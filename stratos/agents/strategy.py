from stratos.agents.common import run_agent
def analyze(sources, company, company_analysis, financial_analysis, momentum_analysis):
    context = {
        "company": company,
        "company_analysis": company_analysis,
        "financial_analysis": financial_analysis,
        "momentum_analysis": momentum_analysis,
    }
    return run_agent("Value Improvement Strategist",
        "Act as a rigorous strategy consultant. Identify 3-5 testable opportunities across growth, operations, technology, competitive positioning and governance. For each include evidence, hypothesis, potential value driver, KPI, assumptions, feasibility, risks and validation questions. Do not claim access to internal company data.",
        sources, extra=str(context)[:9000])
