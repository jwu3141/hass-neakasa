"""Active cleaning cycle on the M9."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..m9 import CLEANING, MODES
from ..m9_entity import NeakasaM9Entity


class NeakasaM9CleaningBinarySensor(NeakasaM9Entity, BinarySensorEntity):
    """Active cleaning cycle."""

    _attr_translation_key = "m9_cleaning"
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _source = "deviceServiceMode"

    @property
    def is_on(self) -> bool | None:
        """Return an indication only when the device reports it."""
        mode = self._reading
        return mode == CLEANING if mode is not None and mode in MODES else None
