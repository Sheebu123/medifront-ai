"""Tests for stats and Gemini triage endpoints and services."""

import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from app.api.dependencies import get_authenticated_user, get_current_profile
from app.db.session import get_db_session
from app.main import app
from app.models.profile import ProfileModel
from app.schemas.auth import AuthenticatedUser, Profile, UserRole
from app.schemas.stats import StatsResponse
from app.schemas.triage import TriageRequest, TriageResponse
from app.services.triage import _call_gemini


async def asgi_request(
    method: str,
    path: str,
    headers: list[tuple[bytes, bytes]] | None = None,
    body: bytes = b"",
) -> tuple[int, dict]:
    """Call an ASGI app directly and return status code and JSON payload."""
    messages: list[dict] = []
    request_sent = False

    async def receive() -> dict:
        nonlocal request_sent
        if not request_sent:
            request_sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        messages.append(message)

    req_headers = [(b"host", b"testserver"), (b"accept", b"application/json")]
    if headers:
        req_headers.extend(headers)

    await app(
        {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "root_path": "",
            "headers": req_headers,
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
            "state": {},
        },
        receive,
        send,
    )

    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    raw_body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    return status, payload


class StatsEndpointTests(unittest.IsolatedAsyncioTestCase):
    async def test_stats_requires_authentication(self) -> None:
        status, payload = await asgi_request("GET", "/api/v1/stats")
        self.assertEqual(status, 401)
        self.assertIn("bearer token", payload.get("detail", "").lower())

    @patch("app.api.stats.get_stats")
    async def test_stats_returns_counts_for_authenticated_user(
        self,
        mock_get_stats: AsyncMock,
    ) -> None:
        from uuid import uuid4

        user_id = uuid4()
        dummy_user = AuthenticatedUser(user_id=user_id)
        dummy_profile = Profile(id=user_id, role=UserRole.PATIENT, full_name="Test Patient", phone=None)
        mock_get_stats.return_value = StatsResponse(patients=10, doctors=4, appointments=7)

        app.dependency_overrides[get_authenticated_user] = lambda: dummy_user
        app.dependency_overrides[get_current_profile] = lambda: dummy_profile
        app.dependency_overrides[get_db_session] = lambda: AsyncMock()

        try:
            status, payload = await asgi_request("GET", "/api/v1/stats")
            self.assertEqual(status, 200)
            self.assertEqual(payload["patients"], 10)
            self.assertEqual(payload["doctors"], 4)
            self.assertEqual(payload["appointments"], 7)
        finally:
            app.dependency_overrides.clear()


class TriageServiceAndEndpointTests(unittest.IsolatedAsyncioTestCase):
    async def test_triage_requires_authentication(self) -> None:
        status, payload = await asgi_request(
            "POST",
            "/api/v1/triage",
            headers=[(b"content-type", b"application/json")],
            body=json.dumps({"symptoms": "Severe headache"}).encode("utf-8"),
        )
        self.assertEqual(status, 401)

    async def test_call_gemini_raises_without_api_key(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                await _call_gemini(TriageRequest(symptoms="Chest pain"))
            self.assertIn("GEMINI_API_KEY not set", str(ctx.exception))

    @patch("httpx.AsyncClient.post")
    async def test_call_gemini_parses_emergency_priority(self, mock_post: AsyncMock) -> None:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json = MagicMock(return_value={
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps({
                                    "priority": "emergency",
                                    "notes": "Severe chest pain radiating to arm indicates potential acute coronary syndrome. Immediate evaluation required."
                                })
                            }
                        ]
                    }
                }
            ]
        })
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
            result = await _call_gemini(TriageRequest(symptoms="Chest pain radiating to left arm"))
            self.assertEqual(result.priority, "emergency")
            self.assertIn("Immediate evaluation required", result.notes or "")

    @patch("httpx.AsyncClient.post")
    async def test_call_gemini_parses_opd_priority(self, mock_post: AsyncMock) -> None:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json = MagicMock(return_value={
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps({
                                    "priority": "opd",
                                    "notes": "Persistent high fever and cough for 3 days warrants outpatient physician evaluation."
                                })
                            }
                        ]
                    }
                }
            ]
        })
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
            result = await _call_gemini(TriageRequest(symptoms="Persistent fever of 102F and productive cough"))
            self.assertEqual(result.priority, "opd")

    @patch("httpx.AsyncClient.post")
    async def test_call_gemini_parses_routine_priority(self, mock_post: AsyncMock) -> None:
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.json = MagicMock(return_value={
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps({
                                    "priority": "routine",
                                    "notes": "Mild seasonal runny nose without red flag symptoms can be managed with routine care."
                                })
                            }
                        ]
                    }
                }
            ]
        })
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
            result = await _call_gemini(TriageRequest(symptoms="Mild runny nose and sneezing"))
            self.assertEqual(result.priority, "routine")


if __name__ == "__main__":
    unittest.main()
