"""Product contract tests. Every external provider is mocked."""
import asyncio
from contextlib import closing

from fastapi.testclient import TestClient
import pytest

from app.config.settings import get_settings
from app.database.db import get_connection, init_db
from app.main import create_app
from app.schemas.research import NormalizedWebResult, ResearchTargetInput
from app.services import job_service, research_engine

PASSWORD = "a strong test password"


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("PAID_RESEARCH_ENABLED", "false")
    monkeypatch.setenv("RESEARCH_ENABLED", "true")
    get_settings.cache_clear()

    async def discussion(**kwargs):
        return [], [], False

    async def wiki(**kwargs):
        return None, False

    async def news(target_name, **kwargs):
        return [NormalizedWebResult(
            title=f"{target_name} product announcement", url="https://example.com/topic",
            canonical_url="https://example.com/topic", source="example.com",
            snippet=f"{target_name} announced updates to its product.",
            provider="google_news_rss", retrieval_timestamp="2026-12-08T00:00:00Z",
            query_category="recent_developments",
        )], False

    monkeypatch.setattr(research_engine, "fetch_hacker_news", discussion)
    monkeypatch.setattr(research_engine, "fetch_wikipedia_summary", wiki)
    monkeypatch.setattr(research_engine, "fetch_google_news_rss", news)
    yield
    get_settings.cache_clear()


