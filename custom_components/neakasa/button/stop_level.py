"""M9 control for stopping a leveling cycle."""

from __future__ import annotations

from .level import NeakasaLevelButton


class NeakasaStopLevelButton(NeakasaLevelButton):
    """Request a stop even when the device reports a fault or a cat."""

    _unique_id_suffix = "stop_level"
    _attr_translation_key = "stop_level"
    _attr_icon = "mdi:stop-circle-outline"

    async def async_press(self) -> None:
        """Stop leveling without starting any other cycle."""
        await self.coordinator.invoke_service(self._iot_id, "stop_level")
