from stratos.audit import audit_sources
from stratos.export import report_to_markdown
from stratos.schemas import ResearchInput, Source

def test_research_input_validation():
    req = ResearchInput(company_name="Acme", company_url="https://example.com")
    assert req.period_months == 12

def test_auditor_flags_missing_source_ids():
    sources = [Source(
        title="Example", url="https://example.com", retrieved_at="2026-01-01T00:00:00Z"
    )]
    sections = {"company": {"findings": [
        {"claim": "Claim A", "evidence_ids": ["S99"]}
    ]}}
    audit = audit_sources(sources, sections)
    assert audit["claims_without_valid_source_ids"] == 1

def test_markdown_export():
    report = {
        "company_name": "Acme", "company_url": "https://example.com",
        "created_at": "2026-01-01", "period_months": 12,
        "sections": {"company": {"executive_summary": "Test summary."}},
        "sources": [], "audit": {}
    }
    assert "# STRATOS AI — Acme" in report_to_markdown(report)
