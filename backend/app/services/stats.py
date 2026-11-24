"""Service for aggregating simple system statistics.

The service is deliberately lightweight: it runs a few COUNT queries
against the Neon PostgreSQL tables and returns a small Pydantic model.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import AppointmentModel
from app.models.profile import ProfileModel
from app.schemas.stats import StatsResponse


async def get_stats(session: AsyncSession) -> StatsResponse:
    """Return aggregate counts for patients, doctors and appointments.

    The function executes three scalar COUNT queries in a single
    transaction.  ``func.count`` works with ``select`` for async
    execution.
    """
    patient_cnt_stmt = select(func.count(ProfileModel.id)).where(ProfileModel.role == "patient")
    doctor_cnt_stmt = select(func.count(ProfileModel.id)).where(ProfileModel.role == "doctor")
    appointment_cnt_stmt = select(func.count(AppointmentModel.id))

    patient_cnt = await session.scalar(patient_cnt_stmt) or 0
    doctor_cnt = await session.scalar(doctor_cnt_stmt) or 0
    appointment_cnt = await session.scalar(appointment_cnt_stmt) or 0

    return StatsResponse(
        patients=int(patient_cnt),
        doctors=int(doctor_cnt),
        appointments=int(appointment_cnt),
    )
