"""Background worker for the kiosk login API request."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient, ApiError


class LoginWorker(QThread):
    login_finished = Signal(object)
    login_failed = Signal(str)

    def __init__(self, client: ApiClient, account_id: str) -> None:
        super().__init__()
        self._client = client
        self._account_id = account_id

    def run(self) -> None:
        try:
            result = self._client.login(self._account_id)
        except ApiError as exc:
            self.login_failed.emit(str(exc))
            return
        self.login_finished.emit(result)
