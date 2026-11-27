"""Shared lgpio pin factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gpiozero.pins.lgpio import LGPIOFactory

_pin_factory = None


def get_pin_factory() -> LGPIOFactory:
    global _pin_factory
    if _pin_factory is None:
        from gpiozero.pins.lgpio import LGPIOFactory

        _pin_factory = LGPIOFactory()
    return _pin_factory
