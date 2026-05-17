import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch

from app.services.scraper_service import ScrapedData

pytestmark = pytest.mark.asyncio

MOCK_SCRAPED = ScrapedData(
    url="https://acme.com",
    title="Acme Corp - Cloud Solutions",
    meta_description="Enterprise cloud platform built for scale.",
    og_tags={"og:title": "Acme Corp", "og:description": "...", "og:image": "..."},
    canonical_url="https://acme.com/",
    h1_tags=["Welcome to Acme Corp"],
    visible_text="Acme Corp provides enterprise cloud solutions for modern teams.",
    script_srcs=[
        "https://cdn.jsdelivr.net/npm/react@18/umd/react.min.js",
        "https://www.googletagmanager.com/gtag/js?id=G-123",
    ],
    link_tags=[{"rel": "canonical", "href": "https://acme.com/"}],
    img_alts=["Hero image", "Team"],
)

MOCK_SUMMARY = "Acme Corp is an enterprise cloud solutions provider. They serve modern engineering teams with scalable infrastructure tools. Their platform focuses on reliability and developer experience."

MOCK_OUTREACH = [
    "Angle 1: Reference their React-based stack and offer a performance audit.",
    "Angle 2: Mention their missing sitemap and offer to fix it.",
    "Angle 3: Connect their GTM setup to a conversion optimization offer.",
]


async def _register_and_login(client: AsyncClient, email: str = "analyst@example.com") -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securepassword"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securepassword"},
    )
    return resp.json()["access_token"]


async def test_analyze_full_flow(client: AsyncClient):
    token = await _register_and_login(client)

    with (
        patch("app.api.routes.analyze.scrape_website", new=AsyncMock(return_value=MOCK_SCRAPED)),
        patch(
            "app.api.routes.analyze.generate_summary",
            new=AsyncMock(return_value=MOCK_SUMMARY),
        ),
        patch(
            "app.api.routes.analyze.generate_outreach_ideas",
            new=AsyncMock(return_value=MOCK_OUTREACH),
        ),
    ):
        response = await client.post(
            "/api/v1/analyze",
            json={"url": "https://acme.com"},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    data = response.json()

    assert "summary" in data
    assert isinstance(data["summary"], str)
    assert len(data["summary"]) > 0

    assert "technologies" in data
    assert isinstance(data["technologies"], list)
    # React and GTM should be detected from mock script srcs
    assert "React" in data["technologies"]

    assert "seo_suggestions" in data
    assert isinstance(data["seo_suggestions"], list)

    assert "outreach_ideas" in data
    assert isinstance(data["outreach_ideas"], list)
    assert len(data["outreach_ideas"]) == 3


async def test_analyze_requires_auth(client: AsyncClient):
    response = await client.post("/api/v1/analyze", json={"url": "https://acme.com"})
    assert response.status_code == 401


async def test_analyze_invalid_url(client: AsyncClient):
    token = await _register_and_login(client, "urltest@example.com")
    response = await client.post(
        "/api/v1/analyze",
        json={"url": "not-a-url"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


async def test_analyze_blocked_host(client: AsyncClient):
    token = await _register_and_login(client, "blocktest@example.com")
    response = await client.post(
        "/api/v1/analyze",
        json={"url": "http://localhost/admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


async def test_analyze_scraper_timeout_returns_422(client: AsyncClient):
    import httpx

    token = await _register_and_login(client, "timeout@example.com")

    with patch(
        "app.api.routes.analyze.scrape_website",
        new=AsyncMock(side_effect=httpx.TimeoutException("timeout")),
    ):
        response = await client.post(
            "/api/v1/analyze",
            json={"url": "https://slow.example.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert response.status_code == 422


async def test_analyze_openai_failure_returns_502(client: AsyncClient):
    token = await _register_and_login(client, "openai_fail@example.com")

    with (
        patch("app.api.routes.analyze.scrape_website", new=AsyncMock(return_value=MOCK_SCRAPED)),
        patch(
            "app.api.routes.analyze.generate_summary",
            new=AsyncMock(side_effect=RuntimeError("OpenAI request timed out.")),
        ),
    ):
        response = await client.post(
            "/api/v1/analyze",
            json={"url": "https://acme.com"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert response.status_code == 502


async def test_history_populated_after_analysis(client: AsyncClient):
    token = await _register_and_login(client, "history_user@example.com")

    with (
        patch("app.api.routes.analyze.scrape_website", new=AsyncMock(return_value=MOCK_SCRAPED)),
        patch(
            "app.api.routes.analyze.generate_summary",
            new=AsyncMock(return_value=MOCK_SUMMARY),
        ),
        patch(
            "app.api.routes.analyze.generate_outreach_ideas",
            new=AsyncMock(return_value=MOCK_OUTREACH),
        ),
    ):
        await client.post(
            "/api/v1/analyze",
            json={"url": "https://acme.com"},
            headers={"Authorization": f"Bearer {token}"},
        )

    history = await client.get(
        "/api/v1/history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert history.status_code == 200
    body = history.json()
    assert body["total"] >= 1
    assert len(body["items"]) >= 1
    assert body["items"][0]["url"] == "https://acme.com/"
