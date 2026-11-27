"""On-screen keypad for entering the kiosk account ID."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import config


class AccountKeypad(QWidget):
    submitted = Signal(str)
    cancelled = Signal()
    activity = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(10)

        title = QLabel("Enter your 6-character account ID")
        title.setStyleSheet(f"font-size: {config.UI_BODY_FONT_SIZE}px; font-weight: bold;")
        layout.addWidget(title)

        self._entry = QLineEdit()
        self._entry.setReadOnly(True)
        self._entry.setMaxLength(config.ACCOUNT_ID_LENGTH)
        self._entry.setMinimumHeight(config.UI_BUTTON_HEIGHT)
        self._entry.setStyleSheet(f"font-size: {config.UI_BODY_FONT_SIZE}px;")
        layout.addWidget(self._entry)

        keys = QGridLayout()
        columns = 8
        for index, character in enumerate(sorted(config.ACCOUNT_ID_CHARACTERS)):
            button = QPushButton(character)
            button.setMinimumHeight(config.UI_BUTTON_HEIGHT)
            button.clicked.connect(lambda checked=False, value=character: self._append(value))
            keys.addWidget(button, index // columns, index % columns)
        layout.addLayout(keys)

        controls = QGridLayout()
        self._delete_button = QPushButton("Delete")
        self._clear_button = QPushButton("Clear")
        self._submit_button = QPushButton("Continue")
        self._back_button = QPushButton("Back")
        for column, button in enumerate((
            self._delete_button,
            self._clear_button,
            self._submit_button,
            self._back_button,
        )):
            button.setMinimumHeight(config.UI_BUTTON_HEIGHT)
            controls.addWidget(button, 0, column)
        layout.addLayout(controls)

        self._delete_button.clicked.connect(self._delete)
        self._clear_button.clicked.connect(self.clear)
        self._submit_button.clicked.connect(self._submit)
        self._back_button.clicked.connect(self.cancelled.emit)
        self._entry.textChanged.connect(self._update_submit)
        self._update_submit()

    def _append(self, character: str) -> None:
        self.activity.emit()
        if len(self._entry.text()) < config.ACCOUNT_ID_LENGTH:
            self._entry.setText(self._entry.text() + character)

    def _delete(self) -> None:
        self.activity.emit()
        self._entry.setText(self._entry.text()[:-1])

    def _submit(self) -> None:
        self.submitted.emit(self._entry.text())

    def clear(self) -> None:
        self.activity.emit()
        self._entry.clear()

    def _update_submit(self, _text: str = "") -> None:
        self._submit_button.setEnabled(len(self._entry.text()) == config.ACCOUNT_ID_LENGTH)
