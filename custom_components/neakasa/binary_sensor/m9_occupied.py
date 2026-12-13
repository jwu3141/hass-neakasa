"""Reported cat or animal presence on the M9."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..m9 import MODES, OCCUPIED
from ..m9_entity import NeakasaM9Entity


class NeakasaM9OccupiedBinarySensor(NeakasaM9Entity, BinarySensorEntity):
    """Reported cat or animal presence."""

    _attr_translation_key = "m9_occupied"
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY
    _source = "deviceServiceMode"

    @property
    def is_on(self) -> bool | None:
        """Return an indication only when the device reports it."""
        mode = self._reading
        return mode in OCCUPIED if mode is not None and mode in MODES else None
