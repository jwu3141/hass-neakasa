"""M9 device activity."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..m9 import MODES
from ..m9_entity import NeakasaM9Entity


class NeakasaM9StatusSensor(NeakasaM9Entity, SensorEntity):
    """M9 activity, whose codes differ from the M1 bucket status."""

    _attr_translation_key = "m9_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_icon = "mdi:state-machine"
    _source = "deviceServiceMode"

    @property
    def options(self) -> list[str]:
        """Return the translated states supported by this model."""
        return list(MODES.values())

    @property
    def native_value(self) -> str | None:
        """Return a known activity only."""
        code = self._reading
        return MODES.get(code) if code is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Keep unrecognized codes visible for firmware changes."""
        return {**super().extra_state_attributes, "code": self._reading}
