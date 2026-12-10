from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.security import validate_public_url

ResearchDepth = Literal["quick", "standard", "deep"]
TargetType = Literal["company", "brand", "product", "startup_idea", "industry"]


class ResearchTargetInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    target_name: str = Field(..., min_length=1, max_length=200)
    target_type: TargetType = "company"
    website_url: Optional[str] = Field(default=None, max_length=2048)
    objective: Optional[str] = Field(default=None, max_length=1000)
    industry: Optional[str] = Field(default=None, max_length=200)
    depth: ResearchDepth = "standard"
    focus: Literal["company", "competitors", "market", "customers", "comparison", "startup"] = "company"
    region: str = Field(default="", max_length=80)
    language: Literal["en", "hi", "es", "fr", "de", "pt"] = "en"
    time_range: Optional[Literal[30, 90, 365]] = None

    @property
    def include_social(self) -> bool:
        return self.focus in {"company", "customers", "startup"} or self.depth == "deep"

    @property
    def include_exa(self) -> bool:
        return self.focus != "customers"

    @property
    def include_free_sources(self) -> bool:
        return True

    @field_validator("target_name")
    @classmethod
    def clean_target_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if not cleaned:
            raise ValueError("target_name cannot be blank.")
        return cleaned

    @field_validator("website_url")
    @classmethod
    def check_website_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        return validate_public_url(v)


class NormalizedWebResult(BaseModel):
    title: str
    url: str
    canonical_url: str
    source: str
    snippet: str
    published_date: Optional[str] = None
    retrieval_timestamp: str
    provider: str
    query_category: str = "general"
    fallback_used: Optional[str] = None


class NormalizedSocialPost(BaseModel):
    post_id: str
    text: str
    created_at_utc: Optional[datetime] = None
    likes: Optional[float] = None
    reposts: Optional[float] = None
    replies: Optional[float] = None
    views: Optional[float] = None
    author_username: Optional[str] = None
    author_followers: Optional[float] = None
    retrieval_timestamp: Optional[str] = None
    source_platform: str = "x"
    target_entity: str
    post_url: Optional[str] = None
    language: Optional[str] = None
    is_low_quality: bool = False
    quality_reason: Optional[str] = None


class CostEstimate(BaseModel):
    estimated_web_calls: int
    estimated_exa_calls: int
    estimated_social_items: int
    estimated_apify_cost_usd: float
    estimated_total_cost_usd: float
    requires_approval: bool
    notes: List[str] = Field(default_factory=list)


class ResearchEvidenceBundle(BaseModel):
    target_name: str
    mode: str
    depth: ResearchDepth
    web_results: List[NormalizedWebResult] = Field(default_factory=list)
    social_posts: List[NormalizedSocialPost] = Field(default_factory=list)
    dedup_stats: Dict[str, int] = Field(default_factory=dict)
    cache_hits: int = 0
    cost_estimate: Optional[CostEstimate] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
