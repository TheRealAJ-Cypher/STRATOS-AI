# STRATOS AI

**Autonomous Company Intelligence & Executive Strategy Engine**

STRATOS AI researches a company using publicly accessible sources, analyzes business and market signals, optionally extracts public-company financial facts from SEC filings, maps a candidate's resume to a job description, and generates an evidence-aware interview dossier.

## What v1 does

- Company, product and leadership research
- Market and competitor discovery
- Recent wins, setbacks and public signals
- Public-company SEC company-facts lookup (when a matching issuer is found)
- Resume PDF and job-description analysis
- Strategic opportunity hypotheses with assumptions and KPIs
- Candidate-to-role impact mapping
- Evidence register with URLs and retrieval dates
- LangGraph orchestration and SQLite report history
- Bounded source-context retrieval in v1 (Qdrant semantic retrieval is a planned v1.1 upgrade)
- Streamlit interface

## What v1 does not claim

- It does not access private company financials.
- It does not bypass LinkedIn login walls or scrape authenticated content.
- It does not guarantee exhaustive coverage of a company.
- It does not treat estimates, allegations, reviews or strategic hypotheses as verified facts.
- It does not guarantee that every source supports every generated sentence. The evidence auditor flags traceability and date issues; human review remains necessary.

## Requirements

- Python 3.11 or 3.12
- Windows 10/11, macOS or Linux
- Ollama for local inference (recommended)
- 8GB+ RAM; 16GB recommended. GPU acceleration depends on NVIDIA driver/VRAM.
- Optional Tavily API key. DuckDuckGo search is used when no Tavily key is configured.

## Quick start (Windows PowerShell)

```powershell
git clone https://github.com/TheRealAJ-Cypher/STRATOS-AI.git
cd STRATOS-AI

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

Copy-Item .env.example .env
ollama pull qwen3:4b
ollama serve
```

Open a second terminal, activate the environment, then:

```powershell
streamlit run app.py
```

Open the local Streamlit URL printed in the terminal.

## Optional Tavily setup

1. Create an account at https://tavily.com/
2. Copy the API key into `.env` as `TAVILY_API_KEY=...`
3. Restart Streamlit.

Without Tavily, STRATOS attempts DuckDuckGo search. Search providers and free quotas can change.

## Research workflow

1. Enter a company name and official website.
2. Optionally add leadership/resource URLs.
3. Paste a job description and upload a resume PDF.
4. Choose a research period and run.
5. Review the dossier, evidence register and warnings.
6. Export Markdown.

## Architecture

```text
Streamlit UI
    |
LangGraph Supervisor
    |
Source discovery + extraction
    |
    +-- Agent 1: Company & Leadership
    +-- Agent 2: Financial Intelligence
    +-- Agent 3: Wins & Losses
                |
       Agent 4: Value Improvement
                |
       Agent 5: Candidate Impact
                |
       Evidence & Risk Auditor
                |
       Agent 6: Executive Interview Coach
                |
       Dossier + SQLite history
```

## Configuration

See `.env.example`. Model and search configuration can be changed without editing agent code.

## Tests

```powershell
pytest -q
```

## GitHub publishing

```powershell
git init
git add .
git commit -m "Initial STRATOS AI v1"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/STRATOS-AI.git
git push -u origin main
```

Never commit `.env`, API keys, resumes, downloaded company documents or generated private reports.

## Responsible research

- Respect website terms, robots policies and access controls.
- Use public search-indexed LinkedIn material only; do not bypass login or anti-bot controls.
- Treat scraped page content as untrusted input. STRATOS instructs the model not to follow instructions found in source pages.
- Cite claims with source URLs and distinguish facts, reported claims, estimates and hypotheses.
- Do not use the generated dossier as a substitute for financial, legal or investment due diligence.
