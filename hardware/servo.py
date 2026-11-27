"""Servo flap control."""

import logging
import time

from gpiozero import AngularServo
from gpiozero.exc import GPIOZeroError

import config
from hardware.pins import get_pin_factory

LOGGER = logging.getLogger(__name__)

_servo: AngularServo | None = None


def _get_servo() -> AngularServo:
    global _servo
    if _servo is None:
        _servo = AngularServo(
            config.SERVO_PIN,
            min_angle=config.FLAP_CLOSED_ANGLE,
            max_angle=config.FLAP_OPEN_ANGLE,
            min_pulse_width=config.SERVO_MIN_PULSE_WIDTH_SECONDS,
            max_pulse_width=config.SERVO_MAX_PULSE_WIDTH_SECONDS,
            initial_angle=None,
            pin_factory=get_pin_factory(),
        )
    return _servo


def _move_flap(angle: int) -> None:
    servo = _get_servo()
    try:
        servo.angle = angle
        time.sleep(config.SERVO_SETTLE_SECONDS)
    except (GPIOZeroError, OSError, RuntimeError):
        LOGGER.exception("Could not move the flap servo.")
        raise
    finally:
        servo.value = None


def open_flap() -> None:
    _move_flap(config.FLAP_OPEN_ANGLE)


def close_flap() -> None:
    _move_flap(config.FLAP_CLOSED_ANGLE)
