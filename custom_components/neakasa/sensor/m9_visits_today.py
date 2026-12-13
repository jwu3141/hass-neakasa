"""Daily visit counter for the M9."""

from __future__ import annotations

from homeassistant.components.sensor import SensorStateClass

from ..m9_history import visits_today
from .m9_history import NeakasaM9HistorySensor


class NeakasaM9VisitsTodaySensor(NeakasaM9HistorySensor):
    """Completed visits that began today, across all cats."""

    _attr_translation_key = "m9_visits_today"
    _attr_icon = "mdi:counter"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    @property
    def native_value(self) -> int | None:
        """Return zero on a day with no visits and unknown without a snapshot."""
        records = self._records
        return len(visits_today(records)) if records is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """List the newest visits today without exposing cat or record IDs."""
        visits = visits_today(self._records or [])
        visits.sort(key=lambda row: row.start_time, reverse=True)
        return {
            "visits": [
                {
                    "start_time": visit.start_time,
                    "end_time": visit.end_time,
                    "duration_seconds": visit.duration,
                    "weight_kg": visit.weight_kg,
                }
                for visit in visits[:50]
            ]
        }
