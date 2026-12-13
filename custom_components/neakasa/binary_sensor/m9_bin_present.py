"""Waste bin position on the M9."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
)

from ..m9 import flag
from ..m9_entity import NeakasaM9Entity


class NeakasaM9BinPresentBinarySensor(NeakasaM9Entity, BinarySensorEntity):
    """Waste bin position."""

    _attr_translation_key = "m9_bin_present"
    _attr_icon = "mdi:delete-outline"
    _source = "trashCanPosi"

    @property
    def is_on(self) -> bool | None:
        """Return an indication only when the device reports it."""
        return flag(self._reading)
