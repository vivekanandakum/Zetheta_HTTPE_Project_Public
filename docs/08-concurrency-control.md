# Concurrency Control & Distributed Locking

## 1. Concurrency Anomalies and OCC Correctness

Financial systems must prevent critical anomalies such as double-spending (lost updates) and write-skew (inconsistent reads leading to invalid writes).

### The Problem: Write-Skew Anomaly
Imagine Account A has 1000 INR. Two concurrent transactions try to debit it:
- Txn 1: Debits 800 INR. Reads balance = 1000.
- Txn 2: Debits 600 INR. Reads balance = 1000.

Under `SNAPSHOT ISOLATION`, both transactions see the original balance of 1000. They both validate that `1000 - 800 > 0` and `1000 - 600 > 0`.
If both commit successfully, the final balance is `-400 INR`, which violates the `available_balance >= 0` invariant.

### The Solution: Optimistic Concurrency Control (OCC)
We use OCC via a `version` integer column on the `accounts` table.

**Correctness Argument:**
1. Both Txn 1 and Txn 2 read: `balance = 1000, version = 1`.
2. Txn 1 executes: `UPDATE accounts SET balance = 200, version = 2 WHERE account_id = 'A' AND version = 1`.
3. Txn 1 commits. The database now has `version = 2`.
4. Txn 2 executes: `UPDATE accounts SET balance = 400, version = 2 WHERE account_id = 'A' AND version = 1`.
5. **The Magic:** The `WHERE version = 1` clause in Txn 2 will match **0 rows** because Txn 1 already changed the version to 2.
6. Txn 2 detects that `rows_affected == 0`, rolls back, and retries.
7. On retry, Txn 2 reads `balance = 200, version = 2`. It validates `200 - 600 < 0` and legitimately fails for insufficient funds.

This mechanism entirely prevents write-skew and lost updates without holding long-lived pessimistic database locks (`SELECT FOR UPDATE`), thereby maximizing throughput.

## 2. Distributed Locking with Fencing Tokens

For operations that strictly require single-threaded execution across the cluster (e.g., triggering a merchant settlement batch process exactly once at midnight), OCC on a row is not enough. We need a Distributed Lock.

We implement **Redlock** (via Redis) but enhance it with **Fencing Tokens** to handle edge cases where a process pauses (e.g., JVM Garbage Collection) and loses the lock without knowing it.

1. **Acquire Lock:** Process A acquires lock `settlement_lock_M123` from Redis and receives a fencing token (e.g., an incrementing integer `token=5`).
2. **Execute:** Process A begins processing.
3. **GC Pause:** Process A freezes for 30 seconds. Redis TTL expires. The lock is released.
4. **New Lock:** Process B acquires the lock and receives `token=6`. Process B writes to the database successfully (the DB enforces `token >= current_token`).
5. **Wake Up:** Process A wakes up and tries to write to the database using `token=5`.
6. **Rejection:** The database rejects Process A because its fencing token (5) is older than the current token (6) stored on the resource.

## 3. Database Isolation Levels

To balance correctness and performance, different isolation levels are used depending on the query type:

| Query Type | Isolation Level | Justification |
| :--- | :--- | :--- |
| **Balance Debit/Credit** | `REPEATABLE READ` | Used in conjunction with OCC. Ensures we don't see phantom reads during the validation phase before the UPDATE. |
| **Dashboard Balance Read** | `READ COMMITTED` | The user dashboard only needs the latest committed data. `READ COMMITTED` provides the highest throughput for read-heavy operations. |
| **Reconciliation Batch** | `SNAPSHOT ISOLATION` (or `REPEATABLE READ`) | Ensures the reconciliation job sees a perfectly consistent snapshot of all accounts at a specific point in time, unaffected by ongoing transactions. |
| **Audit Queries** | `SERIALIZABLE` | For strict regulatory audits where anomalous reads are strictly forbidden. |
