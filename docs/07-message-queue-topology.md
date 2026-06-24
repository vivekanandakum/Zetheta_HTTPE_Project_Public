# Message Queue Topology Design

This document details the configuration of the Apache Kafka message queue designed to handle up to 18,000 TPS of event streaming.

## 1. Topic Structure

We organize topics by domain events.

| Topic Name | Purpose | Partitions | Retention | Key Strategy |
| :--- | :--- | :--- | :--- | :--- |
| `tx.events.completed` | Downstream processing (notifications, audit) | 64 | 7 Days | `account_id` |
| `tx.events.failed` | Failed txns for logging and alerting | 16 | 7 Days | `account_id` |
| `sys.fraud.flagged` | Transactions flagged for manual review | 8 | 30 Days | `transaction_id` |
| `merchant.settlements` | End-of-day batch settlement commands | 16 | 14 Days | `merchant_id` |

**Partition Count Calculation:** 
For `tx.events.completed`:
- Target throughput: 18,000 msgs/sec.
- Single consumer throughput capacity (Notification Service): ~300 msgs/sec.
- Minimum partitions required = 18,000 / 300 = 60.
- We choose 64 partitions to allow smooth distribution across a consumer group size that is a power of 2 (e.g., 16, 32, or 64 pods).

## 2. Consumer Group Topology

**Consumer Group: `cg-notifications`**
- Subscribes to: `tx.events.completed`
- Pods: 32 (Auto-scaling up to 64)
- Processing: Each pod handles 2 partitions. If lag exceeds 10,000 messages (monitored via Prometheus), the Horizontal Pod Autoscaler (HPA) scales the group to 64 pods, where each pod processes 1 partition.

**Consumer Group: `cg-audit`**
- Subscribes to: `tx.events.completed`, `tx.events.failed`
- Pods: 8 (Batch writing to S3)
- Processing: Optimized for high-throughput batching rather than low latency. Each pod handles 8 partitions.

## 3. Exactly-Once Semantics (EOS) Implementation

To ensure events are published to Kafka *only* if the database transaction commits (and *guaranteed* to be published if it does commit), we use the **Transactional Outbox Pattern with Change Data Capture (CDC)**.

1. **Dual Write Avoidance:** The Payment Service does NOT call `kafka.send()` directly. Instead, as part of the ACID transaction that updates balances, it `INSERT`s an event payload into the `transaction_events` outbox table.
2. **Debezium (CDC):** A Debezium connector tails the PostgreSQL Write-Ahead Log (WAL). When it sees a commit containing inserts to `transaction_events`, it publishes those events to the Kafka topics.
3. **Producer EOS:** Debezium produces to Kafka using `enable.idempotence=true` to prevent duplicates during network retries.
4. **Consumer EOS:** The Notification Service stores the processed `transaction_id` in Redis. If a message is re-delivered, it checks Redis and skips processing (idempotent consumer).

## 4. Dead Letter Queue (DLQ) and Retry Policies

If a consumer fails to process a message (e.g., a bug in the code or a dependency outage):
1. **In-Memory Retries:** Consumer attempts 3 rapid retries (e.g., 100ms, 500ms, 1s backoff).
2. **Retry Topic:** If it still fails, the message is pushed to a `tx.events.retry` topic with a delayed consumer (e.g., 5 minutes).
3. **DLQ:** If it fails after 3 cycles through the retry topic, it is pushed to `tx.events.dlq`.
4. **Handling:** Messages in the DLQ trigger a P3 alert. Engineers manually inspect the payloads, fix the underlying issue, and use a script to replay the DLQ back into the main topic.
