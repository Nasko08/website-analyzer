from app.core.logging import get_logger
from app.services.scraper_service import ScrapedData

logger = get_logger(__name__)


def analyze_seo(data: ScrapedData) -> list[str]:
    """Check a scraped page for common SEO issues and return actionable suggestions.

    Checks for title tag, meta description, Open Graph tags, canonical URL,
    H1 presence, image alt attributes, robots meta, and sitemap reference.

    Args:
        data: ScrapedData from the scraper service.

    Returns:
        List of specific, actionable SEO suggestion strings.
        Empty list means no issues were detected.
    """
    suggestions: list[str] = []

    # Title tag
    if not data.title:
        suggestions.append("Missing <title> tag — add a descriptive page title (50-60 characters).")
    elif len(data.title) < 20:
        suggestions.append(
            f"Title tag is too short ({len(data.title)} chars) — aim for 50-60 characters."
        )
    elif len(data.title) > 65:
        suggestions.append(
            f"Title tag is too long ({len(data.title)} chars) — keep it under 65 characters to avoid truncation."
        )

    # Meta description
    if not data.meta_description:
        suggestions.append(
            "Missing meta description — add a compelling description (120-160 characters) to improve CTR."
        )
    elif len(data.meta_description) < 50:
        suggestions.append(
            f"Meta description is too short ({len(data.meta_description)} chars) — aim for 120-160 characters."
        )
    elif len(data.meta_description) > 165:
        suggestions.append(
            f"Meta description is too long ({len(data.meta_description)} chars) — keep it under 165 characters."
        )

    # Open Graph tags
    required_og = {"og:title", "og:description", "og:image"}
    missing_og = required_og - set(data.og_tags.keys())
    if missing_og:
        missing_str = ", ".join(sorted(missing_og))
        suggestions.append(
            f"Missing Open Graph tags: {missing_str} — add them for better social media sharing previews."
        )

    # Canonical URL
    if not data.canonical_url:
        suggestions.append(
            "No canonical URL tag found — add <link rel='canonical'> to prevent duplicate content issues."
        )

    # H1 tag
    if not data.h1_tags:
        suggestions.append(
            "No <h1> tag found — add exactly one H1 with your primary keyword."
        )
    elif len(data.h1_tags) > 1:
        suggestions.append(
            f"Multiple <h1> tags found ({len(data.h1_tags)}) — use only one H1 per page."
        )

    # Image alt attributes
    images_without_alt = sum(1 for alt in data.img_alts if not alt)
    if images_without_alt > 0:
        suggestions.append(
            f"{images_without_alt} image(s) missing alt attributes — add descriptive alt text for accessibility and SEO."
        )

    # Robots meta
    if data.robots_meta and any(
        directive in data.robots_meta.lower() for directive in ["noindex", "nofollow"]
    ):
        suggestions.append(
            f"Robots meta tag contains restrictive directive: '{data.robots_meta}' — verify this is intentional."
        )

    # Sitemap reference
    has_sitemap = any(
        "sitemap" in lnk.get("href", "").lower() for lnk in data.link_tags
    )
    if not has_sitemap:
        suggestions.append(
            "No sitemap link found in <head> — consider adding a reference to your sitemap.xml."
        )

    logger.info("seo_analysis_complete", url=data.url, issues_found=len(suggestions))
    return suggestions
