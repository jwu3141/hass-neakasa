"""Total time cats spent in the M9 today."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfTime

from ..m9_history import visits_today
from .m9_history import NeakasaM9HistorySensor


class NeakasaM9VisitDurationTodaySensor(NeakasaM9HistorySensor):
    """Time occupied by completed visits that began today."""

    _attr_translation_key = "m9_visit_duration_today"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    @property
    def native_value(self) -> int | None:
        """Return the sum of visit durations in seconds."""
        records = self._records
        if records is None:
            return None
        return sum(row.duration for row in visits_today(records))
