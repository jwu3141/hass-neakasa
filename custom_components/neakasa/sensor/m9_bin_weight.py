"""Raw waste bin weight on the M9."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity

from ..m9 import integer
from ..m9_entity import NeakasaM9Entity


class NeakasaM9BinWeightSensor(NeakasaM9Entity, SensorEntity):
    """Raw waste bin weight as reported by the device."""

    _attr_translation_key = "m9_bin_weight"
    _attr_icon = "mdi:delete-outline"
    _source = "trashCanWeight"

    @property
    def native_value(self) -> int | None:
        """Return the reading without substituting zero for missing data."""
        return self._reading

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Include the corresponding configured limit."""
        return {
            **super().extra_state_attributes,
            "overload_threshold": integer(self._props, "trashCanOverWeight"),
        }
