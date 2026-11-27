"""Helpers for validating the supplied image-folder classification dataset."""

from pathlib import Path


IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


def validate_classification_dataset(
    dataset_root: Path,
    class_names: tuple[str, ...],
    splits: tuple[str, ...],
) -> None:
    if not dataset_root.is_dir():
        raise ValueError(f"Dataset directory not found: {dataset_root}")

    for split in splits:
        split_path = dataset_root / split
        if not split_path.is_dir():
            raise ValueError(f"Dataset split directory not found: {split_path}")

        actual_names = tuple(sorted(path.name for path in split_path.iterdir() if path.is_dir()))
        if actual_names != class_names:
            raise ValueError(
                f"Class folders in {split_path} do not match config.CLASS_NAMES. "
                f"Expected {class_names}; found {actual_names}."
            )

        for class_name in class_names:
            class_path = split_path / class_name
            if not any(
                image.is_file() and image.suffix.lower() in IMAGE_SUFFIXES
                for image in class_path.rglob("*")
            ):
                raise ValueError(f"No supported images found in {class_path}")
