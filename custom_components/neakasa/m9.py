"""Wire contracts observed on the Singapore M9 and its Aliyun model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN

if TYPE_CHECKING:
    from .api_client import NeakasaApiClient

EXPECTED = (
    "deviceServiceMode",
    "nowError",
    "trashCanPosi",
    "cleanConfig",
    "machineWeight",
    "trashCanWeight",
    "deviceMsg",
    "NetWorkStatus",
    "childLockOnOff",
    "autoLevel",
    "silentMode",
    "DND_Mode",
    "activatedCarbonDaysLeft",
    "bToiletReminder",
)
MODES = {
    1: "idle",
    2: "returning_home",
    3: "leveling",
    4: "cleaning",
    5: "emptying",
    6: "cat_present",
    7: "paused",
    8: "fault",
    9: "weight_recovery",
    10: "animal_detected",
    11: "initializing",
    12: "powered_off",
}
ERRORS = (
    "normal",
    "motor_stalled",
    "motor_pulse",
    "hall_sensor",
    "machine_scale",
    "bin_scale",
    "coprocessor",
    "bin_overload",
    "machine_overload",
    "chamber_missing",
    "bin_missing",
    "relay",
    "provisioning",
    "factory_setup",
    "machine_calibration",
    "machine_uncalibrated",
    "bin_uncalibrated",
    "bin_calibration",
    "animal_detected",
)
OCCUPIED = (6, 10)
KITTEN = 2
CLEANING = 4
IDLE = 1
ONLINE = 1
SERVICES = {
    "clean": ("cleanNow", {"bStartClean": 1}),
    "stop_clean": ("cleanNow", {"bStartClean": 0}),
    "level": ("smoothNow", {"bStartSmooth": 1}),
    "stop_level": ("smoothNow", {"bStartSmooth": 0}),
}


def matches(product_name: str, product_key: str) -> bool:
    """Identify the model even if a partial property read lacks its usual keys."""
    name = str(product_name).lower().replace("_", "").replace(" ", "").replace("-", "")
    return name in {"neakasam9", "m9"} or product_key == "a13iUBv0Li7"


def integer(props: dict[str, Any], key: str) -> int | None:
    """Read an integer without treating a missing, boolean or corrupt value as zero."""
    entry = props.get(key)
    raw = entry.get("value") if isinstance(entry, dict) else None
    return raw if type(raw) is int else None


def flag(raw: object) -> bool | None:
    """Interpret only the two values defined by a binary property."""
    return bool(raw) if type(raw) is int and raw in (0, 1) else None


def unavailable() -> HomeAssistantError:
    """Provide a translatable refusal when the M9 cannot confirm a write."""
    return HomeAssistantError(
        translation_domain=DOMAIN, translation_key="m9_unavailable"
    )


def merge_config(
    key: str, fresh: dict[str, Any], changes: dict[str, Any]
) -> dict[str, Any]:
    """Keep the machine's other settings intact, including any firmware additions."""
    if key == "cleanConfig":
        field = "cleanType"
        valid = (
            type(fresh.get(field)) is int
            and fresh[field] in (0, 1, 2)
            and flag(fresh.get("smartOrPeriod")) is not None
            and type(fresh.get("cleanTime")) is int
            and type(changes.get(field)) is int
            and changes[field] in (0, 1, 2)
        )
    else:
        field = "active"
        valid = (
            flag(fresh.get(field)) is not None
            and type(fresh.get("startTime")) is int
            and type(fresh.get("endTime")) is int
            and isinstance(fresh.get("weekRept"), str)
            and flag(changes.get(field)) is not None
        )
    if not valid:
        raise unavailable()
    return {**fresh, field: changes[field]}


def ready(props: dict[str, Any]) -> bool:
    """Check the reported idle state, error, bin and configured overload limits."""
    for key, expected in (
        ("deviceServiceMode", IDLE),
        ("nowError", 0),
        ("trashCanPosi", 1),
    ):
        if integer(props, key) != expected:
            return False
        stamp = props[key].get("time")
        if type(stamp) is not int or stamp <= 0:
            return False
    for prefix in ("machine", "trashCan"):
        weight = integer(props, prefix + "Weight")
        limit = integer(props, prefix + "OverWeight")
        if weight is None or limit is None or limit <= 0 or weight >= limit:
            return False
    return "trashCanUsage" not in props or integer(props, "trashCanUsage") == 0


async def invoke(client: NeakasaApiClient, iot_id: str, service: str) -> None:
    """Check a fresh read before motion, keeping stop available during a fault."""
    identifier, args = SERVICES[service]
    if service in ("clean", "level"):
        status = await client.get_device_status(iot_id)
        if type(status.get("status")) is not int or status["status"] != ONLINE:
            raise unavailable()
        props = await client.get_device_properties(iot_id)
        if not isinstance(props, dict) or not ready(props):
            raise unavailable()
    await client.invoke_service(iot_id, identifier, dict(args))
