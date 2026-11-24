"""API router for statistics endpoint.

Provides a ``GET /stats`` route that returns aggregate counts for
patients, doctors and appointments.  The endpoint is protected by an
authenticated user (any role may request it).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_profile
from app.db.session import get_db_session
from app.schemas.stats import StatsResponse
from app.services.stats import get_stats

router = APIRouter(prefix="/api/v1/stats", tags=["statistics"])

@router.get("", response_model=StatsResponse)
async def stats(
    _: object = Depends(get_current_profile),
    session: AsyncSession = Depends(get_db_session),
) -> StatsResponse:
    """Return system‑wide statistics.
    """
    return await get_stats(session)
