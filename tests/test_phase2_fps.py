"""Five-minute camera and NCNN classifier throughput check for Raspberry Pi 5."""

import sys
import time
from pathlib import Path

import cv2

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import config
from core.classifier import WasteClassifier


def run_benchmark(classifier: WasteClassifier) -> int:
    camera = cv2.VideoCapture(config.CAMERA_DEVICE)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
    if not camera.isOpened():
        print(f"FAIL: could not open camera {config.CAMERA_DEVICE}")
        return 1

    frames = 0
    started_at = time.perf_counter()
    next_report_at = started_at + config.CLASSIFICATION_FPS_REPORT_INTERVAL_SECONDS
    try:
        while time.perf_counter() - started_at < config.CLASSIFICATION_FPS_TEST_SECONDS:
            received, frame = camera.read()
            if not received or frame is None:
                print("FAIL: camera stopped returning frames during the benchmark")
                return 1

            classifier.classify(frame)
            frames += 1
            now = time.perf_counter()
            if now >= next_report_at:
                elapsed = now - started_at
                print(f"Progress: {elapsed:.0f}s, average {frames / elapsed:.2f} FPS")
                next_report_at += config.CLASSIFICATION_FPS_REPORT_INTERVAL_SECONDS
    finally:
        camera.release()

    elapsed = time.perf_counter() - started_at
    average_fps = frames / elapsed
    print(f"Average camera + classifier throughput: {average_fps:.2f} FPS over {elapsed:.0f}s")
    if average_fps < config.MINIMUM_CLASSIFICATION_FPS:
        print(f"FAIL: target is at least {config.MINIMUM_CLASSIFICATION_FPS:.1f} FPS")
        return 2
    print(f"PASS: target of {config.MINIMUM_CLASSIFICATION_FPS:.1f} FPS was met")
    return 0


def main() -> int:
    classifier = WasteClassifier()
    return run_benchmark(classifier)


if __name__ == "__main__":
    raise SystemExit(main())
