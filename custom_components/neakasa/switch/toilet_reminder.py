"""M9 toilet notification setting."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..coordinator import NeakasaCoordinator

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo


class NeakasaToiletReminderSwitch(CoordinatorEntity[NeakasaCoordinator], SwitchEntity):
    """Control notifications for M9 litter box visits."""

    _attr_has_entity_name = True
    _attr_translation_key = "toilet_reminder"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:bell-outline"

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the notification setting."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-toilet_reminder"

    @callback
    def _handle_coordinator_update(self) -> None:
        write_state_if_changed(self, self._iot_id)

    @property
    def is_on(self) -> bool | None:
        """Return the last notification setting reported by this M9."""
        snap = self.coordinator.device_snapshot(self._iot_id)
        return snap.toilet_reminder if snap else None

    async def async_turn_on(self, **kwargs: object) -> None:  # noqa: ARG002
        """Enable visit notifications."""
        await self.coordinator.set_property(self._iot_id, "toilet_reminder", 1)

    async def async_turn_off(self, **kwargs: object) -> None:  # noqa: ARG002
        """Disable visit notifications."""
        await self.coordinator.set_property(self._iot_id, "toilet_reminder", 0)
