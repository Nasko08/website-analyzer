import re

from app.core.constants import (
    TECH_CATEGORY_ANALYTICS,
    TECH_CATEGORY_CDN,
    TECH_CATEGORY_CMS,
    TECH_CATEGORY_CSS,
    TECH_CATEGORY_ECOMMERCE,
    TECH_CATEGORY_FRONTEND,
)
from app.core.logging import get_logger
from app.services.scraper_service import ScrapedData

logger = get_logger(__name__)

# (pattern, technology_name, category)
_SCRIPT_PATTERNS: list[tuple[str, str, str]] = [
    # Frontend frameworks
    (r"react(?:\.min)?\.js|react-dom", "React", TECH_CATEGORY_FRONTEND),
    (r"vue(?:\.min)?\.js|vue@", "Vue.js", TECH_CATEGORY_FRONTEND),
    (r"angular(?:\.min)?\.js|@angular/core", "Angular", TECH_CATEGORY_FRONTEND),
    (r"_next/static|__next", "Next.js", TECH_CATEGORY_FRONTEND),
    (r"nuxt(?:\.min)?\.js|/_nuxt/", "Nuxt.js", TECH_CATEGORY_FRONTEND),
    (r"svelte(?:\.min)?\.js", "Svelte", TECH_CATEGORY_FRONTEND),
    (r"ember(?:\.min)?\.js", "Ember.js", TECH_CATEGORY_FRONTEND),
    (r"backbone(?:\.min)?\.js", "Backbone.js", TECH_CATEGORY_FRONTEND),
    (r"jquery(?:\.min)?\.js|jquery-\d", "jQuery", TECH_CATEGORY_FRONTEND),
    # CSS frameworks
    (r"bootstrap(?:\.min)?\.(?:css|js)", "Bootstrap", TECH_CATEGORY_CSS),
    (r"tailwind(?:css)?(?:\.min)?\.css", "Tailwind CSS", TECH_CATEGORY_CSS),
    (r"bulma(?:\.min)?\.css", "Bulma", TECH_CATEGORY_CSS),
    (r"materialize(?:\.min)?\.css", "Materialize", TECH_CATEGORY_CSS),
    (r"foundation(?:\.min)?\.css", "Foundation", TECH_CATEGORY_CSS),
    # Analytics
    (r"google-analytics\.com|gtag/js|analytics\.js", "Google Analytics", TECH_CATEGORY_ANALYTICS),
    (r"googletagmanager\.com", "Google Tag Manager", TECH_CATEGORY_ANALYTICS),
    (r"hotjar\.com", "Hotjar", TECH_CATEGORY_ANALYTICS),
    (r"segment\.com|cdn\.segment", "Segment", TECH_CATEGORY_ANALYTICS),
    (r"mixpanel(?:\.min)?\.js", "Mixpanel", TECH_CATEGORY_ANALYTICS),
    (r"amplitude(?:\.min)?\.js|cdn\.amplitude", "Amplitude", TECH_CATEGORY_ANALYTICS),
    (r"plausible\.io", "Plausible", TECH_CATEGORY_ANALYTICS),
    (r"clarity\.ms", "Microsoft Clarity", TECH_CATEGORY_ANALYTICS),
    # CDN
    (r"cdn\.jsdelivr\.net", "jsDelivr CDN", TECH_CATEGORY_CDN),
    (r"cdnjs\.cloudflare\.com", "Cloudflare CDN", TECH_CATEGORY_CDN),
    (r"unpkg\.com", "unpkg CDN", TECH_CATEGORY_CDN),
    (r"cloudfront\.net", "Amazon CloudFront", TECH_CATEGORY_CDN),
    (r"fastly\.net", "Fastly CDN", TECH_CATEGORY_CDN),
    # E-commerce
    (r"shopify(?:\.com|cdn)", "Shopify", TECH_CATEGORY_ECOMMERCE),
    (r"woocommerce(?:\.min)?\.js", "WooCommerce", TECH_CATEGORY_ECOMMERCE),
    (r"magento", "Magento", TECH_CATEGORY_ECOMMERCE),
    (r"bigcommerce", "BigCommerce", TECH_CATEGORY_ECOMMERCE),
]

_GENERATOR_PATTERNS: list[tuple[str, str, str]] = [
    (r"wordpress", "WordPress", TECH_CATEGORY_CMS),
    (r"drupal", "Drupal", TECH_CATEGORY_CMS),
    (r"joomla", "Joomla", TECH_CATEGORY_CMS),
    (r"squarespace", "Squarespace", TECH_CATEGORY_CMS),
    (r"wix", "Wix", TECH_CATEGORY_CMS),
    (r"webflow", "Webflow", TECH_CATEGORY_CMS),
    (r"ghost", "Ghost", TECH_CATEGORY_CMS),
    (r"contentful", "Contentful", TECH_CATEGORY_CMS),
    (r"sanity", "Sanity", TECH_CATEGORY_CMS),
]


def detect_tech_stack(data: ScrapedData) -> list[str]:
    """Detect technologies used by a website using pattern matching on HTML artifacts.

    Analyzes script src URLs, generator meta tags, and link tags to identify
    frontend frameworks, CMS platforms, analytics tools, CDN providers, and more.

    Args:
        data: ScrapedData from the scraper service.

    Returns:
        Deduplicated list of detected technology names.
    """
    found: dict[str, str] = {}  # name -> category

    all_script_text = " ".join(data.script_srcs).lower()

    for pattern, name, category in _SCRIPT_PATTERNS:
        if re.search(pattern, all_script_text, re.IGNORECASE):
            found[name] = category

    # Check generator meta tag
    generator_lower = data.generator.lower()
    for pattern, name, category in _GENERATOR_PATTERNS:
        if re.search(pattern, generator_lower, re.IGNORECASE):
            found[name] = category

    # WordPress also detectable by /wp-content/ paths in scripts or links
    link_text = " ".join(lnk.get("href", "") for lnk in data.link_tags).lower()
    if "wp-content" in link_text or "wp-includes" in link_text:
        found.setdefault("WordPress", TECH_CATEGORY_CMS)

    # Webflow via attribute on html tag is harder to detect here, check link
    if "webflow.com" in link_text or "webflow" in all_script_text:
        found.setdefault("Webflow", TECH_CATEGORY_CMS)

    detected = list(found.keys())
    logger.info("techstack_detected", url=data.url, technologies=detected)
    return detected
