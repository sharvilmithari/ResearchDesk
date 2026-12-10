"""Zero-cost open research tools: Hacker News Algolia, Google News RSS, Wikipedia."""

from datetime import datetime, timezone
import re
from typing import List, Optional, Tuple
from urllib.parse import quote_plus, urlparse
import xml.etree.ElementTree as ET

import httpx

from app.config.settings import Settings, get_settings
from app.schemas.research import NormalizedSocialPost, NormalizedWebResult
from app.services.cache_service import get_cached_response, log_api_usage, set_cached_response
from app.tools.apify_tool import assess_post_quality
from app.tools.web_dedup import canonicalize_url
from app.utils.logging_config import setup_logger

logger = setup_logger("researchdesk.tools.free_sources")

POLITE_HEADERS = {"User-Agent": "ResearchDesk/1.0 (Competitive Intelligence Research Bot)"}


def _strip_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", " ", raw or "").strip()


async def fetch_hacker_news(
    query: str,
    target_name: str,
    max_results: int = 8,
    settings: Optional[Settings] = None,
    client: Optional[httpx.AsyncClient] = None,
    run_id: Optional[str] = None,
    comments: bool = False,
) -> Tuple[List[NormalizedWebResult], List[NormalizedSocialPost], bool]:
    """Queries Hacker News Algolia API (keyless, free) for tech stories and user discussions."""
    cfg = settings or get_settings()
    scope = f"{max_results}:{comments}"
    cached = get_cached_response("hackernews", query, extra=scope)
    if cached is not None:
        web = [NormalizedWebResult(**w) for w in cached.get("web", [])]
        social = [NormalizedSocialPost(**s) for s in cached.get("social", [])]
        return web, social, True

    url = f"https://hn.algolia.com/api/v1/search?query={quote_plus(query)}&hitsPerPage={min(max_results, 20)}"
    if comments:
        url += "&tags=comment"
    retrieval_time = datetime.now(timezone.utc).isoformat()
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=cfg.request_timeout_seconds)

    try:
        resp = await http.get(url, headers=POLITE_HEADERS)
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
    except Exception as exc:
        logger.warning("Hacker News fetch failed (%s)", type(exc).__name__)
        raise
    finally:
        if owns_client:
            await http.aclose()

    web_results: List[NormalizedWebResult] = []
    social_posts: List[NormalizedSocialPost] = []

    for hit in hits:
        obj_id = str(hit.get("objectID") or "")
        hn_link = f"https://news.ycombinator.com/item?id={obj_id}" if obj_id.isdecimal() else ""
        story_url = hit.get("url") or hn_link
        title = hit.get("title") or hit.get("story_title") or ""
        comment_text = _strip_html(hit.get("comment_text") or hit.get("story_text") or "")
        created_at = hit.get("created_at")

        if title and story_url:
            web_results.append(
                NormalizedWebResult(
                    title=title,
                    url=story_url,
                    canonical_url=canonicalize_url(story_url),
                    source=urlparse(story_url).netloc or "news.ycombinator.com",
                    snippet=title if comments else comment_text[:450] or title,
                    published_date=created_at[:10] if isinstance(created_at, str) else None,
                    retrieval_timestamp=retrieval_time,
                    provider="hackernews",
                    query_category="customer_reviews",
                )
            )

        opinion_text = comment_text or title
        if comment_text and hn_link:
            low_q, reason = assess_post_quality(opinion_text)
            points = hit.get("points")
            social_posts.append(
                NormalizedSocialPost(
                    post_id=f"hn_{obj_id}" if obj_id else "",
                    text=opinion_text[:800],
                    created_at_utc=datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    if isinstance(created_at, str)
                    else None,
                    likes=float(points) if points is not None else None,
                    replies=float(hit["num_comments"]) if hit.get("num_comments") is not None else None,
                    author_username=hit.get("author"),
                    retrieval_timestamp=retrieval_time,
                    source_platform="hackernews",
                    target_entity=target_name,
                    post_url=hn_link or story_url,
                    language="en",
                    is_low_quality=low_q,
                    quality_reason=reason,
                )
            )

    set_cached_response(
        "hackernews",
        query,
        {
            "web": [w.model_dump() for w in web_results],
            "social": [s.model_dump(mode="json") for s in social_posts],
        },
        extra=scope,
    )
    log_api_usage("hackernews", "search", len(web_results) + len(social_posts), 0.0, run_id=run_id)
    return web_results, social_posts, False


