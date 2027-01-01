from pathlib import Path
from time import monotonic_ns

import cv2
import mediapipe as mp
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_CANDIDATES = [
    PROJECT_ROOT / "ml" / "models" / "hand_landmarker.task",
    PROJECT_ROOT / ".venv-pilot" / "hand_landmarker.task",
]

GESTURE_LABELS = ("backward", "forward", "left", "right", "stop")
CLASS_TO_COMMAND = {
    "stop": "STOP",
    "backward": "BACKWARD",
    "forward": "FORWARD",
    "left": "LEFT",
    "right": "RIGHT",
    "neutral": "STOP",
}


def _resolve_model_path() -> Path:
    for candidate in MODEL_CANDIDATES:
        if candidate.exists():
            return candidate
    locations = "\n".join(f"  - {p}" for p in MODEL_CANDIDATES)
    raise FileNotFoundError(
        "MediaPipe hand landmarker model not found. Expected one of:\n"
        f"{locations}\n"
        "Download hand_landmarker.task and place it at ml/models/hand_landmarker.task."
    )


def _classify(landmarks: np.ndarray) -> str:
    """Rule-based gesture classification from 21 normalized hand landmarks.

    Uses the four non-thumb fingers. Each finger counts as extended when it is
    straight and its tip is farther from the wrist than its PIP joint.
    """
    extended = 0
    for base in (5, 9, 13, 17):
        mcp, pip, dip, tip = landmarks[base : base + 4]
        a = mcp - pip
        b = tip - pip
        denom = np.linalg.norm(a) * np.linalg.norm(b)
        if denom < 1e-6:
            return "neutral"
        straight = float(np.dot(a, b) / denom) < float(np.cos(np.deg2rad(150)))
        outward = float(np.linalg.norm(tip)) > float(np.linalg.norm(pip))
        if straight and outward:
            extended += 1
    return GESTURE_LABELS[extended]


class GestureInference:
    def __init__(self):
        model_path = _resolve_model_path()
        vision = mp.tasks.vision
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(model_path),
                delegate=mp.tasks.BaseOptions.Delegate.CPU,
            ),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._start_ns = monotonic_ns()
        self._last_timestamp_ms = -1

        print("GestureBot MediaPipe hand landmarker loaded successfully.")
        print(f"Model: {model_path}")
        print("Mode: VIDEO (CPU)")

    def _timestamp_ms(self) -> int:
        # MediaPipe VIDEO mode requires strictly increasing integer timestamps.
        ts = (monotonic_ns() - self._start_ns) // 1_000_000
        if ts <= self._last_timestamp_ms:
            ts = self._last_timestamp_ms + 1
        self._last_timestamp_ms = ts
        return int(ts)

    def predict(self, frame: np.ndarray) -> dict:
        """Accept an OpenCV BGR frame and return a gesture prediction."""
        if frame is None or frame.size == 0:
            raise ValueError("Received empty camera frame.")

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(mp_image, self._timestamp_ms())

        if not result.hand_landmarks:
            gesture = "neutral"
            confidence = 0.0
            top_predictions = [
                {"gesture": "neutral", "confidence": 0.0},
                {"gesture": "stop", "confidence": 0.0},
                {"gesture": "forward", "confidence": 0.0},
            ]
            return {
                "gesture": gesture,
                "confidence": confidence,
                "confidence_percent": 0.0,
                "command": CLASS_TO_COMMAND[gesture],
                "top_predictions": top_predictions,
                "landmarks": [],
            }

        hand = result.hand_landmarks[0]
        landmarks = [{"x": float(p.x), "y": float(p.y)} for p in hand]
        xyz = np.array([(p.x, p.y, p.z) for p in hand], dtype=np.float32)
        if xyz.shape != (21, 3) or not np.isfinite(xyz).all():
            gesture = "neutral"
            return {
                "gesture": gesture,
                "confidence": 0.0,
                "confidence_percent": 0.0,
                "command": CLASS_TO_COMMAND[gesture],
                "top_predictions": [
                    {"gesture": "neutral", "confidence": 0.0},
                    {"gesture": "stop", "confidence": 0.0},
                    {"gesture": "forward", "confidence": 0.0},
                ],
                "landmarks": [],
            }

        height, width = frame.shape[:2]
        points = (xyz - xyz[0]) * np.array([width, height, width], dtype=np.float32)
        scale = float(np.linalg.norm(points[9]))
        if scale < 1e-6:
            gesture = "neutral"
            return {
                "gesture": gesture,
                "confidence": 0.0,
                "confidence_percent": 0.0,
                "command": CLASS_TO_COMMAND[gesture],
                "top_predictions": [
                    {"gesture": "neutral", "confidence": 0.0},
                    {"gesture": "stop", "confidence": 0.0},
                    {"gesture": "forward", "confidence": 0.0},
                ],
                "landmarks": [],
            }

        normalized = (points / scale).astype(np.float32)
        gesture = _classify(normalized)

        # Rule-based classifier: report a high confidence for a valid detection.
        # The frontend stability filter still guards against flicker.
        confidence = 0.99
        scores = {label: 0.0 for label in (*GESTURE_LABELS, "neutral")}
        scores[gesture] = confidence
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        top_predictions = [
            {"gesture": name, "confidence": round(value * 100, 2)}
            for name, value in ranked[:3]
        ]

        return {
            "gesture": gesture,
            "confidence": confidence,
            "confidence_percent": round(confidence * 100, 2),
            "command": CLASS_TO_COMMAND[gesture],
            "top_predictions": top_predictions,
            "landmarks": landmarks,
        }

    def close(self):
        close = getattr(self._landmarker, "close", None)
        if callable(close):
            close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
