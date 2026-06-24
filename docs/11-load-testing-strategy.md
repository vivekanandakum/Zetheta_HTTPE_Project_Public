# Load Testing Strategy

To validate the architecture's capability to handle 12,000+ TPS, we define 8 distinct load testing scenarios. Tests will be executed using distributed Locust workers (see `load-tests/scenarios/locustfile.py`).

## Metrics Collection Strategy
- **Application Metrics:** Prometheus scraping `/metrics` endpoints from all Kotlin/Go pods (exposing Micrometer/Prometheus registries).
- **Infrastructure Metrics:** AWS CloudWatch exporter.
- **Tracing:** OpenTelemetry traces sampled at 1% and sent to Jaeger.
- **Dashboards:** Grafana dashboards visualizing `txn_requests_total`, `txn_processing_duration_seconds`, and `db_connection_pool_active`.

## Test Scenarios

### 1. LT-001: Baseline Performance
- **Description:** Steady-state at current peak to establish baseline.
- **Duration:** 30 min
- **Target TPS:** 1,200
- **Pass Criteria:** p99 latency < 50ms; 0% error rate.

### 2. LT-002: Target Load
- **Description:** Sustained at target peak to validate architecture.
- **Duration:** 60 min
- **Target TPS:** 12,000
- **Pass Criteria:** p99 latency < 100ms; Error rate < 0.01%. Memory utilization stable.

### 3. LT-003: Burst Capacity
- **Description:** 150% of target to test burst handling.
- **Duration:** 15 min
- **Target TPS:** 18,000
- **Pass Criteria:** System degrades gracefully. p99 < 250ms. No crashed pods (OOM). HPA scales appropriately.

### 4. LT-004: Soak Test
- **Description:** Extended run at 80% target to detect memory leaks.
- **Duration:** 4 hours
- **Target TPS:** 9,600
- **Pass Criteria:** Heap memory charts in Grafana show flat trends post-GC. No DB connection leaks.

### 5. LT-005: Ramp-Up
- **Description:** Gradual 0 to 15,000 TPS to find inflection points.
- **Duration:** 30 min
- **Target TPS:** 0 → 15,000
- **Pass Criteria:** Identify exact TPS where p99 crosses 100ms.

### 6. LT-006: Failover Under Load
- **Description:** 12K TPS with DB primary killed at T+10min.
- **Duration:** 30 min
- **Target TPS:** 12,000
- **Pass Criteria:** 0 committed data loss. Recovery within 30 seconds. p99 < 5s during the failover window. Circuit breakers function correctly.

### 7. LT-007: Mixed Workload
- **Description:** 60% P2P, 20% balance checks, 10% merchant, 5% reversals, 5% other.
- **Duration:** 60 min
- **Target TPS:** 12,000
- **Pass Criteria:** All paths maintain specific SLAs (e.g., reads < 20ms, writes < 100ms).

### 8. LT-008: Hot Partition
- **Description:** All traffic aimed at a single account to test worst-case OCC contention.
- **Duration:** 10 min
- **Target TPS:** 5,000
- **Pass Criteria:** System does not lock up. OCC backoff algorithms kick in. Legitimate rejections sent with 409 Conflict.
