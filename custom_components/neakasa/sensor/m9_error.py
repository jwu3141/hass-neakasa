"""M9 device fault codes."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..m9 import ERRORS
from ..m9_entity import NeakasaM9Entity


class NeakasaM9ErrorSensor(NeakasaM9Entity, SensorEntity):
    """Device-reported fault with its numeric code."""

    _attr_translation_key = "m9_error"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_icon = "mdi:alert-circle-outline"
    _source = "nowError"

    @property
    def options(self) -> list[str]:
        """Return the translated states supported by this model."""
        return list(ERRORS)

    @property
    def native_value(self) -> str | None:
        """Return the fault named by the M9 schema."""
        code = self._reading
        return ERRORS[code] if code is not None and 0 <= code < len(ERRORS) else None

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Keep unrecognized codes visible for firmware changes."""
        return {**super().extra_state_attributes, "code": self._reading}
