# High-Level Architecture Design

This document details the High-Level Design (HLD) for PayScale's High-Throughput Transaction Processing Engine (HTTPE), designed to handle 12,000+ TPS with sub-100ms latency.

## Architecture Overview
The system employs a microservices architecture deployed on an elastic cloud infrastructure, utilizing database sharding and event-driven asynchronous processing to achieve horizontal scalability.

### 1. API Gateway Layer
- **Responsibility:** Request routing, API rate limiting, JWT authentication, SSL termination, and serving as the single entry point for all client requests.
- **Technology:** Kong (or AWS API Gateway). Justification: Kong is highly performant (built on NGINX), supports robust plugin ecosystems for rate limiting (Redis-backed), and handles massive concurrent connections efficiently.
- **Scaling:** Horizontally scaled via Auto-Scaling Groups (ASGs).
- **Failure Handling:** Employs circuit breakers to immediately reject traffic if backend services are down, preventing cascade failures.

### 2. Load Balancer
- **Responsibility:** L7 load balancing, health checks, TLS termination, and traffic distribution across API Gateway instances.
- **Technology:** AWS Application Load Balancer (ALB). Justification: Fully managed, scales automatically to handle massive traffic bursts, native integration with AWS ASGs.
- **Scaling:** Managed by AWS.
- **Failure Handling:** Cross-AZ deployment ensures high availability.

### 3. Transaction Orchestrator
- **Responsibility:** Manages distributed transactions (Sagas) across multiple services. Handles state machine transitions, compensation logic (rollbacks) on failure, and idempotency checks.
- **Technology:** Custom state machine implemented in Kotlin/Java. Justification: For maximum throughput and minimum latency, a custom, lightweight state machine reading from an in-memory Redis cache (for idempotency) is faster than heavy workflow engines like Temporal for this specific, bounded use case.
- **Scaling:** Stateless microservice, horizontally scalable.
- **Failure Handling:** Uses the Outbox pattern to ensure state changes are reliably published to Kafka even if the orchestrator pod crashes mid-flight.

### 4. Payment Processing Service
- **Responsibility:** Core business logic for payments: validating balances, processing debits/credits, currency conversion, and fee calculation.
- **Technology:** Kotlin/Java microservice. Justification: Excellent performance, robust concurrency libraries, and strong typing.
- **Scaling:** Horizontally scalable via ASG based on CPU/Queue metrics.
- **Failure Handling:** Optimistic Concurrency Control (OCC) handles concurrent modifications gracefully by retrying.

### 5. Account Service
- **Responsibility:** Manages user accounts, tier definitions, freezing/unfreezing logic, and CRUD operations on account profiles.
- **Technology:** Kotlin/Java microservice with dedicated database partition/shard.
- **Scaling:** Horizontally scalable.
- **Failure Handling:** Read replicas are utilized if the primary database is overwhelmed.

### 6. Notification Service
- **Responsibility:** Asynchronous delivery of transaction statuses via WebSockets, Push, SMS, and Email.
- **Technology:** Go microservice + Firebase/AWS SNS. Justification: Go's goroutines are highly efficient for maintaining thousands of concurrent WebSocket connections.
- **Scaling:** Scales independently based on notification queue depth.
- **Failure Handling:** Non-critical path. Uses dead-letter queues (DLQ) for failed deliveries.

### 7. Fraud Detection Service
- **Responsibility:** Real-time rule evaluation, ML inference, and velocity checks within a strict 15ms SLA.
- **Technology:** Python/FastAPI or Go + Redis Feature Store + ONNX runtime. Justification: Fast model inference required; ONNX provides optimized execution.
- **Scaling:** Horizontally scalable, highly CPU-bound.
- **Failure Handling:** Protected by a Circuit Breaker (CB-FRAUD). If the service times out (>15ms) or fails, the circuit opens, and transactions are allowed through but flagged for asynchronous manual review.

### 8. Reconciliation Service
- **Responsibility:** Periodic background jobs verifying double-entry bookkeeping constraints and cross-service balance consistency.
- **Technology:** Python/Spark or custom Kotlin service running against a read-replica or analytics database.
- **Scaling:** Scaled vertically or via Spark clusters based on data volume.
- **Failure Handling:** Retries failed jobs; alerts if discrepancies exceed predefined thresholds.

### 9. Audit & Compliance Service
- **Responsibility:** Immutable logging of all state transitions, regulatory report generation, and PII masking.
- **Technology:** Consumes events from Kafka and writes to an append-only datastore (e.g., AWS S3 via Kinesis Firehose).
- **Scaling:** Highly scalable as a simple Kafka consumer.
- **Failure Handling:** Checkpoints Kafka offsets only after successful writes to S3.

### 10. Message Queue / Event Bus
- **Responsibility:** Asynchronous inter-service communication, event sourcing, and buffer against traffic spikes.
- **Technology:** Apache Kafka. Justification: See ADR-001. Unmatched throughput, exactly-once semantics, and replayability.
- **Scaling:** Partitioning topics by `account_id`; scaling brokers horizontally.
- **Failure Handling:** Replication factor of 3, `min.insync.replicas=2` to guarantee no message loss during broker failures.

### 11. Database Layer
- **Responsibility:** ACID-compliant, persistent storage of accounts, ledgers, and transaction states.
- **Technology:** PostgreSQL with Citus extension. Justification: See ADR-002. Sharding enables horizontal write scaling.
- **Scaling:** Horizontal sharding by `account_id`.
- **Failure Handling:** Synchronous replication to standby nodes; automated failover using Patroni. Connection pooling via PgBouncer prevents connection exhaustion.

### 12. Cache Layer
- **Responsibility:** Extremely fast access to hot data (idempotency keys, user sessions, fraud features, rate limit counters).
- **Technology:** Redis Cluster. Justification: Sub-millisecond latency, native clustering, rich data structures.
- **Scaling:** Data partitioned across multiple master nodes.
- **Failure Handling:** Redis Sentinel/Cluster handles automatic master failover. Application falls back to database queries (at degraded performance) if cache is entirely unavailable.

### 13. Observability Stack
- **Responsibility:** Metrics collection, distributed tracing, log aggregation, and alerting.
- **Technology:** Prometheus (Metrics), Grafana (Dashboards), Jaeger (Tracing), ELK Stack (Logging).
- **Scaling:** Deployed on separate, dedicated infrastructure to ensure observability remains available even when the main system is under stress.
- **Failure Handling:** Uses UDP or asynchronous agents (Filebeat/Promtail) to ensure application performance is not impacted if the observability stack goes down.