def sign_up(client, email):
    response = client.post("/api/v1/account/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201
    assert "httponly" in response.headers["Set-Cookie"].lower()
    assert PASSWORD not in response.text


def start(client, name="Stripe"):
    return client.post("/api/v1/research/start", json={"target_name": name, "depth": "quick"})


def test_register_without_code_and_sign_in(setup):
    with TestClient(create_app()) as client:
        sign_up(client, "owner@example.com")
        assert client.delete("/api/v1/account/session").status_code == 204
        other = {"email": "OWNER@example.com", "password": "a different test password"}
        assert client.post("/api/v1/account/register", json=other).status_code == 409
        assert client.post("/api/v1/account/session", json=other).status_code == 401
        correct = {"email": "owner@example.com", "password": PASSWORD}
        assert client.post("/api/v1/account/session", json=correct).status_code == 200
        assert client.get("/api/v1/account").json()["email"] == "owner@example.com"



def test_profile_updates_name_and_requires_password_for_email(setup):
    with TestClient(create_app()) as client:
        sign_up(client, "owner@example.com")
        path = "/api/v1/account/profile"
        assert client.put(path, json={"email": "owner@example.com", "display_name": "Alex"}).status_code == 200
        assert client.put("/api/v1/account/preferences", json={"theme": "dark"}).status_code == 200
        changed = {"email": "new@example.com", "display_name": "Alex", "current_password": PASSWORD}
        assert client.put(path, json={**changed, "current_password": "wrong"}).status_code == 403
        response = client.put(path, json=changed)
        assert response.status_code == 200
        assert response.json()["preferences"]["display_name"] == "Alex"
        assert response.json()["preferences"]["theme"] == "dark"
        assert client.get("/api/v1/account").json()["email"] == "new@example.com"
        assert client.post("/api/v1/account/session", json={"email": "owner@example.com", "password": PASSWORD}).status_code == 401
        assert client.post("/api/v1/account/session", json={"email": "new@example.com", "password": PASSWORD}).status_code == 200


def test_apple_research_keeps_company_sources_and_excludes_fruit(setup, monkeypatch):
    def source(title, url, snippet, category, provider):
        return NormalizedWebResult(
            title=title, url=url, canonical_url=url, source=url.split("/")[2], snippet=snippet,
            retrieval_timestamp="2026-12-08T00:00:00Z", provider=provider, query_category=category,
        )

    async def wiki(target_name, **kwargs):
        assert target_name == "Apple Inc."
        return source(
            "Apple Inc.", "https://en.wikipedia.org/wiki/Apple_Inc.",
            "Apple Inc. develops the iPhone and MacBook.", "company_overview", "wikipedia",
        ), False

    async def news(query, **kwargs):
        assert '"Apple Inc."' in query
        return [
            source("Apple harvest", "https://example.com/apple-harvest",
                   "The apple market grew as the fruit harvest increased.", "recent_developments", "google_news_rss"),
            source("Apple announces a new iPhone", "https://www.apple.com/newsroom/iphone/",
                   "The new iPhone was announced.", "recent_developments", "google_news_rss"),
            source("Fruit cultivation", "https://en.wikipedia.org/wiki/Apple",
                   "An apple is an edible fruit.", "company_overview", "google_news_rss"),
        ], False

    monkeypatch.setattr(research_engine, "fetch_wikipedia_summary", wiki)
    monkeypatch.setattr(research_engine, "fetch_google_news_rss", news)
    with TestClient(create_app()) as client:
        sign_up(client, "owner@example.com")
        job = start(client, "Apple").json()
        assert job["target_name"] == "Apple Inc."
        data = client.get(f"/api/v1/research/{job['run_id']}/results").json()
        assert data["target_name"] == "Apple Inc."
        assert data["website_url"] == "https://www.apple.com/"
        assert data["executive_summary"] == "Apple Inc. develops the iPhone and MacBook."
        assert data["summary_source_urls"] == ["https://en.wikipedia.org/wiki/Apple_Inc."]
        assert {item["url"] for item in data["citations"]} == {
            "https://en.wikipedia.org/wiki/Apple_Inc.", "https://www.apple.com/newsroom/iphone/",
        }


def test_apple_industry_research_can_match_fruit():
    target = ResearchTargetInput(target_name="Apple", target_type="industry", focus="market")
    assert research_engine.subject_matches(target, "Apple harvest", "Apple is an edible fruit.")


def test_account_bound_pipeline_and_exports(setup, monkeypatch):
    async def partial_failure(**kwargs):
        raise RuntimeError("source temporarily unavailable")

    monkeypatch.setattr(research_engine, "fetch_wikipedia_summary", partial_failure)
    with TestClient(create_app()) as client:
        assert start(client).status_code == 401
        sign_up(client, "owner@example.com")
        owner_cookie = client.cookies.get("researchdesk_session")
        assert client.get("/api/v1/research/history").json() == []
        response = start(client)
        assert response.status_code == 200
        assert response.json()["status"] == "queued"
        run_id = response.json()["run_id"]
        path = f"/api/v1/research/{run_id}"
        status = client.get(f"{path}/status").json()
        assert status["status"] == "completed"
        assert status["sources_discovered"] == 1
        report = client.get(f"{path}/results").json()
        assert report["citations"][0]["url"] == "https://example.com/topic"
        assert report["sentiment_breakdown"]["total_analyzed"] == 0
        assert report["competitors"] == []
        assert "mode" not in report and "provider" not in report["citations"][0]
        assert report["partial"]
        assert any("temporarily unavailable" in note for note in report["evidence_limitations"])
        assert not client.get("/api/v1/research/history").json()[0]["saved"]
        assert client.put(f"{path}/saved", json={"saved": True}).status_code == 200
        assert client.get("/api/v1/research/history").json()[0]["saved"]
        assert client.get(f"{path}/report?format=pdf").content.startswith(b"%PDF-")
        assert "# ResearchDesk" in client.get(f"{path}/report?format=markdown").text
        assert client.get(f"{path}/report?format=json").json()["target_name"] == "Stripe"
        assert client.get("/api/v1/research/data").json()["reports"][0]["target_name"] == "Stripe"
        assert client.put("/api/v1/account/preferences", json={"theme": "dark"}).status_code == 200
        assert client.get("/api/v1/account").json()["preferences"]["theme"] == "dark"

        client.cookies.clear()
        sign_up(client, "other@example.com")
        assert client.get("/api/v1/research/history").json() == []
        assert client.get(f"{path}/results").status_code == 404
        assert client.get(f"{path}/report?format=pdf").status_code == 404
        assert client.put(f"{path}/saved", json={"saved": False}).status_code == 404
        assert client.delete(path).status_code == 404
        assert client.post(f"{path}/cancel").status_code == 404
        client.cookies.clear()
        client.cookies.set("researchdesk_session", owner_cookie)
        assert client.delete(path).status_code == 204
        assert client.get(f"{path}/status").status_code == 404


def test_failed_sources_and_quota(setup, monkeypatch):
    async def unavailable(**kwargs):
        raise RuntimeError("private provider details")

    monkeypatch.setattr(research_engine, "fetch_google_news_rss", unavailable)
    monkeypatch.setenv("DAILY_RESEARCH_LIMIT", "1")
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        sign_up(client, "owner@example.com")
        run_id = start(client).json()["run_id"]
        path = f"/api/v1/research/{run_id}"
        status = client.get(f"{path}/status").json()
        assert status["status"] == "failed"
        assert "private provider" not in status["error_message"]
        assert client.get(f"{path}/results").status_code == 409
        assert client.delete(path).status_code == 204
        assert start(client).status_code == 429


@pytest.mark.asyncio
async def test_worker_cancellation_and_duplicate(setup, monkeypatch):
    init_db()
    with closing(get_connection()) as db, db:
        db.execute("INSERT INTO accounts VALUES ('owner', 'owner@example.com', '', '', '{}')")
    began = asyncio.Event()
    finished = asyncio.Event()

    async def delayed(*args, **kwargs):
        began.set()
        try:
            await asyncio.Event().wait()
        finally:
            finished.set()

    monkeypatch.setattr(job_service, "run_agent_workflow", delayed)
    target = ResearchTargetInput(target_name="Stripe")
    job, queued = job_service.create_research_job(target, "owner")
    assert queued
    duplicate, queued = job_service.create_research_job(target, "owner")
    assert duplicate.run_id == job.run_id and not queued
    worker = asyncio.create_task(job_service.execute_research_job(job.run_id, "owner"))
    await asyncio.wait_for(began.wait(), 2)
    assert job_service.cancel_job(job.run_id, "owner").status == "cancelling"
    await asyncio.wait_for(worker, 2)
    assert finished.is_set()
    row = job_service.read_job(job.run_id, "owner")
    assert row["status"] == "cancelled" and not row["results_json"]


def test_neon_jwt_accepts_small_clock_skew_and_rejects_expired_token(monkeypatch):
    from datetime import datetime, timezone
    from types import SimpleNamespace

    import jwt
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from fastapi import HTTPException, Request

    from app.api import neon_identity
    from app.config.settings import Settings

    key = Ed25519PrivateKey.generate()
    cfg = Settings(NEON_AUTH_BASE_URL="https://branch.example.com/neondb/auth",
                   NEON_AUTH_JWKS_URL="https://branch.example.com/neondb/auth/.well-known/jwks.json")
    monkeypatch.setattr(neon_identity, "signing_keys", lambda _: SimpleNamespace(
        get_signing_key_from_jwt=lambda token: SimpleNamespace(key=key.public_key()),
    ))
    monkeypatch.setattr(neon_identity, "ensure_owner", lambda owner, email: (owner, email))
    now = int(datetime.now(timezone.utc).timestamp())
    claims = {"sub": "test-identity", "email": "test@example.com", "iss": "https://branch.example.com"}

    def request(iat, exp):
        token = jwt.encode({**claims, "iat": iat, "exp": exp}, key, algorithm="EdDSA")
        return Request({"type": "http", "headers": [(b"authorization", ("Bearer " + token).encode())]})

    assert neon_identity.managed_account(request(now + 3, now + 600), cfg) == ("neon:test-identity", "test@example.com")
    with pytest.raises(HTTPException) as failure:
        neon_identity.managed_account(request(now - 600, now - 60), cfg)
    assert failure.value.status_code == 401


def test_budget_and_cross_site_protection(setup, monkeypatch):
    monkeypatch.setenv("PAID_RESEARCH_ENABLED", "true")
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-unused-test")
    monkeypatch.setenv("DAILY_BUDGET_USD", "0")
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        sign_up(client, "owner@example.com")
        assert start(client).status_code == 429
        assert client.delete("/api/v1/account/session", headers={"Origin": "https://other.example"}).status_code == 403

def test_report_has_dated_news_and_cited_sector_performance(setup, monkeypatch):
    def source(title, url, snippet=None, published=None, category="recent_developments"):
        return NormalizedWebResult(
            title=title, url=url, canonical_url=url, source=url.split("/")[2],
            snippet=snippet or title, published_date=published,
            retrieval_timestamp="2026-12-09T00:00:00Z", provider="test-fixture",
            query_category=category,
        )

    async def overview(**kwargs):
        return source(
            "Orion Devices business profile", "https://example.com/orion",
            "Orion Devices develops consumer electronics. "
            + "Its research teams work on smartphones and accessories for several markets. " * 10,
            category="company_overview",
        ), False

    async def news(query, max_results, **kwargs):
        assert max_results > 4
        if "market share" in query:
            return [
                source("Orion Devices increases smartphone market share to 10%",
                       "https://sector.example.com/orion-smartphones",
                       "Orion Devices increased its smartphone market share from 8% to 10% in the quarter.",
                       "Tue, 08 Dec 2026 12:00:00 GMT"),
                source("Smartphone market share rises to 10% for Orion Devices",
                       "https://other.example.com/orion-smartphones", published="2026-12-08"),
            ], False
        articles = [
            source(f"Orion Devices announces update {day}", f"https://example.org/orion-{day}",
                   published=f"2026-12-{day:02d}T08:00:00Z")
            for day in range(1, 7)
        ]
        articles.extend([
            source("Orion Devices announces update 6", "https://another.example.com/orion-6", published="2026-12-06"),
            source("Orion Devices unspecified date", "https://example.org/orion-undated", published="unknown"),
        ])
        return articles, False

    monkeypatch.setattr(research_engine, "fetch_wikipedia_summary", overview)
    monkeypatch.setattr(research_engine, "fetch_google_news_rss", news)
    with TestClient(create_app()) as client:
        sign_up(client, "report-check@example.com")
        job = start(client, "Orion Devices").json()
        path = f"/api/v1/research/{job['run_id']}"
        result = client.get(f"{path}/results")
        assert result.status_code == 200
        report = result.json()
        assert len(report["executive_summary"]) > 600
        recent = report["recent_developments"]
        assert len(recent) == 7
        dates = [item["published_date"] for item in recent]
        assert dates == sorted(dates, reverse=True) and dates[0] == "2026-12-08"
        assert "https://example.org/orion-undated" not in {item["url"] for item in recent}
        sectors = [item for item in report["findings"] if item["category"] == "sector"]
        assert len(sectors) == 1
        sector = sectors[0]
        assert sector["sector"] == "Smartphones" and "8% to 10%" in sector["text"]
        urls = {item["url"] for item in report["citations"]}
        assert set(sector["source_urls"]).issubset(urls)
        assert all(item["url"] in urls for item in recent)
        markdown = client.get(f"{path}/report?format=markdown").text
        assert "## Sector performance" in markdown and "2026-12-08" in markdown


def test_report_does_not_use_retrieval_dates_as_news_dates(setup):
    with TestClient(create_app()) as client:
        sign_up(client, "undated-check@example.com")
        job = start(client, "Stripe").json()
        result = client.get(f"/api/v1/research/{job['run_id']}/results")
        assert result.status_code == 200
        report = result.json()
        assert report["recent_developments"] == []
        assert report["partial"]
        assert any("Fewer than five" in note for note in report["evidence_limitations"])
        assert not any(item["category"] == "sector" for item in report["findings"])
