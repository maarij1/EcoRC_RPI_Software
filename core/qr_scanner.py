"""Decode plain-text account IDs from QR code camera frames."""

import cv2
import numpy as np


class QRScanner:
    def __init__(self) -> None:
        self._detector = cv2.QRCodeDetector()

    def decode(self, frame: np.ndarray) -> str | None:
        value, _, _ = self._detector.detectAndDecode(frame)
        decoded = value.strip()
        return decoded or None
