import pytest

from agents.conversation.agent import ConversationAgent
from agents.comparison.agent import ProductComparisonAgent
from agents.search.agent import ProductSearchAgent
from backend.app.config.settings import settings


def test_web_listing_details_are_not_inferred_from_the_search_query():
    agent = ProductSearchAgent()

    assert agent._extract_specs("Laptop product page") == {}
    assert agent._extract_price("Price: ₹50,000", 80000) == (50000.0, 50000.0)
    assert agent._extract_rating_and_reviews("Laptop product page") == (0.0, 0)


def test_search_accepts_product_pages_from_additional_retailers():
    agent = ProductSearchAgent()

    assert not agent._is_junk_store_listing(
        "Laptop product listing",
        "https://www.vijaysales.com/product/asus-laptop-model"
    )
    assert not agent._is_junk_store_listing(
        "Laptop product listing",
        "https://shop.example.com/products/laptop-model"
    )
    assert not agent._is_junk_store_listing(
        "Laptop product listing",
        "https://www.ebay.in/itm/1234567890"
    )
    assert agent._is_junk_store_listing(
        "Laptop results",
        "https://shop.example.com/search?q=laptop"
    )
    assert agent._is_junk_store_listing(
        "Laptop review",
        "https://shop.example.com/blog/laptop-review"
    )


@pytest.mark.asyncio
async def test_search_combines_live_sources_and_preserves_provenance(monkeypatch):
    monkeypatch.setattr(settings, "SERPAPI_API_KEY", "configured")
    monkeypatch.setattr(settings, "GOOGLE_SEARCH_API_KEY", "configured")
    monkeypatch.setattr(settings, "GOOGLE_SEARCH_ENGINE_ID", "configured")
    monkeypatch.setattr(settings, "BING_SEARCH_API_KEY", "configured")

    async def shopping_search(query, budget_max):
        return [{
            "title": "Lenovo ThinkPad Laptop",
            "url": "https://www.amazon.in/dp/B0TEST123",
            "snippet": "Price: ₹50,000"
        }]

    async def empty_search(*args, **kwargs):
        return []

    agent = ProductSearchAgent()
    monkeypatch.setattr(agent, "_search_serpapi", shopping_search)
    monkeypatch.setattr(agent, "_search_google_cse", empty_search)
    monkeypatch.setattr(agent, "_search_bing_api", empty_search)
    monkeypatch.setattr(agent, "_search_live_web", empty_search)
    monkeypatch.setattr(agent, "_search_duckduckgo_html", empty_search)

    result = await agent._execute({
        "query": "Lenovo laptop",
        "plan": {
            "original_query": "Lenovo laptop",
            "category": "laptop",
            "budget_max": 100000,
            "preferred_brands": []
        }
    })

    assert any(product["discovery_source"] == "Google Shopping" for product in result["products"])
    assert any(source["name"] == "Amazon" for source in result["merchant_sources"])
    assert all(
        source["name"] != "Local catalog (not live-checked)"
        for source in result["merchant_sources"]
    )
    assert {source["name"] for source in result["sources_status"]} == {
        "Google Shopping",
        "Google Search",
        "Bing Search",
        "Bing Web",
        "DuckDuckGo",
        "Local catalog (not live-checked)"
    }


@pytest.mark.asyncio
async def test_conversation_answer_explains_comparison_without_inventing_missing_facts(monkeypatch):
    async def no_llm_answer(*args, **kwargs):
        return None

    agent = ConversationAgent()
    monkeypatch.setattr(agent, "_synthesize_with_llm", no_llm_answer)

    result = await agent._execute({
        "query": "laptop for programming",
        "plan": {"original_query": "laptop for programming", "category": "laptop"},
        "verified_products": [
            {
                "name": "Top laptop",
                "price": 60000,
                "specifications": {"ram_gb": 16, "storage_gb": 512},
                "recommendation_explanation": "Matches the requested use and budget."
            },
            {"name": "Value laptop", "price": 50000, "specifications": {}}
        ],
        "comparison_highlights": {
            "best_value": "Value laptop",
            "best_performance": "Top laptop",
            "cheapest_suitable": "Value laptop"
        },
        "merchant_sources": [{"name": "Vijay Sales"}],
        "sources_status": [{"name": "Bing Web", "status": "searched"}]
    })

    answer = result["conversational_content"]
    assert "No fully confirmed match" in answer
    assert "missing specifications were not assumed" in answer
    assert "Best value" not in answer
    assert "₹50,000" not in answer
    assert "Listed specifications" not in answer
    assert "4.5/5" not in answer
    assert "Retailer websites with matching listings: Vijay Sales" in result["transparency_statement"]


@pytest.mark.asyncio
async def test_comparison_marks_unlisted_facts_instead_of_guessing():
    agent = ProductComparisonAgent()
    result = await agent._execute({
        "budget_annotated_products": [{
            "name": "Laptop without published specs",
            "product_url": "https://shop.example.com/products/laptop",
            "price": 50000,
            "specifications": {},
            "trust_score": None
        }]
    })

    values_by_feature = {
        row["key"]: row["values"]["https://shop.example.com/products/laptop"]
        for row in result["comparison_matrix"]
    }
    assert values_by_feature["ram"] == "Not listed"
    assert values_by_feature["rating"] == "Not listed"
    assert values_by_feature["warranty"] == "Not listed"
    assert values_by_feature["trust"] == "Not independently verified"
    assert result["highlights"]["best_rated"] is None
