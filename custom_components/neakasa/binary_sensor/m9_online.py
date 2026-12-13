"""Cloud connectivity on the M9."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..m9_entity import NeakasaM9Entity


class NeakasaM9OnlineBinarySensor(NeakasaM9Entity, BinarySensorEntity):
    """Cloud connectivity."""

    _attr_translation_key = "m9_online"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _source = ""

    @property
    def is_on(self) -> bool | None:
        """Return an indication only when the device reports it."""
        snap = self._snap
        return snap.online if snap else None
