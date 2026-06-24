# Project Reflection

The ZeTheta High-Throughput Transaction Processing Engine (HTTPE) project presented a formidable challenge: scaling an architecture from 1,200 TPS to 12,000+ TPS within a strict 15-day simulated timeframe and a $45,000/month infrastructure budget. This required a fundamental paradigm shift from a monolithic mindset to distributed systems thinking.

### Key Learnings
1. **The Cost of Consistency:** In a monolithic PostgreSQL database, ACID guarantees are practically free. In a sharded environment, maintaining consistency across shards requires complex patterns like Sagas or Two-Phase Commits. Designing the P2P payment flow to use an Orchestrator with compensating transactions was a profound learning experience in balancing consistency with availability and throughput.
2. **Exactly-Once Semantics are Hard:** Ensuring that a financial transaction is processed exactly once, despite network timeouts, pod crashes, and message broker failures, touches every layer of the stack. Combining client-side Idempotency Keys (stored in Redis) with the Transactional Outbox Pattern (using Debezium CDC and Kafka) provided a robust, mathematically sound solution to this problem.
3. **Performance Budgeting:** Treating latency as a strict budget (100ms p99) was highly effective. It forced the decision to move Notifications and Audit logging out of the synchronous path and into Kafka. It also highlighted the necessity of extremely fast, localized fraud inference.

### Trade-off Decisions
The most difficult decision was selecting the sharding strategy. While a Geographic shard key (`ap-south` vs `ap-north`) might seem appealing for data locality, the mathematical reality is that it creates severe hot spots. I opted for Hash-Based Sharding on `account_id`. The trade-off is a high percentage (75%) of cross-shard transactions for P2P payments, which increases orchestration overhead, but the benefit of perfectly uniform data and write distribution is mandatory for surviving massive traffic spikes like the Diwali sale.

Another significant trade-off was choosing Optimistic Concurrency Control (OCC) over pessimistic locking. Pessimistic locks (`SELECT FOR UPDATE`) are easier to reason about but cause severe thread pooling bottlenecks under high contention. OCC pushes the complexity to the application layer (handling retries with exponential backoff) but allows the database to process vastly more concurrent operations.

### Conclusion
This project successfully transformed a brittle, vertically scaled system into a resilient, horizontally scalable architecture. By rigorously applying circuit breakers, bulkheads, and event-driven decoupling, the new design not only meets the 12,000 TPS target but provides the foundational elasticity to scale well beyond it in the future.
