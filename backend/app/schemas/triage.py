"""Pydantic schemas for the AI triage endpoint.

The request contains the raw symptom description supplied by the patient.
The response returns a priority level (emergency/opd/routine) and an
optional suggested doctor ID.
"""

from pydantic import BaseModel
from uuid import UUID
from typing import Literal, Optional

class TriageRequest(BaseModel):
    symptoms: str
    # optional hint about urgency – not required for core logic
    urgency: Optional[Literal["emergency", "opd", "routine"]] = None

class TriageResponse(BaseModel):
    priority: Literal["emergency", "opd", "routine"]
    suggested_doctor_id: Optional[UUID] = None
    notes: Optional[str] = None
