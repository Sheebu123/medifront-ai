"""Service for AI‑powered triage using Google Gemini.

The function receives a symptom description, forwards it to Gemini's
1.5‑flash model and parses the terse answer into a structured
``TriageResponse``.
"""

import json
import os
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel

from app.schemas.triage import TriageRequest, TriageResponse


async def _call_gemini(request: TriageRequest) -> TriageResponse:
    """Send the request to Gemini and decode the response.

    Uses Gemini REST API with structured JSON output mode to classify
    the urgency (emergency, opd, or routine) with clinical rationale notes.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment")

    prompt = (
        "You are an AI hospital triage assistant. Classify the patient symptoms into priority level: "
        "'emergency', 'opd', or 'routine'.\n"
        "Return ONLY a JSON object matching this schema:\n"
        "{\n"
        '  "priority": "emergency" | "opd" | "routine",\n'
        '  "notes": "brief clinical explanation of the priority and immediate guidance"\n'
        "}\n\n"
        f"Symptoms: {request.symptoms}"
    )

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent",
            json=payload,
            params={"key": api_key},
        )
        resp.raise_for_status()

    try:
        content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as exc:
        raise RuntimeError(f"Unexpected Gemini response format: {exc}")

    priority: Literal["emergency", "opd", "routine"] = "routine"
    notes = content

    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            raw_priority = str(parsed.get("priority", "")).lower()
            if raw_priority in ("emergency", "opd", "routine"):
                priority = raw_priority  # type: ignore[assignment]
            notes = parsed.get("notes") or content
    except Exception:
        lowered = content.lower()
        if "emergency" in lowered:
            priority = "emergency"
        elif "opd" in lowered:
            priority = "opd"
        else:
            priority = "routine"

    return TriageResponse(priority=priority, suggested_doctor_id=None, notes=notes)
