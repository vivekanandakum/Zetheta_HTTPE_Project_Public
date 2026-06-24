# Technology Evaluation Matrix

This document provides a comparative analysis of technology options for the three major architectural components: Database, Message Queue, and Cache.

## 1. Database (Distributed Transactional Storage)

**Options Evaluated:** PostgreSQL + Citus, CockroachDB, TiDB

| Criteria | PostgreSQL + Citus | CockroachDB | TiDB |
| :--- | :--- | :--- | :--- |
| **Performance (Write-Heavy)** | High (with careful shard key design) | Medium (consensus overhead) | Medium-High (separate storage/compute) |
| **Operational Complexity** | Medium (if managed) to High (if self-hosted) | Low (built for easy scaling) | Medium |
| **Cost** | Low-Medium (open source, standard hardware) | Medium-High (Enterprise features cost) | Medium |
| **Team Expertise** | High (Team already uses PostgreSQL) | Low | Low |
| **Consistency / Isolation** | Strict Serializable available | Strict Serializable by default | Snapshot Isolation (default), Serializable |
| **Community Support** | Excellent (PostgreSQL ecosystem) | Strong | Strong |

**Selection:** PostgreSQL + Citus (or CockroachDB). Given the existing team expertise in PostgreSQL and the strict budget ceiling ($45k/mo), PostgreSQL with Citus offers the most cost-effective path to horizontal sharding while reusing existing knowledge. See `ADR-002`.

---

## 2. Message Queue (Asynchronous Event Bus)

**Options Evaluated:** Apache Kafka, RabbitMQ, Amazon SQS

| Criteria | Apache Kafka | RabbitMQ | Amazon SQS |
| :--- | :--- | :--- | :--- |
| **Throughput** | Extremely High (>1M msg/sec) | Medium (starts degrading at high volumes) | Extremely High (virtually unlimited) |
| **Latency** | Low (ms level) | Low (ms level) | Medium-Low (tens of ms) |
| **Operational Complexity** | High (ZooKeeper/KRaft, partition tuning) | Medium | Very Low (Fully Managed) |
| **Event Sourcing Support** | Excellent (log retention, replay) | Poor (messages deleted on ack) | Poor (no replay capability) |
| **Exactly-Once Semantics** | Supported (Transactional Producer/Consumer) | Not natively supported | Not supported |
| **Cost** | Medium (Compute/Storage heavy) | Low-Medium | Variable (Pay per request, can be high at scale) |

**Selection:** Apache Kafka. Kafka uniquely supports event sourcing (immutable audit trails required by RBI) and exactly-once semantics, which are critical for financial transactions. See `ADR-001`.

---

## 3. Cache Layer

**Options Evaluated:** Redis Cluster, Memcached, Hazelcast

| Criteria | Redis Cluster | Memcached | Hazelcast |
| :--- | :--- | :--- | :--- |
| **Performance** | Extremely High (sub-ms) | Extremely High (sub-ms) | High |
| **Data Structures** | Rich (Strings, Hashes, Lists, Sets, Sorted Sets) | Simple (Strings only) | Rich (Map, Queue, Ringbuffer) |
| **Persistence / Durability**| Yes (AOF / RDB) | No (In-memory only) | Yes |
| **Clustering / Sharding** | Native (Redis Cluster) | Client-side only | Native |
| **Operational Complexity** | Medium | Low | Medium |

**Selection:** Redis Cluster. The rich data structures in Redis are necessary for complex use cases like rate-limiting (sliding windows), idempotency keys, and circuit breaker state tracking. Memcached is too simple, and Hazelcast introduces unnecessary JVM overhead.
