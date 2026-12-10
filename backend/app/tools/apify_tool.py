"""Generalized Apify social intelligence tool (reused & adapted from BTC repo)."""

import asyncio
from datetime import datetime, timezone
import re
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx
from typing import Any, Dict, List, Optional, Tuple

from app.config.settings import Settings, get_settings
from app.schemas.research import NormalizedSocialPost
from app.services.cache_service import get_cached_response, log_api_usage, set_cached_response
from app.services.cost_service import estimate_apify_cost
from app.utils.logging_config import setup_logger

logger = setup_logger("researchdesk.tools.apify")

SPAM_PATTERNS = (
    "giveaway",
    "airdrop",
    "click link in bio",
    "dm for promo",
    "100x guaranteed",
)


def map_apify_item_to_post(item: Dict[str, Any], target_entity: str) -> NormalizedSocialPost:
    """Maps varied Apify actor item schemas to NormalizedSocialPost without fabricating metrics."""
    raw_id = item.get("id") or item.get("id_str") or item.get("tweet_id") or item.get("postId")
    post_id = str(raw_id) if raw_id is not None else ""

    text = str(
        item.get("text")
        or item.get("fullText")
        or item.get("full_text")
        or item.get("tweet")
        or item.get("message")
        or ""
    ).strip()

    raw_ts = item.get("createdAt") or item.get("created_at") or item.get("timestamp") or item.get("date")
    created_at_utc: Optional[datetime] = None
    if raw_ts:
        try:
            iso_str = str(raw_ts).replace("Z", "+00:00")
            created_at_utc = datetime.fromisoformat(iso_str)
            if created_at_utc.tzinfo is None:
                created_at_utc = created_at_utc.replace(tzinfo=timezone.utc)
        except ValueError:
            try:
                created_at_utc = parsedate_to_datetime(str(raw_ts))
            except (TypeError, ValueError):
                pass

    author_obj = item.get("author") or item.get("user") or {}
    username: Optional[str] = None
    followers: Optional[float] = None
    if isinstance(author_obj, dict):
        raw_user = author_obj.get("userName") or author_obj.get("screen_name") or author_obj.get("name")
        username = str(raw_user) if raw_user else None
        raw_fol = author_obj.get("followers") or author_obj.get("followers_count") or author_obj.get("followersCount")
        if raw_fol is not None:
            followers = float(raw_fol)
    if followers is None and item.get("authorFollowers") is not None:
        followers = float(item["authorFollowers"])

    likes = item.get("likeCount") if item.get("likeCount") is not None else item.get("favorite_count")
    reposts = item.get("retweetCount") if item.get("retweetCount") is not None else item.get("retweet_count")
    replies = item.get("replyCount") if item.get("replyCount") is not None else item.get("reply_count")
    views = item.get("viewCount") if item.get("viewCount") is not None else item.get("views")

    post_url = item.get("url") or item.get("twitterUrl") or (
        f"https://x.com/i/web/status/{post_id}" if post_id else None
    )
    lang = item.get("lang") or item.get("language")

    is_low_quality, reason = assess_post_quality(text)

    return NormalizedSocialPost(
        post_id=post_id,
        text=text,
        created_at_utc=created_at_utc,
        likes=float(likes) if likes is not None else None,
        reposts=float(reposts) if reposts is not None else None,
        replies=float(replies) if replies is not None else None,
        views=float(views) if views is not None else None,
        author_username=username,
        author_followers=followers,
        source_platform="x",
        retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
        target_entity=target_entity,
        post_url=post_url,
        language=str(lang) if lang else None,
        is_low_quality=is_low_quality,
        quality_reason=reason,
    )


def assess_post_quality(text: str) -> Tuple[bool, Optional[str]]:
    """Identifies empty, overly short, or spammy social posts."""
    cleaned = (text or "").strip()
    if len(cleaned) < 15:
        return True, "too_short"
    lowered = cleaned.lower()
    for pat in SPAM_PATTERNS:
        if pat in lowered:
            return True, f"spam_keyword:{pat}"
    urls = re.findall(r"https?://\S+", cleaned)
    if len(urls) >= 3 and len(cleaned) < 120:
        return True, "excessive_links"
    return False, None


