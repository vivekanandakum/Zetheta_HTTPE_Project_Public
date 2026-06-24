CREATE TABLE notification_log (
    notification_id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(user_id),
    transaction_id UUID REFERENCES transactions(transaction_id),
    notification_type VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL
);
