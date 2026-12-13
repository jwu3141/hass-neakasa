"""M9 control for stopping a cleaning cycle."""

from __future__ import annotations

from .clean import NeakasaCleanButton


class NeakasaStopCleanButton(NeakasaCleanButton):
    """Request a stop even when the device reports a fault or a cat."""

    _unique_id_suffix = "stop_clean"
    _attr_translation_key = "stop_clean"
    _attr_icon = "mdi:stop-circle-outline"

    async def async_press(self) -> None:
        """Stop cleaning without starting any other cycle."""
        await self.coordinator.invoke_service(self._iot_id, "stop_clean")
