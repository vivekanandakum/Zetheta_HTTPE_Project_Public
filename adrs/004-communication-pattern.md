# ADR-004: Synchronous vs. Asynchronous Communication Patterns

**Status:** Accepted

**Context:**
A payment transaction involves multiple microservices: API Gateway, Orchestrator, Fraud, Payment, Account, Notification, and Audit. We must decide which inter-service communications block the client response (synchronous) and which happen in the background (asynchronous). Strict latency budgets (<100ms p99) force us to minimize synchronous calls, but financial risk and user experience require immediate validation.

**Decision:**
We will adopt a **Hybrid Communication Pattern**:
1. **Synchronous (REST/gRPC):** Used ONLY for the critical path required to validate and commit the transaction.
   - Client -> API Gateway -> Orchestrator
   - Orchestrator -> Fraud Service (with strict 15ms circuit breaker timeout)
   - Orchestrator -> Payment Service -> Database
2. **Asynchronous (Event-Driven via Kafka):** Used for all post-commit operations.
   - Outbox CDC -> Kafka
   - Kafka -> Notification Service
   - Kafka -> Audit & Compliance
   - Kafka -> Reconciliation

**Alternatives Considered:**
- **Fully Synchronous:** Rejected. Calling Notification and Audit services synchronously during the payment flow would push p99 latency well above 100ms and make the payment availability dependent on the availability of non-critical services (violating the Bulkhead pattern).
- **Fully Asynchronous (Event Sourcing end-to-end):** Rejected. While highly scalable, returning a "202 Accepted" to the client and requiring them to poll for status provides a poor user experience for P2P payments where users expect immediate confirmation of funds transfer.

**Consequences:**
- **Positive:** We decouple non-critical services, ensuring that a failure in the SMS provider does not prevent users from sending money. We strictly control the latency of the critical path.
- **Negative (Trade-offs):** We must implement robust CDC (Change Data Capture) and the Outbox Pattern to bridge the synchronous database commit with the asynchronous Kafka publication safely.

**Compliance:**
By keeping the fraud check in the synchronous path, we ensure no transaction is committed without passing real-time velocity and risk checks, complying with RBI security mandates.
