from typing import Dict, Any, Optional
from agents.base_agent import AbstractAgent


class ProductTrustAgent(AbstractAgent):
    """Flags observable listing anomalies without claiming independent verification."""

    def __init__(self):
        super().__init__(
            name="Product Safety / Trust Agent",
            description="Surfaces listing anomalies and states what could not be verified"
        )

    async def _execute(
        self,
        context: Dict[str, Any],
        on_progress: Optional[Any] = None
    ) -> Dict[str, Any]:
        extracted_data = context.get("extracted_products", [])
        products = []
        flagged_items = []

        for item in extracted_data:
            product = dict(item)
            warnings = []
            price = product.get("price", 0.0)
            original_price = product.get("original_price", price)
            specs = product.get("specifications", {})
            category = str(product.get("category") or "").lower()

            if (
                price > 0
                and price < 35000
                and ("rtx" in str(specs.get("gpu", "")).lower() or specs.get("ram_gb", 0) >= 32)
            ):
                warnings.append(
                    "Unusually low listed price for the advertised configuration; confirm the exact model and seller."
                )
            if (
                original_price > price > 0
                and (original_price - price) / original_price > 0.80
            ):
                warnings.append(
                    "The listing shows a discount above 80%; compare the listed price with the retailer's product page."
                )
            if category in {"electronics", "laptop", "home-furniture", "appliances"} and not specs.get("warranty_months"):
                product.setdefault("listing_notes", []).append("Warranty not found in the returned listing data.")

            product["trust_score"] = None
            product["trust_status"] = "Not independently verified"
            product["trust_warnings"] = warnings
            product["is_safe"] = None
            products.append(product)
            if warnings:
                flagged_items.append(product)

        if on_progress:
            await on_progress(
                self.name,
                "progress",
                f"Reviewed {len(extracted_data)} listings; {len(flagged_items)} have price claims that need manual checking.",
                {"reviewed_count": len(extracted_data), "flagged_count": len(flagged_items)}
            )

        return {
            "verified_products": products,
            "flagged_products": flagged_items
        }
