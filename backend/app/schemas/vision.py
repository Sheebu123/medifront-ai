"""Pydantic schemas for the Vision Monitor API."""

from pydantic import BaseModel, Field


class DetectionItem(BaseModel):
    """Single detected person bounding box."""

    label: str
    confidence: float
    box_xyxy: list[int]


class VisionStatusResponse(BaseModel):
    """Current camera and person detection status."""

    running: bool
    camera_index: int
    person_count: int
    detections: list[DetectionItem] = Field(default_factory=list)
    error: str | None = None


class VisionFrameResponse(VisionStatusResponse):
    """Latest annotated webcam frame with person detections."""

    frame_base64: str | None = None


class VisionImageRequest(BaseModel):
    """Base64-encoded image payload for single-frame person detection."""

    image_base64: str = Field(min_length=1)


class VisionImageResponse(BaseModel):
    """Detection result and annotated JPEG for a single uploaded image."""

    person_count: int
    detections: list[DetectionItem] = Field(default_factory=list)
    annotated_image_base64: str
