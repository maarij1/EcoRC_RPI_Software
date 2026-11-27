
"""EcoRC Raspberry Pi kiosk entry point."""

import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtWidgets import QApplication

import config
from ui.main_window import MainWindow

LOGGER = logging.getLogger(__name__)


def configure_logging() -> None:
    try:
        config.LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            config.LOG_DIRECTORY / config.LOG_FILE_NAME,
            maxBytes=config.LOG_MAX_BYTES,
            backupCount=config.LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
    except OSError:
        logging.basicConfig(level=config.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
        LOGGER.exception("File logging is unavailable; continuing with console logging.")
        return

    logging.basicConfig(
        level=config.LOG_LEVEL,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=(file_handler, logging.StreamHandler()),
    )


def main() -> int:
    configure_logging()
    app = QApplication(sys.argv)

    window = MainWindow()
    if config.FULLSCREEN:
        window.showFullScreen()
    else:
        window.resize(800, 480)
        window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
