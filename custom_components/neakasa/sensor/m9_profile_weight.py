"""Weight saved in the M9 cat profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import UnitOfMass

from ..m9_history import weight_kg
from .m9_history import NeakasaM9HistorySensor

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo

    from ..coordinator import NeakasaCoordinator


class NeakasaM9ProfileWeightSensor(NeakasaM9HistorySensor):
    """Keep the profile value distinct from the scale's latest measurement."""

    _attr_translation_key = "m9_profile_weight"
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_suggested_display_precision = 2

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
        cat_name: str,
        cat_id: str,
    ) -> None:
        """Attach this profile to the litter box using its stable cat ID."""
        super().__init__(coordinator, device_info, iot_id)
        self._cat_id = cat_id
        self._attr_translation_placeholders = {"name": cat_name}
        self._attr_unique_id = f"{iot_id}-cat-{cat_id}-profile-weight"

    @property
    def native_value(self) -> float | None:
        """Return the weight saved for this profile, if present."""
        snap = self.coordinator.device_snapshot(self._iot_id)
        if snap is None:
            return None
        for cat in snap.cat_list:
            if str(cat["id"]).strip() == self._cat_id:
                return weight_kg(cat)
        return None
