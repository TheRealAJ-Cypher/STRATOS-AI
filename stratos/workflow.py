from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any, Callable, Optional, TypedDict

from langgraph.graph import END, StateGraph
from stratos.agents.candidate import analyze as candidate_agent
from stratos.agents.coach import analyze as coach_agent
from stratos.agents.company import analyze as company_agent
from stratos.agents.financial import analyze as financial_agent
from stratos.agents.momentum import analyze as momentum_agent
from stratos.agents.strategy import analyze as strategy_agent
from stratos.audit import audit_sources
from stratos.config import settings
from stratos.research.extract import enrich_sources
from stratos.research.search import search_web
from stratos.research.sec import sec_company_facts
from stratos.schemas import ResearchInput, Source


class State(TypedDict, total=False):
    request: dict
    sources: list
    sec_data: dict
    sections: dict
    audit: dict
    warnings: list
    report: dict


def _notify(callback: Optional[Callable[[str], None]], message: str) -> None:
    if callback:
        try:
            callback(message)
        except Exception:
            pass


def build_graph(on_progress: Optional[Callable[[str], None]] = None):
    def discover(state: State) -> dict:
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

        _notify(on_progress, f"Searching public web sources across {len(queries)} research angles...")
        results = []
        # Run web searches concurrently so rate-limits or slow queries don't stack sequentially
        with ThreadPoolExecutor(max_workers=4) as pool:
            future_to_query = {pool.submit(search_web, q): q for q in queries}
            for future in as_completed(future_to_query):
                try:
                    items = future.result(timeout=20)
                    if items:
                        results.extend(items)
                except Exception:
                    pass

        # User-provided URLs are first-class sources, not merely search hints.
        now = datetime.now(timezone.utc).isoformat()
        for extra_url in [url] + req.extra_urls:
            if extra_url.strip().startswith(("https://", "http://")):
                results.insert(
                    0,
                    Source(
                        title=f"User-provided URL: {extra_url}",
                        url=extra_url,
                        snippet="",
                        content="",
                        source_type="user_provided",
                        retrieved_at=now,
                        domain="",
                        query="user input",
                    ),
                )

        unique, seen = [], set()
        for item in results:
            if item.url not in seen:
                seen.add(item.url)
                unique.append(item)

        _notify(on_progress, f"Extracting content from top {min(len(unique), settings.max_sources)} unique URLs...")
        sources = enrich_sources(unique, settings.max_sources)

        _notify(on_progress, "Checking SEC EDGAR public company filings...")
        try:
            sec_data = sec_company_facts(name)
        except Exception as exc:
            sec_data = {"status": "error", "note": f"SEC lookup skipped: {exc}"}

        warnings = []
        if not sources:
            warnings.append("No web sources were collected. Check network/search provider configuration.")
        if sec_data.get("status") != "matched":
            warnings.append(sec_data.get("note", "SEC issuer match unavailable."))

        _notify(on_progress, f"Source discovery complete ({len(sources)} sources ready).")
        return {"sources": sources, "sec_data": sec_data, "warnings": warnings}

    def company_node(state: State) -> dict:
        _notify(on_progress, "Agent 1/6: Analyzing company overview, products & leadership...")
        req = ResearchInput(**state["request"])
        result = company_agent(state["sources"], req.company_name)
        return {"sections": {**state.get("sections", {}), "company": result}}

    def financial_node(state: State) -> dict:
        _notify(on_progress, "Agent 2/6: Analyzing financial intelligence & unit economics...")
        req = ResearchInput(**state["request"])
        result = financial_agent(state["sources"], req.company_name, state.get("sec_data", {}))
        return {"sections": {**state.get("sections", {}), "financial": result}}

    def momentum_node(state: State) -> dict:
        _notify(on_progress, "Agent 3/6: Evaluating recent wins, losses & market momentum...")
        req = ResearchInput(**state["request"])
        result = momentum_agent(state["sources"], req.company_name, req.period_months)
        return {"sections": {**state.get("sections", {}), "momentum": result}}

    def strategy_node(state: State) -> dict:
        _notify(on_progress, "Agent 4/6: Synthesizing value-improvement & strategic hypotheses...")
        req = ResearchInput(**state["request"])
        sec = state["sections"]
        result = strategy_agent(
            state["sources"],
            req.company_name,
            sec.get("company", {}),
            sec.get("financial", {}),
            sec.get("momentum", {}),
        )
        return {"sections": {**sec, "strategy": result}}

    def candidate_node(state: State) -> dict:
        _notify(on_progress, "Agent 5/6: Mapping candidate resume & JD impact fit...")
        req = ResearchInput(**state["request"])
        result = candidate_agent(
            state["sources"],
            req.company_name,
            req.resume_text,
            req.job_description,
            state["sections"].get("strategy", {}),
        )
        return {"sections": {**state["sections"], "candidate": result}}

    def audit_node(state: State) -> dict:
        _notify(on_progress, "Auditing source citations and claim traceability...")
        audit = audit_sources(state["sources"], state["sections"])
        return {"audit": audit}

    def coach_node(state: State) -> dict:
        _notify(on_progress, "Agent 6/6: Preparing executive interview strategy & playbook...")
        req = ResearchInput(**state["request"])
        sec = state["sections"]
        result = coach_agent(
            state["sources"],
            req.company_name,
            sec.get("company", {}),
            sec.get("financial", {}),
            sec.get("momentum", {}),
            sec.get("strategy", {}),
            sec.get("candidate", {}),
        )
        return {"sections": {**sec, "executive_coach": result}}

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


def run_research(
    request: ResearchInput,
    on_progress: Optional[Callable[[str], None]] = None,
) -> dict:
    app = build_graph(on_progress=on_progress)
    result = app.invoke(
        {
            "request": request.model_dump(),
            "sources": [],
            "sections": {},
            "warnings": [],
        },
        config={"recursion_limit": 20},
    )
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