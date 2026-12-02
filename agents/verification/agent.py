from typing import Dict, Any, Optional
from agents.base_agent import AbstractAgent


class FactVerificationAgent(AbstractAgent):
    """Reports listing evidence without implying claims were independently checked."""

    def __init__(self):
        super().__init__(
            name="Verification Agent",
            description="Audits presence of listing fields and reports verification limits"
        )

    async def _execute(
        self,
        context: Dict[str, Any],
        on_progress: Optional[Any] = None
    ) -> Dict[str, Any]:
        ranked_products = context.get("ranked_products", [])
        verified_products = []

        for item in ranked_products:
            product = dict(item)
            claims_present = []
            warnings = [
                "Listing details come from search results and have not been independently checked against the retailer page."
            ]

            if product.get("price", 0) > 0:
                claims_present.append("A price was returned by the search source")
            else:
                warnings.append("The search source did not return a usable price.")

            url = product.get("product_url") or product.get("url") or ""
            if url.startswith(("http://", "https://")):
                claims_present.append("A product URL was returned by the search source")
            else:
                warnings.append("The search source did not return a product URL.")

            specs = product.get("specifications") or {}
            if specs:
                claims_present.append(f"{len(specs)} specification field(s) were present in listing data")
            else:
                warnings.append("No specifications were present in the returned listing data.")

            product["verification"] = {
                "is_verified": False,
                "claims_checked": claims_present,
                "warnings": warnings,
                "confidence_score": 0.0,
                "verification_badge": "Not independently verified"
            }
            verified_products.append(product)

        if on_progress:
            await on_progress(
                self.name,
                "progress",
                f"Checked returned listing fields for {len(verified_products)} products; retailer claims were not independently verified.",
                {"audited_count": len(verified_products)}
            )

        return {
            "verified_products": verified_products,
            "verification_summary": {
                "total_audited": len(verified_products),
                "fully_verified": 0,
                "requires_caution": len(verified_products)
            }
        }
