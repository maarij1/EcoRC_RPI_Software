"""Qt Widgets state flow for the EcoRC kiosk."""

import logging

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

import config
from gpiozero.exc import GPIOZeroError
from core.api_client import ApiClient, Choice, DepositResult, LoginResult, PickupResult
from core.states import KioskState
from hardware.leds import leds_off, leds_on
from hardware.sensors import is_bin_full
from hardware.servo import close_flap, open_flap
from ui.camera_thread import CameraScanMode, CameraThread
from ui.deposit_worker import DepositWorker
from ui.keypad import AccountKeypad
from ui.login_worker import LoginWorker
from ui.pickup_worker import PickupWorker
from ui.screens import PickupConfirmScreen, ThankYouScreen, create_screen
from ui.status_worker import StatusWorker

LOGGER = logging.getLogger(__name__)


class MainWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("EcoRC Kiosk")
        self._api_client = ApiClient()
        self._stack = QStackedWidget()
        self._pages: dict[KioskState, QWidget] = {}
        self._buttons: dict[KioskState, dict[str, QPushButton]] = {}
        self._messages: dict[KioskState, QLabel] = {}
        self._pickup_confirmation = PickupConfirmScreen()
        self._thank_you_screen = ThankYouScreen()
        self._keypad = AccountKeypad()
        self._camera_thread: CameraThread | None = None
        self._login_worker: LoginWorker | None = None
        self._deposit_worker: DepositWorker | None = None
        self._pickup_worker: PickupWorker | None = None
        self._status_worker: StatusWorker | None = None
        self._pending_account_id: str | None = None
        self._active_account_id: str | None = None
        self._selected_waste_type: str | None = None
        self._selected_pickup_item: str | None = None
        self._bin_full = False
        self._deposit_choice: Choice | None = None
        self._error_return_state = KioskState.READY
        self._failed_login_attempts = 0
        self._lockout_seconds_remaining = 0
        self._lockout_timer = QTimer(self)
        self._lockout_timer.setInterval(1000)
        self._lockout_timer.timeout.connect(self._tick_login_lockout)
        self._error_timer = QTimer(self)
        self._error_timer.setSingleShot(True)
        self._error_timer.timeout.connect(self._error_timeout)
        self._watchdog_timer = QTimer(self)
        self._watchdog_timer.setSingleShot(True)
        self._watchdog_timer.timeout.connect(self._watchdog_timeout)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._stack)
        self._create_screens()
        self._connect_screens()
        try:
            leds_on()
            close_flap()
        except (GPIOZeroError, OSError, RuntimeError):
            LOGGER.exception("Could not initialize the kiosk hardware.")
            self._show_error("Kiosk hardware could not be initialized.", KioskState.READY)
        else:
            self.set_state(KioskState.READY)

    def set_state(self, state: KioskState, message: str | None = None) -> None:
        if state not in self._pages:
            raise ValueError(f"No screen is registered for state {state.name}.")
        if message is not None and state in self._messages:
            self._messages[state].setText(message)
        self._stack.setCurrentWidget(self._pages[state])
        self._watchdog_timer.start(config.WATCHDOG_SECONDS * 1000)

    @property
    def account_id(self) -> str | None:
        return self._active_account_id

    def _add_screen(
        self,
        state: KioskState,
        title: str,
        message: str,
        actions: tuple[tuple[str, str], ...],
    ) -> None:
        page, buttons, message_label = create_screen(title, message, actions)
        self._pages[state] = page
        self._buttons[state] = buttons
        self._messages[state] = message_label
        self._stack.addWidget(page)

    def _create_screens(self) -> None:
        self._create_entry_screens()
        self._create_login_screens()
        self._create_main_menu_screen()
        self._create_classification_screens()
        self._create_deposit_screens()
        self._create_pickup_screens()
        self._create_thank_you_screen()
        self._create_error_screen()

    def _create_entry_screens(self) -> None:
        self._add_screen(
            KioskState.READY,
            "EcoRC Kiosk",
            "Welcome. Press Start to begin.",
            (("start", "Start"), ("exit", "Exit")),
        )
        self._add_screen(KioskState.CHECK_SPACE, "Checking bin", "Please wait.", ())
        self._add_screen(
            KioskState.INSTRUCTION,
            "Before you begin",
            "Prepare your e-waste item, then continue to login.",
            (("continue", "Continue"), ("back", "Back")),
        )

    def _create_login_screens(self) -> None:
        self._add_screen(
            KioskState.LOGIN_CHOICE,
            "Login",
            "Choose how to log in to your account.",
            (
                ("scan_qr", "Scan QR"),
                ("enter_id", "Enter ID"),
                ("back", "Back"),
            ),
        )
        self._add_screen(
            KioskState.QR_SCANNING,
            "Scan your account QR",
            "Hold your account QR code in front of the camera.",
            (("cancel", "Cancel"),),
        )
        self._pages[KioskState.ID_ENTRY] = self._keypad
        self._stack.addWidget(self._keypad)
        self._add_screen(KioskState.LOGIN_PENDING, "Checking account", "Please wait.", ())
        self._add_screen(KioskState.LOGIN_LOCKOUT, "Login temporarily locked", "", ())
        self._add_screen(KioskState.WELCOME, "Welcome", "", (("continue", "Continue"),))

    def _create_main_menu_screen(self) -> None:
        self._add_screen(
            KioskState.MAIN_MENU,
            "Main menu",
            "Choose what you would like to do.",
            (
                ("drop", "Drop e-waste"),
                ("pickup", "Request pickup"),
                ("start_over", "Start over"),
            ),
        )

    def _create_classification_screens(self) -> None:
        self._add_screen(
            KioskState.WASTE_SELECT,
            "Select item type",
            "Choose the item type, then hold it centered in the camera view. "
            "The classifier reads the full frame, not just the item.",
            tuple((f"class_{index}", name) for index, name in enumerate(config.CLASS_NAMES))
            + (("menu", "Back to menu"),),
        )
        self._add_screen(
            KioskState.WASTE_SCAN,
            "Classifying item",
            "Hold the selected item clearly in front of the camera.",
            (("cancel", "Cancel"),),
        )
        self._add_screen(
            KioskState.WASTE_MATCHED,
            "Item matched",
            "",
            (("open_flap", "Open flap"), ("menu", "Back to menu")),
        )
        self._add_screen(KioskState.OPEN_FLAP, "Drop the item", "", ())
        self._add_screen(
            KioskState.DROP_COMPLETE,
            "Drop window closed",
            "Continue to choose what happens to the reward.",
            (("continue", "Continue"),),
        )

    def _create_deposit_screens(self) -> None:
        self._add_screen(
            KioskState.REWARD_CHOICE,
            "Choose what happens to the reward",
            "Donate the item or add the server-calculated points to your account.",
            (("donate", "Donate"), ("account", "Add to Account")),
        )
        self._add_screen(KioskState.DEPOSIT_PENDING, "Recording deposit", "Please wait.", ())

    def _create_thank_you_screen(self) -> None:
        self._pages[KioskState.THANK_YOU] = self._thank_you_screen
        self._buttons[KioskState.THANK_YOU] = {"done": self._thank_you_screen.done_button}
        self._messages[KioskState.THANK_YOU] = self._thank_you_screen.message_label
        self._stack.addWidget(self._thank_you_screen)

    def _create_pickup_screens(self) -> None:
        self._add_screen(
            KioskState.PICKUP_SELECT,
            "Request a pickup",
            "Choose a large item for pickup.",
            tuple((f"item_{index}", item) for index, item in enumerate(config.PICKUP_ITEM_TYPES))
            + (("menu", "Back to menu"),),
        )
        self._pages[KioskState.PICKUP_CONFIRM] = self._pickup_confirmation
        self._stack.addWidget(self._pickup_confirmation)
        self._add_screen(KioskState.PICKUP_PENDING, "Submitting pickup", "Please wait.", ())
        self._add_screen(
            KioskState.PICKUP_DONE,
            "Pickup requested",
            "",
            (("done", "Done"),),
        )

    def _create_error_screen(self) -> None:
        self._add_screen(
            KioskState.ERROR,
            "Something went wrong",
            "The kiosk could not complete that action.",
            (("retry_login", "Back to login"), ("start_over", "Return to start")),
        )

    def _connect_screens(self) -> None:
        self._buttons[KioskState.READY]["start"].clicked.connect(
            self._start_session
        )
        self._buttons[KioskState.READY]["exit"].clicked.connect(self.close)
        self._buttons[KioskState.INSTRUCTION]["continue"].clicked.connect(
            lambda: self.set_state(KioskState.LOGIN_CHOICE)
        )
        self._buttons[KioskState.INSTRUCTION]["back"].clicked.connect(
            lambda: self.set_state(KioskState.READY)
        )
        self._connect_login_actions()
        self._connect_menu_actions()
        self._connect_pickup_actions()
        self._connect_account_entry()

    def _start_session(self, _checked: bool = False) -> None:
        self.set_state(KioskState.CHECK_SPACE)
        QTimer.singleShot(0, self._check_bin_space)

    def _check_bin_space(self) -> None:
        self._bin_full = is_bin_full()
        worker = StatusWorker(self._api_client, self._bin_full)
        self._status_worker = worker
        worker.status_reported.connect(self._on_status_reported)
        worker.status_failed.connect(self._on_status_failed)
        worker.finished.connect(self._clear_status_worker)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _clear_status_worker(self) -> None:
        self._status_worker = None

    def _on_status_reported(self, bin_full: bool) -> None:
        self._bin_full = bin_full
        self.set_state(KioskState.INSTRUCTION)

    def _on_status_failed(self, message: str) -> None:
        LOGGER.warning("Could not report bin status: %s", message)
        self._show_error(
            "Could not check the bin status. Check the network and try again.",
            KioskState.READY,
        )

    def _show_main_menu(self, _checked: bool = False) -> None:
        drop_button = self._buttons[KioskState.MAIN_MENU]["drop"]
        drop_button.setEnabled(not self._bin_full)
        message = (
            "Bin full. Drop e-waste is unavailable; pickup requests are still available."
            if self._bin_full
            else "Choose what you would like to do."
        )
        self._messages[KioskState.MAIN_MENU].setText(message)
        self.set_state(KioskState.MAIN_MENU)

    def _connect_account_entry(self) -> None:
        self._keypad.submitted.connect(self._submit_login)
        self._keypad.cancelled.connect(self._cancel_account_entry)
        self._keypad.activity.connect(self._reset_watchdog)

    def _cancel_account_entry(self) -> None:
        self._keypad.clear()
        self.set_state(KioskState.LOGIN_CHOICE)

    def _connect_login_actions(self) -> None:
        actions = self._buttons[KioskState.LOGIN_CHOICE]
        actions["scan_qr"].clicked.connect(self._start_qr_scan)
        actions["enter_id"].clicked.connect(lambda: self.set_state(KioskState.ID_ENTRY))
        actions["back"].clicked.connect(lambda: self.set_state(KioskState.INSTRUCTION))
        self._buttons[KioskState.QR_SCANNING]["cancel"].clicked.connect(self._cancel_qr_scan)
        self._buttons[KioskState.WELCOME]["continue"].clicked.connect(
            self._show_main_menu
        )
        self._buttons[KioskState.ERROR]["retry_login"].clicked.connect(
            self._return_from_error
        )

    def _connect_menu_actions(self) -> None:
        actions = self._buttons[KioskState.MAIN_MENU]
        actions["drop"].clicked.connect(lambda: self.set_state(KioskState.WASTE_SELECT))
        actions["pickup"].clicked.connect(lambda: self.set_state(KioskState.PICKUP_SELECT))
        actions["start_over"].clicked.connect(self._start_over)
        self._buttons[KioskState.WASTE_SELECT]["menu"].clicked.connect(self._show_main_menu)
        self._buttons[KioskState.WASTE_SCAN]["cancel"].clicked.connect(
            self._cancel_classification_scan
        )
        self._buttons[KioskState.WASTE_MATCHED]["menu"].clicked.connect(
            self._show_main_menu
        )
        self._buttons[KioskState.WASTE_MATCHED]["open_flap"].clicked.connect(
            self._open_flap
        )
        self._buttons[KioskState.DROP_COMPLETE]["continue"].clicked.connect(
            lambda: self.set_state(KioskState.REWARD_CHOICE)
        )
        self._buttons[KioskState.REWARD_CHOICE]["donate"].clicked.connect(
            lambda checked=False: self._submit_deposit("donate")
        )
        self._buttons[KioskState.REWARD_CHOICE]["account"].clicked.connect(
            lambda checked=False: self._submit_deposit("account")
        )
        self._buttons[KioskState.THANK_YOU]["done"].clicked.connect(self._start_over)
        self._buttons[KioskState.PICKUP_DONE]["done"].clicked.connect(self._start_over)
        self._connect_waste_selection()

    def _connect_waste_selection(self) -> None:
        for index, class_name in enumerate(config.CLASS_NAMES):
            button = self._buttons[KioskState.WASTE_SELECT][f"class_{index}"]
            button.clicked.connect(
                lambda checked=False, selected=class_name: self._select_waste_type(selected)
            )

    def _connect_pickup_actions(self) -> None:
        self._buttons[KioskState.PICKUP_SELECT]["menu"].clicked.connect(self._show_main_menu)
        for index, item_type in enumerate(config.PICKUP_ITEM_TYPES):
            button = self._buttons[KioskState.PICKUP_SELECT][f"item_{index}"]
            button.clicked.connect(
                lambda checked=False, item=item_type: self._select_pickup_item(item)
            )
        self._pickup_confirmation.confirm_button.clicked.connect(self._submit_pickup)
        self._pickup_confirmation.back_button.clicked.connect(
            lambda: self.set_state(KioskState.PICKUP_SELECT)
        )
        self._buttons[KioskState.ERROR]["start_over"].clicked.connect(
            self._start_over
        )

    def _select_pickup_item(self, item_type: str) -> None:
        self._selected_pickup_item = item_type
        self._pickup_confirmation.set_item(item_type)
        self._pickup_confirmation.quantity.setValue(config.PICKUP_DEFAULT_QUANTITY)
        self.set_state(KioskState.PICKUP_CONFIRM)

    def _submit_pickup(self) -> None:
        if self._active_account_id is None or self._selected_pickup_item is None:
            self._show_error("Please log in before requesting a pickup.", KioskState.READY)
            return
        if self._pickup_worker is not None and self._pickup_worker.isRunning():
            return

        worker = PickupWorker(
            self._api_client,
            self._active_account_id,
            self._selected_pickup_item,
            self._pickup_confirmation.quantity.value(),
        )
        self._pickup_worker = worker
        worker.pickup_finished.connect(self._handle_pickup_result)
        worker.pickup_failed.connect(self._handle_pickup_error)
        worker.finished.connect(self._clear_pickup_worker)
        worker.finished.connect(worker.deleteLater)
        self.set_state(KioskState.PICKUP_PENDING)
        worker.start()

    def _clear_pickup_worker(self) -> None:
        self._pickup_worker = None

    def _handle_pickup_result(self, result: PickupResult) -> None:
        if not isinstance(result, PickupResult):
            self._show_error("Pickup response was invalid.", KioskState.READY)
            return
        if not result.ok:
            error = (result.error or "").lower()
            message = (
                "Please add your address on the website before requesting pickup."
                if "address" in error
                else "Could not submit the pickup request."
            )
            self._show_error(message, KioskState.READY)
            return
        if not result.request_id:
            self._show_error("Pickup request was accepted without a request number.", KioskState.READY)
            return
        self.set_state(
            KioskState.PICKUP_DONE,
            f"Pickup request {result.request_id} is pending.",
        )

    def _handle_pickup_error(self, message: str) -> None:
        LOGGER.warning("Pickup request failed: %s", message)
        friendly_message = (
            "Please add your address on the website before requesting pickup."
            if "address" in message.lower()
            else "Could not submit the pickup request. Please try again later."
        )
        self._show_error(friendly_message, KioskState.READY)

    def _start_qr_scan(self, _checked: bool = False) -> None:
        if self._camera_thread is not None and self._camera_thread.isRunning():
            self._show_error("A QR scan is already in progress.", KioskState.LOGIN_CHOICE)
            return

        self.set_state(KioskState.QR_SCANNING)
        thread = CameraThread(parent=self)
        self._camera_thread = thread
        thread.account_id_found.connect(self._submit_login)
        thread.scan_failed.connect(self._qr_scan_failed)
        thread.scan_timed_out.connect(self._qr_scan_timed_out)
        thread.finished.connect(self._clear_camera_thread)
        thread.finished.connect(thread.deleteLater)
        thread.start()

    def _cancel_qr_scan(self) -> None:
        if self._camera_thread is not None and self._camera_thread.isRunning():
            self._camera_thread.requestInterruption()
        self.set_state(KioskState.LOGIN_CHOICE)

    def _clear_camera_thread(self) -> None:
        self._camera_thread = None

    def _qr_scan_failed(self, message: str) -> None:
        LOGGER.warning("QR camera scan failed: %s", message)
        self._show_error(message, KioskState.LOGIN_CHOICE)

    def _qr_scan_timed_out(self) -> None:
        self._show_error("QR scan timed out. Try again.", KioskState.LOGIN_CHOICE)

    def _select_waste_type(self, item_type: str) -> None:
        self._selected_waste_type = item_type
        self.set_state(
            KioskState.WASTE_SCAN,
            f"Hold {item_type} in view. Waiting for a stable classification.",
        )
        self._start_classifier_scan()

    def _start_classifier_scan(self) -> None:
        if self._camera_thread is not None and self._camera_thread.isRunning():
            self._show_error("The camera is already in use.", KioskState.WASTE_SELECT)
            return

        thread = CameraThread(CameraScanMode.CLASSIFICATION, self)
        self._camera_thread = thread
        thread.classification_found.connect(self._handle_classification)
        thread.scan_failed.connect(self._classification_scan_failed)
        thread.scan_timed_out.connect(self._classification_scan_timed_out)
        thread.finished.connect(self._clear_camera_thread)
        thread.finished.connect(thread.deleteLater)
        thread.start()

    def _cancel_classification_scan(self) -> None:
        if self._camera_thread is not None and self._camera_thread.isRunning():
            self._camera_thread.requestInterruption()
        self.set_state(KioskState.WASTE_SELECT)

    def _handle_classification(self, label: str, confidence: float) -> None:
        if self._selected_waste_type is None:
            self._show_error("No item type was selected.", KioskState.WASTE_SELECT)
            return
        if label != self._selected_waste_type:
            self._show_error(
                f"Selected {self._selected_waste_type}, but classifier predicted {label}.",
                KioskState.WASTE_SELECT,
            )
            return
        self.set_state(
            KioskState.WASTE_MATCHED,
            f"Matched {label} with {confidence:.0%} confidence. "
            "Open the flap when you are ready to drop the item.",
        )

    def _open_flap(self, _checked: bool = False) -> None:
        try:
            open_flap()
        except (GPIOZeroError, OSError, RuntimeError):
            LOGGER.exception("Could not open the flap.")
            self._show_error("The flap could not be opened.", KioskState.READY)
            return
        self.set_state(
            KioskState.OPEN_FLAP,
            f"Please place the item in the bin. The flap closes in "
            f"{config.FLAP_OPEN_SECONDS} seconds.",
        )
        QTimer.singleShot(config.FLAP_OPEN_SECONDS * 1000, self._finish_drop)

    def _finish_drop(self) -> None:
        try:
            close_flap()
        except (GPIOZeroError, OSError, RuntimeError):
            LOGGER.exception("Could not close the flap after the drop.")
            self._show_error("The flap could not be closed. Please contact an operator.", KioskState.READY)
            return
        self.set_state(KioskState.DROP_COMPLETE)

    def _submit_deposit(self, choice: Choice) -> None:
        if self._active_account_id is None or self._selected_waste_type is None:
            self._show_error("Login or item information is missing.", KioskState.READY)
            return
        if self._deposit_worker is not None and self._deposit_worker.isRunning():
            return

        self._deposit_choice = choice
        self.set_state(KioskState.DEPOSIT_PENDING)
        worker = DepositWorker(
            self._api_client,
            self._active_account_id,
            self._selected_waste_type,
            choice,
        )
        self._deposit_worker = worker
        worker.deposit_finished.connect(self._handle_deposit_result)
        worker.deposit_failed.connect(self._handle_deposit_error)
        worker.finished.connect(self._clear_deposit_worker)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _clear_deposit_worker(self) -> None:
        self._deposit_worker = None

    def _handle_deposit_result(self, result: DepositResult) -> None:
        if (
            not isinstance(result, DepositResult)
            or not result.ok
            or self._deposit_choice is None
            or self._active_account_id is None
        ):
            self._show_error("The deposit was not confirmed by the backend.", KioskState.READY)
            return

        if self._deposit_choice == "account":
            message = (
                f"{result.points_added} points were added to your account. "
                f"Your total is {result.total_points} points."
            )
        elif result.points_added == 0:
            message = "Thank you for donating this item. No points were added to your account."
        else:
            LOGGER.error("Backend returned points for a donation choice.")
            message = "Donation recorded. Please check your account online for the reward status."

        try:
            leds_off()
        except (GPIOZeroError, OSError, RuntimeError):
            LOGGER.exception("Could not switch the inner LEDs off after the deposit.")

        if not self._thank_you_screen.set_content(self._active_account_id, message):
            self._messages[KioskState.THANK_YOU].setText(
                f"{message} Your QR code could not be displayed; use your existing account QR."
            )
        self.set_state(KioskState.THANK_YOU)

    def _handle_deposit_error(self, message: str) -> None:
        self._deposit_choice = None
        LOGGER.warning("Waste deposit request failed: %s", message)
        self._show_error(
            "Could not confirm the deposit. Please check your account before trying again.",
            KioskState.READY,
        )

    def _classification_scan_failed(self, message: str) -> None:
        LOGGER.warning("Waste classification failed: %s", message)
        self._show_error(
            "The camera or classifier is unavailable. Please try again.",
            KioskState.WASTE_SELECT,
        )

    def _classification_scan_timed_out(self) -> None:
        self._show_error(
            "No stable item classification was found. Try again.",
            KioskState.WASTE_SELECT,
        )

    def _submit_login(self, account_id: str) -> None:
        if self._lockout_seconds_remaining:
            self.set_state(KioskState.LOGIN_LOCKOUT, self._lockout_message())
            return
        try:
            normalized_id = ApiClient.normalize_account_id(account_id)
        except ValueError:
            self._handle_invalid_login()
            return

        if self._login_worker is not None and self._login_worker.isRunning():
            return
        self._pending_account_id = normalized_id
        self._keypad.clear()
        self.set_state(KioskState.LOGIN_PENDING)
        worker = LoginWorker(self._api_client, normalized_id)
        self._login_worker = worker
        worker.login_finished.connect(self._handle_login_result)
        worker.login_failed.connect(self._handle_login_error)
        worker.finished.connect(self._clear_login_worker)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _clear_login_worker(self) -> None:
        self._login_worker = None

    def _handle_login_result(self, result: LoginResult) -> None:
        if not result.valid:
            self._pending_account_id = None
            self._handle_invalid_login()
            return
        display_name = result.display_name.strip() if result.display_name else ""
        if not display_name or self._pending_account_id is None:
            self._pending_account_id = None
            self._show_error("Login response was incomplete.", KioskState.LOGIN_CHOICE)
            return

        self._failed_login_attempts = 0
        self._active_account_id = self._pending_account_id
        self._pending_account_id = None
        self.set_state(KioskState.WELCOME, self._masked_greeting(display_name))

    @staticmethod
    def _masked_greeting(display_name: str) -> str:
        return f"Welcome, {display_name.strip()[0]}***"

    def _handle_login_error(self, message: str) -> None:
        self._pending_account_id = None
        LOGGER.warning("Kiosk login request failed: %s", message)
        self._show_error(
            "Login service is unavailable. Try again later.",
            KioskState.LOGIN_CHOICE,
        )

    def _handle_invalid_login(self) -> None:
        self._failed_login_attempts += 1
        if self._failed_login_attempts >= config.LOGIN_MAX_FAILED_ATTEMPTS:
            self._start_login_lockout()
            return
        remaining = config.LOGIN_MAX_FAILED_ATTEMPTS - self._failed_login_attempts
        self._show_error(
            f"Invalid ID. {remaining} attempts remain.",
            KioskState.LOGIN_CHOICE,
        )

    def _start_login_lockout(self) -> None:
        self._lockout_seconds_remaining = config.LOGIN_LOCKOUT_SECONDS
        self.set_state(KioskState.LOGIN_LOCKOUT, self._lockout_message())
        self._lockout_timer.start()

    def _tick_login_lockout(self) -> None:
        self._lockout_seconds_remaining -= 1
        if self._lockout_seconds_remaining <= 0:
            self._lockout_timer.stop()
            self._failed_login_attempts = 0
            self.set_state(KioskState.LOGIN_CHOICE)
            return
        self.set_state(KioskState.LOGIN_LOCKOUT, self._lockout_message())

    def _lockout_message(self) -> str:
        return f"Too many incorrect IDs. Try again in {self._lockout_seconds_remaining} seconds."

    def _start_over(self) -> None:
        self._error_timer.stop()
        self._active_account_id = None
        self._pending_account_id = None
        self._selected_waste_type = None
        self._selected_pickup_item = None
        self._deposit_choice = None
        try:
            leds_on()
            close_flap()
        except (GPIOZeroError, OSError, RuntimeError):
            LOGGER.exception("Could not reset kiosk hardware.")
            self._show_error("Kiosk hardware could not be reset.", KioskState.READY)
            return
        self.set_state(KioskState.READY)

    def _show_error(self, message: str, return_state: KioskState) -> None:
        self._error_return_state = return_state
        self.set_state(KioskState.ERROR, message)
        self._error_timer.start(config.ERROR_SCREEN_SECONDS * 1000)

    def _return_from_error(self) -> None:
        self._error_timer.stop()
        self.set_state(self._error_return_state)

    def _error_timeout(self) -> None:
        self._start_over()

    def _watchdog_timeout(self) -> None:
        if self._stack.currentWidget() is self._pages[KioskState.READY]:
            return
        LOGGER.warning("Kiosk watchdog timed out; returning to READY.")
        self._start_over()

    def _reset_watchdog(self) -> None:
        self._watchdog_timer.start(config.WATCHDOG_SECONDS * 1000)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._error_timer.stop()
        self._watchdog_timer.stop()
        if self._camera_thread is not None and self._camera_thread.isRunning():
            self._camera_thread.requestInterruption()
            self._camera_thread.wait()
        if self._login_worker is not None and self._login_worker.isRunning():
            self._login_worker.wait()
        if self._status_worker is not None and self._status_worker.isRunning():
            self._status_worker.wait()
        if self._deposit_worker is not None and self._deposit_worker.isRunning():
            self._deposit_worker.wait()
        if self._pickup_worker is not None and self._pickup_worker.isRunning():
            self._pickup_worker.wait()
        try:
            close_flap()
        except (GPIOZeroError, OSError, RuntimeError):
            LOGGER.exception("Could not close the flap while exiting.")
        super().closeEvent(event)
