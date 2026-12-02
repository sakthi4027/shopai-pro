from datetime import datetime, timezone
from typing import Dict, Any, Optional
from agents.base_agent import AbstractAgent


class ReviewAnalysisAgent(AbstractAgent):
    """Only reports review sentiment when actual review text is available."""

    def __init__(self):
        super().__init__(
            name="Review Analysis Agent",
            description="Analyzes supplied review text without synthesizing customer feedback"
        )

    async def _execute(
        self,
        context: Dict[str, Any],
        on_progress: Optional[Any] = None
    ) -> Dict[str, Any]:
        products = context.get("budget_annotated_products", [])
        reviews_by_product = {}

        for product in products:
            analysis = {
                "positive_themes": [],
                "negative_themes": [],
                "common_complaints": [],
                "important_warnings": [],
                "sentiment_positive_pct": None,
                "sentiment_neutral_pct": None,
                "sentiment_negative_pct": None,
                "aspect_scores": {},
                "analyzed_review_count": 0,
                "sample_reviews": [],
                "analysis_status": "No review text was retrieved; sentiment was not calculated.",
                "last_analyzed": datetime.now(timezone.utc).isoformat(),
            }
            product["review_analysis"] = analysis
            reviews_by_product[product.get("product_url") or product.get("url") or product.get("name")] = analysis

        if on_progress:
            await on_progress(
                self.name,
                "progress",
                f"Review text was unavailable for {len(products)} products; no sentiment claims were generated.",
                {"product_count": len(products), "review_text_available": False}
            )

        return {"reviews_by_product": reviews_by_product}
