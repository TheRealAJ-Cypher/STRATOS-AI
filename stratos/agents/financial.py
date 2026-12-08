from stratos.agents.common import run_agent
def analyze(sources, company, sec_data):
    return run_agent("Financial Intelligence",
        "Summarize disclosed financial information, funding, valuation only if sourced, profitability, growth signals and financial unknowns. Separate reported figures from estimates. Never estimate revenue from headcount.",
        sources, extra=company, sec_data=sec_data)
