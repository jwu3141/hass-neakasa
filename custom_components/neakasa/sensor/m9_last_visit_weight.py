"""Weight from the last M9 visit, including unrecognised cats."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfMass

from ..m9_history import latest_visit
from .m9_history import NeakasaM9HistorySensor


class NeakasaM9LastVisitWeightSensor(NeakasaM9HistorySensor):
    """The cat weight reported by the most recent completed visit."""

    _attr_translation_key = "m9_last_visit_weight"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    @property
    def native_value(self) -> float | None:
        """Return the measured weight if this visit had a valid reading."""
        visit = latest_visit(self._records or [])
        return visit.weight_kg if visit else None
