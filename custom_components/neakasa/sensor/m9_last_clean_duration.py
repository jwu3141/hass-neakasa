"""Duration of the M9's last cleaning cycle."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfTime

from ..m9_history import latest_clean
from .m9_history import NeakasaM9HistorySensor


class NeakasaM9LastCleanDurationSensor(NeakasaM9HistorySensor):
    """How long the M9 spent on the last completed clean."""

    _attr_translation_key = "m9_last_clean_duration"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int | None:
        """Return the elapsed seconds from the recorded start and end."""
        clean = latest_clean(self._records or [])
        return clean.duration if clean else None
