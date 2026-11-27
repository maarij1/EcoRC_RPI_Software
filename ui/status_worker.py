"""Background worker for reporting the bin-full status."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient, ApiError


class StatusWorker(QThread):
    status_reported = Signal(bool)
    status_failed = Signal(str)

    def __init__(self, client: ApiClient, bin_full: bool) -> None:
        super().__init__()
        self._client = client
        self._bin_full = bin_full

    def run(self) -> None:
        try:
            if not self._client.update_status(self._bin_full):
                raise ApiError("The backend did not accept the bin status.")
        except ApiError as exc:
            self.status_failed.emit(str(exc))
            return
        self.status_reported.emit(self._bin_full)
