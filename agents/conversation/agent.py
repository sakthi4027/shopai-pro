import logging
import httpx
from typing import Dict, Any, Optional, List
from agents.base_agent import AbstractAgent
from backend.app.config.settings import settings

logger = logging.getLogger(__name__)


def is_proper_product_link(url: Optional[str]) -> bool:
    if not url or url == "#" or not url.startswith("http"):
        return False
    u = url.lower()
    if any(unwanted in u for unwanted in ["/search?", "/search/", "?q=", "&q=", "?k=", "&k=", "/searchb?", "search_query=", "/s?", "/browse", "/category", "/tag/", "/blog/"]):
        return False
    parts = u.split("://", 1)[-1].split("/", 1)
    if len(parts) < 2 or not parts[1].strip() or parts[1].strip() in ["in/en", "in/en/", "in", "in/"]:
        return False
    return True


class ConversationAgent(AbstractAgent):
    """
    Conversation Agent:
    - Synthesizes the final ChatGPT-style response with embedded structured cards.
    - Integrates ultra-fast Groq LLM (llama-3.3-70b-versatile), Gemini, or OpenAI when keys are configured.
    - Highlights 🏆 Best Overall, 💰 Best Value, ⚡ Best Performance, 💵 Lowest Price.
    - Provides multi-seller purchase links with verified lowest price.
    - Generates actionable follow-up suggestions.
    - Explicitly reports searched sources and notes any unavailable sources.
    """
    def __init__(self):
        super().__init__(
            name="Conversation Agent",
            description="Generates conversational, transparent ChatGPT-style shopping intelligence with structured product cards and follow-ups"
        )

    async def _execute(
        self, 
        context: Dict[str, Any], 
        on_progress: Optional[Any] = None
    ) -> Dict[str, Any]:
        plan = context.get("plan", {})
        query = plan.get("original_query", context.get("query", ""))
        category = plan.get("category", "products")
        budget_max = plan.get("budget_max")
        verified_products = context.get("verified_products", context.get("ranked_products", []))
        sources_status = context.get("sources_status", [])
        merchant_sources = context.get("merchant_sources", [])
        comparison_highlights = context.get("comparison_highlights", {})
        
        # 1. Source Transparency Statement
        searched_sources = [s["name"] for s in sources_status if s.get("status") == "searched"]
        unavailable_sources = [s["name"] for s in sources_status if s.get("status") != "searched"]
        
        retailer_names = [source["name"] for source in merchant_sources if source.get("name")]
        transparency_text = (
            f"Search providers: {', '.join(searched_sources) or 'none returned results'}. "
            f"Retailer websites with matching listings: {', '.join(retailer_names) or 'none'}."
        )
        if unavailable_sources:
            transparency_text += f" Unavailable providers: {', '.join(unavailable_sources)}."

        # 2. Build the response from structured evidence only; generated prose can invent unsupported facts.
        # 3. Response Synthesis (Strictly Key Points - No Paragraphs)
        count_found = len(verified_products)
        if count_found == 0:
            lines = [
                f"• **Search Status**: No products found matching *\"{query}\"* across available sources.",
                "• **Suggested Action**: Try broadening your search query or adjusting budget constraints.",
                "• **Category Check**: Explore related categories for alternative options."
            ]
            return {
                "conversational_content": "\n".join(lines),
                "products_payload": [],
                "total_products_found": 0,
                "comparison_payload": {},
                "transparency_statement": transparency_text,
                "follow_up_suggestions": [
                    "Search across all brands",
                    "Increase budget ceiling",
                    "Explore all retail categories"
                ]
            }

        top_p = verified_products[0]
        top_specs = top_p.get("specifications") or top_p.get("specs") or {}
        
        lines = []
        if (
            float(top_p.get("score_match") or 0) < 30
            or not top_p.get("requirements_satisfied", True)
        ):
            lines.append(
                f"• **No fully confirmed match**: **{top_p.get('name', 'Top-ranked result')}** is the closest returned result, but one or more requested requirements are missing or unmet."
            )
            lines.append(
                "• Review the requirement notes on the result card or try a broader query; missing specifications were not assumed."
            )
        else:
            top_price = top_p.get("price")
            price_text = f" at ₹{top_price:,.0f}" if isinstance(top_price, (int, float)) and top_price > 0 else ""
            lines.append(f"• **Top match**: **{top_p.get('name', 'Top-ranked result')}**{price_text}.")

            explanation = top_p.get("recommendation_explanation")
            if explanation:
                lines.append(f"• **Why it matches**: {explanation}")

            spec_highlights = []
            for key, label in [
                ("cpu", "CPU"),
                ("processor", "Processor"),
                ("ram_gb", "GB RAM"),
                ("storage_gb", "GB storage"),
                ("gpu", "GPU"),
                ("screen_size_inches", "inch display"),
                ("battery_life_hours", "hour battery"),
            ]:
                value = top_specs.get(key)
                if value not in (None, "", 0):
                    spec_highlights.append(f"{value} {label}" if key not in {"cpu", "processor", "gpu"} else str(value))
            if spec_highlights:
                lines.append(f"• **Listed specifications**: {'; '.join(list(dict.fromkeys(spec_highlights))[:5])}.")

            products_by_name = {product.get("name"): product for product in verified_products}
            for label, key in [
                ("Best value", "best_value"),
                ("Best performance", "best_performance"),
                ("Lowest listed price", "cheapest_suitable"),
            ]:
                winner_name = comparison_highlights.get(key)
                winner = products_by_name.get(winner_name)
                if winner and winner_name != top_p.get("name"):
                    winner_price = winner.get("price")
                    winner_price_text = (
                        f" at ₹{winner_price:,.0f}"
                        if isinstance(winner_price, (int, float)) and winner_price > 0
                        else ""
                    )
                    lines.append(f"• **{label}**: **{winner_name}**{winner_price_text}.")
                    if len(lines) >= 5:
                        break

            rating = top_p.get("rating")
            review_count = top_p.get("review_count")
            if isinstance(rating, (int, float)) and rating > 0:
                rating_text = f"⭐ {rating:g}/5"
                if isinstance(review_count, int) and review_count > 0:
                    rating_text += f" from {review_count:,} reviews"
                lines.append(f"• **Listing rating**: {rating_text}.")

        # Follow-up Suggestions
        follow_ups = []
        if category == "laptop":
            follow_ups = [
                "Which one has the best battery life?",
                "Show only products under ₹75,000",
                "Compare top 2 models side-by-side",
                "Only show ASUS and Lenovo",
                "Show next 20 results"
            ]
        elif category == "smartphone":
            follow_ups = [
                "Which one has the best camera sensor?",
                "Show 256GB storage options only",
                "Compare Samsung vs OnePlus",
                "Where is the lowest verified price?",
                "Show next 20 results"
            ]
        else:
            follow_ups = [
                "Sort by lowest price",
                "Show options from trusted sellers only",
                "Compare top 2 choices",
                "Show next 20 results"
            ]

        final_markdown = "\n".join(lines)

        if on_progress:
            await on_progress(self.name, "progress", "Synthesized conversational intelligence and follow-up guidance.", None)

        return {
            "conversational_content": final_markdown,
            "follow_up_suggestions": follow_ups,
            "transparency_statement": transparency_text
        }

    async def _synthesize_with_llm(
        self,
        query: str,
        top_candidates: List[Dict[str, Any]],
        comparison_highlights: Dict[str, Any],
        retailer_names: List[str],
    ) -> Optional[str]:
        """Synthesizes grounded conversational assistant commentary via Groq, Gemini, or OpenAI"""
        if not top_candidates:
            return None

        products_summary = "\n".join([
            f"- {p.get('name')} | price={p.get('price')} | rating={p.get('rating')} "
            f"| reviews={p.get('review_count')} | specs={p.get('specifications') or p.get('specs', {})} "
            f"| store={p.get('seller') or p.get('source')} "
            f"| match explanation={p.get('recommendation_explanation')}"
            for p in top_candidates
        ])
        evidence = (
            f"User query: {query}\n"
            f"Top matching listings:\n{products_summary}\n"
            f"Comparison winners: {comparison_highlights}\n"
            f"Retailer websites represented: {', '.join(retailer_names) or 'none'}"
        )

        # 1. Try Groq (ultra-fast LLM inference)
        if settings.GROQ_API_KEY:
            models_to_try = [m for m in [settings.GROQ_MODEL, "openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"] if m]
            async with httpx.AsyncClient(timeout=8.0) as client:
                for model_name in dict.fromkeys(models_to_try):
                    try:
                        resp = await client.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={
                                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": model_name,
                                "messages": [
                                    {
                                        "role": "system",
                                        "content": (
                                            "You are a grounded shopping research assistant. Provide 4 to 6 useful bullet points "
                                            "starting with '• '. Explain the strongest match, relevant listed specifications, "
                                            "comparison winners, and retailer coverage when evidence is available. You may note "
                                            "missing information. Never invent prices, ratings, stock, specifications, or claims "
                                            "of verification. Use only the supplied evidence."
                                        )
                                    },
                                    {
                                        "role": "user",
                                        "content": evidence
                                    }
                                ],
                                "temperature": 0.2,
                                "max_tokens": 450
                            }
                        )
                        if resp.status_code == 200:
                            data = resp.json()
                            content = data["choices"][0]["message"].get("content", "").strip()
                            if content:
                                return content
                        else:
                            logger.warning("Groq shopping summary returned HTTP %s", resp.status_code)
                    except (httpx.HTTPError, ValueError, KeyError, IndexError) as error:
                        logger.warning("Groq shopping summary failed for model %s: %s", model_name, error)

        # 2. Try Gemini
        if settings.GEMINI_API_KEY:
            try:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    gemini_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={settings.GEMINI_API_KEY}"
                    resp = await client.post(
                        gemini_url,
                        json={
                            "contents": [{
                                "parts": [{
                                    "text": (
                                        "You are a grounded shopping research assistant. Provide 4 to 6 concise bullet points. "
                                        "Explain the best match, listed specifications, comparison winners, and represented "
                                        "retailer websites when evidence exists. Use only these facts; never invent missing "
                                        f"prices, ratings, availability, or specifications.\n\n{evidence}"
                                    )
                                }]
                            }],
                            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 450}
                        }
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        candidates = data.get("candidates", [])
                        if candidates:
                            return candidates[0]["content"]["parts"][0]["text"].strip()
                    logger.warning("Gemini shopping summary returned HTTP %s", resp.status_code)
            except (httpx.HTTPError, ValueError, KeyError, IndexError) as error:
                logger.warning("Gemini shopping summary failed: %s", error)

        return None
