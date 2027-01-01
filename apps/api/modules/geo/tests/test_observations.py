import json
from datetime import UTC, datetime, timedelta
from io import StringIO
from typing import Any
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from modules.geo.observations import commute_window

pytestmark = pytest.mark.django_db
# Sunday UTC, Monday 00:30 in Dhaka.
_MONDAY = datetime(2026, 12, 27, 18, 30, tzinfo=UTC)
_NOW = _MONDAY + timedelta(minutes=15)


def _line(**overrides: Any) -> str:
    row = {
        "block": "east-rampura",
        "to": "ewu",
        "mode": "walk",
        "observed_at": _MONDAY.isoformat(),
        "minutes": 10,
    }
    return json.dumps({**row, **overrides}) + "\n"


def _estimate(lines: str, mode: str = "walk") -> dict[str, Any]:
    return commute_window(
        StringIO(lines),
        _NOW,
        block="east-rampura",
        to="ewu",
        mode=mode,
        weekday=0,
        hour=0,
    )


def test_window_uses_dhaka_weekday_and_equal_weight_per_date() -> None:
    lines = "".join(
        _line(minutes=minutes, observed_at=(_MONDAY - timedelta(weeks=i)).isoformat())
        for i, minutes in enumerate([120, 10, 15, 25])
    )
    lines += _line(minutes=120) * 20
    lines += _line(minutes=180, observed_at=(_MONDAY - timedelta(weeks=8)).isoformat())
    lines += _line(minutes=180, observed_at=(_MONDAY - timedelta(days=1)).isoformat())
    lines += _line(minutes=180, observed_at=(_MONDAY - timedelta(weeks=5, hours=2)).isoformat())
    result = _estimate(lines)
    assert result["source"] == "observed_window"
    assert result["days"] == 4
    assert result["minutes"] == 20


def test_sparse_evidence_only_falls_back_to_a_matching_daytime_mode() -> None:
    result = _estimate(_line() * 5)
    assert result["days"] == 1
    assert result["source"] == "daytime_estimate"
    assert result["minutes"] > 0
    result = _estimate("", mode="bus")
    assert result["source"] == "insufficient"
    assert result["minutes"] is None


@pytest.mark.parametrize(
    "line",
    [
        "{",
        "[]",
        "{}",
        _line().replace("{", '{"minutes": 1,'),
        _line(minutes=False),
        _line(minutes=0),
        _line(minutes=361),
        _line(observed_at="2026-12-20T10:00"),
        _line(observed_at="2027-01-01T00:00:00Z"),
        _line(block="any"),
        _line(mode="bus"),
        _line(to="du"),
        _line(latitude=9),
    ],
)
def test_malformed_or_mixed_route_input_fails_as_a_batch(line: str) -> None:
    with pytest.raises(ValueError, match="line 2"):
        _estimate(_line() + line)


def test_stream_limits() -> None:
    with pytest.raises(ValueError, match="512"):
        _estimate(" " * 513)
    with pytest.raises(ValueError, match="2000"):
        _estimate(_line() * 2001)


def _command(batch: str, stdout: StringIO) -> None:
    with patch("sys.stdin", StringIO(batch)):
        call_command(
            "commute_window",
            "--block",
            "east-rampura",
            "--to",
            "ewu",
            "--mode",
            "walk",
            "--hour",
            "0",
            "--weekday",
            "0",
            stdout=stdout,
        )


def test_command_handles_empty_evidence_and_never_echoes_invalid_data() -> None:
    stdout = StringIO()
    _command("", stdout)
    assert json.loads(stdout.getvalue())["source"] == "daytime_estimate"
    with pytest.raises(CommandError, match="line 1") as error:
        _command(_line(private_field="sensitive"), stdout)
    assert "sensitive" not in str(error.value) + stdout.getvalue()
