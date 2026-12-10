"""Report Generation Agent: synthesizes verified evidence into a cited intelligence report."""

from datetime import datetime, timezone
import re
from typing import List

from app.tools.source_dates import publication_date
from app.tools.web_dedup import deduplicate_web_results
from app.utils.security import validate_public_url

from app.schemas.agent import (
    CitationItem,
    CompetitiveIntelligenceReport,
    CompetitorProfile,
    Finding,
    MarketOpportunity,
    ResearchPlan,
    SentimentBreakdown,
    VerificationAssessment,
)
from app.schemas.research import NormalizedSocialPost, NormalizedWebResult, ResearchTargetInput


NEWS_TARGET = 5
NEWS_CATEGORIES = {"recent_developments", "sector_performance"}
PERFORMANCE_SIGNALS = re.compile(
    r"\b(market share|shipments?|unit sales|sales|revenue|turnover|earnings|profit(?:ability|s)?|"
    r"margins?|growth|grew|declined|outpaced|overtook|market leader|market position)\b", re.I,
)
SECTOR_TERMS = (
    ("Smartphones", r"\b(?:smartphones?|handsets?|mobile phones?|iphones?)\b"),
    ("Personal computers", r"\b(?:personal computers?|pcs?|laptops?)\b"),
    ("App marketplaces", r"\b(?:app stores?|app marketplaces?)\b"),
    ("Wearables", r"\b(?:wearables?|smartwatches?)\b"),
    ("Cloud services", r"\b(?:cloud services?|cloud infrastructure|cloud computing)\b"),
    ("Semiconductors", r"\b(?:semiconductors?|chips?|foundry)\b"),
    ("Payments", r"\b(?:payments?|payment processing|transaction volume)\b"),
    ("Electric vehicles", r"\b(?:electric vehicles?|evs?)\b"),
    ("Retail", r"\b(?:retail(?:ers?)?|e-commerce|ecommerce)\b"),
)


HEADLINE_FILLER = {"the", "and", "for", "with", "from", "after", "says", "into", "amid", "but", "its"}


def distinct_stories(items: List[NormalizedWebResult]) -> List[NormalizedWebResult]:
    unique, _ = deduplicate_web_results(items)
    seen = []
    stories = []
    for item in unique:
        title = item.title.casefold()
        words = set(re.findall(r"[^\W\d_]{3,}", title)) - HEADLINE_FILLER
        numbers = set(re.findall(r"\d+(?:[.,]\d+)*%?", title))
        date = publication_date(item.published_date)
        duplicate = False
        for old_words, old_numbers, old_date in seen:
            if date and old_date and abs((date - old_date).total_seconds()) > 3 * 86400:
                continue
            if numbers and old_numbers and not numbers & old_numbers:
                continue
            common = len(words & old_words)
            overlap = common / max(len(words | old_words), 1)
            if (common >= 3 and overlap >= 0.72) or (common >= 4 and numbers & old_numbers and overlap >= 0.45):
                duplicate = True
                break
        if not duplicate:
            stories.append(item)
            seen.append((words, numbers, date))
    return stories


def dated_news(web_results: List[NormalizedWebResult]) -> List[dict]:
    dated = {
        item.url: date for item in web_results if item.query_category in NEWS_CATEGORIES
        and (date := publication_date(item.published_date))
    }
    ordered = sorted((item for item in web_results if item.query_category in NEWS_CATEGORIES and item.url in dated),
                     key=lambda item: dated[item.url], reverse=True)
    unique = distinct_stories(ordered)
    return [
        {"title": item.title, "url": item.url, "published_date": dated[item.url].date().isoformat(),
         "source": item.source, "summary": item.snippet[:420]}
        for item in unique[:8]
    ]


def sector_findings(web_results: List[NormalizedWebResult]) -> List[Finding]:
    findings = []
    candidates = [item for item in web_results
                  if item.query_category in NEWS_CATEGORIES | {"industry_trends", "industry_reports"}
                  and PERFORMANCE_SIGNALS.search(f"{item.title} {item.snippet}")]
    for item in distinct_stories(candidates):
        evidence = f"{item.title} {item.snippet}"
        sector = next((label for label, pattern in SECTOR_TERMS if re.search(pattern, evidence, re.I)), None)
        if not sector and item.query_category != "sector_performance":
            continue
        findings.append(Finding(
            title=item.title, text=item.snippet[:600], category="sector", sector=sector,
            source_urls=[item.url],
        ))
    return findings[:6]


class ReportGenerationAgent:
    """Assembles the final structured, cited CompetitiveIntelligenceReport."""

    def build_report(
        self,
        run_id: str,
        target: ResearchTargetInput,
        plan: ResearchPlan,
        mode: str,
        web_results: List[NormalizedWebResult],
        social_posts: List[NormalizedSocialPost],
        sentiment: SentimentBreakdown,
        competitors: List[CompetitorProfile],
        opportunities: List[MarketOpportunity],
        verification: VerificationAssessment,
        iterations_used: int,
    ) -> CompetitiveIntelligenceReport:
        now_iso = datetime.now(timezone.utc).isoformat()

        citations = [
            CitationItem(
                title=w.title,
                url=w.url,
                source=w.source,
                provider=w.provider,
                published_date=w.published_date,
                query_category=w.query_category,
                retrieval_timestamp=w.retrieval_timestamp,
                excerpt=w.snippet[:1200] if w.query_category == "company_overview" else w.snippet[:800],
            )
            for w in web_results
        ]

        known_urls = {citation.url for citation in citations}
        for post in social_posts:
            try:
                url = validate_public_url(post.post_url or "")
            except ValueError:
                continue
            if url in known_urls:
                continue
            known_urls.add(url)
            citations.append(CitationItem(
                title="Public opinion", url=url, source=post.source_platform,
                published_date=post.created_at_utc.isoformat() if post.created_at_utc else None,
                retrieval_timestamp=post.retrieval_timestamp, excerpt=post.text[:420], query_category="customer_reviews",
            ))

        recent_devs = dated_news(web_results)

        risk_factors = [
            w.snippet[:220]
            for w in web_results
            if w.query_category == "business_risks"
        ][:4]
        if not risk_factors:
            risk_factors = ["Insufficient evidence on explicit business risks in retrieved sources."]

        limitations: List[str] = []
        if verification.missing_gaps:
            limitations.extend(verification.missing_gaps)
        if len(recent_devs) < NEWS_TARGET:
            limitations.append("Fewer than five relevant stories with a publication date were available.")
        if competitors and not any(c.pricing != "Insufficient evidence" for c in competitors):
            limitations.append("Detailed competitor pricing could not be verified from retrieved snippets.")

        exec_summary = "The available sources could not support a subject overview."

        company_profile = {
            "name": target.target_name,
            "type": target.target_type,
            "website_url": target.website_url or "Insufficient evidence",
            "industry": target.industry or "Insufficient evidence",
            "web_sources_count": len(web_results),
            "social_posts_count": len(social_posts),
        }

        return CompetitiveIntelligenceReport(
            run_id=run_id,
            target_name=target.target_name,
            target_type=target.target_type,
            website_url=target.website_url,
            research_objective=plan.objective,
            mode=mode,
            depth=target.depth,
            generated_at_utc=now_iso,
            executive_summary=exec_summary,
            company_profile=company_profile,
            sentiment_breakdown=sentiment,
            competitors=competitors,
            recent_developments=recent_devs,
            market_opportunities=opportunities,
            risk_factors=risk_factors,
            evidence_limitations=limitations,
            verification=verification,
            citations=citations,
            iterations_used=iterations_used,
        )
