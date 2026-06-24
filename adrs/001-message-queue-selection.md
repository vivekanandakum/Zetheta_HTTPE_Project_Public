# ADR-001: Use Apache Kafka over RabbitMQ for Event Streaming

**Status:** Accepted

**Context:**
PayScale is transitioning from a 1,200 TPS monolithic architecture to a distributed microservices architecture capable of handling 12,000+ TPS. The system requires an asynchronous communication backbone to decouple services (e.g., separating core payment processing from notifications and settlements). Critical requirements include:
1. High throughput (capable of handling 12,000 TPS with headroom).
2. Exactly-once processing semantics to prevent duplicate financial transactions.
3. Event sourcing capabilities to maintain a complete, immutable audit trail of transaction state changes, as mandated by RBI regulations.
4. Load test BN-002 identified RabbitMQ as a critical bottleneck due to message acknowledgement backlogs under heavy load.

**Decision:**
We will implement Apache Kafka as the central event streaming platform instead of scaling the existing RabbitMQ cluster or migrating to a cloud-native queue like Amazon SQS.
- **Topology:** A multi-broker Kafka cluster (minimum 3 brokers) spread across availability zones.
- **Topics:** Partitioned by `account_id` to guarantee ordering of events for a specific account.
- **Semantics:** Producers will be configured with `enable.idempotence=true` and `transaction.id` to leverage Kafka's transactional API, ensuring Exactly-Once Semantics (EOS) when combined with the Outbox Pattern.

**Alternatives Considered:**
- **RabbitMQ (Current System):** Rejected. While RabbitMQ supports complex routing, its queue-based architecture deletes messages upon consumption. It does not support event replay natively, which makes event sourcing extremely difficult. Furthermore, it struggles with the target throughput without complex clustering that is harder to manage than Kafka.
- **Amazon SQS:** Rejected. SQS is highly scalable and fully managed, but it only guarantees at-least-once delivery. Deduplication must be handled entirely at the application layer, which adds complexity and risk for financial transactions. Additionally, SQS does not support event replay (it is a queue, not a log).

**Consequences:**
- **Positive:** Kafka's log-based architecture natively supports event sourcing and replayability. Partitioning by `account_id` provides guaranteed ordering. It easily scales horizontally to meet the 12,000+ TPS target.
- **Negative (Trade-offs):** Kafka introduces significant operational complexity (managing brokers, partitions, consumer group rebalancing, and historically ZooKeeper/KRaft). The team lacks deep Kafka expertise, creating a learning curve.
- **Technical Debt:** We must implement the Outbox Pattern to bridge the dual-write problem between the PostgreSQL database and Kafka.

**Compliance:**
Kafka's immutable append-only log strongly aligns with RBI's requirement for a tamper-evident, complete audit trail of all financial transactions. Data retention policies on topics can be configured to meet the 2-year hot data retention mandate.
