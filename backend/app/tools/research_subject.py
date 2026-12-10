"""Resolve ambiguous company names and require evidence that matches the subject."""

import re
from urllib.parse import urlsplit

from app.schemas.research import ResearchTargetInput

COMPANY_TYPES = {"company", "brand"}
COMPANY_WORDS = re.compile(
    r"\b(company|corporation|inc|ltd|enterprise|business(?:es)?|startup|headquartered|"
    r"founded|software|platform|product|brand|ceo|revenue|shareholders|earnings|market share|shipments|operating profit|"
    r"empresa|compañía|sociedad|société|entreprise|unternehmen|gesellschaft|companhia)\b", re.I,
)
APPLE_NAME = re.compile(r"apple(?:\s+(?:inc\.?|company))?", re.I)
APPLE_IDENTITY = re.compile(
    r"\b(?:apple\s+(?:inc\.?|aapl|watch|intelligence|music|pay|silicon|vision pro|"
    r"tv\+?|store|ceo|earnings|revenue|stock|shares)|"
    r"aapl|iphones?|ipads?|macbooks?|airpods|macos|iphoneos|ipados|watchos|cupertino)\b",
    re.I,
)
FRUIT_TOPIC = re.compile(
    r"\b(?:apple pie|fruit|orchard|cider|nutrition|cultivar|heirloom apples?|"
    r"apple picking|apple seeds?|apple juice|malus domestica|pomology|pesticides?)\b",
    re.I,
)


def hostname(url: str | None) -> str:
    try:
        return (urlsplit(url or "").hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def on_domain(url: str | None, domain: str) -> bool:
    host = hostname(url)
    return bool(domain and (host == domain or host.endswith("." + domain)))


def is_apple_company(target: ResearchTargetInput) -> bool:
    if target.website_url:
        return on_domain(target.website_url, "apple.com") and target.target_type in COMPANY_TYPES
    return target.target_type in COMPANY_TYPES and APPLE_NAME.fullmatch(target.target_name) is not None


def resolve_subject(target: ResearchTargetInput) -> ResearchTargetInput:
    if is_apple_company(target):
        return target.model_copy(update={
            "target_name": "Apple Inc.",
            "website_url": target.website_url or "https://www.apple.com/",
        })
    return target


def subject_search(target: ResearchTargetInput) -> str:
    if is_apple_company(target):
        return '"Apple Inc."'
    return " ".join(part for part in (target.target_name, target.industry) if part)


def subject_matches(target: ResearchTargetInput, title: str, excerpt: str, url: str = "") -> bool:
    text = f"{title} {excerpt}"
    if is_apple_company(target):
        if on_domain(url, "apple.com"):
            return True
        return not FRUIT_TOPIC.search(title) and bool(APPLE_IDENTITY.search(text))

    site = hostname(target.website_url).removeprefix("www.")
    if site and on_domain(url, site):
        return True
    name = site.split(".")[0] if site and target.target_name.casefold() in {site, f"www.{site}"} else target.target_name
    terms = re.findall(r"[^\W_]+", name.casefold())
    if not terms:
        return False
    # Match the name as a phrase, allowing punctuation between its words.
    pattern = r"\b" + r"[\W_]+".join(map(re.escape, terms)) + r"\b"
    if not re.search(pattern, text.casefold()):
        return False
    if target.target_type in COMPANY_TYPES and len(terms) == 1:
        return bool(COMPANY_WORDS.search(text) or on_domain(url, f"{terms[0]}.com"))
    return True
