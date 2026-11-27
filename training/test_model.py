"""Evaluate classifier accuracy and per-image predictions on the test split."""

import argparse
import sys
from pathlib import Path

import cv2
from ultralytics import YOLO
from ultralytics.engine.results import Results

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import config
from dataset_utils import IMAGE_SUFFIXES, validate_classification_dataset


def top_prediction(result: Results) -> tuple[str, float]:
    if result.probs is None:
        raise RuntimeError("The classifier returned no class probabilities.")
    label = result.names[result.probs.top1]
    confidence = float(result.probs.top1conf.item())
    return label, confidence


def print_predictions(model: YOLO, test_dir: Path, image_size: int) -> None:
    image_paths = sorted(
        path
        for path in test_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )
    if not image_paths:
        raise FileNotFoundError(f"No supported images found in {test_dir}")

    for result in model.predict(
        source=[str(path) for path in image_paths],
        imgsz=image_size,
        device="cpu",
        stream=True,
        verbose=False,
    ):
        label, confidence = top_prediction(result)
        print(f"{Path(result.path).name}: {label} confidence={confidence:.3f}")


def run_camera(model: YOLO, image_size: int) -> int:
    camera = cv2.VideoCapture(config.CAMERA_DEVICE)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
    if not camera.isOpened():
        print(f"ERROR: could not open camera {config.CAMERA_DEVICE}")
        return 1

    try:
        while True:
            received, frame = camera.read()
            if not received or frame is None:
                print("ERROR: camera opened but did not return a frame")
                return 1

            result = model.predict(
                source=frame,
                imgsz=image_size,
                device="cpu",
                verbose=False,
            )[0]
            label, confidence = top_prediction(result)
            print(f"camera: {label} confidence={confidence:.3f}")

            display_frame = frame.copy()
            cv2.putText(
                display_frame,
                f"{label} {confidence:.3f}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2,
            )
            cv2.imshow("EcoRC classifier - press q to quit", display_frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                return 0
    finally:
        camera.release()
        cv2.destroyAllWindows()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=config.ROOT_DIR / "models" / "best.pt")
    parser.add_argument("--data", type=Path, default=config.CLASSIFICATION_DATASET_DIR)
    parser.add_argument("--imgsz", type=int, default=config.CLASSIFICATION_IMAGE_SIZE)
    args = parser.parse_args()

    weights_path = args.weights.resolve()
    dataset_root = args.data.resolve()
    if not weights_path.is_file():
        parser.error(f"Model weights not found: {weights_path}")
    if args.imgsz < 1:
        parser.error("--imgsz must be positive.")
    try:
        validate_classification_dataset(dataset_root, config.CLASS_NAMES, ("val", "test"))
    except ValueError as exc:
        parser.error(str(exc))

    model = YOLO(str(weights_path))
    validation = model.val(data=str(dataset_root), split="val", imgsz=args.imgsz, device="cpu")
    test = model.val(data=str(dataset_root), split="test", imgsz=args.imgsz, device="cpu")
    print(f"Validation top-1 accuracy: {float(validation.top1):.4f}")
    print(f"Test top-1 accuracy: {float(test.top1):.4f}")
    print(f"Test top-5 accuracy: {float(test.top5):.4f}")

    print_predictions(model, dataset_root / "test", args.imgsz)
    print("Live camera test: press q in the camera window to finish.")
    return run_camera(model, args.imgsz)


if __name__ == "__main__":
    raise SystemExit(main())
