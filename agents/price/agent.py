from typing import Dict, Any, Optional
from agents.base_agent import AbstractAgent


class PriceIntelligenceAgent(AbstractAgent):
    """Summarizes prices present in listings without inventing price history or sellers."""

    def __init__(self):
        super().__init__(
            name="Price Intelligence Agent",
            description="Summarizes observed listing prices and only uses real seller data"
        )

    async def _execute(
        self,
        context: Dict[str, Any],
        on_progress: Optional[Any] = None
    ) -> Dict[str, Any]:
        products = context.get("budget_annotated_products", [])
        pricing_intel = {}

        for product in products:
            current_price = float(product.get("price") or 0)
            listed_original_price = float(product.get("original_price") or 0)
            discount_amount = max(0.0, listed_original_price - current_price)
            discount_pct = (
                round(discount_amount / listed_original_price * 100, 1)
                if listed_original_price > current_price > 0 else 0.0
            )

            if current_price <= 0:
                insight = "No usable current price was returned in the listing."
            elif listed_original_price > current_price:
                insight = (
                    f"The listing shows ₹{current_price:,.0f} now and an original/list price "
                    f"of ₹{listed_original_price:,.0f}. This is a listing discount, not verified price history."
                )
            else:
                insight = f"The search result lists a price of ₹{current_price:,.0f}; historical prices are unavailable."

            sellers = []
            for seller in product.get("sellers", []):
                seller_price = float(seller.get("price") or 0)
                if seller_price > 0 and seller.get("product_url"):
                    sellers.append({
                        "seller": seller.get("source") or seller.get("seller_name") or "Listed seller",
                        "price": seller_price,
                        "product_url": seller["product_url"],
                    })

            intel = {
                "current_price": current_price,
                "previous_observed_price": None,
                "discount_amount": discount_amount,
                "discount_pct": discount_pct,
                "price_trend": "unknown",
                "price_insight": insight,
                "history": [],
                "seller_variants": sellers,
            }
            product["price_intelligence"] = intel
            pricing_intel[product.get("product_url") or product.get("url") or product.get("name")] = intel

        if on_progress:
            await on_progress(
                self.name,
                "progress",
                f"Summarized listing prices for {len(products)} products; no historical price series was available.",
                {"product_count": len(products)}
            )

        return {"pricing_intel": pricing_intel}
