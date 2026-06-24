# ADR-005: Cache Invalidation Strategy

**Status:** Accepted

**Context:**
The PayScale system uses a Redis Cluster to cache hot data such as idempotency keys, fraud detection rules, user sessions, and API rate limits. Stale cache data can lead to catastrophic consequences (e.g., using an outdated fraud rule, or incorrectly rejecting an API call due to a stale rate limit). We must define a standardized cache invalidation strategy to ensure consistency between the PostgreSQL database and the Redis cache.

**Decision:**
We will utilize a combination of **Write-Through** and **Cache-Aside with TTL**, depending on the data type.

1. **Idempotency Keys (Strict Consistency required):**
   - **Strategy:** Write-Through (handled by the Orchestrator).
   - **Mechanism:** The Orchestrator strictly writes to Redis (`SETNX`) first. Only if successful does it proceed. The TTL is strictly set to 24 hours. No DB interaction is needed for idempotency keys themselves (they are purely transient state).

2. **Fraud Rules (Eventual Consistency acceptable, High Read throughput):**
   - **Strategy:** Cache-Aside with explicit Invalidation via CDC (Change Data Capture).
   - **Mechanism:** When a fraud rule is updated in PostgreSQL, a Debezium connector captures the change and pushes an event to a Kafka topic (`sys.cache.invalidate`). A dedicated Cache Invalidator service consumes this and deletes the corresponding key in Redis. The next read to the Fraud Service will experience a cache miss, fetch the new rule from PostgreSQL, and populate Redis.
   - **TTL:** All rules have a fallback TTL of 1 hour to prevent eternal staleness if the CDC pipeline fails.

3. **Account Balances:**
   - **Strategy:** NO CACHING.
   - **Mechanism:** To avoid complex distributed cache invalidation anomalies leading to incorrect financial decisions, account balances are **never** cached. All balance checks hit the PostgreSQL primary or a synchronous replica directly. 

**Alternatives Considered:**
- **Write-Behind (Write-Back):** Rejected. Writing to the cache first and asynchronously flushing to the database is extremely fast but poses an unacceptable risk of data loss if the cache node crashes before the flush occurs.
- **Pure TTL (Time-To-Live only):** Rejected for Fraud Rules. Waiting for a TTL to expire before a critical new fraud rule takes effect is dangerous. We need immediate, event-driven invalidation.

**Consequences:**
- **Positive:** We avoid caching the most volatile and critical data (balances), entirely bypassing the hardest problems in distributed cache invalidation. CDC-based invalidation for rules ensures fast propagation of changes without blocking write requests.
- **Negative (Trade-offs):** The CDC invalidation pipeline introduces architectural complexity and moving parts (Debezium + Kafka + Invalidator service).

**Compliance:**
This strategy ensures that security and risk rules (Fraud rules) are updated near real-time, meeting regulatory expectations for responsive risk management.
