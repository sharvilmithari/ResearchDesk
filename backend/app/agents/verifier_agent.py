"""Evaluate focus-specific evidence coverage and prepare one bounded follow-up."""
from app.schemas.agent import CompetitorProfile, VerificationAssessment
from app.schemas.research import NormalizedSocialPost, NormalizedWebResult, ResearchTargetInput
from app.tools.query_builder import scoped_query, TOPICS


class EvidenceVerificationAgent:
    def assess(
        self, target: ResearchTargetInput, web: list[NormalizedWebResult],
        posts: list[NormalizedSocialPost], competitors: list[CompetitorProfile],
    ) -> VerificationAssessment:
        covered = {item.query_category for item in web}
        focus = target.focus
        checks = {
            "company_overview": (focus != "company" or "company_overview" in covered, "Limited company overview evidence."),
            "competitors": (focus not in {"company", "competitors", "comparison"} or bool(competitors),
                            "Competitor details could not be confirmed."),
            "pricing": (focus != "comparison" or any(item.pricing != "Insufficient evidence" for item in competitors),
                        "Comparable pricing could not be confirmed."),
            "industry_trends": (focus not in {"market", "startup"} or bool(covered & {"industry_trends", "industry_reports"}),
                                "Limited market evidence."),
            "customer_reviews": (focus not in {"customers", "startup"} or
                                 len(posts) + sum(item.query_category == "customer_reviews" for item in web) >= 3,
                                 "Too few customer opinions were collected."),
        }
        gaps = [note for passed, note in checks.values() if not passed]
        if len({item.source for item in web}) < 2:
            gaps.append("Web evidence came from fewer than two independent publishers.")
        queries = [scoped_query(target, TOPICS[category]) for category, (passed, _) in checks.items() if not passed]
        return VerificationAssessment(is_sufficient=not gaps, coverage_score=round(1 - len(gaps) / 6, 2),
                                      missing_gaps=gaps, follow_up_queries=queries[:1])
