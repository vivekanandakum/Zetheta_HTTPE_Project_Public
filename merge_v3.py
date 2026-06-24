import os

day_mappings = [
    ("GitHub Repository Information", ["README.md"]),
    ("Day 1 - Onboarding & Scenario Analysis", ["docs/01-scenario-analysis.md"]),
    ("Day 2 - Research, Technology Evaluation & First ADRs", ["docs/02-technology-evaluation.md", "adrs/001-message-queue-selection.md", "adrs/002-database-selection.md"]),
    ("Day 3 - High-Level Architecture Design", ["docs/03-high-level-design.md", "diagrams/system-architecture.puml"]),
    ("Day 4 - Data Flow Design & Sequence Diagrams", ["docs/04-data-flow-design.md", "diagrams/p2p-payment-flow.puml", "diagrams/batch-settlement-flow.puml", "diagrams/failover-flow.puml"]),
    ("Day 5 - Database Schema Design", ["docs/05-database-schema.md", "schemas/erd/erd-diagram.dbml", "schemas/ddl/001-users.sql", "schemas/ddl/002-accounts.sql", "schemas/ddl/003-transactions.sql", "schemas/ddl/004-ledger-entries.sql", "schemas/ddl/005-transaction-events.sql", "schemas/ddl/006-fraud-rules.sql", "schemas/ddl/007-merchant-settlements.sql", "schemas/ddl/008-notification-log.sql"]),
    ("Day 6 - Sharding Strategy Design", ["docs/06-sharding-strategy.md", "adrs/003-sharding-strategy.md"]),
    ("Day 7 - Message Queue Topology Design", ["docs/07-message-queue-topology.md", "adrs/004-communication-pattern.md"]),
    ("Day 8 - Concurrency Control & Distributed Locking", ["docs/08-concurrency-control.md", "adrs/005-cache-invalidation.md", "pseudocode/occ-balance-update.py", "pseudocode/saga-orchestrator.py"]),
    ("Day 9 - Circuit Breaker & Fault Tolerance Design", ["docs/09-fault-tolerance.md", "pseudocode/circuit-breaker.py", "pseudocode/idempotency-handler.py", "diagrams/circuit-breaker-fsm.puml"]),
    ("Day 10 - API Specification Design", ["docs/10-api-specification.md", "api/openapi.yaml"]),
    ("Day 11 - Load Testing Strategy & Performance Budget", ["docs/11-load-testing-strategy.md", "load-tests/performance-budget.md", "load-tests/scenarios/locustfile.py"]),
    ("Day 12 - Capacity Planning & Cost Analysis", ["docs/12-capacity-planning.md"]),
    ("Day 13 - FMEA Document & Chaos Engineering", ["docs/13-fmea.md"]),
    ("Day 14 & 15 - Integration, Polish, Self-Assessment & ARB Prep", ["SELF-ASSESSMENT.md", "REFLECTION.md", "docs/14-architecture-review-deck.md"])
]

out_content = "# Final Report: ZeTheta HTTPE\n\n"
out_content += "**GitHub Repository URL:** [https://github.com/vivekanandakum/Zetheta_HTTPE_Project_Final](https://github.com/vivekanandakum/Zetheta_HTTPE_Project_Final)\n\n"
out_content += "---\n\n"

for day_title, files in day_mappings:
    out_content += f"# {day_title}\n\n"
    for f in files:
        path = os.path.join(r"c:\Users\kumbh\Downloads\zetheta_project", f.replace("/", "\\"))
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as file:
                ext = f.split('.')[-1]
                if ext in ['py', 'yaml', 'sql', 'dbml', 'puml']:
                    out_content += f"\n### File: `{f}`\n```{ext}\n"
                    out_content += file.read()
                    out_content += "\n```\n\n"
                else:
                    out_content += f"\n### File: `{f}`\n\n"
                    out_content += file.read()
                    out_content += "\n\n"
        else:
            print(f"Warning: Missing file {path}")
    out_content += "\n\n---\n<br>\n\n"

out_path = r"c:\Users\kumbh\Downloads\zetheta_project\HTTPE_VivekanandaKumbhar_MainReport_V3.md"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(out_content)

print("Merged successfully to " + out_path)
