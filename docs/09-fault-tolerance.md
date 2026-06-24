# Fault Tolerance Design

At 12,000 TPS, hardware failures, network partitions, and software bugs are not probabilities; they are certainties. This document details the fault tolerance mechanisms implemented to prevent cascade failures.

## 1. Circuit Breakers

Circuit breakers wrap calls to external or downstream services to prevent thread pool exhaustion and degrade gracefully.

| Circuit Breaker | Protected Service | Threshold | Timeout | Fallback Behavior |
| :--- | :--- | :--- | :--- | :--- |
| **CB-FRAUD** | Fraud Detection | 3 / 10s | 15s | Allow txn; flag for manual review |
| **CB-NOTIFY** | Notification | 5 / 30s | 60s | Queue notification; proceed |
| **CB-DB-PRIMARY** | PostgreSQL Primary | 2 / 5s | 10s | Route reads to replica; queue writes |
| **CB-DB-REPLICA** | PostgreSQL Replica | 5 / 10s | 30s | Route reads to primary (rate limited) |
| **CB-CACHE** | Redis Cluster | 3 / 5s | 20s | Bypass cache; query DB directly |
| **CB-SETTLEMENT** | Settlement Batch | 2 / 5s | 60s | Queue settlement for next cycle |

## 2. Bulkhead Isolation

To prevent a failure in one component from consuming resources needed by healthy components, we implement Bulkheads (Thread/Connection Pool isolation).

| Component | Resource Allocation | Rationale |
| :--- | :--- | :--- |
| **API Gateway HTTP Threads** | 50% max allocated to any single downstream service. | Prevents a slow Payment Service from blocking API Gateway threads used for Account Service reads. |
| **PgBouncer Connections** | Max 1000 conns for `transactions`, 500 for `accounts`, 200 for `audit`. | Ensures high-volume `transactions` inserts cannot starve `accounts` read queries. |
| **Kafka Consumers** | Separate Pods/JVMs for Notifications vs. Audit. | A slow Notification push won't slow down regulatory audit logging. |

## 3. Retry Policies (with Jitter)

Retries are only applied to transient errors (e.g., Network timeouts, HTTP 503, OCC conflicts) and never to business logic errors (e.g., HTTP 400, Insufficient Funds).

All retries implement **Exponential Backoff with Jitter** to prevent the "Thundering Herd" problem.
- *Formula:* `sleep = (base_ms * 2^attempt) + random(0, jitter_max)`

| Operation | Max Retries | Base Backoff |
| :--- | :--- | :--- |
| OCC Database Update | 5 | 10ms |
| Internal gRPC/REST Call | 3 | 50ms |
| External API Call (e.g., SMS) | 3 | 500ms |
| Kafka Publish (Idempotent) | `MAX_INT` | N/A (Handled by librdkafka) |

## 4. Idempotency

All payment intent endpoints require a client-generated UUIDv4 `idempotency_key` (See `pseudocode/idempotency-handler.py`). This guarantees that network retries from the client do not result in double-charges. The key is stored in Redis with a 24-hour TTL.

## 5. Graceful Degradation

- **Search/History:** If the read-replica falls too far behind (high replication lag), the API will disable transaction search rather than serving highly stale data or overloading the primary.
- **Cache Misses:** If Redis is down, we implement strict rate limits on the database to prevent cache-stampede from bringing down the database.

## 6. Chaos Engineering Strategy

We utilize Chaos Mesh (or similar tools) to actively inject faults in staging to validate these mechanisms. See the FMEA document (`docs/13-fmea.md`) for detailed experiments covering pod kills, network latency, and memory leaks.
