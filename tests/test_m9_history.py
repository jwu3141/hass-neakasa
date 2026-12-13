"""M9 history sensors read cached records in Home Assistant local time."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfMass, UnitOfTime
from homeassistant.util import dt as dt_util

from custom_components.neakasa.m9_history import latest_clean, latest_visit
from custom_components.neakasa.sensor.m9_average_weight_today import (
    NeakasaM9AverageWeightTodaySensor,
)
from custom_components.neakasa.sensor.m9_last_clean import NeakasaM9LastCleanSensor
from custom_components.neakasa.sensor.m9_last_clean_duration import (
    NeakasaM9LastCleanDurationSensor,
)
from custom_components.neakasa.sensor.m9_last_visit_weight import (
    NeakasaM9LastVisitWeightSensor,
)
from custom_components.neakasa.sensor.m9_visit_duration_today import (
    NeakasaM9VisitDurationTodaySensor,
)
from custom_components.neakasa.sensor.m9_visits_today import NeakasaM9VisitsTodaySensor

_MIDNIGHT = datetime(2026, 12, 13, tzinfo=ZoneInfo("Asia/Singapore"))
_START = int(_MIDNIGHT.timestamp())
_SENSORS = (
    NeakasaM9LastCleanSensor,
    NeakasaM9LastCleanDurationSensor,
    NeakasaM9LastVisitWeightSensor,
    NeakasaM9VisitsTodaySensor,
    NeakasaM9VisitDurationTodaySensor,
    NeakasaM9AverageWeightTodaySensor,
)


@pytest.fixture
async def coordinator(hass, monkeypatch) -> MagicMock:
    """Use a Singapore morning with records on both sides of local midnight."""
    await hass.config.async_set_time_zone("Asia/Singapore")
    monkeypatch.setattr(dt_util, "now", lambda: _MIDNIGHT + timedelta(hours=9))
    coord = MagicMock()
    coord.device_snapshot.return_value = SimpleNamespace(
        is_m9=True, cat_list=[], record_list=[]
    )
    return coord


def _record(kind: int, start: int, end: int, **kwargs) -> dict:
    return {
        "type": kind,
        "start_time": _START + start,
        "end_time": _START + end,
        **kwargs,
    }


def test_clean_uses_last_completed_cycle(coordinator) -> None:
    records = [
        _record(2, 0, 20),
        _record(1, 190, 210),
        _record(2, 60, 185, weight=20, unit=""),
        _record(2, 250, 230),
        _record(2, 300, 300),
        {"type": 2, "start_time": _START + 400, "end_time": 0},
    ]
    coordinator.device_snapshot.return_value.record_list = records
    cleaned = NeakasaM9LastCleanSensor(coordinator, {}, "m9")
    duration = NeakasaM9LastCleanDurationSensor(coordinator, {}, "m9")
    assert cleaned.native_value == datetime.fromtimestamp(_START + 185, tz=UTC)
    assert cleaned.device_class is SensorDeviceClass.TIMESTAMP
    assert duration.native_value == 125
    assert duration.native_unit_of_measurement == UnitOfTime.SECONDS
    assert duration.device_class is SensorDeviceClass.DURATION
    assert latest_clean(records).weight_kg is None


def test_visits_use_measured_weights_including_unmatched_cats(coordinator) -> None:
    records = [
        _record(1, 90, 110, cat_id=0, weight=10, unit="lb"),
        _record(2, 160, 210, weight=20, unit="kg"),
        _record(1, -100, -60, cat_id=8, weight=4.9, unit="kg"),
        _record(1, 0, 60, cat_id=7, weight=4.1, unit="kg"),
    ]
    coordinator.device_snapshot.return_value.record_list = records
    weight = NeakasaM9LastVisitWeightSensor(coordinator, {}, "m9")
    average = NeakasaM9AverageWeightTodaySensor(coordinator, {}, "m9")
    count = NeakasaM9VisitsTodaySensor(coordinator, {}, "m9")
    duration = NeakasaM9VisitDurationTodaySensor(coordinator, {}, "m9")
    assert weight.native_value == pytest.approx(4.5359237)
    assert weight.native_unit_of_measurement == UnitOfMass.KILOGRAMS
    assert average.native_value == pytest.approx((4.5359237 + 4.1) / 2)
    assert average.device_class is SensorDeviceClass.WEIGHT
    assert count.native_value == 2
    assert count.extra_state_attributes["visits"][1] == {
        "start_time": _START,
        "end_time": _START + 60,
        "duration_seconds": 60,
        "weight_kg": 4.1,
    }
    assert count.state_class is SensorStateClass.TOTAL_INCREASING
    assert duration.native_value == 80
    assert duration.native_unit_of_measurement == UnitOfTime.SECONDS
    assert latest_visit(records, cat_id="7").weight_kg == 4.1
    assert latest_visit(records, cat_id=9) is None


@pytest.mark.parametrize(
    ("weight", "unit"),
    [
        (0, "kg"),
        (False, "kg"),
        (-1, "kg"),
        (float("nan"), "kg"),
        (float("inf"), "kg"),
        (1, "unknown"),
        (1, None),
        ("bad", "kg"),
    ],
)
def test_invalid_weight_does_not_hide_the_visit(coordinator, weight, unit) -> None:
    coordinator.device_snapshot.return_value.record_list = [
        _record(1, 0, 60, weight=4000, unit="g"),
        _record(1, 90, 120, weight=weight, unit=unit),
    ]
    assert NeakasaM9LastVisitWeightSensor(coordinator, {}, "m9").native_value is None
    assert NeakasaM9AverageWeightTodaySensor(coordinator, {}, "m9").native_value == 4
    assert NeakasaM9VisitsTodaySensor(coordinator, {}, "m9").native_value == 2
    assert NeakasaM9VisitDurationTodaySensor(coordinator, {}, "m9").native_value == 90


def test_empty_day_and_malformed_rows(coordinator) -> None:
    coordinator.device_snapshot.return_value.record_list = [
        None,
        {},
        _record(3, 100, 110),
        _record(True, 120, 130),
        _record(1, 160, 140),
        _record(1, 86_400, 86_450),
        {"type": 1, "start_time": True, "end_time": _START},
        {"type": 1, "start_time": False, "end_time": True},
        {"type": 1, "start_time": _START, "end_time": "invalid"},
        {"type": 1, "start_time": _START},
    ]
    assert NeakasaM9VisitsTodaySensor(coordinator, {}, "m9").native_value == 0
    assert NeakasaM9VisitDurationTodaySensor(coordinator, {}, "m9").native_value == 0
    assert NeakasaM9AverageWeightTodaySensor(coordinator, {}, "m9").native_value is None
    assert NeakasaM9LastVisitWeightSensor(coordinator, {}, "m9").native_value is None
    assert NeakasaM9LastCleanSensor(coordinator, {}, "m9").native_value is None
    assert NeakasaM9LastCleanDurationSensor(coordinator, {}, "m9").native_value is None


def test_day_rollover_with_cached_records(coordinator, monkeypatch) -> None:
    coordinator.device_snapshot.return_value.record_list = [
        _record(1, 0, 80, weight=3.1, unit="kg")
    ]
    count = NeakasaM9VisitsTodaySensor(coordinator, {}, "m9")
    average = NeakasaM9AverageWeightTodaySensor(coordinator, {}, "m9")
    count.async_write_ha_state = MagicMock()
    coordinator.state_fingerprint.side_effect = ["today", "today", "tomorrow"]
    count._handle_coordinator_update()
    count._handle_coordinator_update()
    count.async_write_ha_state.assert_called_once()
    assert count.native_value == 1
    assert average.native_value == 3.1
    monkeypatch.setattr(dt_util, "now", lambda: _MIDNIGHT + timedelta(days=1))
    count._handle_coordinator_update()
    assert count.async_write_ha_state.call_count == 2
    assert count.native_value == 0
    assert average.native_value is None


@pytest.mark.parametrize("sensor_class", _SENSORS)
def test_missing_device_and_identity(coordinator, sensor_class) -> None:
    sensor = sensor_class(coordinator, {}, "m9")
    assert sensor.unique_id == f"m9-{sensor.translation_key}"
    assert not sensor.should_poll
    coordinator.device_snapshot.return_value = None
    assert sensor.native_value is None


def test_missing_visit_units_use_only_the_matching_profile(coordinator) -> None:
    from custom_components.neakasa.coordinator import _build_device_snapshot

    rows = [
        _record(1, 10, 40, cat_id=1, weight=3500, unit="g"),
        _record(1, 50, 80, cat_id=1, weight=4.1, unit=""),
        _record(1, 90, 120, cat_id=2, weight=10),
        _record(1, 130, 150, cat_id=3, weight=6, unit=""),
        _record(1, 160, 180, cat_id=0, weight=5, unit=""),
        _record(1, 190, 210, cat_id=1, weight=4, unit="invalid"),
        _record(2, 220, 240, cat_id=1, weight=20, unit=""),
    ]
    profiles = [
        {"id": "1", "name": "Miso", "unit": "kg", "weight": 4.0},
        {"id": 2, "name": "Mochi", "unit": "lb", "weight": 9.0},
        {"id": 0, "name": "Unknown", "unit": "kg"},
    ]
    snap = _build_device_snapshot(
        "box",
        "box",
        {},
        {"cat_list": profiles, "record_list": rows},
        0,
        product_name="Neakasa_M9",
    )
    assert rows[1]["unit"] == ""
    assert "unit" not in rows[2]
    assert [r["unit"] for r in snap.record_list] == [
        "g",
        "kg",
        "lb",
        "",
        "",
        "invalid",
        "",
    ]
    coordinator.device_snapshot.return_value = snap
    avg = NeakasaM9AverageWeightTodaySensor(coordinator, {}, "box")
    assert avg.native_value == pytest.approx((3.5 + 4.1 + 4.5359237) / 3)
    assert latest_visit(snap.record_list, cat_id=1).weight_kg is None
    assert latest_visit(snap.record_list, cat_id=2).weight_kg == pytest.approx(
        4.5359237
    )
