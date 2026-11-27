"""On-Pi OpenCV camera check for Phase 0."""

import sys

import cv2

sys.path.insert(0, str(__file__).rsplit("tests", 1)[0])

import config


def main() -> int:
    camera = cv2.VideoCapture(config.CAMERA_DEVICE)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)

    if not camera.isOpened():
        print("FAIL: camera could not be opened")
        return 1

    opened, frame = camera.read()
    camera.release()

    if not opened or frame is None:
        print("FAIL: camera opened but no frame was received")
        return 1

    height, width = frame.shape[:2]
    print(f"PASS: camera opened and returned a {width}x{height} frame")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
