"""
Crowd detection module.

Primary path: YOLOv8 (ultralytics) person detection - most accurate.
Fallback path: OpenCV HOG + Linear SVM people detector - works fully offline,
no model weight download required, so the API keeps working even without
internet access to fetch YOLO weights.

Both paths return a plain integer person count consumed by the rest of the app.
"""
import io
import logging
from typing import Tuple

import numpy as np
from PIL import Image
import cv2

from app.config import settings

logger = logging.getLogger("crowd-detector")

_yolo_model = None
_yolo_load_attempted = False


def _try_load_yolo():
    """Lazily attempt to load YOLOv8. Only runs once per process."""
    global _yolo_model, _yolo_load_attempted
    if _yolo_load_attempted:
        return _yolo_model
    _yolo_load_attempted = True
    try:
        from ultralytics import YOLO
        _yolo_model = YOLO("yolov8n.pt")
        logger.info("YOLOv8 model loaded successfully.")
    except Exception as exc:  # noqa: BLE001
        logger.warning("YOLOv8 unavailable (%s). Falling back to HOG detector.", exc)
        _yolo_model = None
    return _yolo_model


def _detect_with_yolo(image: np.ndarray) -> int:
    model = _try_load_yolo()
    if model is None:
        return _detect_with_hog(image)
    results = model(image, classes=[0], verbose=False)  # class 0 = person
    count = 0
    for r in results:
        count += len(r.boxes)
    return count


def _detect_with_hog(image: np.ndarray) -> int:
    """OpenCV's built-in HOG + SVM pedestrian detector. Fully offline."""
    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    gray_resized = cv2.resize(image, (min(800, image.shape[1]), min(600, image.shape[0])))
    boxes, weights = hog.detectMultiScale(
        gray_resized, winStride=(8, 8), padding=(8, 8), scale=1.05
    )
    return len(boxes)


def classify_density(people: int, capacity: int = 500) -> Tuple[str, str, float]:
    """Return (density_label, risk_label, percent) given a people count and an
    assumed reference capacity for a single camera frame / gate view."""
    percent = min(100.0, round((people / capacity) * 100, 1)) if capacity else 0.0

    if percent < settings.LOW_THRESHOLD:
        density = "LOW"
    elif percent < settings.MEDIUM_THRESHOLD:
        density = "MEDIUM"
    else:
        density = "HIGH"

    if percent >= settings.ALERT_THRESHOLD:
        risk = "CRITICAL"
    elif percent >= settings.MEDIUM_THRESHOLD:
        risk = "HIGH"
    elif percent >= settings.LOW_THRESHOLD:
        risk = "MODERATE"
    else:
        risk = "LOW"

    return density, risk, percent


def detect_crowd_from_bytes(image_bytes: bytes, capacity: int = 500) -> dict:
    """Main entrypoint used by the API. Accepts raw image bytes, returns a
    dict with people count, density, risk and percent occupancy."""
    pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    np_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)

    people = _detect_with_yolo(np_image)
    density, risk, percent = classify_density(people, capacity)

    return {
        "people": int(people),
        "density": density,
        "risk": risk,
        "percent": percent,
    }
