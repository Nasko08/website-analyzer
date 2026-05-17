import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.scraper_service import scrape_website

pytestmark = pytest.mark.asyncio

SAMPLE_HTML = """<!DOCTYPE html>
<html>
<head>
  <title>Acme Corp - Cloud Solutions</title>
  <meta name="description" content="Acme Corp provides world-class cloud solutions.">
  <meta name="keywords" content="cloud, saas, enterprise">
  <meta property="og:title" content="Acme Corp">
  <meta property="og:description" content="Cloud solutions for everyone.">
  <meta property="og:image" content="https://acme.com/og.png">
  <meta name="generator" content="WordPress 6.4">
  <link rel="canonical" href="https://acme.com/">
  <link rel="stylesheet" href="/css/style.css">
</head>
<body>
  <h1>Welcome to Acme Corp</h1>
  <p>We build cloud software that scales.</p>
  <img src="/hero.png" alt="Hero image">
  <img src="/team.png">
  <script src="https://cdn.jsdelivr.net/npm/react@18/umd/react.min.js"></script>
  <script src="https://www.googletagmanager.com/gtag/js?id=G-123456"></script>
</body>
</html>"""


def _make_mock_response(html: str = SAMPLE_HTML, status_code: int = 200):
    mock_response = MagicMock()
    mock_response.text = html
    mock_response.status_code = status_code
    mock_response.raise_for_status = MagicMock()
    return mock_response


@pytest.fixture
def mock_httpx_client():
    with patch("app.services.scraper_service.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(return_value=_make_mock_response())
        mock_cls.return_value = mock_client
        yield mock_client


async def test_scraper_extracts_title(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert data.title == "Acme Corp - Cloud Solutions"


async def test_scraper_extracts_meta_description(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert "cloud solutions" in data.meta_description.lower()


async def test_scraper_extracts_og_tags(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert "og:title" in data.og_tags
    assert "og:image" in data.og_tags


async def test_scraper_extracts_h1(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert len(data.h1_tags) == 1
    assert "Acme Corp" in data.h1_tags[0]


async def test_scraper_extracts_script_srcs(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert any("react" in src.lower() for src in data.script_srcs)
    assert any("googletagmanager" in src.lower() for src in data.script_srcs)


async def test_scraper_extracts_visible_text(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert "cloud software" in data.visible_text


async def test_scraper_detects_generator(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert "WordPress" in data.generator


async def test_scraper_extracts_canonical(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    assert data.canonical_url == "https://acme.com/"


async def test_scraper_extracts_img_alts(mock_httpx_client):
    data = await scrape_website("https://acme.com")
    # hero.png has alt, team.png does not
    assert "Hero image" in data.img_alts
    assert None in data.img_alts


async def test_scraper_http_error_propagates():
    import httpx

    with patch("app.services.scraper_service.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError(
                "404", request=MagicMock(), response=MagicMock(status_code=404)
            )
        )
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_cls.return_value = mock_client

        with pytest.raises(httpx.HTTPStatusError):
            await scrape_website("https://acme.com/404")
