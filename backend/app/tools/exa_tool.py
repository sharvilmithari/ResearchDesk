"""Async Exa semantic discovery tool with automatic Tavily fallback."""

from datetime import datetime, timezone
from typing import List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.config.settings import Settings, get_settings
from app.schemas.research import NormalizedWebResult
from app.services.cache_service import get_cached_response, log_api_usage, set_cached_response
from app.tools.tavily_tool import search_tavily
from app.tools.web_dedup import canonicalize_url
from app.utils.logging_config import setup_logger

logger = setup_logger("researchdesk.tools.exa")


async def search_exa_with_fallback(
    query: str,
    target_name: str,
    query_category: str = "competitor_discovery",
    max_results: int = 5,
    settings: Optional[Settings] = None,
    client: Optional[httpx.AsyncClient] = None,
    run_id: Optional[str] = None,
    start_date: Optional[str] = None,
    language: str = "en",
) -> Tuple[List[NormalizedWebResult], bool]:
    """Searches Exa for semantic competitor/market discovery; falls back to Tavily if Exa is unavailable."""
    cfg = settings or get_settings()
    capped_results = min(max_results, cfg.max_search_results)

    if not cfg.exa_api_key:
        logger.info("Optional semantic search unavailable")
        fallback_items, cache_hit = await search_tavily(
            query=query,
            target_name=target_name,
            query_category=query_category,
            max_results=capped_results,
            settings=cfg,
            client=client,
            run_id=run_id,
            start_date=start_date,
            language=language,
        )
        for item in fallback_items:
            item.fallback_used = "tavily"
        return fallback_items, cache_hit

    scope = f"v2:{capped_results}:{query_category}:{start_date}"
    cached = get_cached_response("exa", query, extra=scope)
    if cached is not None:
        logger.info("Search cache or configuration checked")
        return [NormalizedWebResult(**item) for item in cached], True

    headers = {
        "x-api-key": cfg.exa_api_key.strip(),
        "Content-Type": "application/json",
    }
    payload = {
        "query": query,
        "type": "lite",
        "numResults": capped_results,
        "contents": {"text": {"maxCharacters": 800}},
    }
    if start_date:
        payload["startPublishedDate"] = f"{start_date}T00:00:00.000Z"
    retrieval_time = datetime.now(timezone.utc).isoformat()

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=cfg.request_timeout_seconds)
    try:
        resp = await http.post("https://api.exa.ai/search", json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        if not cfg.tavily_api_key:
            raise
        logger.warning("Exa search failed (%s); falling back to Tavily.", type(exc).__name__)
        fallback_items, cache_hit = await search_tavily(
            query=query,
            target_name=target_name,
            query_category=query_category,
            max_results=capped_results,
            settings=cfg,
            client=client,
            run_id=run_id,
            start_date=start_date,
            language=language,
        )
        for item in fallback_items:
            item.fallback_used = "tavily"
        return fallback_items, cache_hit
    finally:
        if owns_client:
            await http.aclose()

    results: List[NormalizedWebResult] = []
    for item in data.get("results", [])[:capped_results]:
        raw_url = item.get("url", "")
        results.append(
            NormalizedWebResult(
                title=item.get("title") or "Untitled",
                url=raw_url,
                canonical_url=canonicalize_url(raw_url),
                source=urlparse(raw_url).netloc or "unknown",
                snippet=(item.get("text") or item.get("snippet") or "")[:800],
                published_date=item.get("publishedDate"),
                retrieval_timestamp=retrieval_time,
                provider="exa",
                query_category=query_category,
            )
        )

    set_cached_response(
        "exa",
        query,
        [r.model_dump() for r in results],
        extra=scope,
    )
    log_api_usage("exa", f"search:{query_category}", len(results), 0.0, run_id=run_id)
    return results, False
