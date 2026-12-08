from typing import Any
from pydantic import BaseModel, Field, HttpUrl

class ResearchInput(BaseModel):
    company_name: str = Field(min_length=2, max_length=160)
    company_url: str
    extra_urls: list[str] = []
    job_description: str = ""
    resume_text: str = ""
    period_months: int = Field(default=12, ge=1, le=36)

class Source(BaseModel):
    title: str
    url: str
    snippet: str = ""
    content: str = ""
    source_type: str = "web"
    published_date: str | None = None
    retrieved_at: str
    domain: str = ""
    query: str = ""

class AgentResult(BaseModel):
    agent: str
    status: str = "completed"
    findings: dict[str, Any] = {}
    raw_text: str = ""
    warnings: list[str] = []

class ResearchReport(BaseModel):
    company_name: str
    company_url: str
    created_at: str
    sections: dict[str, Any]
    sources: list[Source]
    audit: dict[str, Any]
    warnings: list[str] = []
