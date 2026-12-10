"""Pre-run API usage & cost estimation service."""

from typing import List

from app.config.settings import Settings, get_settings
from app.schemas.research import CostEstimate, ResearchTargetInput
from app.tools.query_builder import build_exa_queries, build_tavily_queries


def estimate_apify_cost(max_items: int, actor_id: str = "apidojo/tweet-scraper") -> float:
    """Estimates Apify run cost in USD based on apidojo/tweet-scraper pay-per-event rates."""
    if max_items <= 0:
        return 0.0
    item_cost_usd = max_items * 0.0004
    compute_cost_usd = 0.0167 * 0.20
    return round(item_cost_usd + compute_cost_usd, 4)


def estimate_research_cost(
    target: ResearchTargetInput,
    settings: Settings | None = None,
) -> CostEstimate:
    """Estimates API calls, social items, and cost before executing a live research job."""
    cfg = settings or get_settings()
    tavily_queries = build_tavily_queries(target) if cfg.tavily_api_key else []
    exa_queries = build_exa_queries(target) if (target.include_exa and (cfg.exa_api_key or cfg.tavily_api_key)) else []

    social_items = 0
    apify_cost = 0.0
    if target.include_social and cfg.apify_api_token:
        depth_multiplier = {"quick": 15, "standard": 35, "deep": 100}[target.depth]
        social_items = min(depth_multiplier, cfg.max_social_posts, cfg.require_approval_above_items)
        apify_cost = estimate_apify_cost(social_items, cfg.apify_actor_id)

    requires_approval = social_items > cfg.require_approval_above_items
    notes: List[str] = []
    if target.include_free_sources:
        notes.append("Open Free Sources active (Hacker News, Google News RSS, Wikipedia — ₹0).")
    if not cfg.tavily_api_key and not cfg.apify_api_token:
        notes.append("No paid API keys configured; research will run exclusively on free open sources.")
    if requires_approval:
        notes.append(
            f"Requested {social_items} social items exceeds threshold ({cfg.require_approval_above_items}); "
            "human approval required before live scraping."
        )
    if target.include_exa and not cfg.exa_api_key and cfg.tavily_api_key:
        notes.append("EXA_API_KEY not configured; Exa discovery will fall back to Tavily.")

    return CostEstimate(
        estimated_web_calls=len(tavily_queries),
        estimated_exa_calls=len(exa_queries),
        estimated_social_items=social_items,
        estimated_apify_cost_usd=apify_cost,
        estimated_total_cost_usd=round(apify_cost, 4),
        requires_approval=requires_approval,
        notes=notes,
    )
