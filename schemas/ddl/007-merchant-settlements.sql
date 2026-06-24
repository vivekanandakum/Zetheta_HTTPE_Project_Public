CREATE TABLE merchant_settlements (
    settlement_id UUID PRIMARY KEY,
    merchant_account_id UUID NOT NULL REFERENCES accounts(account_id),
    total_amount NUMERIC(18,4) NOT NULL,
    fee_amount NUMERIC(18,4) NOT NULL,
    net_amount NUMERIC(18,4) NOT NULL,
    transaction_count INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL,
    settlement_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP
);
CREATE INDEX idx_merch_settle ON merchant_settlements(merchant_account_id, settlement_date);
