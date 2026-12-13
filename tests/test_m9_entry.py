"""Exercise M9 discovery and removal through Home Assistant's entry manager."""

from __future__ import annotations

from unittest.mock import MagicMock, create_autospec, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_FRIENDLY_NAME,
    ATTR_UNIT_OF_MEASUREMENT,
    CONF_PASSWORD,
    CONF_USERNAME,
    STATE_UNAVAILABLE,
    UnitOfMass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.neakasa.api_client import NeakasaApiClient
from custom_components.neakasa.config_flow import NeakasaConfigFlow
from custom_components.neakasa.const import DOMAIN


async def _check_profile_discovery(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    cloud: MagicMock,
    device_id: str,
    last_weight_id: str,
) -> None:
    """Discover Miso on the next return to idle, without reloading the entry."""
    registry = er.async_get(hass)

    def registered() -> dict[str, str]:
        return {
            entity.unique_id: entity.entity_id
            for entity in er.async_entries_for_device(
                registry, device_id, include_disabled_entities=True
            )
        }

    before = registered()
    assert not any(key.startswith("box-cat-") for key in before)
    cloud.get_device_properties.return_value = {
        **cloud.get_device_properties.return_value,
        "deviceServiceMode": {"value": 1, "time": 1_780_000_035_000},
    }
    cloud.get_records.return_value = {
        "cat_list": [{"id": 7, "name": "Miso", "weight": 4.0, "unit": "kg"}],
        "record_list": [
            {
                "type": 1,
                "cat_id": 7,
                "start_time": 1_780_000_000,
                "end_time": 1_780_000_035,
                "weight": 4.25,
                "unit": "",
            }
        ],
    }
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert cloud.get_records.await_count == 2
    after = registered()
    assert after.keys() - before.keys() == {"box-cat-7", "box-cat-7-profile-weight"}
    for entity_id, name, weight in (
        (last_weight_id, "Laundry Cat weight at last visit", 4.25),
        (after["box-cat-7"], "Laundry Cat weight · Miso", 4.25),
        (after["box-cat-7-profile-weight"], "Laundry Profile weight · Miso", 4.0),
    ):
        state = hass.states.get(entity_id)
        assert state.attributes[ATTR_FRIENDLY_NAME] == name
        assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == UnitOfMass.KILOGRAMS
        assert float(state.state) == weight
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert registered() == after


async def test_m9_setup_and_unload(hass: HomeAssistant) -> None:
    """Register an M9, discover a new cat and keep motor starts opt-in."""
    cloud = create_autospec(NeakasaApiClient, instance=True)
    cloud.get_devices.return_value = [
        {
            "iotId": "box",
            "deviceName": "serial",
            "nickName": "Laundry",
            "categoryKey": "CatLitter",
            "productName": "Neakasa_M9",
        }
    ]
    cloud.get_device_properties.return_value = {
        "deviceServiceMode": {"value": 6, "time": 1_780_000_000_000},
        "nowError": {"value": 0},
        "trashCanPosi": {"value": 1},
        "cleanConfig": {"value": {"cleanType": 2, "smartOrPeriod": 0, "cleanTime": 20}},
        "silentMode": {"value": 1},
    }
    cloud.get_device_status.return_value = {"status": 1}
    cloud.get_device_events.return_value = []
    cloud.get_records.return_value = {
        "cat_list": [],
        "record_list": [
            {
                "type": 1,
                "cat_id": 0,
                "start_time": 1_730_000_000,
                "end_time": 1_730_000_035,
                "weight": 4.2,
                "unit": "kg",
            }
        ],
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=NeakasaConfigFlow.VERSION,
        unique_id="account:test@example.com",
        data={CONF_USERNAME: "test@example.com", CONF_PASSWORD: "dummy"},
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.neakasa.coordinator.get_shared_api", return_value=cloud
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED
        try:
            device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, "box")})
            assert device is not None
            assert device.name == "Laundry"
            assert device.model == "M9"
            entities = {
                entity.translation_key: entity
                for entity in er.async_entries_for_device(
                    er.async_get(hass), device.id, include_disabled_entities=True
                )
            }
            assert "sand_percent" not in entities
            status = hass.states.get(entities["m9_status"].entity_id)
            assert status.state == "cat_present"
            assert status.attributes[ATTR_FRIENDLY_NAME] == "Laundry Operating mode"
            assert hass.states.get(entities["m9_occupied"].entity_id).state == "on"
            assert (
                hass.states.get(entities["m9_last_visit_weight"].entity_id).state
                == "4.2"
            )
            assert hass.states.get(entities["silent_mode"].entity_id).state == "on"
            assert (
                hass.states.get(entities["cleaning_mode"].entity_id).state == "kitten"
            )
            for action in ("clean", "level"):
                start = entities[action]
                assert start.disabled_by is er.RegistryEntryDisabler.INTEGRATION
                assert hass.states.get(start.entity_id) is None
                assert hass.states.get(entities[f"stop_{action}"].entity_id) is not None
            cloud.get_records.assert_awaited_once_with("serial")
            await _check_profile_discovery(
                hass,
                entry,
                cloud,
                device.id,
                entities["m9_last_visit_weight"].entity_id,
            )
            cloud.invoke_service.assert_not_awaited()
            cloud.set_device_properties.assert_not_awaited()
        finally:
            assert await hass.config_entries.async_unload(entry.entry_id)
            await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.NOT_LOADED
        assert hass.states.get(status.entity_id).state == STATE_UNAVAILABLE
