"""Infrared detector reading on the M9."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..m9_entity import NeakasaM9Entity


class NeakasaM9InfraredSensor(NeakasaM9Entity, SensorEntity):
    """Infrared detector reading as reported by the device."""

    _attr_translation_key = "m9_infrared"
    _attr_icon = "mdi:access-point"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _source = "IR"

    @property
    def native_value(self) -> int | None:
        """Return the reading without substituting zero for missing data."""
        return self._reading
