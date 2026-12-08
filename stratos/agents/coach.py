from stratos.agents.common import run_agent
def analyze(sources, company, company_analysis, financial_analysis, momentum_analysis, strategy, candidate):
    context = {
        "company": company, "company_profile": company_analysis,
        "financials": financial_analysis, "momentum": momentum_analysis,
        "strategy": strategy, "candidate": candidate,
    }
    return run_agent("Executive Interview Coach",
        "Create an interview briefing: 60-second introduction, why this company, why this role, 10 likely questions with answer guidance, 5 thoughtful interviewer questions tied to sourced evidence, constructive discussion of risks, and a concise 30-60-90 day plan. Never encourage the candidate to state unverified claims as facts.",
        sources, extra=str(context)[:17000])
