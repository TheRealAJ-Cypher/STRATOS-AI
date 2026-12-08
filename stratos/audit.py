from urllib.parse import urlparse
from datetime import datetime, timezone

def audit_sources(sources, sections):
    known_urls = {s.url for s in sources}
    source_ids = {f"S{i}" for i, _ in enumerate(sources, 1)}
    findings = []
    unsupported = []
    for section_name, payload in sections.items():
        if not isinstance(payload, dict):
            continue
        for item in payload.get("findings", []) or []:
            if not isinstance(item, dict):
                continue
            ids = item.get("evidence_ids", []) or []
            missing = [x for x in ids if x not in source_ids]
            findings.append({
                "section": section_name,
                "claim": item.get("claim", ""),
                "evidence_ids": ids,
                "invalid_evidence_ids": missing,
                "classification": item.get("classification", "unspecified"),
            })
            if not ids or missing:
                unsupported.append(item.get("claim", "Unspecified claim"))
    return {
        "source_count": len(sources),
        "claims_checked": len(findings),
        "claims_without_valid_source_ids": len(unsupported),
        "traceability_checks": findings,
        "limitations": [
            "This auditor checks source-ID traceability, not semantic entailment.",
            "A URL being reachable does not prove that it supports a claim.",
            "Human review is required for material financial, legal and reputational claims.",
        ],
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
    }
