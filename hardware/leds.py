"""Inner LED control."""

import logging

from gpiozero import OutputDevice
from gpiozero.exc import GPIOZeroError

import config
from hardware.pins import get_pin_factory

LOGGER = logging.getLogger(__name__)

_led: OutputDevice | None = None


def _get_led() -> OutputDevice:
    global _led
    if _led is None:
        _led = OutputDevice(
            config.LED_PIN,
            active_high=config.LED_ACTIVE_HIGH,
            initial_value=False,
            pin_factory=get_pin_factory(),
        )
    return _led


def leds_on() -> None:
    try:
        _get_led().on()
    except (GPIOZeroError, OSError, RuntimeError):
        LOGGER.exception("Could not switch the inner LEDs on.")
        raise


def leds_off() -> None:
    try:
        _get_led().off()
    except (GPIOZeroError, OSError, RuntimeError):
        LOGGER.exception("Could not switch the inner LEDs off.")
        raise
