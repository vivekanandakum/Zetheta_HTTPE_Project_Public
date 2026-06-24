# Database Sharding Strategy

## 1. Shard Key Selection
The chosen shard key is `account_id`.
**Mathematical Analysis:** UUIDv7 generation provides pseudo-random entropy in the lower bits. A hash function `murmur3(account_id)` provides excellent uniform distribution. For 35 million projected accounts, the probability of any single shard receiving more than `1/N + 0.1%` of the data is statistically negligible.

## 2. Shard Count & Topology
- **Current Load:** 1,200 TPS.
- **Target Load:** 12,000 TPS (burst 18,000).
- **Capacity:** A single heavily-optimized PostgreSQL primary (8 vCPU, 64GB RAM) can handle approximately 4,000 TPS of mixed read/write ledger workload.
- **Topology:** 4 Physical Shards (giving a total capacity of ~16,000 TPS, providing headroom for the 12,000 TPS target, scaling out to 6 shards for 18,000 burst if necessary).
- **Replication:** Each shard has 1 synchronous replica in a different AZ for 99.99% availability.

## 3. Cross-Shard Transactions
Since P2P transfers involve two `account_id`s, 75% of transfers (with 4 shards) will span two shards.
**Protocol:** We use the **Saga Pattern** orchestrated by the application layer.
1. Saga initiates.
2. Debit Shard A (Local transaction). If fails -> abort.
3. Credit Shard B (Local transaction). If fails -> orchestrator triggers compensating transaction on Shard A (Credit back).
This avoids the strict locking overhead of Two-Phase Commit (2PC) across network boundaries, preserving throughput.

## 4. Shard Rebalancing
As we grow from 4 to 8 shards, we use **Consistent Hashing** with Virtual Nodes.
- We map 1,024 "virtual shards" to our 4 physical nodes.
- When adding a 5th node, we reassign 20% of the virtual shards to the new node.
- **Procedure without downtime:** Logical replication (e.g., pglogical) is set up from the old node to the new node for the specific virtual shards. Once synced, a brief (<1 second) write lock is applied to those specific accounts, routing is updated in PgBouncer, and the lock is released.

## 5. Routing Layer
The application uses a routing lookup mechanism. The API Gateway forwards the request to the Payment Service. The Payment Service applies the consistent hashing algorithm `hash(account_id) % 1024` to determine the virtual shard, then checks an in-memory cached routing table (synced from Redis) to map the virtual shard to the physical JDBC connection string.

## 6. Failure Handling
If Shard 2 Primary fails:
1. Connections to Shard 2 timeout.
2. Patroni promotes Shard 2 Replica to Primary.
3. PgBouncer detects the topology change and updates connection pools.
4. During the 10-20s failover, transactions destined for Shards 1, 3, and 4 succeed normally. Transactions destined for Shard 2 queue or return 503 Service Unavailable (handled gracefully by the app).
5. In-flight cross-shard transactions where Shard 2 was involved will trigger the Saga compensation logic.

## 7. Data Locality
To comply with RBI, all shards are pinned to AWS `ap-south-1` (Mumbai). No cross-region replication is permitted outside of India. Multi-AZ deployments handle fault tolerance while satisfying the residency mandate.
