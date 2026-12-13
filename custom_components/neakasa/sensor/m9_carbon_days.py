"""Remaining activated carbon life on the M9."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime

from ..m9 import integer
from ..m9_entity import NeakasaM9Entity


class NeakasaM9CarbonDaysSensor(NeakasaM9Entity, SensorEntity):
    """Remaining activated carbon life as reported by the device."""

    _attr_translation_key = "m9_carbon_days"
    _attr_icon = "mdi:air-filter"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _source = "activatedCarbonDaysLeft"

    @property
    def native_value(self) -> int | None:
        """Return the reading without substituting zero for missing data."""
        return self._reading

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Include the corresponding configured limit."""
        return {
            **super().extra_state_attributes,
            "configured_life": integer(self._props, "activatedCarbonLife"),
        }
