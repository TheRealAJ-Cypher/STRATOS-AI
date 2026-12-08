from stratos.agents.common import run_agent
def analyze(sources, company, period_months):
    return run_agent("Wins & Losses Intelligence",
        f"Identify wins, product launches, contracts, partnerships, awards, setbacks, layoffs, delays and customer complaints in approximately the last {period_months} months. Classify each item as confirmed, reported, customer-reported or unverified. Include dates and source IDs.",
        sources, extra=company)
