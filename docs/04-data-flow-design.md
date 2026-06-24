# Data Flow Design

This document describes the critical data flows in the PayScale HTTPE system, detailing synchronous vs. asynchronous paths, timeout behavior, and compensation logic.

## 1. P2P Payment Transaction Flow (Happy Path + Failure Scenarios)

The P2P payment flow requires strict ACID guarantees and must be processed synchronously up to the point of committing the transaction to the database, ensuring the user receives immediate confirmation. Post-commit actions (notifications, audit) are handled asynchronously.

### Synchronous Path (Critical Path)
1. **API Gateway:** Receives the request, performs rate limiting and JWT validation.
2. **Orchestrator:** Checks Redis for the `idempotency_key`. If it exists, returns the cached response. If not, sets it with status `PROCESSING`.
3. **Fraud Service:** Synchronous call to evaluate the transaction. (Timeout: 15ms).
4. **Payment Service & DB:** The core transaction.
   - Read sender balance.
   - Validate sufficient funds.
   - Decrement sender balance, increment receiver balance, and insert two ledger entries within a single database transaction.
   - **OCC Check:** If the balance version has changed since reading, the transaction is rejected and the service retries (with backoff).
5. **Orchestrator:** Upon DB success, updates the idempotency key to `COMPLETED` and returns `200 OK` to the client.

### Asynchronous Path (Post-Commit)
1. **Outbox Relay:** A background process (e.g., Debezium) reads the committed transaction event from the database's outbox table and publishes it to Kafka.
2. **Notification Service:** Consumes the Kafka event and pushes a WebSocket/FCM notification to the receiver.

### Failure Scenarios & Compensation
- **Fraud Timeout:** If the fraud service takes >15ms, the Circuit Breaker trips. The fallback behavior allows the transaction to proceed but flags it in the database for asynchronous manual review.
- **DB Write Failure (e.g., Node Crash mid-txn):** The orchestrator receives a 500 error from the payment service. It updates the idempotency key to `FAILED` and returns a `500 Internal Server Error`. The sender is not debited because the DB transaction was rolled back.
- **Outbox Publish Failure:** If Kafka is down, the database transaction is already committed. The outbox relay will continuously retry publishing until Kafka is available, ensuring eventual consistency for downstream services.

---

## 2. Batch Merchant Settlement Flow

Merchant settlements aggregate thousands of transactions into a single payout. This is inherently a bulk, asynchronous process.

### Asynchronous Path
1. **Scheduler:** Triggers the Settlement Service at EOD.
2. **Settlement Service:** Queries the `ledger_entries` table for all un-settled transactions for a merchant.
3. **Aggregation:** Sums the transactions and calculates fees.
4. **DB Transaction:** Deducts the aggregated amount from the `SETTLEMENT_POOL` account and credits the merchant's `CURRENT` account. Updates the status of the underlying `ledger_entries` to `SETTLED`.
5. **Notification:** Publishes a `SettlementCompleted` event to Kafka.

### Failure Handling
- **Deadlocks:** Batch operations are prone to deadlocks. Settlements must sort accounts by `account_id` before acquiring any locks (if pessimistic) or rely on OCC retries (if optimistic).
- **Partial Failure:** Handled via the Saga pattern. If the credit to the merchant account fails, the debit to the settlement pool must be reversed (compensating transaction).

---

## 3. System Failover Flow (Database Primary Failure)

Ensuring 99.99% availability requires automated failover if the primary database node crashes.

1. **Failure Detection:** Patroni (or similar high-availability manager) detects that the primary PostgreSQL node is unresponsive.
2. **Circuit Breaker:** The application's DB circuit breaker (CB-DB-PRIMARY) trips after 2 failures in 5 seconds.
3. **Application Fallback:** The application queues incoming write requests or rejects them with a `503 Service Unavailable` with a `Retry-After` header. Read requests are routed to the replica.
4. **Promotion:** Patroni promotes the synchronous standby replica to the new primary. This process takes ~10-20 seconds.
5. **Recovery:** The circuit breaker enters a half-open state, probes the new primary, and upon success, resumes normal write operations. In-flight transactions during the failure window are rolled back and must be retried by the client (handled by the idempotency key).
