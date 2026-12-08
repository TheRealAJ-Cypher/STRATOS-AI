from stratos.agents.common import run_agent
def analyze(sources, company):
    return run_agent("Company & Leadership Intelligence",
        "Profile the company: products, services, customers, business model, geography, leadership names and publicly stated priorities. Do not infer private culture from marketing copy.",
        sources, extra=company)
