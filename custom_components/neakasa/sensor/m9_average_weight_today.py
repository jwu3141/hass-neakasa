"""Average recorded cat weight for M9 visits today."""

from __future__ import annotations

from statistics import fmean

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfMass

from ..m9_history import visits_today
from .m9_history import NeakasaM9HistorySensor


class NeakasaM9AverageWeightTodaySensor(NeakasaM9HistorySensor):
    """Mean cat weight per visit across today's completed visits."""

    _attr_translation_key = "m9_average_weight_today"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    @property
    def native_value(self) -> float | None:
        """Average valid weight readings in kilograms."""
        weights = [
            row.weight_kg
            for row in visits_today(self._records or [])
            if row.weight_kg is not None
        ]
        return fmean(weights) if weights else None
