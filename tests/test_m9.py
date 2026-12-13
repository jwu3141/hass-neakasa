"""Model routing, sensor semantics and coordinator boundaries for the M9."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, create_autospec

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.neakasa import binary_sensor, m9, sensor
from custom_components.neakasa.api_client import NeakasaApiClient
from custom_components.neakasa.coordinator import (
    NeakasaCoordinator,
    _build_device_snapshot,
)
from custom_components.neakasa.exceptions import NeakasaApiClientCommunicationError

_M9 = {
    "deviceName": "box",
    "categoryKey": "CatLitter",
    "productName": "Neakasa_M9",
    "iotId": "nine",
}
_NORMAL = {
    "deviceServiceMode": 1,
    "nowError": 0,
    "machineWeight": 4397,
    "trashCanWeight": 20,
    "trashCanPosi": 1,
    "machineOverWeight": 50000,
    "trashCanOverWeight": 2600,
    "activatedCarbonDaysLeft": 28,
    "activatedCarbonLife": 30,
    "cleanLevel": 1,
    "smoothAngle": 40,
    "deviceMsg": {"swVersion": "1.0.0", "hwVersion": "5"},
    "cleanConfig": {"cleanType": 2, "smartOrPeriod": 0, "cleanTime": 20},
    "DND_Mode": {
        "active": 0,
        "startTime": 82800,
        "endTime": 25200,
        "weekRept": "1111111",
    },
    "NetWorkStatus": {"WIFI_RSSI": -50, "WIFI_NAME": "private", "MAC_ADDR": "private"},
    "userOpenId": "private",
    "provisioningConfig": {"openId": "private"},
    "regionBaseurl": "private",
    "rebootReason": 16,
}
_VISIT = {
    "type": 1,
    "cat_id": 5,
    "start_time": 1700000000,
    "end_time": 1700000034,
    "weight": 4500,
    "unit": "g",
}
_CLEAN = {
    "type": 2,
    "cat_id": 5,
    "start_time": 1700002000,
    "end_time": 1700002115,
    "weight": 20,
    "unit": "",
}


def _props(**changes):
    return {k: {"time": 1234000, "value": v} for k, v in {**_NORMAL, **changes}.items()}


@pytest.fixture
def setup_box(hass, mock_config_entry):
    coord = NeakasaCoordinator(hass, mock_config_entry)
    mock_config_entry.runtime_data.coordinator = coord
    client = create_autospec(NeakasaApiClient, instance=True)
    coord._get_client = AsyncMock(return_value=client)
    client.get_devices.return_value = [_M9]
    client.get_device_status.return_value = {"status": 1}
    client.get_device_properties.return_value = _props()
    client.get_device_events.return_value = []
    client.get_records.return_value = {
        "record_list": [_CLEAN, _VISIT],
        "cat_list": [{"name": "Cat", "id": "5"}],
    }
    return coord, client


async def _discover(hass, entry, coord):
    result = []
    for platform in (sensor, binary_sensor):
        await platform.async_setup_entry(hass, entry, result.extend)
    return {e.unique_id: e for e in result}


async def test_mixed_discovery_and_identity(hass, mock_config_entry, setup_box):
    coord, client = setup_box
    coord.data = await coord.async_update_data()
    nine = coord.data["nine"]
    assert nine.is_m9
    assert nine.model == "M9"
    assert _build_device_snapshot(
        "id", "box", {}, {}, 0, product_key="a13iUBv0Li7"
    ).is_m9
    one = _build_device_snapshot(
        "one",
        "other",
        {"Sand": {"value": {"percent": 63}}},
        {},
        0,
        product_name="Neakasa_M1",
    )
    coord.data["one"] = one
    result = await _discover(hass, mock_config_entry, coord)
    assert "one-m9_status" not in result
    assert "nine-sand_percent" not in result
    assert "nine-current_status" not in result
    assert any(
        k.startswith("one-") and e.translation_key == "sand_percent"
        for k, e in result.items()
    )
    entities = {
        k.removeprefix("nine-"): e for k, e in result.items() if k.startswith("nine-")
    }
    expected = {
        "m9_status": "idle",
        "m9_error": "normal",
        "m9_carbon_days": 28,
        "m9_angle": 40,
        "m9_clean_time": 20,
        "m9_clean_strategy": "smart",
        "m9_clean_level": 1,
        "m9_machine_weight": 4397,
        "m9_bin_weight": 20,
        "m9_infrared": None,
        "m9_stool_weight": None,
        "m9_diagnostics": 16,
        "m9_last_clean_duration": 115,
        "firmware_version": "1.0.0",
        "wifi_rssi": -50,
        "stay_time": 34,
        "cat-5": 4.5,
    }
    for name, value in expected.items():
        assert entities[name].native_value == value, name
    assert entities["last_usage"].native_value.timestamp() == _VISIT["end_time"]
    assert (
        entities["cat-5"].extra_state_attributes["start_time"].timestamp()
        == _VISIT["start_time"]
    )
    assert (
        entities["m9_bin_weight"].extra_state_attributes["overload_threshold"] == 2600
    )
    assert entities["m9_carbon_days"].extra_state_attributes["configured_life"] == 30
    assert (
        entities["m9_machine_weight"].extra_state_attributes["overload_threshold"]
        == 50000
    )
    assert entities["bin_full"].is_on is None
    assert entities["m9_online"].is_on is True
    assert entities["m9_bin_present"].is_on is True
    assert entities["m9_problem"].is_on is False
    assert entities["m9_error"].extra_state_attributes["code"] == 0
    diag = entities["m9_diagnostics"].extra_state_attributes
    assert diag["properties"]["NetWorkStatus"] == {"WIFI_RSSI": -50}
    assert "private" not in json.dumps(diag)
    assert "private" not in json.dumps(await coord.async_get_device_schema())
    assert diag["reported_at_ms"]["machineWeight"] == 1234000
    client.get_device_properties.return_value = {}
    coord.data = await coord.async_update_data()
    for key in (
        "m9_status",
        "m9_error",
        "m9_clean_time",
        "m9_clean_strategy",
        "wifi_rssi",
    ):
        assert entities[key].native_value is None
    for key in ("m9_problem", "m9_bin_present", "m9_occupied", "m9_cleaning"):
        assert entities[key].is_on is None


async def test_operations_and_optional_events(hass, mock_config_entry, setup_box):
    coord, _client = setup_box
    coord.data = await coord.async_update_data()
    entities = await _discover(hass, mock_config_entry, coord)
    for code, label in m9.MODES.items():
        coord.data["nine"].m9 = _props(deviceServiceMode=code)
        assert entities["nine-m9_status"].native_value == label
        assert entities["nine-m9_occupied"].is_on is (code in (6, 10))
        assert entities["nine-m9_cleaning"].is_on is (code == 4)
    coord.data["nine"].m9 = _props(
        deviceServiceMode=-1, nowError=88, trashCanUsage=1, IR=56
    )
    assert entities["nine-m9_status"].native_value is None
    assert entities["nine-m9_status"].extra_state_attributes["code"] == -1
    assert entities["nine-m9_error"].native_value is None
    assert entities["nine-m9_problem"].is_on is True
    assert entities["nine-bin_full"].is_on is True
    assert entities["nine-m9_infrared"].native_value == 56
    coord.data["nine"].toilet_event = {
        "value": {"bbWeight": 11, "catWeight": 3630, "private": "ignore"}
    }
    weight = entities["nine-m9_stool_weight"]
    assert weight.native_value == 11
    assert weight.extra_state_attributes == {"bbWeight": 11, "catWeight": 3630}


async def test_restart_history_on_new_idle_stamp_and_independent_failures(setup_box):
    coord, client = setup_box
    coord.data = await coord.async_update_data()
    initial = coord.state_fingerprint("nine")
    client.get_device_status.return_value = {"status": 3}
    coord.data = await coord.async_update_data()
    assert coord.data["nine"].online is False
    assert initial != coord.state_fingerprint("nine")
    client.get_device_properties.return_value = _props(deviceServiceMode=4)
    coord.data = await coord.async_update_data()
    client.get_records.assert_awaited_once()
    client.get_device_events.return_value = [
        {"identifier": "toiletEvent", "value": {"bbWeight": 7}}
    ]
    client.get_device_properties.return_value = _props()
    client.get_device_properties.return_value["deviceServiceMode"]["time"] += 1
    coord.data = await coord.async_update_data()
    assert coord.data["nine"].toilet_event["value"]["bbWeight"] == 7
    assert client.get_records.await_count == 2
    client.get_device_properties.return_value["deviceServiceMode"]["time"] += 1
    client.get_device_status.side_effect = NeakasaApiClientCommunicationError("offline")
    client.get_device_events.side_effect = NeakasaApiClientCommunicationError(
        "no events"
    )
    coord.data = await coord.async_update_data()
    assert coord.data["nine"].online is None
    assert coord.data["nine"].toilet_event == {}


@pytest.mark.parametrize(
    ("service", "identifier", "key", "value"),
    [
        ("clean", "cleanNow", "bStartClean", 1),
        ("stop_clean", "cleanNow", "bStartClean", 0),
        ("level", "smoothNow", "bStartSmooth", 1),
        ("stop_level", "smoothNow", "bStartSmooth", 0),
    ],
)
async def test_command_dispatch(setup_box, service, identifier, key, value):
    coord, client = setup_box
    coord.data = await coord.async_update_data()
    coord.async_request_refresh = AsyncMock()
    if not value:
        client.get_device_properties.return_value = _props(nowError=1)
    await coord.invoke_service("nine", service)
    client.invoke_service.assert_awaited_once_with("nine", identifier, {key: value})
    coord.async_request_refresh.assert_awaited_once()


async def test_start_interlocks_require_uncached_device_state(setup_box):
    coord, client = setup_box
    coord.data = await coord.async_update_data()
    for props in [
        {},
        {**_props(), "deviceServiceMode": {"value": 1}},
        _props(deviceServiceMode=6),
        _props(deviceServiceMode=10),
        _props(nowError=1),
        _props(trashCanPosi=0),
        _props(trashCanWeight=2600),
        _props(machineWeight=None),
        _props(trashCanUsage=1),
    ]:
        client.get_device_properties.return_value = props
        with pytest.raises(HomeAssistantError):
            await coord.invoke_service("nine", "clean")
    client.get_device_properties.return_value = _props()
    client.get_device_status.return_value = {"status": 3}
    with pytest.raises(HomeAssistantError):
        await coord.invoke_service("nine", "level")
    coord.data = {}
    with pytest.raises(HomeAssistantError):
        await coord.invoke_service("nine", "clean")
    client.invoke_service.assert_not_awaited()
    client.clean_now.assert_not_awaited()


async def test_fresh_config_preserves_siblings_and_blocks_partial_writes(setup_box):
    coord, client = setup_box
    coord.data = await coord.async_update_data()
    fresh = {"cleanType": 2, "smartOrPeriod": 1, "cleanTime": 40, "future": 8}
    window = {**_NORMAL["DND_Mode"], "startTime": 18000}
    client.get_device_properties.return_value = _props(
        cleanConfig=fresh, DND_Mode=window
    )
    await coord.set_property(
        "nine", "clean_cfg", {**_NORMAL["cleanConfig"], "cleanType": 0}
    )
    client.set_device_properties.assert_awaited_with(
        "nine", {"cleanConfig": {**fresh, "cleanType": 0}}
    )
    assert not coord.data["nine"].young_cat_mode
    await coord.set_property("nine", "dnd_cfg", {"active": 1})
    client.set_device_properties.assert_awaited_with(
        "nine", {"DND_Mode": {**window, "active": 1}}
    )
    assert coord.data["nine"].dnd_active is True
    await coord.set_property("nine", "toilet_reminder", 1)
    client.set_device_properties.assert_awaited_with("nine", {"bToiletReminder": 1})
    assert coord.data["nine"].toilet_reminder is True
    client.get_device_properties.return_value = _props(
        cleanConfig={"cleanType": 2}, DND_Mode=None
    )
    for key in ("clean_cfg", "dnd_cfg"):
        with pytest.raises(HomeAssistantError):
            await coord.set_property("nine", key, {})
    assert client.set_device_properties.await_count == 3
