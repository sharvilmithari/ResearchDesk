from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.research import CostEstimate, ResearchDepth

ProgressStage = Literal[
    "queued",
    "planning_research",
    "discovering_competitors",
    "collecting_news",
    "collecting_social_opinions",
    "analysing_sentiment",
    "verifying_evidence",
    "generating_report",
    "awaiting_approval",
    "completed",
    "cancelled",
    "failed",
]


class ResearchPlan(BaseModel):
    target_name: str
    resolved_entity: str
    target_type: str
    objective: str
    depth: ResearchDepth
    selected_tools: List[str]
    planned_web_queries: List[Dict[str, str]]
    planned_exa_queries: List[Dict[str, str]]
    planned_social_terms: List[str]
    cost_estimate: CostEstimate
    rationale: str


class SentimentItemResult(BaseModel):
    text: str
    label: Literal["positive", "neutral", "negative"]
    score: float
    model_name: str
    is_fallback: bool = True


class CustomerTheme(BaseModel):
    label: Literal["praise", "complaint", "need"]
    text: str
    sample_count: int
    source_urls: List[str]


class SentimentBreakdown(BaseModel):
    positive_pct: float
    neutral_pct: float
    negative_pct: float
    total_analyzed: int
    model_used: str
    praised_features: List[str] = Field(default_factory=list)
    recurring_complaints: List[str] = Field(default_factory=list)
    customer_needs: List[str] = Field(default_factory=list)
    themes: List[CustomerTheme] = Field(default_factory=list)
    theme_sources: Dict[str, str] = Field(default_factory=dict)
    sample_urls: List[str] = Field(default_factory=list)


class CompetitorProfile(BaseModel):
    name: str
    positioning: str = "Insufficient evidence"
    target_audience: str = "Insufficient evidence"
    pricing: str = "Insufficient evidence"
    product_features: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    customer_sentiment: str = "Insufficient evidence"
    source_urls: List[str] = Field(default_factory=list)


class MarketOpportunity(BaseModel):
    title: str
    classification: Literal["Verified Fact", "AI Hypothesis (Evidence-Backed)"]
    rationale: str
    supporting_urls: List[str] = Field(default_factory=list)


class VerificationAssessment(BaseModel):
    is_sufficient: bool
    coverage_score: float
    missing_gaps: List[str] = Field(default_factory=list)
    contradictions: List[str] = Field(default_factory=list)
    follow_up_queries: List[str] = Field(default_factory=list)


class CitationItem(BaseModel):
    title: str
    url: str
    source: str
    provider: str = ""
    retrieval_timestamp: Optional[str] = None
    excerpt: str = ""
    published_date: Optional[str] = None
    query_category: str = "general"


class Finding(BaseModel):
    title: str
    text: str
    category: str
    sector: Optional[str] = None
    source_urls: List[str] = Field(default_factory=list)


class CompetitiveIntelligenceReport(BaseModel):
    run_id: str
    target_name: str
    target_type: str
    website_url: Optional[str] = None
    research_objective: str
    mode: str
    depth: ResearchDepth
    generated_at_utc: str
    executive_summary: str
    summary_source_urls: List[str] = Field(default_factory=list)
    company_profile: Dict[str, Any]
    sentiment_breakdown: SentimentBreakdown
    competitors: List[CompetitorProfile]
    recent_developments: List[Dict[str, Optional[str]]]
    market_opportunities: List[MarketOpportunity]
    risk_factors: List[str]
    evidence_limitations: List[str]
    verification: VerificationAssessment
    citations: List[CitationItem]
    iterations_used: int = 1
    findings: List[Finding] = Field(default_factory=list)
    partial: bool = False


class ResearchJobStatusResponse(BaseModel):
    run_id: str
    target_name: str
    depth: ResearchDepth
    status: str
    progress_step: ProgressStage
    error_message: Optional[str] = None
    created_at: str
    updated_at: str
    sources_discovered: int = 0
    companies_identified: int = 0


class ResearchHistoryItem(ResearchJobStatusResponse):
    target_type: str
    saved: bool = False
