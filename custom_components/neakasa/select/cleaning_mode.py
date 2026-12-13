"""M9 manual, automatic and kitten cleaning modes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from ..base_entity import write_state_if_changed
from ..const import DOMAIN
from ..coordinator import NeakasaCoordinator

if TYPE_CHECKING:
    from homeassistant.helpers.device_registry import DeviceInfo

_MODES = {"manual": 0, "automatic": 1, "kitten": 2}


class NeakasaCleaningModeSelect(CoordinatorEntity[NeakasaCoordinator], SelectEntity):
    """Keep kitten and automatic mode mutually exclusive on the M9."""

    _attr_has_entity_name = True
    _attr_translation_key = "cleaning_mode"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:cat"

    def __init__(
        self,
        coordinator: NeakasaCoordinator,
        device_info: DeviceInfo,
        iot_id: str,
    ) -> None:
        """Initialize the M9 cleaning mode control."""
        super().__init__(coordinator)
        self._iot_id = iot_id
        self.device_info = device_info
        self._attr_unique_id = f"{iot_id}-cleaning_mode"

    @callback
    def _handle_coordinator_update(self) -> None:
        write_state_if_changed(self, self._iot_id)

    @property
    def options(self) -> list[str]:
        """Return the three modes defined by cleanConfig.cleanType."""
        return list(_MODES)

    @property
    def current_option(self) -> str | None:
        """Return the reported mode, leaving unsupported codes unknown."""
        snap = self.coordinator.device_snapshot(self._iot_id)
        code = snap.clean_cfg.get("cleanType") if snap else None
        if type(code) is not int:
            return None
        return next((name for name, value in _MODES.items() if value == code), None)

    async def async_select_option(self, option: str) -> None:
        """Change only the mode, preserving the machine's schedule."""
        snap = self.coordinator.device_snapshot(self._iot_id)
        if snap is None or not snap.is_m9 or option not in _MODES:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="m9_unavailable"
            )
        cfg = {**snap.clean_cfg, "cleanType": _MODES[option]}
        await self.coordinator.set_property(self._iot_id, "clean_cfg", cfg)
