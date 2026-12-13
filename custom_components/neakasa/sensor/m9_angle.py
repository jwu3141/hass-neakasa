"""Raw leveling angle on the M9."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity

from ..m9_entity import NeakasaM9Entity


class NeakasaM9AngleSensor(NeakasaM9Entity, SensorEntity):
    """Raw leveling angle as reported by the device."""

    _attr_translation_key = "m9_angle"
    _attr_icon = "mdi:angle-acute"
    _source = "smoothAngle"

    @property
    def native_value(self) -> int | None:
        """Return the reading without substituting zero for missing data."""
        return self._reading
