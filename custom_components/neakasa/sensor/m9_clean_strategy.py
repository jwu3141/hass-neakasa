"""M9 scheduling mode."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from ..m9 import flag
from ..m9_entity import NeakasaM9Entity


class NeakasaM9CleanStrategySensor(NeakasaM9Entity, SensorEntity):
    """The configured automatic cleaning strategy."""

    _attr_translation_key = "m9_clean_strategy"
    _attr_device_class = SensorDeviceClass.ENUM
    _source = "cleanConfig"

    @property
    def options(self) -> list[str]:
        """Return the translated states supported by this model."""
        return ["smart", "periodic"]

    @property
    def native_value(self) -> str | None:
        """Return the saved strategy even when automatic cleaning is off."""
        snap = self._snap
        periodic = flag(snap.clean_cfg.get("smartOrPeriod")) if snap else None
        if periodic is None:
            return None
        return "periodic" if periodic else "smart"
