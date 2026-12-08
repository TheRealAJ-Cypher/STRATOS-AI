from typing import TypedDict, Any
from datetime import datetime, timezone
from langgraph.graph import StateGraph, END
from stratos.schemas import ResearchInput
from stratos.research.search import search_web
from stratos.research.extract import enrich_sources
from stratos.research.sec import sec_company_facts
from stratos.agents.company import analyze as company_agent
from stratos.agents.financial import analyze as financial_agent
from stratos.agents.momentum import analyze as momentum_agent
from stratos.agents.strategy import analyze as strategy_agent
from stratos.agents.candidate import analyze as candidate_agent
from stratos.agents.coach import analyze as coach_agent
from stratos.audit import audit_sources
from stratos.config import settings

class State(TypedDict, total=False):
    request: dict
    sources: list
    sec_data: dict
    sections: dict
    audit: dict
    warnings: list
    report: dict

def discover(state):
    req = ResearchInput(**state["request"])
    name, url = req.company_name, req.company_url
    queries = [
        f'"{name}" official company products services leadership',
        f'"{name}" CEO CTO leadership interview strategy',
        f'"{name}" revenue funding annual report financial results',
        f'"{name}" new projects contracts partnerships awards',
        f'"{name}" layoffs delays losses customer complaints',
        f'"{name}" competitors market share industry trends',
        f'"{name}" AI technology engineering blog careers',
        f'site:linkedin.com/company "{name}"',
        f'site:linkedin.com/in "{name}" CEO OR CTO',
    ]
    results = []
    for query in queries:
        results.extend(search_web(query))
    # User-provided URLs are first-class sources, not merely search hints.
    from stratos.schemas import Source
    now = datetime.now(timezone.utc).isoformat()
    for extra_url in [url] + req.extra_urls:
        if extra_url.strip().startswith(("https://", "http://")):
            results.insert(0, Source(
                title=f"User-provided URL: {extra_url}", url=extra_url,
                snippet="", content="", source_type="user_provided",
                retrieved_at=now, domain="", query="user input"
            ))
    unique, seen = [], set()
    for item in results:
        if item.url not in seen:
            seen.add(item.url)
            unique.append(item)
    sources = enrich_sources(unique, settings.max_sources)
    sec_data = sec_company_facts(name)
    warnings = []
    if not sources:
        warnings.append("No web sources were collected. Check network/search provider configuration.")
    if sec_data.get("status") != "matched":
        warnings.append(sec_data.get("note", "SEC issuer match unavailable."))
    return {"sources": sources, "sec_data": sec_data, "warnings": warnings}

def company_node(state):
    req = ResearchInput(**state["request"])
    result = company_agent(state["sources"], req.company_name)
    return {"sections": {**state.get("sections", {}), "company": result}}

def financial_node(state):
    req = ResearchInput(**state["request"])
    result = financial_agent(state["sources"], req.company_name, state.get("sec_data", {}))
    return {"sections": {**state.get("sections", {}), "financial": result}}

def momentum_node(state):
    req = ResearchInput(**state["request"])
    result = momentum_agent(state["sources"], req.company_name, req.period_months)
    return {"sections": {**state.get("sections", {}), "momentum": result}}

def strategy_node(state):
    req = ResearchInput(**state["request"])
    sec = state["sections"]
    result = strategy_agent(
        state["sources"], req.company_name, sec.get("company", {}),
        sec.get("financial", {}), sec.get("momentum", {})
    )
    return {"sections": {**sec, "strategy": result}}

def candidate_node(state):
    req = ResearchInput(**state["request"])
    result = candidate_agent(
        state["sources"], req.company_name, req.resume_text,
        req.job_description, state["sections"].get("strategy", {})
    )
    return {"sections": {**state["sections"], "candidate": result}}

def audit_node(state):
    audit = audit_sources(state["sources"], state["sections"])
    return {"audit": audit}

def coach_node(state):
    req = ResearchInput(**state["request"])
    sec = state["sections"]
    result = coach_agent(
        state["sources"], req.company_name, sec.get("company", {}),
        sec.get("financial", {}), sec.get("momentum", {}),
        sec.get("strategy", {}), sec.get("candidate", {})
    )
    return {"sections": {**sec, "executive_coach": result}}

def build_graph():
    graph = StateGraph(State)
    graph.add_node("discover", discover)
    graph.add_node("company", company_node)
    graph.add_node("financial", financial_node)
    graph.add_node("momentum", momentum_node)
    graph.add_node("strategy", strategy_node)
    graph.add_node("candidate", candidate_node)
    graph.add_node("audit", audit_node)
    graph.add_node("coach", coach_node)
    graph.set_entry_point("discover")
    graph.add_edge("discover", "company")
    graph.add_edge("company", "financial")
    graph.add_edge("financial", "momentum")
    graph.add_edge("momentum", "strategy")
    graph.add_edge("strategy", "candidate")
    graph.add_edge("candidate", "audit")
    graph.add_edge("audit", "coach")
    graph.add_edge("coach", END)
    return graph.compile()

def run_research(request: ResearchInput) -> dict:
    app = build_graph()
    result = app.invoke({
        "request": request.model_dump(),
        "sources": [],
        "sections": {},
        "warnings": [],
    })
    now = datetime.now(timezone.utc).isoformat()
    report = {
        "company_name": request.company_name,
        "company_url": request.company_url,
        "created_at": now,
        "period_months": request.period_months,
        "sections": result.get("sections", {}),
        "sources": [s.model_dump() for s in result.get("sources", [])],
        "sec_data": result.get("sec_data", {}),
        "audit": result.get("audit", {}),
        "warnings": result.get("warnings", []),
    }
    return report