def deduplicate_social_posts(posts: List[NormalizedSocialPost]) -> Tuple[List[NormalizedSocialPost], int]:
    """Deduplicates social posts by post_id and normalized text."""
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()
    unique: List[NormalizedSocialPost] = []

    for post in posts:
        norm_text = " ".join(post.text.lower().split())
        if not norm_text:
            continue
        if post.post_id and post.post_id in seen_ids:
            continue
        if norm_text in seen_texts:
            continue

        if post.post_id:
            seen_ids.add(post.post_id)
        seen_texts.add(norm_text)
        unique.append(post)

    return unique, len(posts) - len(unique)


async def collect_social_posts(
    target_name: str,
    search_terms: List[str],
    max_items: int = 30,
    language: str = "en",
    settings: Optional[Settings] = None,
    run_id: Optional[str] = None,
) -> Tuple[List[NormalizedSocialPost], bool]:
    cfg = settings or get_settings()
    if not cfg.apify_api_token or not search_terms:
        return [], False
    if cfg.apify_actor_id not in {"apidojo/tweet-scraper", "apidojo~tweet-scraper"}:
        raise ValueError("Unsupported social actor input schema.")
    capped_items = min(max_items, cfg.max_social_posts)
    cache_query = "|".join(search_terms)
    scope = f"v2:{cfg.apify_actor_id}:{capped_items}:{language}"
    cached = get_cached_response("apify", cache_query, extra=scope)
    if cached is not None:
        return [NormalizedSocialPost(**p) for p in cached], True

    actor = quote(cfg.apify_actor_id.replace("/", "~"), safe="")
    endpoint = "https://api.apify.com/v2"
    actor_input = {"searchTerms": search_terms, "maxItems": capped_items,
                   "sort": "Latest", "tweetLanguage": language}
    headers = {"Authorization": f"Bearer {cfg.apify_api_token.strip()}"}
    params = {"timeout": cfg.request_timeout_seconds, "maxItems": capped_items,
              "maxTotalChargeUsd": cfg.apify_max_charge_usd, "restartOnError": "false"}
    async with httpx.AsyncClient(headers=headers, timeout=cfg.request_timeout_seconds, trust_env=False,
                                 transport=httpx.AsyncHTTPTransport(retries=1)) as http:
        response = await http.post(f"{endpoint}/acts/{actor}/runs", json=actor_input, params=params)
        response.raise_for_status()
        run = response.json()["data"]
        run_url = f"{endpoint}/actor-runs/{quote(run['id'], safe='')}"
        try:
            while run["status"] in {"READY", "RUNNING"}:
                response = await http.get(run_url, params={"waitForFinish": 3})
                response.raise_for_status()
                run = response.json()["data"]
                if run["status"] in {"READY", "RUNNING"}:
                    await asyncio.sleep(0.5)
            if run["status"] != "SUCCEEDED":
                raise RuntimeError("Social source did not complete.")
            dataset = quote(run["defaultDatasetId"], safe="")
            response = await http.get(f"{endpoint}/datasets/{dataset}/items", params={"limit": capped_items})
            response.raise_for_status()
            raw_items = response.json()[:capped_items]
        finally:
            if run["status"] in {"READY", "RUNNING", "TIMING-OUT"}:
                try:
                    await http.post(f"{run_url}/abort", timeout=3)
                except httpx.HTTPError:
                    logger.warning("Could not confirm social run abort")
    posts = []
    for item in raw_items:
        try:
            post = map_apify_item_to_post(item, target_name)
        except (ValueError, TypeError, AttributeError):
            continue
        if not post.is_low_quality:
            posts.append(post)
    deduped, _ = deduplicate_social_posts(posts)
    set_cached_response("apify", cache_query, [p.model_dump(mode="json") for p in deduped], extra=scope)
    log_api_usage("apify", "collect_social", len(deduped), estimate_apify_cost(len(raw_items)), run_id=run_id)
    return deduped, False
