import re
from urllib.parse import urlparse


def normalize_url(url: str) -> str:
    """Ensure a URL has an https:// scheme prefix."""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url


def extract_domain(url: str) -> str:
    """Return the bare domain name from a URL (e.g. 'example.com')."""
    parsed = urlparse(url)
    return parsed.netloc.lstrip("www.")


def truncate_text(text: str, max_chars: int = 4000) -> str:
    """Truncate text to a maximum character length, preserving word boundaries."""
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    last_space = truncated.rfind(" ")
    return truncated[:last_space] if last_space > 0 else truncated


def clean_whitespace(text: str) -> str:
    """Collapse multiple whitespace characters into single spaces."""
    return re.sub(r"\s+", " ", text).strip()
