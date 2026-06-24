# ADR-002: Migrate from Monolithic PostgreSQL to Sharded PostgreSQL (via Citus)

**Status:** Accepted

**Context:**
The current monolithic PostgreSQL 15 database is the primary bottleneck for the PayScale system (Load test BN-001: Connection pool exhaustion at 1,800 TPS). To achieve the target of 12,000+ TPS (bursting to 18,000 TPS) with a latency budget of <100ms, a single primary database node is insufficient for the write volume. We must transition to a horizontally scalable database architecture while strictly maintaining ACID properties, exactly-once semantics, and complex relational constraints required for financial ledgers. Furthermore, the infrastructure budget is capped at $45,000/month, and the existing engineering team has deep expertise in PostgreSQL.

**Decision:**
We will adopt a sharded database architecture using **PostgreSQL with the Citus extension** (or equivalent managed distributed PostgreSQL).
- **Topology:** A coordinator node routing queries to multiple worker nodes (shards).
- **Deployment:** Self-managed or fully managed (e.g., Azure Cosmos DB for PostgreSQL) depending on final cost analysis, but fundamentally retaining the PostgreSQL engine.
- **Connection Pooling:** PgBouncer will be deployed in front of the database nodes to multiplex the 2,000+ required connections down to a manageable number for the database engine.

**Alternatives Considered:**
- **CockroachDB / TiDB (New Distributed SQL):** Rejected. While these are excellent, purpose-built distributed SQL databases offering strong consistency, they introduce a massive paradigm shift for the team. The migration risk is high given the 15-day Diwali deadline. The consensus protocols (Raft) in these systems can also introduce higher latency floors compared to raw PostgreSQL.
- **NoSQL (e.g., MongoDB, Cassandra):** Rejected. NoSQL databases scale writes exceptionally well but sacrifice strict ACID guarantees out-of-the-box, relying on eventual consistency. Financial ledgers (double-entry bookkeeping) require multi-row transactions with strict serializability or snapshot isolation. Implementing these guarantees at the application layer over a NoSQL store is error-prone.
- **Vertical Scaling (Bigger EC2 Instance):** Rejected. Upgrading to the largest available instance type provides only temporary relief, creates a massive single point of failure, and is not cost-effective long-term.

**Consequences:**
- **Positive:** We achieve horizontal write scalability while retaining the familiar PostgreSQL ecosystem, dialect, and tooling (pg_dump, EXPLAIN ANALYZE, existing ORMs). We leverage the team's existing expertise.
- **Negative (Trade-offs):** Cross-shard queries and transactions become significantly more expensive or are unsupported depending on the configuration. The schema must be carefully designed around a strong shard key (e.g., `account_id`) to ensure most queries are single-shard.

**Compliance:**
PostgreSQL supports transparent data encryption (via extensions or disk-level encryption) to meet PCI-DSS requirements. By deploying the cluster entirely within AWS `ap-south-1` (Mumbai), we satisfy the RBI Data Localization Directive.
