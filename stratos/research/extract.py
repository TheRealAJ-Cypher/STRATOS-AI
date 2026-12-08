from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urlparse
import requests
import trafilatura
from bs4 import BeautifulSoup
from stratos.config import settings
from stratos.schemas import Source

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

# Domains that block automated HTTP GETs with login walls / HTTP 999; keep their search snippets instead
SKIP_FETCH_DOMAINS = ("linkedin.com", "instagram.com", "facebook.com", "x.com", "twitter.com")
MAX_DOWNLOAD_BYTES = 500_000  # 500 KB cap prevents hanging on massive pages/files


def extract_page(source: Source) -> Source:
    if source.source_type == "system_warning":
        return source

    domain = urlparse(source.url).netloc.lower().replace("www.", "")
    source.domain = domain

    if any(blocked in domain for blocked in SKIP_FETCH_DOMAINS):
        if not source.content:
            source.content = source.snippet
        source.retrieved_at = datetime.now(timezone.utc).isoformat()
        return source

    try:
        timeout = min(getattr(settings, "request_timeout", 8), 8)
        with requests.get(
            source.url,
            headers=HEADERS,
            timeout=(4, timeout),  # (connect_timeout, read_timeout)
            allow_redirects=True,
            stream=True,
        ) as response:
            response.raise_for_status()
            ctype = response.headers.get("content-type", "").lower()
            if "text/html" not in ctype and "text/plain" not in ctype:
                if not source.content:
                    source.content = source.snippet
                return source

            chunks = []
            downloaded = 0
            for chunk in response.iter_content(chunk_size=16384, decode_unicode=True):
                if chunk:
                    chunks.append(chunk)
                    downloaded += len(chunk)
                    if downloaded >= MAX_DOWNLOAD_BYTES:
                        break
            html = "".join(chunks)

        text = trafilatura.extract(html, include_comments=False, include_tables=True)
        if not text:
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(" ", strip=True)

        source.content = (text or source.snippet)[:12000]
        if not source.title:
            soup_title = BeautifulSoup(html, "html.parser").title
            source.title = soup_title.string.strip() if (soup_title and soup_title.string) else source.url
        source.retrieved_at = datetime.now(timezone.utc).isoformat()
    except Exception:
        if not source.content:
            source.content = source.snippet
        source.source_type = source.source_type + "_fetch_failed"
    return source


def enrich_sources(sources: list[Source], max_sources: int | None = None) -> list[Source]:
    target_limit = max_sources or settings.max_sources
    deduped = []
    seen = set()
    for source in sources:
        if source.url in seen:
            continue
        seen.add(source.url)
        deduped.append(source)
        if len(deduped) >= target_limit:
            break

    if not deduped:
        return []

    output_map: dict[int, Source] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        future_to_idx = {pool.submit(extract_page, src): idx for idx, src in enumerate(deduped)}
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            try:
                output_map[idx] = future.result(timeout=12)
            except Exception:
                src = deduped[idx]
                if not src.content:
                    src.content = src.snippet
                output_map[idx] = src

    return [output_map[i] for i in range(len(deduped))]