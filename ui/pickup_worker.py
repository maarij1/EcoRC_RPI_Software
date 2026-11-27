"""Background worker for the pickup-request API call."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient, ApiError, PickupResult


class PickupWorker(QThread):
    pickup_finished = Signal(object)
    pickup_failed = Signal(str)

    def __init__(
        self,
        client: ApiClient,
        account_id: str,
        item_type: str,
        quantity: int,
    ) -> None:
        super().__init__()
        self._client = client
        self._account_id = account_id
        self._item_type = item_type
        self._quantity = quantity

    def run(self) -> None:
        try:
            result: PickupResult = self._client.pickup(
                self._account_id,
                self._item_type,
                self._quantity,
            )
        except ApiError as exc:
            self.pickup_failed.emit(str(exc))
            return
        self.pickup_finished.emit(result)
