# Database Schema Design

This document details the database schema design for the PayScale HTTPE project, including indexing, constraints, and time-based partitioning strategies to support 12,000+ TPS.

## 1. Schema Entities

The schema includes the following core entities (see `schemas/erd/erd-diagram.dbml` and `schemas/ddl/*.sql` for exact definitions):
- `users`: Core profile data.
- `accounts`: Financial accounts linked to users, supporting multiple account types.
- `transactions`: Records of payment intents and their lifecycle state.
- `ledger_entries`: Immutable double-entry bookkeeping records for every transaction.
- `transaction_events`: Event sourcing log for the Saga orchestrator.
- `fraud_rules`: Configurable rules for the fraud detection engine.
- `merchant_settlements`: Aggregated settlement records.
- `notification_log`: Tracking of communication with clients.

## 2. Indexing Strategy

Careful indexing is critical for maintaining sub-millisecond query performance on the database:

1. **`accounts` table:**
   - `PRIMARY KEY (account_id)`: UUIDv7 provides time-ordered distribution, reducing B-tree fragmentation.
   - `INDEX (shard_key, account_id)`: Optimizes routing and lookups within a specific shard.
   - `INDEX (user_id)`: To quickly fetch all accounts for a user on login.

2. **`transactions` table:**
   - `PRIMARY KEY (transaction_id)`: UUIDv7.
   - `UNIQUE INDEX (idempotency_key)`: Critical for enforcing exactly-once semantics and preventing duplicate processing at the database level.
   - `INDEX (source_account_id, created_at)` & `INDEX (destination_account_id, created_at)`: To efficiently generate account statements and transaction histories for users.
   - `INDEX (created_at)`: Necessary for time-based partitioning and archival sweeps.

3. **`ledger_entries` table:**
   - `INDEX (account_id, created_at)`: Optimizes balance reconstruction (event sourcing) and settlement aggregation.
   - `INDEX (transaction_id)`: To quickly find the dual-entry (debit/credit) associated with a specific transaction.

## 3. Constraints and Data Integrity

The database relies on strict constraints to guarantee financial correctness before the application layer:
- **`available_balance CHECK (available_balance >= 0)`**: A hard database-level constraint preventing overdrafts. If the application logic fails or a concurrent race condition bypasses OCC, the database will forcefully reject any update that drops the available balance below zero.
- **Foreign Keys**: Enforce referential integrity between `transactions`, `accounts`, and `users`. (Note: In a heavily sharded environment, FK constraints across shards are often disabled in favor of application-level checks, but they are maintained here for single-shard transactions).

## 4. Time-Based Partitioning Strategy

Both the `transactions` and `ledger_entries` tables will grow extremely fast (12,000 TPS = ~1 billion records per day). Standard B-tree indexes will become too deep to fit in memory. 

To address this, we implement **Time-Based Partitioning** using PostgreSQL's native declarative partitioning:
- **Partition Key:** `created_at`
- **Interval:** Daily or Weekly (depending on exact storage limits per node).
- **Archival:** Data older than 2 years (per RBI guidelines) can be seamlessly detached (`ALTER TABLE DETACH PARTITION`) and moved to cheaper cold storage (e.g., S3) without running expensive `DELETE` queries that cause table bloat and vacuuming overhead.

## 5. Summary
This schema, combined with Citus sharding (detailed in ADR-003) and time-based partitioning, ensures the database can scale writes horizontally while maintaining strict ACID compliance and low query latency.
