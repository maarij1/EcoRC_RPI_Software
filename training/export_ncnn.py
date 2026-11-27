"""Export the retained YOLOv8 classifier to NCNN without changing best.pt."""

import argparse
import sys
from pathlib import Path

from ultralytics import YOLO

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=config.CLASSIFIER_WEIGHTS_PATH)
    parser.add_argument("--imgsz", type=int, default=config.CLASSIFICATION_IMAGE_SIZE)
    args = parser.parse_args()

    weights_path = args.weights.resolve()
    if not weights_path.is_file():
        parser.error(f"Classifier weights not found: {weights_path}")
    if args.imgsz < 1:
        parser.error("--imgsz must be positive.")

    output_path = weights_path.with_name(f"{weights_path.stem}_ncnn_model")
    if output_path.exists():
        parser.error(f"Refusing to overwrite existing NCNN model: {output_path}")

    model = YOLO(str(weights_path))
    if model.task != "classify":
        parser.error(f"Expected a classification model; found task {model.task!r}.")

    exported_path = Path(model.export(format="ncnn", imgsz=args.imgsz))
    if not exported_path.exists():
        raise FileNotFoundError(f"NCNN export did not create its output: {exported_path}")
    print(f"NCNN classifier exported to: {exported_path}")
    print(f"The original classifier remains unchanged: {weights_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
