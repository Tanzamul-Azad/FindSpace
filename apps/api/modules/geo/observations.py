"""Recent Dhaka route samples. No trip identifiers, positions, collection or persistence."""

import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import median
from typing import Any, TextIO
from zoneinfo import ZoneInfo

from .travel import travel_from

_DHAKA = ZoneInfo("Asia/Dhaka")
_MIN_DAYS = 4
_MAX_RECORDS = 2000
_MAX_LINE = 512
_KEYS = {"block", "to", "mode", "observed_at", "minutes"}


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Duplicate field.")
    return values


def _observation(line: str, block: str, to: str, mode: str) -> tuple[datetime, int]:
    row = json.loads(line, object_pairs_hook=_unique)
    if not isinstance(row, dict) or row.keys() != _KEYS:
        raise ValueError("Unexpected fields.")
    if (row["block"], row["to"], row["mode"]) != (block, to, mode):
        raise ValueError("Wrong route or mode.")
    minutes, stamp = row["minutes"], row["observed_at"]
    if type(minutes) is not int or not 1 <= minutes <= 360:
        raise ValueError("Invalid minutes.")
    if not isinstance(stamp, str) or stamp[10:11] != "T":
        raise ValueError("Invalid timestamp.")
    when = datetime.fromisoformat(stamp)
    if when.tzinfo is None:
        raise ValueError("Missing offset.")
    return when.astimezone(_DHAKA), minutes


def commute_window(
    stream: TextIO,
    now: datetime,
    *,
    block: str,
    to: str,
    mode: str,
    weekday: int,
    hour: int,
) -> dict[str, Any]:
    """Weight each qualifying date once. Never borrow a different route or mode."""
    routes = travel_from(block)
    route = next((entry for entry in routes if entry.to == to), None)
    if route is None:
        raise ValueError("Unknown block or landmark.")
    if mode not in ("walk", "bus", "rickshaw") or not 0 <= hour <= 23 or not 0 <= weekday <= 6:
        raise ValueError("Invalid mode or time window.")
    samples: dict[date, list[int]] = defaultdict(list)
    for number in range(1, _MAX_RECORDS + 2):
        line = stream.readline(_MAX_LINE + 1)
        if not line:
            break
        if len(line) > _MAX_LINE or number > _MAX_RECORDS:
            raise ValueError("Input exceeds 2000 rows or 512 characters per row.")
        try:
            observed, minutes = _observation(line, block, to, mode)
            if observed > now:
                raise ValueError("Future timestamp.")
        except (ValueError, OverflowError):
            # Do not echo rejected lines. They might contain personal data.
            raise ValueError(f"Invalid route observation at line {number}.") from None
        if (
            observed > now - timedelta(weeks=8)
            and observed.weekday() == weekday
            and observed.hour == hour
        ):
            samples[observed.date()].append(minutes)
    result: dict[str, Any] = {
        "block": block,
        "to": to,
        "mode": mode,
        "weekday": weekday,
        "hour": hour,
        "time_zone": _DHAKA.key,
        "as_of": now.isoformat(),
        "days": len(samples),
        "minimum_days": _MIN_DAYS,
        "source": "insufficient",
        "minutes": None,
    }
    if len(samples) >= _MIN_DAYS:
        typical = median(median(day) for day in samples.values())
        result.update(source="observed_window", minutes=max(5, 5 * round(typical / 5)))
    elif route.mode == mode:
        result.update(source="daytime_estimate", minutes=route.minutes)
    return result
