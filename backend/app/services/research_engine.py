"""Collect independent sources concurrently and preserve usable evidence."""
import asyncio

import httpx

from app.config.settings import Settings
from app.schemas.agent import ResearchPlan
from app.schemas.research import NormalizedWebResult, ResearchEvidenceBundle, ResearchTargetInput
from app.tools.apify_tool import collect_social_posts, deduplicate_social_posts
from app.tools.exa_tool import search_exa_with_fallback
from app.tools.free_sources_tool import fetch_google_news_rss, fetch_hacker_news, fetch_wikipedia_summary
from app.tools.query_builder import scoped_query, start_date_for
from app.tools.research_subject import COMPANY_TYPES, is_apple_company, on_domain, hostname, subject_matches
from app.tools.source_dates import publication_date
from app.tools.tavily_tool import search_tavily
from app.tools.web_dedup import deduplicate_web_results
from app.utils.logging_config import setup_logger
from app.utils.security import validate_public_url

logger = setup_logger("researchdesk.collection")


def usable_web(target: ResearchTargetInput, result: NormalizedWebResult) -> bool:
    try:
        validate_public_url(result.url)
    except ValueError:
        return False
    published = publication_date(result.published_date)
    earliest = start_date_for(target)
    if earliest and published and published.date().isoformat() < earliest:
        return False
    return bool(result.snippet.strip()) and subject_matches(target, result.title, result.snippet, result.url)


async def run_research_collection(
    target: ResearchTargetInput, plan: ResearchPlan, settings: Settings, run_id: str,
    on_sources,
) -> ResearchEvidenceBundle:
    web, social = [], []
    apple = is_apple_company(target)
    failures = 0
    max_web = min(settings.max_search_results, {"quick": 4, "standard": 6, "deep": 8}[target.depth])
    max_news = min(settings.max_search_results, 15)
    async with httpx.AsyncClient(
        timeout=settings.request_timeout_seconds, trust_env=False,
        transport=httpx.AsyncHTTPTransport(retries=1, limits=httpx.Limits(max_connections=6)),
    ) as client:
        common = {"target_name": target.target_name, "settings": settings, "client": client, "run_id": run_id}

        async def fetch(kind, request):
            try:
                async with asyncio.timeout(settings.request_timeout_seconds + 10):
                    return kind, await request
            except Exception as exc:
                logger.warning("Source request failed (%s, %s)", kind, type(exc).__name__)
                return kind, None

        paid_options = {"start_date": start_date_for(target), "language": target.language}
        time_hint = f" when:{target.time_range}d" if target.time_range else ""
        news_topic = scoped_query(target, "")
        if apple:
            news_topic = news_topic.replace('"Apple Inc."', '("Apple Inc." OR "Apple iPhone" OR AAPL)', 1)
        discussion_query = "Apple iPhone" if apple else target.target_name

        async def company_overview():
            result, hit = await fetch_wikipedia_summary(language=target.language, **common)
            if result and usable_web(target, result):
                return result, hit
            if not apple and target.target_type in COMPANY_TYPES:
                return await fetch_wikipedia_summary(
                    **{**common, "target_name": f"{target.target_name} (company)"}, language=target.language,
                )
            return None, hit

        tasks = [
            fetch("discussion", fetch_hacker_news(query=discussion_query, max_results=max_web, **common)),
            fetch("web", fetch_google_news_rss(query=news_topic + time_hint, max_results=max_news,
                                                      language=target.language, **common)),
            fetch("overview", company_overview()),
        ]
        if target.target_type in COMPANY_TYPES:
            separate_news = news_topic + ' (launch OR products OR partnership OR regulation OR expansion)'
            tasks.append(fetch("web", fetch_google_news_rss(query=separate_news + time_hint,
                                                           max_results=max_news, language=target.language, **common)))
            sector_topic = news_topic + ' ("market share" OR shipments OR earnings OR "segment revenue" OR "operating margin")'
            tasks.append(fetch("sector", fetch_google_news_rss(query=sector_topic + time_hint,
                                                              max_results=max_news, language=target.language, **common)))
        if settings.tavily_api_key:
            tasks.extend(fetch("web", search_tavily(query=q["query"], query_category=q["category"],
                                                   max_results=max_web, **paid_options, **common)) for q in plan.planned_web_queries)
        if settings.exa_api_key:
            tasks.extend(fetch("web", search_exa_with_fallback(query=q["query"], query_category=q["category"],
                                                             max_results=max_web, **paid_options, **common)) for q in plan.planned_exa_queries)
        if target.include_social:
            tasks.append(fetch("discussion", fetch_hacker_news(query=discussion_query, max_results=max_web,
                                                              comments=True, **common)))
        if plan.planned_social_terms and plan.cost_estimate.estimated_social_items:
            tasks.append(fetch("social", collect_social_posts(
                target_name=target.target_name, search_terms=plan.planned_social_terms,
                max_items=plan.cost_estimate.estimated_social_items, language=target.language,
                settings=settings, run_id=run_id,
            )))
        async with asyncio.TaskGroup() as group:
            pending = [group.create_task(task) for task in tasks]
            for future in asyncio.as_completed(pending):
                kind, data = await future
                if data is None:
                    failures += 1
                elif kind == "discussion":
                    web.extend(item for item in data[0] if usable_web(target, item))
                    if target.include_social:
                        social.extend(data[1])
                elif kind == "social":
                    social.extend(data[0])
                elif kind == "overview":
                    if data[0] and usable_web(target, data[0]):
                        web.append(data[0])
                elif kind == "sector":
                    web.extend(item.model_copy(update={"query_category": "sector_performance"})
                               for item in data[0] if usable_web(target, item))
                else:
                    web.extend(item for item in data[0] if usable_web(target, item))
                on_sources(len(deduplicate_web_results(web)[0]))

    official = hostname(target.website_url).removeprefix("www.")
    web.sort(key=lambda item: (item.query_category != "company_overview",
                               item.query_category != "sector_performance",
                               not on_domain(item.url, official), item.query_category, item.provider))
    unique, _ = deduplicate_web_results(web)
    social, _ = deduplicate_social_posts([
        post for post in social if not post.is_low_quality and subject_matches(target, "", post.text, post.post_url or "")
    ])
    return ResearchEvidenceBundle(
        target_name=target.target_name, mode="live", depth=target.depth, web_results=unique,
        social_posts=social, metadata={"source_failures": failures},
    )
