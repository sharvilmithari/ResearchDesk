from pathlib import Path
import sys
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.competitor_agent import CompetitorIntelligenceAgent
from app.agents.llm_provider import LLMProvider
from app.agents.planner_agent import ResearchPlannerAgent
from app.agents.sentiment_agent import GeneralLexiconSentimentAnalyzer, SentimentAnalysisAgent
from app.agents.verifier_agent import EvidenceVerificationAgent
from app.config.settings import get_settings
from app.database.db import init_db
from app.main import app
from app.schemas.research import NormalizedSocialPost, NormalizedWebResult, ResearchTargetInput


@pytest.fixture
def isolated_env(tmp_path, monkeypatch):
    db_file = tmp_path / "phase3_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    get_settings.cache_clear()
    init_db(db_file)
    yield db_file
    get_settings.cache_clear()


def test_general_consumer_sentiment_lexicon():
    analyzer = GeneralLexiconSentimentAnalyzer()
    results = analyzer.analyze_texts([
        "Love this app, super fast and clean UI!",
        "Slow mobile app, expensive pricing and frustrating bugs.",
        "Updated to version 2.4 today.",
    ])
    assert results[0].label == "positive"
    assert results[1].label == "negative"
    assert results[2].label == "neutral"
    assert results[0].is_fallback is True


@pytest.mark.asyncio
async def test_sentiment_agent_with_mocked_llm(isolated_env, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaMockedKey12345678901234567890")
    get_settings.cache_clear()

    llm = LLMProvider(settings=get_settings())
    llm.generate_json = AsyncMock(
        return_value={"labels": ["positive", "positive", "negative"]}
    )
    agent = SentimentAnalysisAgent(llm=llm)
    posts = [NormalizedSocialPost(post_id=str(index), text=text, target_entity="Linear")
             for index, text in enumerate(["Fast UI", "Great onboarding", "Steep pricing"])]
    breakdown = await agent.analyze("Linear", posts, [])
    assert breakdown.positive_pct == 66.7
    assert breakdown.praised_features == ["Fast UI", "Great onboarding"]
    assert breakdown.recurring_complaints == ["Steep pricing"]


@pytest.mark.asyncio
async def test_competitor_agent_missing_data_handling(monkeypatch):
    from app.config.settings import Settings
    llm = LLMProvider(settings=Settings(GEMINI_API_KEY="test-only"))
    llm.generate_json = AsyncMock(return_value={"competitors": [
        {"name": "Sketch", "source_urls": ["https://example.com/figma-competitors"]},
        {"name": "Invented Rival", "source_urls": ["https://example.com/figma-competitors"]},
    ]})
    agent = CompetitorIntelligenceAgent(llm=llm)
    docs = [
        NormalizedWebResult(
            title="Top Figma Competitors: Sketch and Penpot",
            url="https://example.com/figma-competitors",
            canonical_url="https://example.com/figma-competitors",
            source="example.com",
            snippet="Design teams compare Figma with Sketch and Penpot for UI collaboration.",
            retrieval_timestamp="2026-12-05T00:00:00Z",
            provider="test-fixture",
            query_category="competitors",
        )
    ]
    profiles = await agent.analyze("Figma", docs)
    assert [profile.name for profile in profiles] == ["Sketch"]
    assert all(p.pricing == "Insufficient evidence" for p in profiles)


