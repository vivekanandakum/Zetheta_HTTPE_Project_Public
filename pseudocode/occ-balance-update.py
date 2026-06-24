import time
import random
from db_connection import db # Mock database connection

MAX_RETRIES = 5
BASE_BACKOFF_MS = 10

def update_balance_occ(account_id, amount, transaction_type):
    """
    Updates the account balance using Optimistic Concurrency Control (OCC).
    amount: positive for credit, negative for debit.
    """
    for attempt in range(MAX_RETRIES):
        try:
            # 1. Start Transaction
            db.begin()
            
            # 2. Read current state and version
            # Using REPEATABLE READ isolation to prevent non-repeatable reads
            account = db.execute(
                "SELECT available_balance, version FROM accounts WHERE account_id = %s", 
                (account_id,)
            )
            
            if not account:
                db.rollback()
                raise Exception("Account not found")
                
            current_balance = account['available_balance']
            current_version = account['version']
            
            # 3. Business Logic Validation
            new_balance = current_balance + amount
            if new_balance < 0:
                db.rollback()
                raise Exception("Insufficient funds")
                
            # 4. Attempt Update with Version Check (The OCC magic)
            # This UPDATE will only affect 1 row if the version hasn't changed.
            # If another transaction updated the row, the version would be different,
            # and this UPDATE will affect 0 rows.
            result = db.execute("""
                UPDATE accounts 
                SET available_balance = %s, version = version + 1, updated_at = NOW()
                WHERE account_id = %s AND version = %s
            """, (new_balance, account_id, current_version))
            
            if result.rows_affected == 0:
                # Version mismatch! Another transaction beat us to it.
                db.rollback()
                raise ConcurrentModificationException()
                
            # 5. Insert Ledger Entry
            db.execute("""
                INSERT INTO ledger_entries (entry_id, account_id, amount, entry_type, created_at)
                VALUES (uuid_generate_v7(), %s, %s, %s, NOW())
            """, (account_id, amount, transaction_type))
            
            # 6. Commit Transaction
            db.commit()
            return new_balance
            
        except ConcurrentModificationException:
            # Handle OCC failure with exponential backoff and jitter
            if attempt == MAX_RETRIES - 1:
                raise Exception("Max retries exceeded due to high contention")
            
            sleep_time = (BASE_BACKOFF_MS * (2 ** attempt)) + random.uniform(0, 5)
            time.sleep(sleep_time / 1000.0)
            
        except Exception as e:
            # Handle other errors (e.g., Insufficient funds)
            db.rollback()
            raise e