async def fetch_google_news_rss(
    query: str,
    target_name: str,
    max_results: int = 8,
    settings: Optional[Settings] = None,
    client: Optional[httpx.AsyncClient] = None,
    run_id: Optional[str] = None,
    language: str = "en",
) -> Tuple[List[NormalizedWebResult], bool]:
    """Fetches real-time news headlines via keyless Google News RSS."""
    cfg = settings or get_settings()
    scopes = {"en": "US", "hi": "IN", "es": "ES", "fr": "FR", "de": "DE", "pt": "BR"}
    region = scopes.get(language, "US")
    scope = f"{max_results}:{language}"
    cached = get_cached_response("google_news_rss", query, extra=scope)
    if cached is not None:
        return [NormalizedWebResult(**item) for item in cached], True

    rss_url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl={language}-{region}&gl={region}&ceid={region}:{language}"
    retrieval_time = datetime.now(timezone.utc).isoformat()
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=cfg.request_timeout_seconds, follow_redirects=True)

    try:
        resp = await http.get(rss_url, headers=POLITE_HEADERS)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
    except Exception as exc:
        logger.warning("Google News RSS fetch failed (%s)", type(exc).__name__)
        raise
    finally:
        if owns_client:
            await http.aclose()

    results: List[NormalizedWebResult] = []
    for item in root.findall("./channel/item")[:max_results]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip() or None
        desc = " ".join(_strip_html(item.findtext("description") or "").split())
        source_el = item.find("source")
        source_name = (source_el.text.strip() if source_el is not None and source_el.text else "") or "news.google.com"

        if not title or not link:
            continue
        title = title.removesuffix(f" - {source_name}").strip() or title
        if desc.endswith(source_name):
            desc = desc.removesuffix(source_name).strip()

        results.append(
            NormalizedWebResult(
                title=title,
                url=link,
                canonical_url=canonicalize_url(link),
                source=source_name,
                snippet=desc[:450] or title,
                published_date=pub_date,
                retrieval_timestamp=retrieval_time,
                provider="google_news_rss",
                query_category="recent_developments",
            )
        )

    set_cached_response("google_news_rss", query, [r.model_dump() for r in results], extra=scope)
    log_api_usage("google_news_rss", "rss_search", len(results), 0.0, run_id=run_id)
    return results, False


async def fetch_wikipedia_summary(
    target_name: str,
    settings: Optional[Settings] = None,
    client: Optional[httpx.AsyncClient] = None,
    run_id: Optional[str] = None,
    language: str = "en",
) -> Tuple[Optional[NormalizedWebResult], bool]:
    """Fetches structured company/entity context from Wikipedia REST API (keyless, free)."""
    cfg = settings or get_settings()
    locale = language if language in {"en", "hi", "es", "fr", "de", "pt"} else "en"
    host = f"{locale}.wikipedia.org"
    cached = get_cached_response("wikipedia", target_name, extra=locale)
    if cached is not None:
        return (NormalizedWebResult(**cached) if cached else None), True

    slug = quote_plus(target_name.strip().replace(" ", "_"))
    api_url = f"https://{host}/api/rest_v1/page/summary/{slug}"
    retrieval_time = datetime.now(timezone.utc).isoformat()
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=cfg.request_timeout_seconds, follow_redirects=True)

    try:
        resp = await http.get(api_url, headers=POLITE_HEADERS)
        if resp.status_code == 404:
            return None, False
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        logger.warning("Wikipedia summary fetch failed (%s)", type(exc).__name__)
        raise
    finally:
        if owns_client:
            await http.aclose()

    extract = (data.get("extract") or "").strip()
    page_url = (
        data.get("content_urls", {}).get("desktop", {}).get("page")
        or f"https://{host}/wiki/{slug}"
    )
    if not extract or data.get("type") == "disambiguation":
        return None, False

    result = NormalizedWebResult(
        title=f"{data.get('title', target_name)} — Wikipedia Overview",
        url=page_url,
        canonical_url=canonicalize_url(page_url),
        source=host,
        snippet=extract[:1400],
        published_date=None,
        retrieval_timestamp=retrieval_time,
        provider="wikipedia",
        query_category="company_overview",
    )
    set_cached_response("wikipedia", target_name, result.model_dump(), extra=locale)
    log_api_usage("wikipedia", "summary", 1, 0.0, run_id=run_id)
    return result, False

