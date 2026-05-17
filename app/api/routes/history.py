import math
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.db.models.analysis import Analysis
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.history import AnalysisRecord, HistoryResponse

router = APIRouter(prefix="/history", tags=["History"])


@router.get("", response_model=HistoryResponse)
async def get_history(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Items per page",
    ),
) -> HistoryResponse:
    """Return a paginated list of past analyses for the authenticated user.

    Args:
        db: Async database session.
        current_user: Authenticated user making the request.
        page: Page number (starts at 1).
        page_size: Number of items per page (max 100).

    Returns:
        HistoryResponse with items, pagination metadata, and totals.
    """
    # Total count
    count_result = await db.execute(
        select(func.count()).select_from(Analysis).where(Analysis.user_id == current_user.id)
    )
    total: int = count_result.scalar_one()

    # Paginated records, newest first
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Analysis)
        .where(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    analyses = result.scalars().all()

    return HistoryResponse(
        items=[AnalysisRecord.model_validate(a) for a in analyses],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )
