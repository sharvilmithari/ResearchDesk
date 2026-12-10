"""URL canonicalization and headline deduplication (reused & typed from BTC repo)."""

import re
from typing import List, Tuple
from urllib.parse import urlparse, urlunparse

from app.schemas.research import NormalizedWebResult


def canonicalize_url(url: str) -> str:
    """Normalizes URL by stripping query parameters and tracking fragments."""
    if not url:
        return ""
    try:
        parsed = urlparse(url.strip())
        return urlunparse(
            (parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"), "", "", "")
        )
    except Exception:
        return url.strip()


def normalize_title(title: str) -> str:
    """Simplifies headline text for near-duplicate detection."""
    if not title:
        return ""
    clean = re.sub(r"[^\w\s]", "", title.lower()).strip()
    return " ".join(clean.split())


def deduplicate_web_results(
    results: List[NormalizedWebResult],
) -> Tuple[List[NormalizedWebResult], int]:
    """Deduplicates normalized web results by canonical URL and normalized title."""
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    unique: List[NormalizedWebResult] = []

    for item in results:
        canon = item.canonical_url or canonicalize_url(item.url)
        norm_title = normalize_title(item.title)

        if canon and canon in seen_urls:
            continue
        if norm_title and norm_title in seen_titles:
            continue

        if canon:
            seen_urls.add(canon)
        if norm_title:
            seen_titles.add(norm_title)

        unique.append(item)

    removed = len(results) - len(unique)
    return unique, removed
