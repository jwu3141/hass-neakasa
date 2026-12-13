"""Waste bin full indication on the M9."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
)

from ..m9 import flag
from ..m9_entity import NeakasaM9Entity


class NeakasaM9BinFullBinarySensor(NeakasaM9Entity, BinarySensorEntity):
    """Waste bin full indication."""

    _attr_translation_key = "bin_full"
    _attr_icon = "mdi:delete-outline"
    _source = "trashCanUsage"

    @property
    def is_on(self) -> bool | None:
        """Return an indication only when the device reports it."""
        return flag(self._reading)
