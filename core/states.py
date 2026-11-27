"""Screen states for the EcoRC kiosk."""

from enum import Enum, auto


class KioskState(Enum):
    READY = auto()
    CHECK_SPACE = auto()
    INSTRUCTION = auto()
    LOGIN_CHOICE = auto()
    QR_SCANNING = auto()
    ID_ENTRY = auto()
    LOGIN_PENDING = auto()
    LOGIN_LOCKOUT = auto()
    WELCOME = auto()
    MAIN_MENU = auto()
    WASTE_SELECT = auto()
    WASTE_SCAN = auto()
    WASTE_MATCHED = auto()
    OPEN_FLAP = auto()
    DROP_COMPLETE = auto()
    REWARD_CHOICE = auto()
    DEPOSIT_PENDING = auto()
    THANK_YOU = auto()
    PICKUP_SELECT = auto()
    PICKUP_CONFIRM = auto()
    PICKUP_PENDING = auto()
    PICKUP_DONE = auto()
    ERROR = auto()
