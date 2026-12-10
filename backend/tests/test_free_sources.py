from pathlib import Path
import sys
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config.settings import get_settings
from app.database.db import init_db
from app.tools.free_sources_tool import (
    fetch_google_news_rss,
    fetch_hacker_news,
    fetch_wikipedia_summary,
)


@pytest.fixture
def isolated_env(tmp_path, monkeypatch):
    db_file = tmp_path / "free_sources_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    get_settings.cache_clear()
    init_db(db_file)
    yield db_file
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_hacker_news_fetch_and_cache(isolated_env):
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json.return_value = {
        "hits": [
            {
                "objectID": "42001",
                "title": "Show HN: Linear vs Jira speed comparison",
                "url": "https://example.com/linear-speed",
                "author": "dev_builder",
                "points": 145,
                "num_comments": 32,
                "created_at": "2026-12-01T10:00:00Z",
                "comment_text": "Linear feels much faster than Jira for sprint planning.",
            }
        ]
    }
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get = AsyncMock(return_value=resp)

    web, social, hit1 = await fetch_hacker_news("Linear", "Linear", client=mock_client)
    assert hit1 is False
    assert len(web) == 1
    assert web[0].provider == "hackernews"
    assert len(social) == 1
    assert social[0].source_platform == "hackernews"
    assert social[0].likes == 145.0

    web2, social2, hit2 = await fetch_hacker_news("Linear", "Linear", client=mock_client)
    assert hit2 is True
    assert len(web2) == 1
    assert len(social2) == 1
    assert mock_client.get.call_count == 1


@pytest.mark.asyncio
async def test_google_news_rss_parsing(isolated_env):
    rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <item>
          <title>Notion Launches Offline Workspace Update</title>
          <link>https://techcrunch.com/notion-offline</link>
          <pubDate>Tue, 02 Dec 2026 09:00:00 GMT</pubDate>
          <description>&lt;p&gt;Notion rolled out faster local sync.&lt;/p&gt;</description>
          <source url="https://techcrunch.com">TechCrunch</source>
        </item>
      </channel>
    </rss>"""
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.text = rss_xml
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get = AsyncMock(return_value=resp)

    results, hit = await fetch_google_news_rss("Notion", "Notion", client=mock_client)
    assert hit is False
    assert len(results) == 1
    assert results[0].provider == "google_news_rss"
    assert results[0].source == "TechCrunch"
    assert "faster local sync" in results[0].snippet


@pytest.mark.asyncio
async def test_wikipedia_summary_and_404(isolated_env):
    resp_ok = MagicMock()
    resp_ok.status_code = 200
    resp_ok.raise_for_status = MagicMock()
    resp_ok.json.return_value = {
        "title": "Stripe, Inc.",
        "type": "standard",
        "extract": "Stripe is a financial infrastructure platform for businesses.",
        "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Stripe,_Inc."}},
    }
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get = AsyncMock(return_value=resp_ok)

    item, _ = await fetch_wikipedia_summary("Stripe", client=mock_client)
    assert item is not None
    assert item.provider == "wikipedia"
    assert "financial infrastructure" in item.snippet

    resp_404 = MagicMock()
    resp_404.status_code = 404
    mock_client.get = AsyncMock(return_value=resp_404)
    missing, _ = await fetch_wikipedia_summary("NonExistentStartupXYZ", client=mock_client)
    assert missing is None


