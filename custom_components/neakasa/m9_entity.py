"""Shared lifecycle for entities reading M9 properties."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import m9
from .base_entity import write_state_if_changed
from .coordinator import NeakasaCoordinator, NeakasaDeviceSnapshot

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaM9Entity(CoordinatorEntity[NeakasaCoordinator]):
    """Read only this box's snapshot, including per-property update times."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _source = ""

    def __init__(
        self, coordinator: NeakasaCoordinator, device_info: DeviceInfo, iot_id: str
    ) -> None:
        """Attach this reading to the M9."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-{self._attr_translation_key}"

    @callback
    def _handle_coordinator_update(self) -> None:
        write_state_if_changed(self, self._iot_id)

    @property
    def _snap(self) -> NeakasaDeviceSnapshot | None:
        return self.coordinator.device_snapshot(self._iot_id)

    @property
    def _props(self) -> dict[str, Any]:
        snap = self._snap
        return snap.m9 if snap is not None else {}

    @property
    def _reading(self) -> int | None:
        return m9.integer(self._props, self._source)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Report the property timestamp independently of the last poll."""
        wrapper = self._props.get(self._source)
        stamp = wrapper.get("time") if isinstance(wrapper, dict) else None
        return {"reported_at_ms": stamp} if type(stamp) is int else {}
