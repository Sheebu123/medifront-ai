import base64
import pathlib
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_profile
from app.main import app
from app.schemas.auth import Profile, UserRole
from app.vision.camera_manager import CameraUnavailableError


def _dummy_profile() -> Profile:
    return Profile(
        id=uuid4(),
        full_name="Receptionist Demo",
        role=UserRole.RECEPTIONIST,
        phone=None,
        created_at=datetime.now(timezone.utc),
    )


class VisionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        app.dependency_overrides[get_current_profile] = _dummy_profile
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_vision_requires_authentication(self) -> None:
        app.dependency_overrides.clear()
        response = self.client.get("/api/v1/vision/status")
        self.assertEqual(response.status_code, 401)

    def test_start_camera_returns_503_when_unavailable(self) -> None:
        with patch(
            "app.api.vision.camera_manager.start",
            side_effect=CameraUnavailableError("Camera 0 is unavailable"),
        ):
            response = self.client.post("/api/v1/vision/start")
        self.assertEqual(response.status_code, 503)
        self.assertIn("unavailable", response.json()["detail"].lower())

    def test_start_and_stop_camera_success(self) -> None:
        running_state = {
            "running": True,
            "camera_index": 0,
            "person_count": 2,
            "detections": [
                {"label": "person", "confidence": 0.91, "box_xyxy": [10, 20, 100, 220]},
                {"label": "person", "confidence": 0.85, "box_xyxy": [150, 30, 240, 230]},
            ],
            "error": None,
        }
        stopped_state = {
            "running": False,
            "camera_index": 0,
            "person_count": 2,
            "detections": running_state["detections"],
            "error": None,
        }
        with patch("app.api.vision.camera_manager.start", return_value=running_state):
            start_resp = self.client.post("/api/v1/vision/start")
        self.assertEqual(start_resp.status_code, 200)
        self.assertTrue(start_resp.json()["running"])
        self.assertEqual(start_resp.json()["person_count"], 2)

        with patch("app.api.vision.camera_manager.stop", return_value=stopped_state):
            stop_resp = self.client.post("/api/v1/vision/stop")
        self.assertEqual(stop_resp.status_code, 200)
        self.assertFalse(stop_resp.json()["running"])

    def test_detect_image_endpoint_runs_yolo_and_returns_annotated_frame(self) -> None:
        img_path = pathlib.Path(__file__).resolve().parents[1] / "test_person.jpg"
        if not img_path.is_file():
            img_path = (
                pathlib.Path(__file__).resolve().parents[2]
                / "frontend"
                / "public"
                / "placeholder-user.jpg"
            )
        encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
        response = self.client.post(
            "/api/v1/vision/detect-image",
            json={"image_base64": f"data:image/jpeg;base64,{encoded}"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("person_count", data)
        self.assertIn("detections", data)
        self.assertTrue(data["annotated_image_base64"].startswith("data:image/jpeg;base64,"))


if __name__ == "__main__":
    unittest.main()
