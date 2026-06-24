# Failure Mode and Effects Analysis (FMEA)

This document evaluates the potential failure modes in the HTTPE architecture.
**Scoring:** Severity (S), Occurrence (O), Detection (D) each rated 1-10. RPN = S x O x D. RPN > 200 requires immediate mitigation.

| ID | Failure Mode | Effect | S | O | D | RPN | Mitigation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FM-001** | Primary DB node failure | All writes to shard fail; in-flight txns lost | 8 | 4 | 2 | 64 | Patroni auto-failover; WAL replication; Client retries with Idempotency Key. |
| **FM-002** | Kafka broker failure (1/3) | Temporary partition unavailability | 5 | 5 | 2 | 50 | Replication factor=3; min.insync=2. Producers auto-retry. |
| **FM-003** | Redis cluster node failure | Cache miss spike; DB load increases 3-5x | 6 | 4 | 2 | 48 | Redis Sentinel failover; bulkhead DB connection limits to prevent stampede. |
| **FM-004** | Network partition between AZs | Replication lag; potential split-brain | 9 | 3 | 4 | 108 | Fencing tokens for distributed locks; quorum writes (Kafka `acks=all`). |
| **FM-005** | Deadlock in accounts table | Affected txns timeout and retry, p99 spikes | 4 | 6 | 3 | 72 | OCC eliminates pessimistic locks; transactions auto-retry with backoff. |
| **FM-006** | Fraud service timeout | Processing halted; p99 latency spikes >100ms | 6 | 5 | 2 | 60 | CB-FRAUD circuit breaker with 15s fallback to allow and flag. |
| **FM-007** | Idempotency key collision | Legitimate txn rejected as duplicate | 7 | 2 | 5 | 70 | UUIDv4 requirement; strict monitoring for unexpected 409 Conflict rejections. |
| **FM-008** | Full Kafka disk | Messages rejected; outbox table grows infinitely | 9 | 3 | 2 | 54 | Alerting at 70% capacity; strict topic retention policies (7 days max). |
| **FM-009** | Certificate expiration (mTLS) | All inter-service communications fail | 10 | 2 | 3 | 60 | Automated rotation via cert-manager 30d before expiry. |
| **FM-010** | Memory leak in orchestrator | Gradual OOM; increasing GC pauses and latency | 6 | 5 | 4 | 120 | Heap alerting at 80%; automatic pod recycling every 12h if necessary. |
| **FM-011** | API Gateway CPU saturation | Gateway drops connections; system unreachable | 9 | 3 | 2 | 54 | HPA scales gateway pods based on CPU > 60%. |
| **FM-012** | Database connection leak | Connection pool exhausted; 503 errors | 8 | 4 | 4 | 128 | PgBouncer enforces hard limits; strict application-level `finally` blocks for closing DB connections. |
| **FM-013** | Malicious burst (DDoS) | Resources exhausted; legitimate traffic dropped | 7 | 6 | 2 | 84 | WAF rules; Redis-backed tiered rate limiting by IP and Account ID. |
| **FM-014** | Debezium CDC failure | Outbox events not published; notifications stall | 5 | 4 | 3 | 60 | Active monitoring of CDC lag; manual restart runbooks. Core payment path unaffected. |
| **FM-015** | AWS AZ Outage (e.g. AZ-1a goes down) | 33% capacity lost instantly | 8 | 2 | 2 | 32 | Multi-AZ ASG auto-scales remaining AZs to cover load; DB/Redis automatically fail over to AZ-1b/1c. |
| **FM-016** | Saga Compensation Failure | Database inconsistency (e.g. debit without credit) | 10 | 2 | 5 | 100 | DLQ for failed compensations; immediate P1 alert; manual reconciliation dashboard. |
| **FM-017** | Redis memory full (No evictions allowed) | New cache writes fail (OOM command) | 7 | 4 | 2 | 56 | Set `maxmemory-policy allkeys-lru` specifically for rate limit keys; dedicated Redis instance for strict Idempotency keys (no eviction). |
| **FM-018** | Slow network between Gateway and Orchestrator | Latency budget violated; client timeouts | 5 | 7 | 3 | 105 | Envoy/Kong connection timeouts set strictly to 100ms; client instructed to retry with same idempotency key. |
| **FM-019** | Clock Skew > 5s on servers | JWT validation fails; timestamps inconsistent | 6 | 2 | 6 | 72 | Chrony/NTP enforced on all nodes; monitoring of clock drift metrics. |
| **FM-020** | Fraud ML Model drift | High false positive rate blocks legitimate txns | 4 | 5 | 8 | 160 | Continuous background model evaluation; shadow deployments of new models. |
| **FM-021** | Bad deployment / Bug in Payment Service | Widespread transaction failures | 9 | 3 | 2 | 54 | Canary deployments (e.g. 5% traffic); automated rollback if 5xx error rate > 1%. |

## Chaos Engineering Strategy
To validate this FMEA, we execute the following Chaos Experiments in staging using Chaos Mesh:
1. **CE-001 (DB Failover):** `kill -9` primary DB node. *Hypothesis:* Patroni promotes replica within 30s. p99 < 5s during failover. Zero committed data loss.
2. **CE-002 (Kafka Latency):** Inject 500ms network delay to Kafka brokers. *Hypothesis:* Outbox CDC lag increases, but primary synchronous payment flow (API -> Orchestrator -> DB) remains unaffected (<100ms).
3. **CE-003 (Pod Death):** Randomly kill 50% of Payment Service pods. *Hypothesis:* ASG provisions replacements within 90s. Error rate stays < 5% during recovery.
4. **CE-004 (Cache Miss Storm):** Flush Redis cache. *Hypothesis:* DB CPU spikes but does not exceed 80% due to PgBouncer limits. Idempotency logic gracefully falls back to DB if cache missed (for critical checks).
5. **CE-005 (Fraud Timeout):** Apply traffic shaping to Fraud Service to force 20s responses. *Hypothesis:* CB-FRAUD trips after 3 requests. Subsequent requests bypass fraud (flagged for review) and complete within 100ms p99.
