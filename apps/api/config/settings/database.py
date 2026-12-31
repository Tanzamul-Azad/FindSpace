"""Bound connection and query waits consistently on both PostgreSQL roles."""

from typing import Any

from django.core.exceptions import ImproperlyConfigured


def apply_timeouts(
    databases: dict[str, Any], *, connect_seconds: int, statement_ms: int, lock_ms: int
) -> None:
    if connect_seconds < 2 or statement_ms < 0 or lock_ms < 0:
        raise ImproperlyConfigured("Invalid database timeouts")
    for database in databases.values():
        options = database.setdefault("OPTIONS", {})
        options.setdefault("connect_timeout", connect_seconds)
        # Deployment defaults win over arbitrary per-URL wait budgets. Zero
        # explicitly disables a timeout for an operator's maintenance command.
        options["options"] = " ".join(
            (
                options.get("options", ""),
                f"-c statement_timeout={statement_ms}",
                f"-c lock_timeout={lock_ms}",
            )
        ).strip()
