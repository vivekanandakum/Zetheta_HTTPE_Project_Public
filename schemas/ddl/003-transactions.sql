CREATE TABLE transactions (
    transaction_id UUID PRIMARY KEY,
    idempotency_key VARCHAR(128) UNIQUE NOT NULL,
    transaction_type VARCHAR(50) NOT NULL,
    source_account_id UUID REFERENCES accounts(account_id),
    destination_account_id UUID REFERENCES accounts(account_id),
    amount NUMERIC(18,4) NOT NULL,
    status VARCHAR(50) NOT NULL,
    saga_id UUID NOT NULL,
    failure_reason VARCHAR(500),
    created_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    metadata JSONB DEFAULT '{}'
) PARTITION BY RANGE (created_at);
CREATE INDEX idx_txn_source ON transactions(source_account_id, created_at);
CREATE INDEX idx_txn_dest ON transactions(destination_account_id, created_at);
