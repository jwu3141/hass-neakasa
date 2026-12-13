"""Cleaning intensity on the M9."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity

from ..m9_entity import NeakasaM9Entity


class NeakasaM9CleanLevelSensor(NeakasaM9Entity, SensorEntity):
    """Cleaning intensity as reported by the device."""

    _attr_translation_key = "m9_clean_level"
    _attr_icon = "mdi:broom"
    _source = "cleanLevel"

    @property
    def native_value(self) -> int | None:
        """Return the reading without substituting zero for missing data."""
        return self._reading
