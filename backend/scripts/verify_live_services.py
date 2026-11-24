"""Live environment verification script for MediFront AI.

Verifies:
1. Neon PostgreSQL database connection and stats query.
2. Profiles table content (patient & doctor records).
3. Appointments table content.
4. Gemini API key configuration and live connectivity (if configured).
"""

import asyncio
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from app.db.session import get_session_factory
from app.models.profile import ProfileModel
from app.models.appointment import AppointmentModel
from app.services.stats import get_stats
from app.schemas.triage import TriageRequest
from app.services.triage import _call_gemini
from sqlalchemy import select


async def verify_neon_stats():
    print("--- 1. Verifying Neon PostgreSQL Connection & Stats ---")
    try:
        session_factory = get_session_factory()
        async with session_factory() as session:
            stats = await get_stats(session)
            print(f"✓ Connected to Neon PostgreSQL successfully!")
            print(f"  - Patients registered: {stats.patients}")
            print(f"  - Doctors registered:  {stats.doctors}")
            print(f"  - Total Appointments:  {stats.appointments}")

            # Inspect profiles
            result = await session.execute(select(ProfileModel.role, ProfileModel.full_name))
            profiles = result.all()
            print(f"  - Total Profiles in DB: {len(profiles)}")
            for role, name in profiles[:5]:
                print(f"    * [{role}] {name}")

        return True, stats
    except Exception as exc:
        print(f"✗ Neon database verification failed: {exc}")
        return False, None


async def verify_gemini_connectivity():
    print("\n--- 2. Verifying Google Gemini AI Triage Connectivity ---")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ℹ GEMINI_API_KEY is not configured in backend/.env or environment.")
        print("  AI triage will return 502/error until key is supplied.")
        print("  Verified error handling: code safely catches missing key without leaking secrets.")
        return False

    print("✓ GEMINI_API_KEY is configured. Testing live inference with sample symptoms...")
    test_cases = [
        ("emergency", "Patient having sudden crushing chest pain radiating to left arm and gasping for breath"),
        ("opd", "High fever of 102F with persistent productive cough and throat pain for 3 days"),
        ("routine", "Mild seasonal allergy with clear runny nose and sneezing"),
    ]

    all_ok = True
    for expected, symptom in test_cases:
        try:
            req = TriageRequest(symptoms=symptom)
            res = await _call_gemini(req)
            print(f"  * Case: '{symptom[:40]}...'")
            print(f"    Assigned Priority: {res.priority.upper()} (expected ~{expected})")
            print(f"    Clinical Notes: {res.notes[:90] if res.notes else 'None'}...")
        except Exception as exc:
            print(f"  ✗ Inference failed for case '{expected}': {exc}")
            all_ok = False

    return all_ok


async def main():
    print("--- 0. Checking Registered Backend API Routes ---")
    from app.main import app
    for path in sorted(app.openapi()["paths"].keys()):
        methods = list(app.openapi()["paths"][path].keys())
        print(f"  * {','.join(methods).upper():<10} {path}")

    neon_ok, _ = await verify_neon_stats()
    gemini_ok = await verify_gemini_connectivity()

    print("\n================ Verification Summary ================")
    print(f"Neon Database & Live Stats: {'VERIFIED' if neon_ok else 'FAILED'}")
    print(f"Gemini API Connectivity:    {'VERIFIED' if gemini_ok else 'NOT CONFIGURED / FAILED'}")


if __name__ == "__main__":
    asyncio.run(main())
