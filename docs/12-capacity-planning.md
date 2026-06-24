# Capacity Planning & Cost Analysis

This document provides capacity and cost estimates (AWS `ap-south-1`) for three scale targets: 1,200 TPS (Current), 12,000 TPS (Target), and 24,000 TPS (2x Target). The budget ceiling is $45,000/month.

## 1. Capacity Estimates (Compute)

| Service | 1,200 TPS | 12,000 TPS | 24,000 TPS | Instance Type (AWS) |
| :--- | :--- | :--- | :--- | :--- |
| **API Gateway** | 2 | 4 | 8 | `c6g.xlarge` (4 vCPU, 8GB) |
| **Orchestrator** | 2 | 8 | 16 | `m6g.xlarge` (4 vCPU, 16GB) |
| **Payment Service** | 4 | 12 | 24 | `c6g.2xlarge` (8 vCPU, 16GB) |
| **Account Service** | 2 | 6 | 12 | `m6g.xlarge` (4 vCPU, 16GB) |
| **Fraud Detection** | 2 | 4 | 8 | `m6g.2xlarge` (8 vCPU, 32GB) |
| **Notification** | 1 | 3 | 6 | `c6g.large` (2 vCPU, 4GB) |

*Note: We utilize ARM-based Graviton2 instances (`g` series) to improve price-performance ratio by up to 40% compared to x86.*

## 2. Infrastructure Estimates (Storage & Messaging)

| Service | 1,200 TPS | 12,000 TPS | 24,000 TPS | Instance/Setup |
| :--- | :--- | :--- | :--- | :--- |
| **PostgreSQL (Primary + Rep)**| 1 Primary, 1 Rep | 4 Primary, 4 Rep | 8 Primary, 8 Rep | `m6g.2xlarge` (8 vCPU, 32GB) + 1TB gp3 EBS |
| **Kafka Cluster** | 3 Brokers | 3 Brokers | 5 Brokers | `m6g.2xlarge` (8 vCPU, 32GB) + 2TB st1 EBS |
| **Redis Cluster** | 3 Nodes | 6 Nodes | 12 Nodes | `r6g.large` (2 vCPU, 16GB) |
| **Observability (ELK/Prom)** | 2 Nodes | 3 Nodes | 5 Nodes | `m6g.xlarge` (4 vCPU, 16GB) |

## 3. Monthly Cost Projection (at 12,000 TPS Target)

Using AWS On-Demand Pricing (ap-south-1). **Optimization Opportunity:** We can reduce these costs by an additional ~30-40% using Compute Savings Plans for the steady-state baseline load, leaving ASG burst capacity on-demand.

| Category | Component | Quantity | Monthly Cost (est.) |
| :--- | :--- | :--- | :--- |
| **Compute (EKS/ASG)** | Gateway, Orchestrator, Services | ~37 instances | $5,800 |
| **Database Layer** | 4 Shards (8 total nodes), 1TB storage each | 8 instances + 8TB gp3 | $4,500 + $800 = $5,300 |
| **Messaging Layer** | 3 Kafka Brokers, 2TB storage each | 3 instances + 6TB st1 | $1,700 + $400 = $2,100 |
| **Cache Layer** | 6 Redis Nodes | 6 instances | $1,200 |
| **Observability** | 3 Monitoring Nodes | 3 instances | $850 |
| **Network & Data Xfer**| Load Balancers, Cross-AZ traffic, NAT | Variable | ~$4,000 |
| **Contingency / Burst** | Spot instances / Scale-up buffer | Variable | ~$3,000 |
| **TOTAL** | | | **~$22,250 / month** |

## Conclusion
The projected monthly infrastructure cost for sustaining 12,000 TPS is approximately **$22,250**. This leaves an extremely healthy buffer of $22,750 below the strict **$45,000/month ceiling**, allowing ample budget for scaling up to 24,000 TPS during peak Diwali days without requiring immediate architectural redesigns or violating budget constraints.
