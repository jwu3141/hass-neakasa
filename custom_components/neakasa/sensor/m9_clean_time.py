"""M9 cleaning time configuration."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity

from ..m9_entity import NeakasaM9Entity


class NeakasaM9CleanTimeSensor(NeakasaM9Entity, SensorEntity):
    """The raw time setting, whose unit is unspecified in the M9 template."""

    _attr_translation_key = "m9_clean_time"
    _attr_icon = "mdi:timer-outline"
    _source = "cleanConfig"

    @property
    def native_value(self) -> int | None:
        """Return the scheduled interval or delay as stored."""
        snap = self._snap
        raw = snap.clean_cfg.get("cleanTime") if snap else None
        return raw if type(raw) is int else None
