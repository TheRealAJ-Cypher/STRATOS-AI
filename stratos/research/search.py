from datetime import datetime, timezone
from urllib.parse import urlparse
from stratos.config import settings
from stratos.schemas import Source


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().replace("www.", "")
    except Exception:
        return ""


def search_web(query: str, limit: int | None = None) -> list[Source]:
    limit = limit or settings.max_search_results
    rows = []
    now = datetime.now(timezone.utc).isoformat()

    if settings.tavily_api_key:
        try:
            from tavily import TavilyClient
            response = TavilyClient(api_key=settings.tavily_api_key).search(
                query=query, max_results=limit, search_depth="basic"
            )
            for item in response.get("results", []):
                url = item.get("url", "")
                if url:
                    rows.append(Source(
                        title=item.get("title") or url,
                        url=url,
                        snippet=item.get("content", ""),
                        content=item.get("content", ""),
                        source_type="search_result",
                        retrieved_at=now,
                        domain=_domain(url),
                        query=query,
                    ))
            return rows
        except Exception:
            pass

    try:
        from ddgs import DDGS
        with DDGS(timeout=10) as ddgs:
            results = ddgs.text(query, max_results=limit)
            for item in results or []:
                url = item.get("href") or item.get("url") or ""
                if not url:
                    continue
                rows.append(Source(
                    title=item.get("title") or url,
                    url=url,
                    snippet=item.get("body", ""),
                    content=item.get("body", ""),
                    source_type="search_result",
                    retrieved_at=now,
                    domain=_domain(url),
                    query=query,
                ))
    except Exception as exc:
        rows.append(Source(
            title="Search provider unavailable",
            url="https://duckduckgo.com/",
            snippet=f"Search failed: {type(exc).__name__}: {exc}",
            source_type="system_warning",
            retrieved_at=now,
            domain="duckduckgo.com",
            query=query,
        ))
    return rows