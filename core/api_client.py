"""HTTPS client for the kiosk backend API."""

from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlparse

import requests

import config

Choice = Literal["donate", "account"]


class ApiError(RuntimeError):
    """Raised when a backend request fails or returns an invalid response."""


@dataclass(frozen=True)
class LoginResult:
    valid: bool
    display_name: str | None


@dataclass(frozen=True)
class DepositResult:
    ok: bool
    points_added: int
    total_points: int


@dataclass(frozen=True)
class PickupResult:
    ok: bool
    request_id: str | None
    error: str | None


class ApiClient:
    def __init__(self) -> None:
        self._session = requests.Session()

    def login(self, account_id: str) -> LoginResult:
        normalized_id = self.normalize_account_id(account_id)
        data = self._post("/api/kiosk/login", {"account_id": normalized_id})
        valid = self._boolean(data, "valid")
        display_name = self._optional_string(data, "display_name")
        if valid and not display_name:
            raise ApiError("The backend returned a valid login without a display name.")
        return LoginResult(valid=valid, display_name=display_name if valid else None)

    def deposit(
        self,
        account_id: str,
        waste_type: str,
        choice: Choice,
        kiosk_id: str = config.KIOSK_ID,
    ) -> DepositResult:
        normalized_id = self.normalize_account_id(account_id)
        if waste_type not in config.CLASS_NAMES:
            raise ValueError(f"Unsupported waste type: {waste_type}.")
        if choice not in ("donate", "account"):
            raise ValueError("choice must be 'donate' or 'account'.")
        data = self._post(
            "/api/kiosk/deposit",
            {
                "account_id": normalized_id,
                "waste_type": waste_type,
                "choice": choice,
                "kiosk_id": kiosk_id,
            },
        )
        return DepositResult(
            ok=self._boolean(data, "ok"),
            points_added=self._nonnegative_integer(data, "points_added"),
            total_points=self._nonnegative_integer(data, "total_points"),
        )

    def pickup(
        self,
        account_id: str,
        item_type: str,
        quantity: int,
        kiosk_id: str = config.KIOSK_ID,
    ) -> PickupResult:
        normalized_id = self.normalize_account_id(account_id)
        if item_type not in config.PICKUP_ITEM_TYPES:
            raise ValueError(f"Unsupported pickup item type: {item_type}.")
        if not config.PICKUP_MIN_QUANTITY <= quantity <= config.PICKUP_MAX_QUANTITY:
            raise ValueError("Pickup quantity is outside the configured range.")
        data = self._post(
            "/api/kiosk/pickup",
            {
                "account_id": normalized_id,
                "item_type": item_type,
                "quantity": quantity,
                "kiosk_id": kiosk_id,
            },
        )
        ok = self._boolean(data, "ok")
        request_id = self._optional_string(data, "request_id")
        error = self._optional_string(data, "error")
        if ok and not request_id:
            raise ApiError("The backend accepted a pickup but returned no request ID.")
        if not ok and not error:
            raise ApiError("The backend rejected a pickup without an error message.")
        return PickupResult(ok=ok, request_id=request_id, error=error)

    def update_status(self, bin_full: bool, kiosk_id: str = config.KIOSK_ID) -> bool:
        data = self._post(
            "/api/kiosk/status",
            {"kiosk_id": kiosk_id, "bin_full": bin_full},
        )
        return self._boolean(data, "ok")

    def _post(self, endpoint: str, payload: dict[str, object]) -> dict[str, object]:
        base_url = config.API_BASE_URL.rstrip("/")
        if urlparse(base_url).scheme != "https" or not urlparse(base_url).netloc:
            raise ApiError("ECORC_API_BASE_URL must be an HTTPS URL.")
        if not config.KIOSK_API_KEY:
            raise ApiError("ECORC_API_KEY is not configured.")

        try:
            response = self._session.post(
                f"{base_url}{endpoint}",
                json=payload,
                headers={"X-Kiosk-Key": config.KIOSK_API_KEY},
                timeout=config.API_TIMEOUT_SECONDS,
            )
            body = response.json()
        except ValueError as exc:
            raise ApiError("Backend returned invalid JSON.") from exc
        except requests.RequestException as exc:
            raise ApiError("Could not reach the backend API.") from exc

        if not isinstance(body, dict):
            raise ApiError("Backend response must be a JSON object.")
        if response.status_code >= 500:
            raise ApiError(f"Backend returned HTTP {response.status_code}.")
        if response.status_code >= 400 and not isinstance(body.get("error"), str):
            raise ApiError(f"Backend returned HTTP {response.status_code}.")
        return body

    @staticmethod
    def normalize_account_id(account_id: str) -> str:
        normalized_id = account_id.strip().upper()
        if len(normalized_id) != config.ACCOUNT_ID_LENGTH or any(
            character not in config.ACCOUNT_ID_CHARACTERS for character in normalized_id
        ):
            raise ValueError("Account ID must be six characters and omit look-alike characters.")
        return normalized_id

    @staticmethod
    def _boolean(data: dict[str, object], key: str) -> bool:
        value = data.get(key)
        if not isinstance(value, bool):
            raise ApiError(f"Backend response field {key!r} must be a boolean.")
        return value

    @staticmethod
    def _nonnegative_integer(data: dict[str, object], key: str) -> int:
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ApiError(f"Backend response field {key!r} must be a non-negative integer.")
        return value

    @staticmethod
    def _optional_string(data: dict[str, object], key: str) -> str | None:
        value = data.get(key)
        if value is None:
            return None
        if not isinstance(value, str):
            raise ApiError(f"Backend response field {key!r} must be a string.")
        return value
