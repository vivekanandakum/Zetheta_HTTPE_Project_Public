# Architecture Review Board (ARB) Presentation Outline

**Title:** TRANSACTION TITAN: The Scale Architect
**Presenter:** [Intern Name]
**Duration:** 15 Minutes

## Slide 1: Executive Summary & Problem Statement
- **The Challenge:** Scaling PayScale from 1,200 TPS to 12,000+ TPS for the Diwali surge.
- **Constraints:** $45k/mo budget, India data localization, <100ms p99 latency, zero data loss.
- **The Solution:** A decoupled, horizontally sharded, event-driven architecture using PostgreSQL + Citus, Kafka, and Redis.

## Slide 2: High-Level Architecture
- *Visual:* `system-architecture.png`
- Walkthrough of the synchronous critical path (Gateway -> Orchestrator -> DB).
- Walkthrough of the asynchronous path (CDC -> Kafka -> Notifications/Audit).
- Explanation of the Hybrid Communication Pattern.

## Slide 3: Database Sharding Strategy (The Core)
- Why a single PostgreSQL node fails at 1,800 TPS.
- **Decision:** Hash-based sharding on `account_id`.
- **Cross-Shard Txns:** Handled via the Saga pattern to avoid distributed locks.
- **Data Locality:** All shards deployed in `ap-south-1`.

## Slide 4: Concurrency & Consistency
- The Write-Skew problem in financial ledgers.
- **Solution:** Optimistic Concurrency Control (OCC) using version vectors.
- Why OCC is superior to pessimistic locking for our 12,000 TPS target.
- Exactly-Once Semantics (EOS) using Idempotency Keys (Redis) and Transactional Outbox.

## Slide 5: Fault Tolerance & Resilience
- Circuit Breaker design (e.g., CB-FRAUD 15ms timeout).
- Fallback strategies (graceful degradation vs fail-fast).
- DB failover mechanism (Patroni + PgBouncer).

## Slide 6: Capacity Planning & Budget
- Projected compute (Graviton2 ARM instances for cost efficiency).
- **Total Cost:** ~$22,250 / month (well below the $45k ceiling).
- Leaves massive headroom for 24,000 TPS bursts.

## Slide 7: Conclusion & ARB Q&A Prep
- System is horizontally scalable, fault-tolerant, and cost-effective.
- Prepared to answer deep-dives on sharding, OCC, and failure scenarios.
