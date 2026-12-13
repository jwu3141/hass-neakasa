"""Offline discovery and control contracts for the M9."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.neakasa import button, number, select, switch
from custom_components.neakasa.coordinator import _build_device_snapshot

_SCHEDULE = {"cleanType": 2, "smartOrPeriod": 0, "cleanTime": 20}
_WINDOW = {"active": 0, "startTime": 82800, "endTime": 25200, "weekRept": "1111111"}
_CONTROLS = {
    "childLockOnOff": {"value": 1},
    "autoLevel": {"value": 0},
    "silentMode": {"value": 0},
    "bToiletReminder": {"value": 1},
    "DND_Mode": {"value": _WINDOW},
    "cleanConfig": {"value": _SCHEDULE},
}


async def _discover(hass, entry, props):
    coord = MagicMock()
    coord.invoke_service = AsyncMock()
    coord.set_property = AsyncMock()
    entry.runtime_data.coordinator = coord
    snap = _build_device_snapshot(
        "box", "Litter", props, {}, 0, product_name="Neakasa_M9"
    )
    coord.data = {"box": snap}
    coord.device_snapshot.return_value = snap
    entities = []
    for platform in (button, switch, select, number):
        await platform.async_setup_entry(hass, entry, entities.extend)
        rediscover = coord.async_add_listener.call_args.args[0]
        rediscover()
    by_key = {entity.translation_key: entity for entity in entities}
    assert len(by_key) == len(entities)
    assert len({entity.unique_id for entity in entities}) == len(entities)
    return coord, by_key


async def test_only_supported_controls_are_discovered(hass, mock_config_entry):
    _, entities = await _discover(hass, mock_config_entry, _CONTROLS)
    assert set(entities) == {
        "refresh_data",
        "clean",
        "level",
        "stop_clean",
        "stop_level",
        "child_lock",
        "silent_mode",
        "auto_level",
        "do_not_disturb",
        "toilet_reminder",
        "cleaning_mode",
    }
    for name, entity in entities.items():
        if name != "refresh_data":
            assert entity.device_info["model"] == "M9"


@pytest.mark.parametrize("action", ["clean", "level", "stop_clean", "stop_level"])
async def test_only_starts_require_opt_in(hass, mock_config_entry, action):
    coord, entities = await _discover(hass, mock_config_entry, _CONTROLS)
    control = entities[action]
    assert control.entity_registry_enabled_default is action.startswith("stop_")
    if action in ("clean", "level"):
        assert control.unique_id != f"box-{action}"
    await control.async_press()
    coord.invoke_service.assert_awaited_once_with("box", action)


@pytest.mark.parametrize(
    ("name", "code"), [("manual", 0), ("automatic", 1), ("kitten", 2)]
)
async def test_mode_is_one_setting_and_keeps_its_schedule(
    hass, mock_config_entry, name, code
):
    coord, entities = await _discover(hass, mock_config_entry, _CONTROLS)
    mode = entities["cleaning_mode"]
    assert mode.state == "kitten"
    assert set(mode.options) == {"manual", "automatic", "kitten"}
    await mode.async_select_option(name)
    coord.set_property.assert_awaited_once_with(
        "box", "clean_cfg", {**_SCHEDULE, "cleanType": code}
    )
    assert coord.data["box"].clean_cfg["cleanType"] == 2


async def test_unsupported_modes_are_unknown(hass, mock_config_entry):
    coord, entities = await _discover(
        hass, mock_config_entry, {"cleanConfig": {"value": {"cleanType": 99}}}
    )
    mode = entities["cleaning_mode"]
    assert mode.current_option is None
    with pytest.raises(ServiceValidationError):
        await mode.async_select_option("unsupported")
    coord.device_snapshot.return_value = None
    assert mode.current_option is None
    with pytest.raises(ServiceValidationError):
        await mode.async_select_option("automatic")
    coord.set_property.assert_not_awaited()


async def test_unknown_settings_remain_unknown(hass, mock_config_entry):
    _, entities = await _discover(hass, mock_config_entry, {})
    for name in (
        "child_lock",
        "auto_level",
        "silent_mode",
        "do_not_disturb",
        "toilet_reminder",
        "cleaning_mode",
    ):
        assert entities[name].state is None


async def test_boolean_settings_and_dnd_window(hass, mock_config_entry):
    coord, entities = await _discover(hass, mock_config_entry, _CONTROLS)
    for name in ("child_lock", "silent_mode", "auto_level", "toilet_reminder"):
        control = entities[name]
        assert control.is_on is (name in ("child_lock", "toilet_reminder"))
        await control.async_turn_off()
        coord.set_property.assert_awaited_with("box", name, 0)
        await control.async_turn_on()
        coord.set_property.assert_awaited_with("box", name, 1)
    dnd = entities["do_not_disturb"]
    assert dnd.state == "off"
    await dnd.async_turn_on()
    coord.set_property.assert_awaited_with("box", "dnd_cfg", {**_WINDOW, "active": 1})
    assert coord.data["box"].dnd_cfg["active"] == 0


async def test_control_updates_skip_duplicate_reports(hass, mock_config_entry):
    coord, entities = await _discover(hass, mock_config_entry, _CONTROLS)
    coord.state_fingerprint.return_value = "scan"
    for name in ("toilet_reminder", "cleaning_mode"):
        control = entities[name]
        control.async_write_ha_state = MagicMock()
        control._handle_coordinator_update()
        control._handle_coordinator_update()
        control.async_write_ha_state.assert_called_once()
