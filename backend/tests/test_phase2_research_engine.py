from pathlib import Path
import sys
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config.settings import Settings, get_settings
from app.database.db import init_db
from app.main import app
from app.schemas.research import ResearchTargetInput
from app.services.cache_service import get_cached_response, set_cached_response
from app.services.cost_service import estimate_research_cost
from app.tools.apify_tool import (
    assess_post_quality,
    collect_social_posts,
    deduplicate_social_posts,
    map_apify_item_to_post,
)
from app.tools.exa_tool import search_exa_with_fallback
from app.tools.query_builder import build_apify_social_terms, build_tavily_queries
from app.tools.tavily_tool import search_tavily
from app.tools.web_dedup import canonicalize_url, deduplicate_web_results


@pytest.fixture
def isolated_env(tmp_path, monkeypatch):
    db_file = tmp_path / "phase2_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    get_settings.cache_clear()
    init_db(db_file)
    yield db_file
    get_settings.cache_clear()


def test_dynamic_query_generation_no_btc_hardcoding():
    target = ResearchTargetInput(target_name="Samsung", industry="Consumer Electronics", depth="standard")
    tavily_q = build_tavily_queries(target)
    social_terms = build_apify_social_terms(target)

    assert len(tavily_q) == 5
    assert all("Samsung" in q["query"] for q in tavily_q)
    assert not any("bitcoin" in q["query"].lower() for q in tavily_q)

    assert len(social_terms) == 3
    assert any("complaints" in t.lower() for t in social_terms)
    assert any("review" in t.lower() for t in social_terms)


def test_cost_estimation_caps_social_items():
    cfg = Settings(APIFY_API_TOKEN="unused-token", MAX_SOCIAL_POSTS=12)
    target = ResearchTargetInput(target_name="Notion", depth="deep")
    estimate = estimate_research_cost(target, settings=cfg)
    assert estimate.estimated_social_items == 12
    assert estimate.estimated_apify_cost_usd > 0


def test_web_deduplication_and_canonicalization():
    assert canonicalize_url("https://Example.COM/pricing/?utm_source=x#top") == "https://example.com/pricing"

    from app.schemas.research import NormalizedWebResult

    items = [
        NormalizedWebResult(
            title="Notion Pricing Plans!",
            url="https://notion.so/pricing?ref=1",
            canonical_url=canonicalize_url("https://notion.so/pricing?ref=1"),
            source="notion.so",
            snippet="Pricing details",
            retrieval_timestamp="2026-12-05T00:00:00Z",
            provider="tavily",
        ),
        NormalizedWebResult(
            title="Notion Pricing Plans",
            url="https://notion.so/pricing?ref=2",
            canonical_url=canonicalize_url("https://notion.so/pricing?ref=2"),
            source="notion.so",
            snippet="Duplicate pricing details",
            retrieval_timestamp="2026-12-05T00:00:00Z",
            provider="tavily",
        ),
    ]
    unique, removed = deduplicate_web_results(items)
    assert len(unique) == 1
    assert removed == 1


def test_apify_mapping_spam_filter_and_dedup():
    raw_items = [
        {
            "id": "101",
            "text": "Samsung Galaxy battery life has been amazing for my daily commute.",
            "createdAt": "2026-12-05T10:00:00Z",
            "likeCount": 14,
            "author": {"userName": "tech_user", "followers": 1200},
        },
        {
            "id": "101",
            "text": "Samsung Galaxy battery life has been amazing for my daily commute.",
            "createdAt": "2026-12-05T10:00:00Z",
        },
        {
            "id": "102",
            "text": "FREE Samsung giveaway! Click link in bio for airdrop!",
            "createdAt": "2026-12-05T11:00:00Z",
        },
    ]
    posts = [map_apify_item_to_post(it, target_entity="Samsung") for it in raw_items]
    assert posts[0].likes == 14.0
    assert posts[0].views is None  # Never fabricated
    assert posts[0].is_low_quality is False
    assert posts[2].is_low_quality is True
    assert "spam_keyword" in (posts[2].quality_reason or "")

    deduped, removed = deduplicate_social_posts(posts)
    assert len(deduped) == 2
    assert removed == 1

    short_flag, reason = assess_post_quality("ok")
    assert short_flag is True
    assert reason == "too_short"


