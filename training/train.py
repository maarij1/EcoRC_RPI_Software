"""Train the EcoRC YOLOv8n classifier on the local PC CPU."""

import argparse
import sys
from pathlib import Path

from ultralytics import YOLO

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import config
from dataset_utils import validate_classification_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=config.CLASSIFICATION_DATASET_DIR)
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--imgsz", type=int, default=config.CLASSIFICATION_IMAGE_SIZE)
    parser.add_argument("--project", type=Path, default=Path(__file__).with_name("runs"))
    parser.add_argument("--name", default="ecorc-yolov8n-cls")
    args = parser.parse_args()

    if not 50 <= args.epochs <= 100:
        parser.error("--epochs must be between 50 and 100.")
    if args.batch < 1 or args.imgsz < 1:
        parser.error("--batch and --imgsz must be positive.")

    dataset_root = args.data.resolve()
    try:
        validate_classification_dataset(dataset_root, config.CLASS_NAMES, ("train", "val", "test"))
    except ValueError as exc:
        parser.error(str(exc))

    project_dir = args.project.resolve()
    run_dir = project_dir / args.name
    if run_dir.exists():
        parser.error(f"Training output already exists: {run_dir}; choose a new --name.")

    model = YOLO("yolov8n-cls.pt")
    model.train(
        data=str(dataset_root),
        imgsz=args.imgsz,
        epochs=args.epochs,
        batch=args.batch,
        device="cpu",
        project=str(project_dir),
        name=args.name,
    )

    best_weights = run_dir / "weights" / "best.pt"
    if not best_weights.is_file():
        raise FileNotFoundError(f"Training did not produce the expected weights: {best_weights}")

    best_model = YOLO(str(best_weights))
    metrics = best_model.val(data=str(dataset_root), split="val", imgsz=args.imgsz, device="cpu")
    top1 = float(metrics.top1)
    top5 = float(metrics.top5)
    print(f"Validation top-1 accuracy: {top1:.4f}")
    print(f"Validation top-5 accuracy: {top5:.4f}")
    print(f"Best weights: {best_weights}")

    if top1 < 0.80:
        print("TARGET NOT MET: top-1 accuracy is below 0.80; improve the dataset and retrain.")
        return 2
    print("TARGET MET: validation top-1 accuracy is at least 0.80.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
