# ADR-003: Database Sharding Strategy (Hash-Based)

**Status:** Accepted

**Context:**
To support 12,000 TPS, the PostgreSQL database must be sharded. We must choose a shard key and a distribution strategy. The data must reside entirely within India (RBI requirement). Transactions frequently occur between accounts, so cross-shard transactions are a major concern.

**Decision:**
We will use **Hash-Based Sharding** with `account_id` as the primary shard key, distributed via a consistent hashing ring.
- **Shard Key:** `account_id`
- **Distribution:** `hash(account_id) % N` (where N is the number of virtual shards on the consistent hashing ring).
- **Topology:** We will start with 4 physical shards (primary + 1 synchronous replica each) deployed in AWS `ap-south-1`.

**Alternatives Considered:**
- **Range-Based Sharding (e.g., A-M, N-Z):** Rejected. Account UUIDs are naturally random, making range sharding identical to hash sharding, but if we used sequentially generated IDs, it would lead to massive hot spots on the newest shard.
- **Geographic Sharding (North vs. South India):** Rejected. P2P payments often occur across state lines, creating too many cross-shard transactions. Additionally, geographic distribution in India is skewed heavily toward major metros, creating severe data imbalances.
- **`user_id` as Shard Key:** Rejected. While it keeps a user's multiple accounts on the same shard, P2P transfers are between different users anyway. `account_id` is more granular.

**Consequences:**
- **Positive:** Hash-based sharding provides the most mathematically uniform distribution of data and write load. It minimizes the risk of a single "hot" merchant crashing a specific node.
- **Negative (Trade-offs):** 100% of P2P transactions between random accounts have a `(N-1)/N` probability of being cross-shard (where N is the number of shards). With 4 shards, 75% of P2P transactions are cross-shard. We must use a Two-Phase Commit (2PC) or an orchestrator (Saga) to handle these safely.

**Compliance:**
All shards will be deployed strictly within Indian AWS regions. The uniform distribution of data ensures we do not hit physical storage limits, maintaining the required 2-year hot data retention.
