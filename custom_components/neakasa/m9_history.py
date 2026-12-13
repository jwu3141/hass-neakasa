"""Interpret completed M9 visit and clean records in the REST response."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from operator import attrgetter
from typing import TYPE_CHECKING

from homeassistant.const import UnitOfMass
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import MassConverter

if TYPE_CHECKING:
    from collections.abc import Iterator

type _Records = Sequence[object]
_VISIT = 1
_CLEAN = 2


@dataclass(frozen=True, slots=True)
class NeakasaM9Record:
    """A completed activity in Unix seconds, with optional measured cat weight."""

    start_time: int
    end_time: int
    weight_kg: float | None

    @property
    def duration(self) -> int:
        """Return occupied or cleaning time in seconds."""
        return self.end_time - self.start_time


def weight_kg(row: Mapping[str, object]) -> float | None:
    """Convert a measured or profile weight only when its unit is known."""
    weight = row.get("weight")
    unit = row.get("unit")
    if (
        isinstance(weight, bool)
        or not isinstance(weight, (int, float))
        or not isfinite(weight)
        or weight <= 0
        or not isinstance(unit, str)
        or unit not in MassConverter.VALID_UNITS
    ):
        return None
    return MassConverter.convert(weight, unit, UnitOfMass.KILOGRAMS)


def resolve_visit_units(
    records: _Records,
    profiles: _Records,
) -> list[dict[str, object]]:
    """Fill blank visit units from the matching profile without editing cached rows."""
    units = {
        str(cat["id"]).strip(): cat["unit"]
        for cat in profiles
        if isinstance(cat, dict)
        and cat.get("id") is not None
        and str(cat["id"]).strip() not in ("", "0")
        and isinstance(cat.get("unit"), str)
    }
    result = []
    for row in records:
        if not isinstance(row, dict):
            continue
        unit = row.get("unit")
        if row.get("type") == _VISIT and (
            unit is None or (isinstance(unit, str) and not unit.strip())
        ):
            profile_unit = units.get(str(row.get("cat_id")).strip())
            if profile_unit:
                result.append({**row, "unit": profile_unit})
                continue
        result.append(row)
    return result


def _completed(
    records: _Records,
    kind: int,
    *,
    cat_id: str | int | None = None,
) -> Iterator[NeakasaM9Record]:
    now = dt_util.now().timestamp()
    for row in records:
        if not isinstance(row, Mapping):
            continue
        entry_type = row.get("type")
        if isinstance(entry_type, bool) or entry_type != kind:
            continue
        if cat_id is not None and str(row.get("cat_id")).strip() != str(cat_id).strip():
            continue
        start, end = row.get("start_time"), row.get("end_time")
        if (
            isinstance(start, bool)
            or isinstance(end, bool)
            or not isinstance(start, int)
            or not isinstance(end, int)
            or not 0 < start < end <= now
        ):
            continue
        yield NeakasaM9Record(start, end, weight_kg(row) if kind == _VISIT else None)


def latest_visit(
    records: _Records, *, cat_id: str | int | None = None
) -> NeakasaM9Record | None:
    """Return the last completed visit, including unmatched cats by default."""
    return max(
        _completed(records, _VISIT, cat_id=cat_id),
        key=attrgetter("end_time"),
        default=None,
    )


def latest_clean(records: _Records) -> NeakasaM9Record | None:
    """Return the last completed clean regardless of the order of the records."""
    return max(_completed(records, _CLEAN), key=attrgetter("end_time"), default=None)


def visits_today(records: _Records) -> list[NeakasaM9Record]:
    """Group completed visits by their start date in Home Assistant local time."""
    midnight = dt_util.start_of_local_day().timestamp()
    return [row for row in _completed(records, _VISIT) if row.start_time >= midnight]
