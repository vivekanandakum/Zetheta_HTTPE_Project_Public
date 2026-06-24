import os

files_to_merge = [
    "README.md",
    "docs/01-scenario-analysis.md",
    "docs/02-technology-evaluation.md",
    "adrs/001-message-queue-selection.md",
    "adrs/002-database-selection.md",
    "docs/03-high-level-design.md",
    "docs/04-data-flow-design.md",
    "docs/05-database-schema.md",
    "docs/06-sharding-strategy.md",
    "adrs/003-sharding-strategy.md",
    "docs/07-message-queue-topology.md",
    "adrs/004-communication-pattern.md",
    "docs/08-concurrency-control.md",
    "adrs/005-cache-invalidation.md",
    "docs/09-fault-tolerance.md",
    "docs/10-api-specification.md",
    "docs/11-load-testing-strategy.md",
    "docs/12-capacity-planning.md",
    "docs/13-fmea.md",
    "docs/14-architecture-review-deck.md",
    "SELF-ASSESSMENT.md",
    "REFLECTION.md"
]

out_content = "# Final Report: ZeTheta HTTPE\n\n"

for f in files_to_merge:
    path = os.path.join(r"c:\Users\kumbh\Downloads\zetheta_project", f.replace("/", "\\"))
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as file:
            out_content += f"\n\n---\n<br>\n\n" # Page separator
            out_content += file.read()

out_path = r"c:\Users\kumbh\Downloads\zetheta_project\HTTPE_VivekanandaKumbhar_MainReport.md"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(out_content)

print("Merged successfully to " + out_path)
