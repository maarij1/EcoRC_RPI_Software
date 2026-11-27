import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

TRAINING_DIR = Path(__file__).resolve().parents[1] / "training"
sys.path.insert(0, str(TRAINING_DIR))

import test_model


class PrintPredictionsTests(unittest.TestCase):
    def test_predicts_images_recursively_from_class_folders(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            test_dir = Path(temporary_directory) / "test"
            first_image = test_dir / "Battery" / "first.jpg"
            second_image = test_dir / "Keyboard" / "second.JPG"
            first_image.parent.mkdir(parents=True)
            second_image.parent.mkdir(parents=True)
            first_image.write_bytes(b"image")
            second_image.write_bytes(b"image")
            (test_dir / "readme.txt").write_text("not an image", encoding="utf-8")

            model = Mock()
            model.predict.return_value = iter(
                [
                    SimpleNamespace(path=str(first_image)),
                    SimpleNamespace(path=str(second_image)),
                ]
            )
            output = io.StringIO()

            with patch.object(test_model, "top_prediction", return_value=("Battery", 0.9)):
                with contextlib.redirect_stdout(output):
                    test_model.print_predictions(model, test_dir, 224)

            self.assertEqual(
                model.predict.call_args.kwargs["source"],
                [str(first_image), str(second_image)],
            )
            self.assertIn("first.jpg", output.getvalue())
            self.assertIn("second.JPG", output.getvalue())

    def test_raises_clear_error_when_no_images_exist(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            test_dir = Path(temporary_directory) / "test"
            test_dir.mkdir()
            model = Mock()

            with self.assertRaisesRegex(FileNotFoundError, "No supported images"):
                test_model.print_predictions(model, test_dir, 224)

            model.predict.assert_not_called()


if __name__ == "__main__":
    unittest.main()
