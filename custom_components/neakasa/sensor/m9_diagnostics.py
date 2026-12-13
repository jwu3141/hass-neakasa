"""Additional M9 telemetry for templates and firmware troubleshooting."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from ..m9_entity import NeakasaM9Entity

# Only explicitly reviewed fields can enter Home Assistant's state history.
# In particular, never copy provisioning, account, network or server addresses.
_SCALARS = (
    "GenHighSvcEnv",
    "activatedCarbonDaysLeft",
    "activatedCarbonLife",
    "autoLevel",
    "bRegionLock",
    "bToiletReminder",
    "childLockOnOff",
    "cleanLevel",
    "devMode",
    "deviceServiceMode",
    "dumpConfig",
    "forceUpdateBase",
    "IR",
    "is12HourFormat",
    "machineOverWeight",
    "machineWeight",
    "motorStuckCur",
    "nowError",
    "rebootReason",
    "region",
    "rssi",
    "silentMode",
    "smoothAngle",
    "timestamp",
    "toleranceHall",
    "trashCanOverWeight",
    "trashCanPosi",
    "trashCanUsage",
    "trashCanWeight",
    "unit_pref",
)
_MEMBERS = {
    "DND_Mode": ("active", "startTime", "endTime", "weekRept"),
    "NetWorkStatus": ("WIFI_RSSI",),
    "catLitterMsg": ("catLitterType", "catLitterCoefficient"),
    "cleanConfig": ("cleanType", "smartOrPeriod", "cleanTime"),
    "copcMsg": ("irThreshold", "copcMode", "version"),
    "datePoint": ("pointType", "param1", "param2"),
    "deviceAllStatus": ("trashCanInPosi",),
    "deviceMsg": ("devType", "swVersion", "devMode", "hwVersion"),
    "disconn": ("lockCnt", "rssi", "disconnReason", "reconnFailed", "ts"),
    "timeZoneMsg": ("dst", "year", "zone", "timeZoneID"),
    "weightSlope": (
        "trashCanSlope",
        "machineSlope_k0",
        "machineSlope_k1",
        "machineSlope_k2",
        "machineSlope_k3",
    ),
}


class NeakasaM9DiagnosticsSensor(NeakasaM9Entity, SensorEntity):
    """Raw diagnostic values with the most recent reboot code as state."""

    _attr_translation_key = "m9_diagnostics"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:chip"
    _source = "rebootReason"

    @property
    def native_value(self) -> int | None:
        """Return the device's last reboot reason code."""
        return self._reading

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose selected values and the corresponding Unix millisecond timestamps."""
        fields: dict[str, Any] = {}
        stamps: dict[str, int] = {}
        for key, entry in self._props.items():
            if not isinstance(entry, dict):
                continue
            value = entry.get("value")
            if key in _MEMBERS and isinstance(value, dict):
                value = {
                    k: value[k]
                    for k in _MEMBERS[key]
                    if isinstance(value.get(k), (int, float, str))
                }
            elif key not in _SCALARS or not isinstance(value, (int, float, str)):
                continue
            fields[key] = value
            if type(entry.get("time")) is int:
                stamps[key] = entry["time"]
        return {"properties": fields, "reported_at_ms": stamps}
