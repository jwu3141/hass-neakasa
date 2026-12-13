"""Optional weight measurement sent in M9 toilet events."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity

from ..m9_entity import NeakasaM9Entity


class NeakasaM9StoolWeightSensor(NeakasaM9Entity, SensorEntity):
    """The most recent reported stool weight, with no inferred unit."""

    _attr_translation_key = "m9_stool_weight"
    _attr_icon = "mdi:scale"

    @property
    def native_value(self) -> int | None:
        """Use only the event field, never a difference between scale readings."""
        weight = self.extra_state_attributes.get("bbWeight")
        return weight if type(weight) is int else None

    @property
    def extra_state_attributes(self) -> dict[str, int]:
        """Keep the event times and paired weight beside the measurement."""
        snap = self._snap
        event = snap.toilet_event if snap else {}
        data = event.get("value")
        if not isinstance(data, dict):
            return {}
        return {
            k: data[k]
            for k in ("inTime", "outTime", "bbWeight", "catWeight")
            if type(data.get(k)) is int
        }
