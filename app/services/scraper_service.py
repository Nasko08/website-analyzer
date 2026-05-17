from dataclasses import dataclass, field

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.core.constants import USER_AGENT
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class ScrapedData:
    url: str
    title: str = ""
    meta_description: str = ""
    meta_keywords: str = ""
    og_tags: dict = field(default_factory=dict)
    canonical_url: str = ""
    robots_meta: str = ""
    h1_tags: list[str] = field(default_factory=list)
    visible_text: str = ""
    script_srcs: list[str] = field(default_factory=list)
    link_tags: list[dict] = field(default_factory=list)
    img_alts: list[str | None] = field(default_factory=list)
    generator: str = ""


async def scrape_website(url: str) -> ScrapedData:
    """Fetch and parse a website, extracting text, meta tags, and asset URLs.

    Args:
        url: The fully-qualified URL to scrape.

    Returns:
        ScrapedData dataclass with all extracted fields.

    Raises:
        httpx.TimeoutException: If the request exceeds the configured timeout.
        httpx.HTTPStatusError: If the server returns a 4xx/5xx response.
        httpx.RequestError: For network-level failures.
    """
    logger.info("scraping_url", url=url)

    headers = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=settings.SCRAPER_TIMEOUT_SECONDS,
        headers=headers,
    ) as client:
        response = await client.get(url)
        response.raise_for_status()

    content = response.text[: settings.SCRAPER_MAX_CONTENT_LENGTH]
    soup = BeautifulSoup(content, "html.parser")

    data = ScrapedData(url=url)

    # Title
    title_tag = soup.find("title")
    data.title = title_tag.get_text(strip=True) if title_tag else ""

    # Meta tags
    for meta in soup.find_all("meta"):
        name = (meta.get("name") or "").lower()
        prop = (meta.get("property") or "").lower()
        content_val = meta.get("content", "")

        if name == "description":
            data.meta_description = content_val
        elif name == "keywords":
            data.meta_keywords = content_val
        elif name == "robots":
            data.robots_meta = content_val
        elif name == "generator":
            data.generator = content_val
        elif prop.startswith("og:"):
            data.og_tags[prop] = content_val

    # Canonical
    canonical = soup.find("link", rel="canonical")
    if canonical:
        data.canonical_url = canonical.get("href", "")

    # H1 tags
    data.h1_tags = [h.get_text(strip=True) for h in soup.find_all("h1")]

    # Script sources
    data.script_srcs = [
        s.get("src", "") for s in soup.find_all("script") if s.get("src")
    ]

    # Link tags (rel attributes)
    data.link_tags = [
        {"rel": " ".join(lnk.get("rel", [])), "href": lnk.get("href", "")}
        for lnk in soup.find_all("link")
    ]

    # Image alt attributes
    data.img_alts = [img.get("alt") for img in soup.find_all("img")]

    # Visible text — remove scripts/styles first
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    data.visible_text = " ".join(soup.get_text(separator=" ").split())[:8000]

    logger.info("scraping_complete", url=url, text_length=len(data.visible_text))
    return data
