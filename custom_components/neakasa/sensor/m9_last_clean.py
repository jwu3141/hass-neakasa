"""Timestamp of the most recent completed M9 cleaning cycle."""

from __future__ import annotations

from datetime import UTC, datetime

from homeassistant.components.sensor import SensorDeviceClass

from ..m9_history import latest_clean
from .m9_history import NeakasaM9HistorySensor


class NeakasaM9LastCleanSensor(NeakasaM9HistorySensor):
    """When the M9 last finished cleaning."""

    _attr_translation_key = "m9_last_clean"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        """Return the last clean's end time in UTC."""
        clean = latest_clean(self._records or [])
        return datetime.fromtimestamp(clean.end_time, tz=UTC) if clean else None
