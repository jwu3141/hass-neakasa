"""Current fault indication on the M9."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from ..m9_entity import NeakasaM9Entity


class NeakasaM9ProblemBinarySensor(NeakasaM9Entity, BinarySensorEntity):
    """Current fault indication."""

    _attr_translation_key = "m9_problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _source = "nowError"

    @property
    def is_on(self) -> bool | None:
        """Return an indication only when the device reports it."""
        code = self._reading
        return code != 0 if code is not None else None
