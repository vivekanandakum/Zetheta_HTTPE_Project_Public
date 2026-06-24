# Performance Budget (Target: 100ms p99)

This document breaks down the 100ms p99 latency target into distinct budgets across the critical synchronous path for a P2P transaction.

| Processing Stage | Budget (ms) | Justification |
| :--- | :--- | :--- |
| **API Gateway (SSL + routing)** | 3-5 | Hardware SSL offload + in-memory routing in Kong. |
| **Authentication / JWT validation** | 2-3 | Local validation within the Gateway using cached public keys. No DB call. |
| **Idempotency check (Redis GET)** | 1-2 | Single `SETNX` operation against the local AZ Redis cluster. Sub-ms network hop. |
| **Fraud detection (sync path)** | 10-15 | Highly optimized ONNX inference using pre-calculated features from Redis. Circuit breaker cuts off at 15ms. |
| **Database read (account balance)** | 3-5 | Indexed query on the `account_id` shard. |
| **Business logic (validation)** | 1-2 | In-memory computation in Kotlin/Java. No I/O. |
| **Database write (debit + ledger)** | 8-15 | Transactional write with `fsync` overhead (WAL flush) plus row updates and Outbox inserts. |
| **Response serialization** | 2-3 | JSON serialization and transmission back through the gateway. |
| **TOTAL (worst case path)** | **30-50** | **Provides ~50ms of headroom** to account for network jitter, GC pauses, or OCC retry loops before violating the 100ms p99 target. |
