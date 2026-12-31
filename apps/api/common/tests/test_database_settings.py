from typing import Any

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.settings.database import apply_timeouts


def test_limits_apply_to_both_roles_without_overwriting_tls_or_app_options() -> None:
    databases: dict[str, Any] = {
        "default": {"OPTIONS": {"options": "-c timezone=UTC", "sslmode": "verify-full"}},
        "replica": {"OPTIONS": {"connect_timeout": 6}},
    }
    apply_timeouts(databases, connect_seconds=3, statement_ms=5000, lock_ms=1500)
    assert databases["default"]["OPTIONS"] == {
        "options": "-c timezone=UTC -c statement_timeout=5000 -c lock_timeout=1500",
        "connect_timeout": 3,
        "sslmode": "verify-full",
    }
    assert databases["replica"]["OPTIONS"] == {
        "options": "-c statement_timeout=5000 -c lock_timeout=1500",
        "connect_timeout": 6,
    }


def test_maintenance_override_and_bad_timeouts() -> None:
    db: dict[str, Any] = {"default": {}}
    apply_timeouts(db, connect_seconds=3, statement_ms=0, lock_ms=0)
    assert db["default"]["OPTIONS"]["options"] == "-c statement_timeout=0 -c lock_timeout=0"
    for connect, statement, lock in [(0, 1, 1), (3, -1, 1), (3, 1, -1)]:
        with pytest.raises(ImproperlyConfigured):
            apply_timeouts(db, connect_seconds=connect, statement_ms=statement, lock_ms=lock)
