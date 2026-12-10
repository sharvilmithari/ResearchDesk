"""Build bounded, objective-specific searches from a validated target."""
from datetime import date, timedelta
from urllib.parse import urlsplit

from app.schemas.research import ResearchTargetInput
from app.tools.research_subject import is_apple_company, subject_search

TOPICS = {
    "company_overview": "official website business model products and services company overview",
    "competitors": "direct competitors alternatives and comparison",
    "customer_reviews": "customer experiences public reviews complaints and praised features",
    "pricing": "official pricing plans product features comparison",
    "recent_developments": "recent news product launches and announcements",
    "industry_trends": "market landscape developments trends and demand",
    "business_risks": "business challenges risks and market barriers",
}
PRIORITIES = {
    "company": ("company_overview", "competitors", "recent_developments"),
    "competitors": ("competitors", "pricing", "company_overview"),
    "market": ("industry_trends", "business_risks", "recent_developments"),
    "customers": ("customer_reviews", "company_overview", "competitors"),
    "comparison": ("competitors", "pricing", "customer_reviews"),
    "startup": ("industry_trends", "customer_reviews", "competitors"),
}
LANGUAGES = {"en": "English", "hi": "Hindi", "es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese"}


def start_date_for(target: ResearchTargetInput) -> str | None:
    if target.time_range:
        return (date.today() - timedelta(days=target.time_range)).isoformat()
    return None


def scoped_query(target: ResearchTargetInput, words: str) -> str:
    parts = [subject_search(target), words, target.region or ""]
    if target.language != "en":
        parts.append(f"results in {LANGUAGES[target.language]}")
    if target.time_range:
        parts.append(f"since {(date.today() - timedelta(days=target.time_range)).isoformat()}")
    return " ".join(part for part in parts if part)


def build_tavily_queries(target: ResearchTargetInput) -> list[dict[str, str]]:
    order = dict.fromkeys((*PRIORITIES[target.focus], *TOPICS))
    limit = {"quick": 3, "standard": 5, "deep": 7}[target.depth]
    website = urlsplit(target.website_url).hostname if target.website_url else None
    return [
        {"category": category, "query": scoped_query(target, TOPICS[category] + (f" {target.objective[:220]}" if target.objective and index == 0 else "") + (
            f" site:{website}" if website and category == "company_overview" else ""
        ))}
        for index, category in enumerate(list(order)[:limit])
    ]


def build_exa_queries(target: ResearchTargetInput) -> list[dict[str, str]]:
    categories = [
        ("competitor_discovery", "direct competitors and similar offerings"),
        ("industry_reports", "industry reports market demand and challenges"),
        ("similar_products", "product comparisons and positioning"),
    ]
    if target.focus in {"market", "startup"}:
        categories[0], categories[1] = categories[1], categories[0]
    return [{"category": key, "query": scoped_query(target, text)}
            for key, text in categories[:{"quick": 1, "standard": 2, "deep": 3}[target.depth]]]


def build_apify_social_terms(target: ResearchTargetInput) -> list[str]:
    name = target.target_name.replace('"', "").replace("\\", "")
    if is_apple_company(target):
        name = "Apple Inc."
    since = f" since:{(date.today() - timedelta(days=target.time_range)).isoformat()}" if target.time_range else ""
    terms = ("customer experience", "complaints", "product reviews", "product launches", "alternatives")
    return [f'"{name}" {topic}{since}' for topic in terms[:{"quick": 2, "standard": 3, "deep": 5}[target.depth]]]
