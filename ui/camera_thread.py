"""Background camera worker for QR login and waste classification."""

import time
from enum import Enum, auto

import cv2
from numpy import ndarray
from PySide6.QtCore import QObject, QThread, Signal

import config
from core.qr_scanner import QRScanner


class CameraScanMode(Enum):
    QR = auto()
    CLASSIFICATION = auto()


class CameraThread(QThread):
    account_id_found = Signal(str)
    classification_found = Signal(str, float)
    scan_failed = Signal(str)
    scan_timed_out = Signal()

    def __init__(
        self,
        mode: CameraScanMode = CameraScanMode.QR,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._mode = mode

    def run(self) -> None:
        try:
            camera = cv2.VideoCapture(config.CAMERA_DEVICE)
        except cv2.error as exc:
            self.scan_failed.emit(f"Could not initialize camera: {exc}")
            return
        try:
            try:
                if not camera.isOpened():
                    self.scan_failed.emit("Could not open the camera.")
                    return

                camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
                camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
                if self._mode is CameraScanMode.QR:
                    self._scan_qr(camera)
                else:
                    self._scan_classification(camera)
            except cv2.error as exc:
                self.scan_failed.emit(f"Camera operation failed: {exc}")
        finally:
            try:
                camera.release()
            except cv2.error as exc:
                self.scan_failed.emit(f"Could not release the camera: {exc}")

    def _scan_qr(self, camera: cv2.VideoCapture) -> None:
        try:
            scanner = QRScanner()
        except cv2.error as exc:
            self.scan_failed.emit(f"Could not initialize QR scanning: {exc}")
            return
        deadline = time.monotonic() + config.QR_TIMEOUT_SECONDS
        while not self.isInterruptionRequested():
            if time.monotonic() >= deadline:
                self.scan_timed_out.emit()
                return

            frame = self._read_frame(camera)
            if frame is None:
                return
            try:
                account_id = scanner.decode(frame)
            except cv2.error as exc:
                self.scan_failed.emit(f"QR scan failed: {exc}")
                return
            if account_id is not None:
                self.account_id_found.emit(account_id)
                return
            self.msleep(int(1000 / config.CAMERA_FPS))

    def _scan_classification(self, camera: cv2.VideoCapture) -> None:
        try:
            from core.classifier import WasteClassifier

            classifier = WasteClassifier()
        except (FileNotFoundError, ImportError, RuntimeError, OSError) as exc:
            self.scan_failed.emit(f"Could not load the classifier: {exc}")
            return

        deadline = time.monotonic() + config.CLASSIFICATION_SCAN_TIMEOUT_SECONDS
        while not self.isInterruptionRequested():
            if time.monotonic() >= deadline:
                self.scan_timed_out.emit()
                return

            frame = self._read_frame(camera)
            if frame is None:
                return
            try:
                prediction = classifier.classify(frame)
            except (RuntimeError, ValueError, OSError, cv2.error) as exc:
                self.scan_failed.emit(f"Classifier inference failed: {exc}")
                return
            if prediction is not None:
                self.classification_found.emit(*prediction)
                return
            self.msleep(int(1000 / config.CAMERA_FPS))

    def _read_frame(self, camera: cv2.VideoCapture) -> ndarray | None:
        try:
            received, frame = camera.read()
        except cv2.error as exc:
            self.scan_failed.emit(f"Camera read failed: {exc}")
            return None
        if not received or frame is None:
            self.scan_failed.emit("The camera stopped returning frames.")
            return None
        return frame
