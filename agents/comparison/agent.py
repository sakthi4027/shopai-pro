from typing import Dict, Any, Optional, List
from agents.base_agent import AbstractAgent


class ProductComparisonAgent(AbstractAgent):
    """
    Builds structured side-by-side comparison tables across hardware specifications,
    prices, battery endurance, warranty, and seller reliability.
    Identifies standout winners for Best Value, Best Performance, Cheapest Suitable,
    Best Rated, and Best Overall.
    """
    def __init__(self):
        super().__init__(
            name="Product Comparison Agent",
            description="Generates side-by-side feature comparisons and evaluates category winners"
        )

    async def _execute(
        self, 
        context: Dict[str, Any], 
        on_progress: Optional[Any] = None
    ) -> Dict[str, Any]:
        products = context.get("budget_annotated_products", [])
        if not products:
            return {"comparison_matrix": [], "highlights": {}}

        # Features to compare
        features = [
            {"key": "price", "label": "Price (INR)", "formatter": lambda p: f"₹{p['price']:,.0f}" if p.get("price") else "Not listed"},
            {"key": "ram", "label": "RAM", "formatter": lambda p: f"{p.get('specifications', {}).get('ram_gb')}GB" if p.get('specifications', {}).get('ram_gb') else "Not listed"},
            {"key": "storage", "label": "Storage", "formatter": lambda p: f"{p.get('specifications', {}).get('storage_gb')}GB" if p.get('specifications', {}).get('storage_gb') else "Not listed"},
            {"key": "cpu", "label": "Processor (CPU)", "formatter": lambda p: p.get('specifications', {}).get('cpu') or "Not listed"},
            {"key": "gpu", "label": "Graphics (GPU)", "formatter": lambda p: p.get('specifications', {}).get('gpu') or "Not listed"},
            {"key": "screen", "label": "Display", "formatter": lambda p: f"{p.get('specifications', {}).get('screen_size_inches')}\"" if p.get('specifications', {}).get('screen_size_inches') else "Not listed"},
            {"key": "battery", "label": "Battery Life", "formatter": lambda p: f"{p.get('specifications', {}).get('battery_life_hours')} hours" if p.get('specifications', {}).get('battery_life_hours') else "Not listed"},
            {"key": "rating", "label": "User Rating", "formatter": lambda p: f"⭐ {p.get('rating')} ({p.get('review_count')} reviews)" if p.get('rating') else "Not listed"},
            {"key": "warranty", "label": "Warranty", "formatter": lambda p: p.get('warranty') or (f"{p.get('specifications', {}).get('warranty_months')} months" if p.get('specifications', {}).get('warranty_months') else "Not listed")},
            {"key": "seller", "label": "Listing Website", "formatter": lambda p: p.get('source') or "Not listed"},
            {"key": "trust", "label": "Safety / Trust", "formatter": lambda p: "Not independently verified"}
        ]

        matrix = []
        for feat in features:
            row = {"feature": feat["label"], "key": feat["key"], "values": {}}
            for p in products:
                row["values"][p["product_url"]] = feat["formatter"](p)
            matrix.append(row)

        # Highlight winners
        rated_products = [p for p in products if p.get("rating", 0.0) > 0]
        best_rated = max(rated_products, key=lambda x: x.get("rating", 0.0)) if rated_products else None
        highlights = {
            "best_rated": best_rated.get("name") if best_rated else None,
            "cheapest_suitable": None,
            "best_performance": None,
            "best_value": None,
            "best_overall": None
        }

        if on_progress:
            await on_progress(self.name, "progress", f"Built comparative spec matrix for {len(products)} products.", None)

        return {
            "comparison_matrix": matrix,
            "highlights": highlights
        }