@pytest.mark.asyncio
async def test_tavily_mocked_live_and_sqlite_cache(isolated_env, monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-mockedkey1234567890")
    get_settings.cache_clear()
    cfg = get_settings()

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "results": [
            {
                "title": "Linear Pricing Overview",
                "url": "https://linear.app/pricing?utm=test",
                "content": "Linear offers Free, Basic, and Plus plans.",
                "published_date": "2026-11-20",
            }
        ]
    }
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post = AsyncMock(return_value=mock_response)

    results_1, hit_1 = await search_tavily(
        query="Linear pricing",
        target_name="Linear",
        query_category="pricing",
        settings=cfg,
        client=mock_client,
    )
    assert hit_1 is False
    assert len(results_1) == 1
    assert results_1[0].provider == "tavily"
    assert mock_client.post.call_count == 1

    # Second call should hit SQLite cache and NOT call HTTP
    results_2, hit_2 = await search_tavily(
        query="Linear pricing",
        target_name="Linear",
        query_category="pricing",
        settings=cfg,
        client=mock_client,
    )
    assert hit_2 is True
    assert len(results_2) == 1
    assert mock_client.post.call_count == 1


@pytest.mark.asyncio
async def test_exa_falls_back_to_tavily_when_unconfigured(isolated_env, monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-mockedkey1234567890")
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    get_settings.cache_clear()
    cfg = get_settings()

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "results": [
            {
                "title": "Competitors to Linear",
                "url": "https://example.com/linear-competitors",
                "content": "Jira, Shortcut, and Asana compete with Linear.",
            }
        ]
    }
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post = AsyncMock(return_value=mock_response)

    results, _ = await search_exa_with_fallback(
        query="Direct competitors to Linear",
        target_name="Linear",
        settings=cfg,
        client=mock_client,
    )
    assert len(results) == 1
    assert results[0].provider == "tavily"
    assert results[0].fallback_used == "tavily"


@pytest.mark.asyncio
async def test_apify_request_schema_and_run_bounds(isolated_env, monkeypatch):
    import json

    cfg = Settings(APIFY_API_TOKEN="test-only", MAX_SOCIAL_POSTS=12, APIFY_MAX_CHARGE_USD=0.03)
    requests = []

    def respond(request):
        requests.append(request)
        assert request.headers["Authorization"] == "Bearer test-only"
        if request.method == "POST":
            assert request.url.path == "/v2/acts/apidojo~tweet-scraper/runs"
            assert request.url.params["maxTotalChargeUsd"] == "0.03"
            assert request.url.params["maxItems"] == "12"
            body = json.loads(request.content)
            assert body == {"searchTerms": ['"Samsung" reviews'], "maxItems": 12,
                            "sort": "Latest", "tweetLanguage": "hi"}
            return httpx.Response(201, json={"data": {"id": "test-run", "status": "READY"}})
        if "/actor-runs/" in request.url.path:
            return httpx.Response(200, json={"data": {"status": "SUCCEEDED", "defaultDatasetId": "test-data"}})
        assert request.url.params["limit"] == "12"
        return httpx.Response(200, json=[
            {"id": "101", "text": "Samsung device review based on a year of use."},
            {"id": "102", "text": "Free Samsung giveaway, click link in bio."},
        ])

    async_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **options: async_client(
        headers=options["headers"], transport=httpx.MockTransport(respond),
    ))
    posts, cached = await collect_social_posts("Samsung", ['"Samsung" reviews'], 80, "hi", settings=cfg)
    assert not cached and [post.post_id for post in posts] == ["101"]
    assert len(requests) == 3
