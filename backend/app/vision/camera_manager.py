"""Lightweight OpenCV webcam manager with YOLOv8n person detection."""

from __future__ import annotations

import base64
import threading
import time
from typing import Any

import cv2
import numpy as np

from app.vision.person_detector import annotate_frame, detect_persons


class CameraUnavailableError(RuntimeError):
    """Raised when no webcam can be opened or read."""


def _encode_jpeg_base64(frame_bgr: np.ndarray, quality: int = 80) -> str:
    ok, buffer = cv2.imencode(".jpg", frame_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError("Failed to encode frame as JPEG.")
    return base64.b64encode(buffer.tobytes()).decode("ascii")


def detect_from_base64_image(image_base64: str) -> dict[str, Any]:
    """Decode a base64 image (with optional data URL prefix) and detect persons."""
    raw_b64 = image_base64.split(",", 1)[1] if "," in image_base64 else image_base64
    try:
        image_bytes = base64.b64decode(raw_b64)
    except Exception as exc:
        raise ValueError(f"Invalid base64 image payload: {exc}") from exc

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame_bgr is None:
        raise ValueError("Could not decode image bytes.")

    frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    detections = detect_persons(frame_rgb)
    annotated = annotate_frame(frame_bgr, detections)
    return {
        "person_count": len(detections),
        "detections": detections,
        "annotated_image_base64": f"data:image/jpeg;base64,{_encode_jpeg_base64(annotated)}",
    }


class CameraManager:
    """Thread-safe OpenCV webcam capture manager with throttled YOLOv8n inference."""

    def __init__(self, frame_interval_sec: float = 0.2) -> None:
        self._lock = threading.Lock()
        self._cap: cv2.VideoCapture | None = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._camera_index = 0
        self._frame_interval_sec = frame_interval_sec
        self._latest_frame_base64: str | None = None
        self._latest_detections: list[dict[str, Any]] = []
        self._last_error: str | None = None

    def start(self, camera_index: int = 0) -> dict[str, Any]:
        """Open the webcam and start lightweight background person detection."""
        with self._lock:
            if self._running:
                return self._status_locked()

            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                cap.release()
                self._last_error = (
                    f"Camera {camera_index} is unavailable or could not be opened."
                )
                raise CameraUnavailableError(self._last_error)

            ok, frame_bgr = cap.read()
            if not ok or frame_bgr is None:
                cap.release()
                self._last_error = (
                    f"Camera {camera_index} opened but failed to return a video frame."
                )
                raise CameraUnavailableError(self._last_error)

            # Process initial frame immediately so first UI render has data.
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            detections = detect_persons(frame_rgb)
            annotated = annotate_frame(frame_bgr, detections)

            self._cap = cap
            self._camera_index = camera_index
            self._latest_detections = detections
            self._latest_frame_base64 = f"data:image/jpeg;base64,{_encode_jpeg_base64(annotated)}"
            self._last_error = None
            self._running = True

            self._thread = threading.Thread(
                target=self._capture_loop,
                name="medifront-vision-capture",
                daemon=True,
            )
            self._thread.start()
            return self._status_locked()

    def stop(self) -> dict[str, Any]:
        """Stop the capture loop and release the webcam."""
        thread_to_join: threading.Thread | None = None
        with self._lock:
            self._running = False
            thread_to_join = self._thread
            self._thread = None

        if thread_to_join and thread_to_join.is_alive():
            thread_to_join.join(timeout=2.0)

        with self._lock:
            if self._cap is not None:
                self._cap.release()
                self._cap = None
            return self._status_locked()

    def status(self) -> dict[str, Any]:
        """Return current camera status and latest detection summary."""
        with self._lock:
            return self._status_locked()

    def latest_frame(self) -> dict[str, Any]:
        """Return current camera status together with the latest annotated frame."""
        with self._lock:
            payload = self._status_locked()
            payload["frame_base64"] = self._latest_frame_base64
            return payload

    def _status_locked(self) -> dict[str, Any]:
        return {
            "running": self._running,
            "camera_index": self._camera_index,
            "person_count": len(self._latest_detections),
            "detections": list(self._latest_detections),
            "error": self._last_error,
        }

    def _capture_loop(self) -> None:
        while True:
            with self._lock:
                if not self._running or self._cap is None:
                    break
                cap = self._cap

            ok, frame_bgr = cap.read()
            if not ok or frame_bgr is None:
                with self._lock:
                    self._last_error = "Lost connection to webcam while reading frame."
                    self._running = False
                    if self._cap is not None:
                        self._cap.release()
                        self._cap = None
                break

            try:
                frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                detections = detect_persons(frame_rgb)
                annotated = annotate_frame(frame_bgr, detections)
                encoded = f"data:image/jpeg;base64,{_encode_jpeg_base64(annotated)}"
                with self._lock:
                    self._latest_detections = detections
                    self._latest_frame_base64 = encoded
                    self._last_error = None
            except Exception as exc:
                with self._lock:
                    self._last_error = f"Vision inference error: {exc}"

            time.sleep(self._frame_interval_sec)


camera_manager = CameraManager()
