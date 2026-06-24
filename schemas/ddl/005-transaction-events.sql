CREATE TABLE transaction_events (
    event_id UUID PRIMARY KEY,
    saga_id UUID NOT NULL,
    transaction_id UUID NOT NULL REFERENCES transactions(transaction_id),
    event_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL
);
CREATE INDEX idx_txn_events_saga ON transaction_events(saga_id);
