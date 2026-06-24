CREATE TABLE accounts (
    account_id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(user_id),
    account_type VARCHAR(50) NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'INR',
    available_balance NUMERIC(18,4) NOT NULL DEFAULT 0 CHECK (available_balance >= 0),
    ledger_balance NUMERIC(18,4) NOT NULL DEFAULT 0,
    version BIGINT NOT NULL DEFAULT 1,
    status VARCHAR(50) NOT NULL,
    tier VARCHAR(50) NOT NULL,
    shard_key INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
CREATE INDEX idx_accounts_user_id ON accounts(user_id);
CREATE INDEX idx_accounts_shard_key ON accounts(shard_key, account_id);
