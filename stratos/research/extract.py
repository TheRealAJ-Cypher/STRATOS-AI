from datetime import datetime, timezone
from urllib.parse import urlparse
import requests
import trafilatura
from bs4 import BeautifulSoup
from stratos.config import settings
from stratos.schemas import Source

HEADERS = {"User-Agent": "STRATOS-AI/1.0 (public research; contact: contact@example.com)"}

def extract_page(source: Source) -> Source:
    if source.source_type == "system_warning":
        return source
    try:
        response = requests.get(
            source.url, headers=HEADERS, timeout=settings.request_timeout,
            allow_redirects=True
        )
        response.raise_for_status()
        ctype = response.headers.get("content-type", "").lower()
        if "text/html" not in ctype and "text/plain" not in ctype:
            # Keep the search snippet when the target is a PDF, image, or unsupported media type.
            return source
        text = trafilatura.extract(response.text, include_comments=False, include_tables=True)
        if not text:
            soup = BeautifulSoup(response.text, "html.parser")
            text = soup.get_text(" ", strip=True)
        source.content = (text or source.snippet)[:18000]
        source.title = source.title or (BeautifulSoup(response.text, "html.parser").title.string if BeautifulSoup(response.text, "html.parser").title else source.url)
        source.domain = urlparse(response.url).netloc.lower().replace("www.", "")
        source.retrieved_at = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        if not source.content:
            source.content = source.snippet
        source.source_type = source.source_type + "_fetch_failed"
    return source

def enrich_sources(sources: list[Source], max_sources: int | None = None) -> list[Source]:
    output = []
    seen = set()
    for source in sources:
        if source.url in seen:
            continue
        seen.add(source.url)
        output.append(extract_page(source))
        if len(output) >= (max_sources or settings.max_sources):
            break
    return output
