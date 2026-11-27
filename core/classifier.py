"""NCNN-backed, confidence-gated classifier for the EcoRC camera."""

from pathlib import Path

import numpy as np
from ultralytics import YOLO

import config


class WasteClassifier:
    def __init__(self, model_path: Path = config.YOLO_MODEL_PATH) -> None:
        if not model_path.exists():
            raise FileNotFoundError(f"NCNN classifier not found: {model_path}")
        self._model = YOLO(str(model_path))
        self.reset()

    def classify(self, frame: np.ndarray) -> tuple[str, float] | None:
        if frame.size == 0:
            raise ValueError("Cannot classify an empty camera frame.")

        result = self._model.predict(
            source=frame,
            imgsz=config.CLASSIFICATION_IMAGE_SIZE,
            device="cpu",
            verbose=False,
        )[0]
        if result.probs is None:
            raise RuntimeError("The classifier returned no class probabilities.")

        label = result.names[result.probs.top1]
        confidence = float(result.probs.top1conf.item())
        if confidence < config.CONFIDENCE_THRESHOLD:
            self.reset()
            return None

        if label == self._candidate_label:
            self._candidate_frames += 1
        else:
            self._candidate_label = label
            self._candidate_frames = 1

        if self._candidate_frames < config.CONSECUTIVE_CLASSIFICATION_FRAMES:
            return None
        return label, confidence

    def reset(self) -> None:
        self._candidate_label: str | None = None
        self._candidate_frames = 0
