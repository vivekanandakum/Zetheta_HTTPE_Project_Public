CREATE TABLE fraud_rules (
    rule_id UUID PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL,
    rule_definition JSONB NOT NULL,
    action VARCHAR(50) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL
);
