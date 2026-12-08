import json

def report_to_markdown(report: dict) -> str:
    lines = [
        f"# STRATOS AI — {report.get('company_name', 'Company')}",
        f"**Generated:** {report.get('created_at', '')}",
        f"**Website:** {report.get('company_url', '')}",
        f"**Research window:** {report.get('period_months', 12)} months",
        "",
        "> Research assistant output. Verify material claims against original sources. Strategic recommendations are hypotheses, not internal company facts.",
    ]
    labels = {
        "company": "Company & Leadership Intelligence",
        "financial": "Financial Intelligence",
        "momentum": "Wins & Losses Intelligence",
        "strategy": "Value Improvement Strategy",
        "candidate": "Candidate Impact & Fit",
        "executive_coach": "Executive Interview Coach",
    }
    for key, title in labels.items():
        section = report.get("sections", {}).get(key, {})
        lines += ["", f"## {title}", ""]
        lines.append(section.get("executive_summary", "No summary generated."))
        for heading in ("findings", "risks", "unknowns", "recommendations"):
            values = section.get(heading, [])
            if values:
                lines += ["", f"### {heading.replace('_', ' ').title()}"]
                for item in values:
                    if isinstance(item, dict):
                        lines.append(f"- **{item.get('claim', item.get('title', 'Finding'))}** — {item.get('classification', '')} | Evidence: {', '.join(item.get('evidence_ids', []))}")
                        if item.get("confidence") is not None:
                            lines.append(f"  - Confidence: {item.get('confidence')}")
                    else:
                        lines.append(f"- {item}")
    lines += ["", "## Evidence Register", ""]
    for i, source in enumerate(report.get("sources", []), 1):
        lines.append(f"- [S{i}] [{source.get('title', 'Source')}]({source.get('url', '')}) — {source.get('retrieved_at', '')}")
    lines += ["", "## Audit", "", "```json", json.dumps(report.get("audit", {}), indent=2), "```"]
    return "\n".join(lines)
