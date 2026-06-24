CREATE TABLE ledger_entries (
    entry_id UUID PRIMARY KEY,
    transaction_id UUID NOT NULL REFERENCES transactions(transaction_id),
    account_id UUID NOT NULL REFERENCES accounts(account_id),
    amount NUMERIC(18,4) NOT NULL,
    entry_type VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING',
    created_at TIMESTAMP NOT NULL
) PARTITION BY RANGE (created_at);
CREATE INDEX idx_ledger_acct ON ledger_entries(account_id, created_at);
CREATE INDEX idx_ledger_txn ON ledger_entries(transaction_id);
