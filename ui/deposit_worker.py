"""Background worker for the waste-deposit API request."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient, ApiError, Choice, DepositResult


class DepositWorker(QThread):
    deposit_finished = Signal(object)
    deposit_failed = Signal(str)

    def __init__(
        self,
        client: ApiClient,
        account_id: str,
        waste_type: str,
        choice: Choice,
    ) -> None:
        super().__init__()
        self._client = client
        self._account_id = account_id
        self._waste_type = waste_type
        self._choice = choice

    def run(self) -> None:
        try:
            result: DepositResult = self._client.deposit(
                self._account_id,
                self._waste_type,
                self._choice,
            )
        except ApiError as exc:
            self.deposit_failed.emit(str(exc))
            return
        self.deposit_finished.emit(result)
