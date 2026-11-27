"""Ultrasonic bin-full sensor."""

from __future__ import annotations

import logging
import statistics
import time
from typing import TYPE_CHECKING

import config
from hardware.pins import get_pin_factory

if TYPE_CHECKING:
    from gpiozero import DistanceSensor

LOGGER = logging.getLogger(__name__)
_sensor: DistanceSensor | None = None


def _get_sensor() -> DistanceSensor:
    global _sensor
    if _sensor is None:
        from gpiozero import DistanceSensor

        _sensor = DistanceSensor(
            echo=config.ULTRASONIC_ECHO_PIN,
            trigger=config.ULTRASONIC_TRIG_PIN,
            max_distance=config.ULTRASONIC_MAX_DISTANCE_M,
            pin_factory=get_pin_factory(),
        )
    return _sensor


def _read_median_cm() -> float:
    readings: list[float] = []
    for index in range(config.ULTRASONIC_READINGS):
        readings.append(_get_sensor().distance * config.ULTRASONIC_MAX_DISTANCE_CM)
        if index + 1 < config.ULTRASONIC_READINGS:
            time.sleep(config.ULTRASONIC_READ_INTERVAL_SECONDS)
    return float(statistics.median(readings))


def is_bin_full() -> bool:
    from gpiozero.exc import GPIOZeroError

    for attempt in range(config.ULTRASONIC_RETRY_ATTEMPTS):
        try:
            return _read_median_cm() < config.BIN_FULL_DISTANCE_CM
        except (GPIOZeroError, OSError, RuntimeError) as exc:
            if attempt + 1 == config.ULTRASONIC_RETRY_ATTEMPTS:
                LOGGER.warning("Ultrasonic sensor failed after retry: %s", exc)
                return False
            LOGGER.warning("Ultrasonic sensor read failed; retrying: %s", exc)
    return False
