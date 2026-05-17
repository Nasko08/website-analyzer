from urllib.parse import urlparse

from fastapi import HTTPException, status


_BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
_ALLOWED_SCHEMES = {"http", "https"}


def validate_url(url: str) -> None:
    """Validate that a URL is safe to scrape.

    Rejects localhost/internal addresses and non-HTTP(S) schemes to prevent
    SSRF attacks and configuration mistakes.

    Args:
        url: The URL string to validate.

    Raises:
        HTTPException 422: If the URL is invalid or targets a blocked host.
    """
    try:
        parsed = urlparse(url)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid URL format.",
        )

    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"URL scheme '{parsed.scheme}' is not allowed. Use http or https.",
        )

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="URL must include a hostname.",
        )

    if hostname in _BLOCKED_HOSTS or hostname.startswith("192.168.") or hostname.startswith("10."):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Requests to internal/private network addresses are not allowed.",
        )
