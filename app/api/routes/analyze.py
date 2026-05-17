import time
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.logging import get_logger
from app.db.models.analysis import Analysis
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse
from app.services.outreach_service import generate_outreach_ideas
from app.services.scraper_service import scrape_website
from app.services.seo_service import analyze_seo
from app.services.summarizer_service import generate_summary
from app.services.techstack_service import detect_tech_stack
from app.utils.validators import validate_url

router = APIRouter(prefix="/analyze", tags=["Analysis"])
logger = get_logger(__name__)


@router.post("", response_model=AnalyzeResponse, status_code=status.HTTP_200_OK)
async def analyze_website(
    payload: AnalyzeRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> AnalyzeResponse:
    """Scrape and analyze a company website.

    Orchestrates scraping, tech-stack detection, SEO analysis, AI summarization,
    and outreach generation. Persists the result to the database for history.

    Args:
        payload: Request body containing the URL to analyze.
        request: FastAPI request (for logging).
        db: Async database session.
        current_user: Authenticated user making the request.

    Returns:
        AnalyzeResponse with summary, technologies, SEO suggestions, and outreach ideas.

    Raises:
        HTTPException 422: If the URL is not reachable or returns a bad status.
        HTTPException 502: If the OpenAI call fails.
    """
    url = str(payload.url)
    start = time.monotonic()

    logger.info("analyze_request", url=url, user_id=current_user.id)

    # Validate URL format
    validate_url(url)

    # 1. Scrape
    try:
        scraped = await scrape_website(url)
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Request to '{url}' timed out. The site may be slow or unreachable.",
        )
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Website returned HTTP {exc.response.status_code}.",
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not reach '{url}': {exc}",
        )

    # 2. Tech stack (sync, no I/O)
    technologies = detect_tech_stack(scraped)

    # 3. SEO analysis (sync, no I/O)
    seo_suggestions = analyze_seo(scraped)

    # 4. AI summary
    try:
        summary = await generate_summary(scraped.visible_text, url)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    # 5. Outreach ideas
    try:
        outreach_ideas = await generate_outreach_ideas(
            summary=summary,
            technologies=technologies,
            seo_suggestions=seo_suggestions,
            url=url,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    # 6. Persist to DB
    record = Analysis(
        user_id=current_user.id,
        url=url,
        summary=summary,
        technologies=technologies,
        seo_suggestions=seo_suggestions,
        outreach_ideas=outreach_ideas,
    )
    db.add(record)
    await db.commit()

    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info("analyze_complete", url=url, duration_ms=duration_ms, user_id=current_user.id)

    return AnalyzeResponse(
        summary=summary,
        technologies=technologies,
        seo_suggestions=seo_suggestions,
        outreach_ideas=outreach_ideas,
    )
