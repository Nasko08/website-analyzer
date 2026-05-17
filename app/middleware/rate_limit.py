import time
from collections import defaultdict
from threading import Lock

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.constants import HTTP_429_DETAIL
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Sliding window state: ip -> list of timestamps
_request_log: dict[str, list[float]] = defaultdict(list)
_lock = Lock()

_WINDOW_SECONDS = 60


def _get_client_ip(request: Request) -> str:
    """Extract the real client IP, respecting X-Forwarded-For."""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window per-IP rate limiter.

    Uses an in-memory counter with a 60-second TTL window. Exempt paths
    (like /health) skip rate limiting entirely. Returns HTTP 429 with a
    Retry-After header when the limit is exceeded.
    """

    EXEMPT_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)

        ip = _get_client_ip(request)
        now = time.monotonic()
        limit = settings.RATE_LIMIT_PER_MINUTE

        with _lock:
            timestamps = _request_log[ip]
            # Evict timestamps outside the window
            cutoff = now - _WINDOW_SECONDS
            _request_log[ip] = [t for t in timestamps if t > cutoff]

            if len(_request_log[ip]) >= limit:
                oldest = _request_log[ip][0]
                retry_after = int(_WINDOW_SECONDS - (now - oldest)) + 1
                logger.warning("rate_limit_exceeded", ip=ip, count=len(_request_log[ip]))
                return JSONResponse(
                    status_code=429,
                    content={"detail": HTTP_429_DETAIL},
                    headers={"Retry-After": str(retry_after)},
                )

            _request_log[ip].append(now)

        return await call_next(request)
