"""API router for AI triage endpoint.

Exposes ``POST /triage`` which forwards the request to the Gemini
service and returns a structured ``TriageResponse``.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_profile
from app.db.session import get_db_session
from app.schemas.triage import TriageRequest, TriageResponse
from app.services.triage import _call_gemini

router = APIRouter(prefix="/triage", tags=["ai", "triage"])

@router.post("", response_model=TriageResponse)
async def triage(
    payload: TriageRequest,
    session: AsyncSession = Depends(get_db_session),
    _: object = Depends(get_current_profile),  # require auth
) -> TriageResponse:
    """Run Gemini triage and return the parsed response."""
    try:
        return await _call_gemini(payload)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
