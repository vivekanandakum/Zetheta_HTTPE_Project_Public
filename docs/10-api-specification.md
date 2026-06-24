# API Specification Design

This document details the architectural principles behind the PayScale HTTPE API, emphasizing high throughput, idempotency, and efficient pagination. See `api/openapi.yaml` for the exact schema.

## 1. Idempotency Implementation
All state-mutating endpoints (e.g., `POST /payments`) mandate an `Idempotency-Key` HTTP header. 
- The client generates a unique UUIDv4.
- The API Gateway passes this to the Orchestrator.
- If the client times out and retries, the server uses this key to return the cached result of the original transaction rather than processing a second debit. This prevents double-spend under poor network conditions.

## 2. Cursor-Based Pagination
For `GET /accounts/{accountId}/transactions`, we use **cursor-based pagination** rather than traditional offset-based pagination (`limit`, `offset`).
- **Why?** Offset pagination (`OFFSET 100000 LIMIT 20`) is $O(N)$ in PostgreSQL. The database must scan and discard 100,000 rows before returning 20. This degrades performance severely on large datasets and causes CPU spikes.
- **Implementation:** The client receives a `next_cursor` in the response. This cursor is an encoded representation of the `created_at` timestamp (from the UUIDv7). The next query becomes `WHERE created_at < decoded_cursor ORDER BY created_at DESC LIMIT 20`. This uses an index seek, resulting in an $O(1)$ query regardless of depth.

## 3. Rate Limiting Strategy
Rate limits are enforced at the API Gateway layer using Redis. We employ the Sliding Window Log algorithm to prevent burst traffic exactly at the boundary of a time window.
Limits are tiered by Account Type:
- **BASIC:** 50 requests / minute
- **PREMIUM:** 200 requests / minute
- **MERCHANT:** 1000 requests / minute
Violations return HTTP `429 Too Many Requests`.

## 4. Error Handling
All errors follow a standardized `ErrorResponse` schema (defined in the YAML) containing an application-specific `error_code` (e.g., `INSUFFICIENT_FUNDS`, `ACCOUNT_FROZEN`) and a human-readable `message`. This allows frontend clients to implement specific logic without parsing text strings.
