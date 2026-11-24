"""Pydantic schemas for statistics endpoint"""

from pydantic import BaseModel

class StatsResponse(BaseModel):
    patients: int
    doctors: int
    appointments: int
