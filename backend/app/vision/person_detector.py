import threading
import numpy as np
from pathlib import Path
from typing import List, Dict, Union, Optional
import cv2

_model: Optional["YOLO"] = None
_model_lock = threading.Lock()

def _load_model() -> "YOLO":
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from ultralytics import YOLO
                _model = YOLO("yolov8n.pt")
    return _model

def detect_persons(
    image: Union[str, Path, np.ndarray], 
    conf_threshold: float = 0.25
) -> List[Dict]:
    """Run person detection on an image (Path, str, or RGB NumPy array)."""
    model = _load_model()
    
    # Ultralytics expects BGR for NumPy arrays; convert if RGB is passed
    if isinstance(image, np.ndarray):
        image = image[..., ::-1]

    # Filter class 0 (person) natively and silence console logs
    results = model(image, classes=[0], conf=conf_threshold, verbose=False)
    
    detections: List[Dict] = []
    for r in results:
        for box in r.boxes:
            detections.append({
                "label": "person",
                "confidence": float(box.conf[0]),
                "box_xyxy": [int(v) for v in box.xyxy[0].tolist()],
            })
    return detections



def annotate_frame(frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
    """Draw person bounding boxes and confidence labels onto a BGR frame."""
    annotated = frame.copy()
    for det in detections:
        x1, y1, x2, y2 = det["box_xyxy"]
        conf = det["confidence"]
        label = f"{det['label']} {conf:.2f}"

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color=(0, 255, 0), thickness=2)

        (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
        label_top = max(0, y1 - text_h - 8)
        cv2.rectangle(annotated, (x1, label_top), (x1 + text_w, label_top + text_h + 8), (0, 255, 0), -1)

        cv2.putText(
            annotated,
            label,
            (x1, label_top + text_h + 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            fontScale=0.6,
            color=(0, 0, 0),
            thickness=1,
            lineType=cv2.LINE_AA,
        )
    return annotated


def draw_detections(
    image_path: Union[str, Path], 
    detections: List[Dict], 
    output_path: Union[str, Path] = "output.jpg"
) -> None:
    """Read an image from disk, draw bounding boxes, and save the output."""
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not load image at {image_path}")

    annotated = annotate_frame(img, detections)
    cv2.imwrite(str(output_path), annotated)