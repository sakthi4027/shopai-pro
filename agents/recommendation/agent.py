import re
from typing import Any, Dict, List

from agents.base_agent import AbstractAgent


class RecommendationAgent(AbstractAgent):
    """Ranks products using only query matches and facts present in listing data."""

    def __init__(self):
        super().__init__(
            name="Recommendation Agent",
            description="Ranks listing candidates against query evidence and explicit requirements"
        )

    async def _execute(
        self,
        context: Dict[str, Any],
        on_progress: Any = None
    ) -> Dict[str, Any]:
        plan = context.get("plan", {})
        products = context.get("budget_annotated_products", [])
        budget_max = self._positive_number(plan.get("budget_max"))
        required_features = plan.get("required_features", [])
        query = str(plan.get("original_query") or context.get("query", ""))
        query_tokens = self._tokens(query)
        scored_products = []

        for product in products:
            specs = product.get("specifications") or {}
            evidence_text = " ".join(
                str(product.get(key) or "")
                for key in (
                    "name", "product_name", "brand", "model", "category",
                    "subcategory", "description", "snippet"
                )
            )
            evidence_text += " " + " ".join(
                f"{key} {value}" for key, value in specs.items()
            )
            evidence_tokens = set(self._tokens(evidence_text))
            matched_tokens = [token for token in query_tokens if token in evidence_tokens]
            lexical_match = (
                len(matched_tokens) / len(query_tokens) if query_tokens else 0.0
            )

            requirement_scores = []
            reasons = []
            for requirement in required_features:
                requirement_text = str(requirement)
                lowered = requirement_text.lower()
                ram_match = re.search(
                    r"\b(\d+)\s*gb\s*(?:ram|memory)\b|\b(?:ram|memory)\s*(\d+)\s*gb\b",
                    requirement_text,
                    re.I,
                )
                storage_match = re.search(
                    r"\b(\d+(?:\.\d+)?)\s*(tb|gb)\s*(?:ssd|storage)?\b",
                    requirement_text,
                    re.I,
                )

                if ram_match:
                    target = float(ram_match.group(1) or ram_match.group(2))
                    actual = self._positive_number(specs.get("ram_gb"))
                    requirement_scores.append(min(actual / target, 1.0) if actual else 0.0)
                    reasons.append(
                        f"{actual:g}GB RAM listed ({'meets' if actual >= target else f'below the {target:g}GB target'})"
                        if actual else f"{target:g}GB RAM requirement cannot be confirmed"
                    )
                    continue

                if storage_match and any(term in lowered for term in ("ssd", "storage", "tb")):
                    amount = float(storage_match.group(1))
                    target = amount * (1024 if storage_match.group(2).lower() == "tb" else 1)
                    actual = self._positive_number(specs.get("storage_gb"))
                    requirement_scores.append(min(actual / target, 1.0) if actual else 0.0)
                    reasons.append(
                        f"{actual:g}GB storage listed ({'meets' if actual >= target else f'below the {target:g}GB target'})"
                        if actual else f"{target:g}GB storage requirement cannot be confirmed"
                    )
                    continue

                if any(term in lowered for term in ("gpu", "graphics", "rtx", "cuda")):
                    gpu = str(specs.get("gpu") or "")
                    expected_gpu = self._tokens(requirement_text)
                    required_gpu_terms = [
                        token for token in expected_gpu
                        if token in {"rtx", "gtx", "cuda", "radeon", "arc"}
                    ]
                    requested_gpu_model = re.search(r"\b(?:rtx|gtx)\s*(\d{4})\b", lowered)
                    if requested_gpu_model:
                        required_gpu_terms.append(f"model:{requested_gpu_model.group(1)}")
                    if required_gpu_terms:
                        gpu_lower = gpu.lower()
                        matched_gpu_terms = sum(
                            bool(
                                re.search(
                                    rf"\b(?:rtx|gtx)\s*{term.split(':', 1)[1]}\b",
                                    gpu_lower,
                                )
                            )
                            if term.startswith("model:")
                            else bool(re.search(rf"\b{re.escape(term)}\b", gpu_lower))
                            for term in required_gpu_terms
                        )
                        gpu_match = matched_gpu_terms / len(required_gpu_terms) if gpu else 0.0
                    else:
                        gpu_match = 1.0 if gpu else 0.0
                    requirement_scores.append(gpu_match)
                    reasons.append(
                        f"{gpu} listed" if gpu else "Requested graphics capability is not listed"
                    )
                    continue

                requirement_tokens = self._tokens(requirement_text)
                if requirement_tokens:
                    matched = sum(token in evidence_tokens for token in requirement_tokens)
                    requirement_scores.append(matched / len(requirement_tokens))
                    if matched < len(requirement_tokens):
                        reasons.append(f"Could not confirm all details for: {requirement_text}")

            if query_tokens and lexical_match == 0 and not requirement_scores:
                continue

            requirement_match = (
                sum(requirement_scores) / len(requirement_scores)
                if requirement_scores else lexical_match
            )
            score_match = round(
                100 * (
                    0.25 * lexical_match + 0.75 * requirement_match
                    if requirement_scores else lexical_match
                ),
                1,
            )

            price = self._positive_number(product.get("price"))
            price_score = 0.0
            if price:
                reasons.append(f"Listed price: ₹{price:,.0f}")
                if budget_max:
                    price_score = max(0.0, min(100.0, 100 * (budget_max - price) / budget_max))
                    reasons.append(
                        "within the requested budget" if price <= budget_max
                        else "over the requested budget"
                    )
            else:
                reasons.append("Price is not confirmed in the search result")

            score_spec_coverage = self._spec_coverage_score(specs)
            score_reviews = min(
                100.0,
                self._positive_number(product.get("rating")) * 20.0
            )
            score_weights = [(score_match, 0.85)]
            if budget_max and price:
                score_weights.append((price_score, 0.15))
            score_overall = round(
                sum(score * weight for score, weight in score_weights)
                / sum(weight for _, weight in score_weights),
                1,
            )

            result = dict(product)
            result["score_overall"] = score_overall
            result["score_match"] = score_match
            result["score_price"] = round(price_score, 1) if price else 0.0
            result["score_spec_coverage"] = score_spec_coverage
            result["score_reviews"] = score_reviews
            result["requirements_match_score"] = round(requirement_match * 100, 1)
            result["requirements_assessed"] = len(requirement_scores)
            result["requirements_satisfied"] = (
                not required_features
                or (
                    len(requirement_scores) == len(required_features)
                    and all(score >= 1.0 for score in requirement_scores)
                )
            )
            result["recommendation_evidence"] = {
                "query_terms_matched": matched_tokens,
                "query_terms_considered": query_tokens,
                "requirements_assessed": len(requirement_scores),
                "requirements_total": len(required_features),
            }
            result["recommendation_explanation"] = "; ".join(dict.fromkeys(reasons))
            scored_products.append(result)

        scored_products.sort(
            key=lambda item: (
                item["score_overall"],
                item["score_match"],
                item.get("score_spec_coverage", 0),
            ),
            reverse=True,
        )

        if (
            scored_products
            and scored_products[0]["score_match"] >= 30
            and scored_products[0]["requirements_satisfied"]
        ):
            scored_products[0]["badge"] = "Best Overall"

        suitable = [
            item for item in scored_products
            if item.get("requirements_assessed", 0) > 0
            and item.get("requirements_match_score") == 100
            and self._positive_number(item.get("price")) > 0
            and (
                not budget_max
                or item["price"] <= budget_max * 1.1
            )
        ]
        cheapest = min(suitable, key=lambda item: item["price"], default=None)
        if cheapest and not cheapest.get("badge"):
            cheapest["badge"] = "Cheapest Suitable"

        best_value_candidates = [
            item for item in suitable
            if item.get("budget_status") == "Within Budget"
        ]
        best_value = max(
            best_value_candidates,
            key=lambda item: item["score_match"] / item["price"],
            default=None,
        )
        if best_value and not best_value.get("badge"):
            best_value["badge"] = "Best Value"

        if on_progress:
            await on_progress(
                self.name,
                "progress",
                f"Ranked {len(scored_products)} listings using query and listing evidence.",
                {"ranked_count": len(scored_products)}
            )

        return {"ranked_products": scored_products}

    @staticmethod
    def _tokens(text: str) -> List[str]:
        ignored = {
            "a", "an", "and", "are", "best", "buy", "for", "find", "good", "give",
            "help", "i", "in", "me", "of", "on", "or", "please", "product", "show",
            "suitable", "the", "to", "with", "under", "below", "less", "than",
            "laptop", "laptops", "phone", "phones", "smartphone", "smartphones",
        }
        return [
            token for token in re.findall(r"[a-z]+|[0-9]+", text.lower())
            if token not in ignored and not token.isdigit()
        ]

    @staticmethod
    def _positive_number(value: Any) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return 0.0
        return number if number > 0 else 0.0

    def _spec_coverage_score(self, specs: Dict[str, Any]) -> float:
        fields = (
            "ram_gb", "storage_gb", "battery_life_hours",
            "screen_size_inches", "cpu", "gpu",
        )
        available = sum(
            1 for key in fields
            if specs.get(key) not in (None, "", 0)
        )
        return round(available / len(fields) * 100, 1)
