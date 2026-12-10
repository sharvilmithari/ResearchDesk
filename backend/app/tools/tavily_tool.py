"""Async Tavily web & news research tool with caching."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.config.settings import Settings, get_settings
from app.schemas.research import NormalizedWebResult
from app.services.cache_service import get_cached_response, log_api_usage, set_cached_response
from app.tools.web_dedup import canonicalize_url
from app.utils.logging_config import setup_logger

logger = setup_logger("researchdesk.tools.tavily")


async def search_tavily(
    query: str,
    target_name: str,
    query_category: str = "general",
    max_results: int = 5,
    settings: Optional[Settings] = None,
    client: Optional[httpx.AsyncClient] = None,
    run_id: Optional[str] = None,
    start_date: Optional[str] = None,
    language: str = "en",
) -> Tuple[List[NormalizedWebResult], bool]:
    """Executes a Tavily search with SQLite caching.

    Returns:
        (results, cache_hit)
    """
    cfg = settings or get_settings()
    capped_results = min(max_results, cfg.max_search_results)

    if not cfg.tavily_api_key:
        logger.info("Search cache or configuration checked")
        return [], False

    scope = f"v2:{capped_results}:{query_category}:{start_date}:{language}"
    # Check cache first
    cached = get_cached_response("tavily", query, extra=scope)
    if cached is not None:
        logger.info("Search cache or configuration checked")
        return [NormalizedWebResult(**item) for item in cached], True

    payload: Dict[str, Any] = {
        "query": query,
        "max_results": capped_results,
        "search_depth": "basic",
        "include_answer": False,
        "include_published_date": True,
        "language": language,
        "auto_parameters": False,
    }
    if start_date:
        payload["start_date"] = start_date
    headers = {"Authorization": f"Bearer {cfg.tavily_api_key.strip()}"}
    retrieval_time = datetime.now(timezone.utc).isoformat()

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=cfg.request_timeout_seconds)
    try:
        resp = await http.post("https://api.tavily.com/search", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    finally:
        if owns_client:
            await http.aclose()

    results: List[NormalizedWebResult] = []
    for item in data.get("results", [])[:capped_results]:
        raw_url = item.get("url", "")
        results.append(
            NormalizedWebResult(
                title=item.get("title", "") or "Untitled",
                url=raw_url,
                canonical_url=canonicalize_url(raw_url),
                source=item.get("source") or urlparse(raw_url).netloc or "unknown",
                snippet=item.get("content", ""),
                published_date=item.get("published_date"),
                retrieval_timestamp=retrieval_time,
                provider="tavily",
                query_category=query_category,
            )
        )

    set_cached_response(
        "tavily",
        query,
        [r.model_dump() for r in results],
        extra=scope,
    )
    log_api_usage("tavily", f"search:{query_category}", len(results), 0.0, run_id=run_id)
    return results, False
