from stratos.agents.common import run_agent
def analyze(sources, company, resume_text, job_description, strategy):
    context = {
        "company": company,
        "resume": resume_text[:9000],
        "job_description": job_description[:9000],
        "strategic_opportunities": strategy,
    }
    return run_agent("Candidate Impact & Fit Mapper",
        "Compare candidate evidence with role requirements and company opportunities. Classify capabilities as proven, transferable or development_needed. Never invent candidate achievements or metrics. Produce role-fit themes, gaps, interview proof points and 30-60-90 day contribution hypotheses with measurable KPIs.",
        sources, extra=str(context)[:15000])
