"""Reusable Qt Widgets screens for the kiosk."""

from collections.abc import Sequence
import logging

import cv2
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

import config

LOGGER = logging.getLogger(__name__)


def create_screen(
    title: str,
    message: str,
    actions: Sequence[tuple[str, str]],
) -> tuple[QWidget, dict[str, QPushButton], QLabel]:
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(36, 24, 36, 24)
    layout.setSpacing(16)

    heading = QLabel(title)
    heading.setWordWrap(True)
    heading.setStyleSheet(f"font-size: {config.UI_TITLE_FONT_SIZE}px; font-weight: bold;")
    layout.addWidget(heading)

    message_label = QLabel(message)
    message_label.setWordWrap(True)
    message_label.setStyleSheet(f"font-size: {config.UI_BODY_FONT_SIZE}px;")
    layout.addWidget(message_label)

    action_layout = QGridLayout()
    buttons: dict[str, QPushButton] = {}
    columns = 2 if len(actions) > 4 else 1
    for index, (action_id, label) in enumerate(actions):
        button = QPushButton(label)
        button.setMinimumHeight(config.UI_BUTTON_HEIGHT)
        action_layout.addWidget(button, index // columns, index % columns)
        buttons[action_id] = button
    layout.addLayout(action_layout)
    layout.addStretch(1)
    return page, buttons, message_label


class PickupConfirmScreen(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 24, 36, 24)
        layout.setSpacing(16)

        title = QLabel("Confirm pickup request")
        title.setStyleSheet(f"font-size: {config.UI_TITLE_FONT_SIZE}px; font-weight: bold;")
        layout.addWidget(title)

        self.item_label = QLabel()
        self.item_label.setStyleSheet(f"font-size: {config.UI_BODY_FONT_SIZE}px;")
        layout.addWidget(self.item_label)

        self.quantity = QSpinBox()
        self.quantity.setRange(config.PICKUP_MIN_QUANTITY, config.PICKUP_MAX_QUANTITY)
        self.quantity.setValue(config.PICKUP_DEFAULT_QUANTITY)
        self.quantity.setPrefix("Quantity: ")
        self.quantity.setMinimumHeight(config.UI_BUTTON_HEIGHT)
        layout.addWidget(self.quantity)

        self.confirm_button = QPushButton("Submit request")
        self.confirm_button.setMinimumHeight(config.UI_BUTTON_HEIGHT)
        self.back_button = QPushButton("Back")
        self.back_button.setMinimumHeight(config.UI_BUTTON_HEIGHT)
        layout.addWidget(self.confirm_button)
        layout.addWidget(self.back_button)
        layout.addStretch(1)

    def set_item(self, item_type: str) -> None:
        self.item_label.setText(f"Selected item: {item_type}")


class ThankYouScreen(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 24, 36, 24)
        layout.setSpacing(16)

        title = QLabel("Thank you")
        title.setStyleSheet(f"font-size: {config.UI_TITLE_FONT_SIZE}px; font-weight: bold;")
        layout.addWidget(title)

        self.message_label = QLabel()
        self.message_label.setWordWrap(True)
        self.message_label.setStyleSheet(f"font-size: {config.UI_BODY_FONT_SIZE}px;")
        layout.addWidget(self.message_label)

        self.qr_label = QLabel()
        self.qr_label.setFixedSize(config.QR_DISPLAY_SIZE, config.QR_DISPLAY_SIZE)
        layout.addWidget(self.qr_label)

        self.done_button = QPushButton("Done")
        self.done_button.setMinimumHeight(config.UI_BUTTON_HEIGHT)
        layout.addWidget(self.done_button)
        layout.addStretch(1)

    def set_content(self, account_id: str, message: str) -> bool:
        self.message_label.setText(message)
        try:
            qr = cv2.QRCodeEncoder_create().encode(account_id)
            qr = cv2.copyMakeBorder(
                qr,
                config.QR_BORDER_MODULES,
                config.QR_BORDER_MODULES,
                config.QR_BORDER_MODULES,
                config.QR_BORDER_MODULES,
                cv2.BORDER_CONSTANT,
                value=255,
            )
            image = QImage(
                qr.data,
                qr.shape[1],
                qr.shape[0],
                qr.strides[0],
                QImage.Format.Format_Grayscale8,
            ).copy()
            pixmap = QPixmap.fromImage(image).scaled(
                config.QR_DISPLAY_SIZE,
                config.QR_DISPLAY_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
        except (AttributeError, cv2.error):
            LOGGER.exception("Could not create the account QR code.")
            self.qr_label.clear()
            return False
        self.qr_label.setPixmap(pixmap)
        return True
