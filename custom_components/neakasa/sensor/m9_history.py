"""Shared lifecycle for sensors that read the M9's existing record list."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..coordinator import NeakasaCoordinator

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaM9HistorySensor(CoordinatorEntity[NeakasaCoordinator], SensorEntity):
    """Read M9 history from coordinator snapshots without additional cloud calls."""

    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Attach this sensor to the litter box."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-{self._attr_translation_key}"

    @callback
    def _handle_coordinator_update(self) -> None:
        write_state_if_changed(self, self._iot_id)

    @property
    def _records(self) -> list[dict[str, object]] | None:
        snap = self.coordinator.device_snapshot(self._iot_id)
        return snap.record_list if snap is not None and snap.is_m9 else None
