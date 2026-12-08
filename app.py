import inspect
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import streamlit as st
from stratos.export import report_to_markdown
from stratos.resume import extract_resume_text
from stratos.schemas import ResearchInput
from stratos.storage import list_reports, save_report
from stratos.workflow import run_research

# Try importing load_report if defined in storage.py; fallback gracefully if not
try:
    from stratos.storage import load_report
except ImportError:
    load_report = None

st.set_page_config(page_title="STRATOS AI", page_icon="🧭", layout="wide")

st.markdown("""
<style>
.main {background: #0b1020;}
.block-container {padding-top: 2rem; max-width: 1400px;}
[data-testid="stMetric"] {background: rgba(255,255,255,.04); padding: 14px; border-radius: 12px;}
.stratos-sub {color: #9aa8c7; letter-spacing: .12em; font-size: .75rem;}
</style>
""", unsafe_allow_html=True)


def check_ollama_status(base_url: str = "http://localhost:11434") -> tuple[bool, list[str]]:
    """Checks if local Ollama is reachable and returns installed model names."""
    try:
        req = urllib.request.Request(f"{base_url}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                return True, models
    except Exception:
        pass
    return False, []


def execute_workflow_safely(req: ResearchInput, progress_callback=None):
    """Passes on_progress only if run_research supports it, preventing TypeErrors."""
    sig = inspect.signature(run_research)
    if "on_progress" in sig.parameters:
        return run_research(req, on_progress=progress_callback)
    return run_research(req)


st.title("🧭 STRATOS AI")
st.markdown(
    '<div class="stratos-sub">AUTONOMOUS COMPANY INTELLIGENCE & EXECUTIVE STRATEGY ENGINE</div>',
    unsafe_allow_html=True,
)
st.write("Investigate a company. Understand its market. Prepare your strategic point of view.")

with st.sidebar:
    st.header("Research configuration")
    period = st.slider("Recent developments window (months)", 3, 36, 12)

    ollama_online, installed_models = check_ollama_status()
    if ollama_online:
        st.success(f"Ollama online ({len(installed_models)} model{'s' if len(installed_models) != 1 else ''} ready)")
        if installed_models:
            st.caption(f"Available: {', '.join(installed_models[:4])}")
    else:
        st.error("Ollama offline (localhost:11434 unreachable). Start Ollama or fallback summaries will be generated.")

    st.caption("Local inference uses Ollama. Search uses Tavily when configured, otherwise DuckDuckGo.")
    st.divider()
    st.subheader("Recent reports")
    try:
        recent = list_reports(10)
        if not recent:
            st.caption("No saved reports yet.")
        for rid, company, created in recent:
            label = f"#{rid} · {company} · {created[:10]}"
            if load_report is not None:
                if st.button(label, key=f"load_rep_{rid}", use_container_width=True):
                    loaded = load_report(rid)
                    if loaded:
                        st.session_state["stratos_report"] = loaded
                        st.rerun()
            else:
                st.caption(label)
    except Exception:
        st.caption("No saved reports yet.")

left, right = st.columns([1, 1])
with left:
    company_name = st.text_input("Company name *", placeholder="e.g. Microsoft")
    company_url = st.text_input("Official website URL *", placeholder="https://www.microsoft.com")
    extra_urls_text = st.text_area(
        "Additional public URLs (optional)",
        placeholder="One URL per line: leadership page, investor relations, newsroom...",
    )
with right:
    job_description = st.text_area(
        "Target job description (optional)",
        height=160,
        placeholder="Paste the complete job description...",
    )
    resume_file = st.file_uploader("Resume PDF (optional)", type=["pdf"])
    st.caption("Resume text is processed locally. Do not upload confidential documents.")

with st.expander("Research scope & responsible-use notes"):
    st.write(
        "STRATOS uses public sources only. It does not bypass login walls, scrape authenticated LinkedIn content, "
        "or access private company data. Private-company revenue may be unavailable. Estimates and strategic hypotheses must be labelled."
    )

run = st.button("🚀 Start company intelligence research", type="primary", use_container_width=True)

if run:
    if len(company_name.strip()) < 2:
        st.error("Enter a valid company name.")
        st.stop()
    if not company_url.strip().startswith(("https://", "http://")):
        st.error("Enter a valid company website beginning with https:// or http://.")
        st.stop()

    try:
        with st.spinner("Reading resume and preparing research workflow..."):
            resume_text = extract_resume_text(resume_file) if resume_file else ""
            req = ResearchInput(
                company_name=company_name.strip(),
                company_url=company_url.strip(),
                extra_urls=[x.strip() for x in extra_urls_text.splitlines() if x.strip()],
                job_description=job_description.strip(),
                resume_text=resume_text,
                period_months=period,
            )

        status_messages: list[str] = []

        def record_progress(msg: str) -> None:
            status_messages.append(msg)

        progress = st.status("STRATOS research workflow running...", expanded=True)
        progress.write("Discovering public sources and company filings...")
        timer_placeholder = progress.empty()
        log_placeholder = progress.empty()

        start_time = time.time()
        rendered_count = 0

        # Run the blocking multi-agent workflow in a worker thread while keeping Streamlit's WebSocket alive
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(execute_workflow_safely, req, record_progress)

            while not future.done():
                elapsed = int(time.time() - start_time)
                timer_placeholder.caption(
                    f"⏳ Running multi-agent research & local Ollama inference... ({elapsed}s elapsed)"
                )
                if len(status_messages) > rendered_count:
                    with log_placeholder.container():
                        for line in status_messages:
                            st.write(f"• {line}")
                    rendered_count = len(status_messages)
                time.sleep(1.0)

            # Raises any exception thrown inside the worker thread cleanly
            report = future.result()

        timer_placeholder.empty()
        progress.write("Saving dossier and running final evidence checks...")
        save_report(report)
        st.session_state["stratos_report"] = report
        progress.update(
            label=f"Research completed in {int(time.time() - start_time)}s. Review the evidence and limitations.",
            state="complete",
        )
    except Exception as exc:
        st.error("Workflow encountered an error during execution:")
        st.exception(exc)
        st.stop()

report = st.session_state.get("stratos_report")
if report:
    st.divider()
    st.header(f"Executive Intelligence Dossier — {report['company_name']}")
    sources = report.get("sources", [])
    audit = report.get("audit", {})
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sources collected", len(sources))
    c2.metric("Claims checked", audit.get("claims_checked", 0))
    c3.metric("Claims without valid source IDs", audit.get("claims_without_valid_source_ids", 0))
    c4.metric("Research window", f"{report.get('period_months', 12)} months")

    if report.get("warnings"):
        for warning in report["warnings"]:
            st.warning(warning)

    tabs = st.tabs([
        "Executive overview",
        "Company",
        "Financials",
        "Wins & losses",
        "Strategy",
        "Candidate fit",
        "Interview coach",
        "Evidence & audit",
    ])
    keys = ["company", "company", "financial", "momentum", "strategy", "candidate", "executive_coach", "audit"]
    titles = [
        "Executive overview",
        "Company & leadership",
        "Financial intelligence",
        "Wins & losses",
        "Value improvement strategy",
        "Candidate impact & fit",
        "Executive interview coach",
        "Evidence & audit",
    ]

    with tabs[0]:
        st.subheader("Executive overview")
        for key in ["company", "financial", "momentum", "strategy", "candidate", "executive_coach"]:
            section = report["sections"].get(key, {})
            st.markdown(f"**{titles[keys.index(key)] if key in keys else key}**")
            st.write(section.get("executive_summary", "No summary generated."))
        st.info("Treat strategic opportunities as hypotheses until validated with internal company context.")

    for tab, key, title in zip(tabs[1:7], keys[1:7], titles[1:7]):
        with tab:
            section = report["sections"].get(key, {})
            st.subheader(title)
            st.write(section.get("executive_summary", "No summary generated."))
            for heading in ["findings", "risks", "unknowns", "recommendations"]:
                items = section.get(heading, [])
                if items:
                    st.markdown(f"#### {heading.replace('_', ' ').title()}")
                    for item in items:
                        if isinstance(item, dict):
                            st.markdown(f"- **{item.get('claim', item.get('title', 'Finding'))}**")
                            st.caption(
                                f"Classification: {item.get('classification', 'unspecified')} · "
                                f"Evidence: {', '.join(item.get('evidence_ids', []))} · "
                                f"Confidence: {item.get('confidence', 'not supplied')}"
                            )
                        else:
                            st.markdown(f"- {item}")
            if section.get("agent_status") == "fallback":
                st.warning("Local model was unavailable; this section contains fallback diagnostics, not completed AI analysis.")

    with tabs[7]:
        st.subheader("Evidence register")
        for i, source in enumerate(sources, 1):
            with st.expander(f"[S{i}] {source.get('title', source.get('url'))}"):
                st.markdown(f"[Open source]({source.get('url')})")
                st.caption(f"Retrieved: {source.get('retrieved_at')} · Type: {source.get('source_type')}")
                st.write((source.get("content") or source.get("snippet") or "")[:1600])
        st.subheader("Evidence audit")
        st.json(audit)

    md = report_to_markdown(report)
    st.download_button(
        "⬇️ Download dossier (Markdown)",
        md,
        file_name=f"STRATOS_{report['company_name'].replace(' ', '_')}.md",
        mime="text/markdown",
    )
    st.download_button(
        "⬇️ Download raw report (JSON)",
        json.dumps(report, indent=2),
        file_name="stratos_report.json",
        mime="application/json",
    )