from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone

from common.models import IdempotencyRecord
from conftest import Api, staff
from modules.identity.checks import live_configuration


def test_private_results_and_errors_are_never_stored(api: Api, settings: Any) -> None:
    # A functioning cache is necessary to exercise the public opt-in branch.
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "privacy-directives",
        }
    }
    for path in ("/v1/auth/session", "/v1/me/messages", "/v1/staff/log"):
        response = api.get(path)
        assert "no-store" in response["Cache-Control"]
        assert "Cookie" in response["Vary"]
    api.sign_in()
    for path in ("/v1/auth/session", "/v1/me/messages", "/v1/me/messages/questions"):
        response = api.get(path)
        assert response.status_code == 200
        assert "no-store" in response["Cache-Control"]
    assert api.get("/v1/listings")["Cache-Control"].startswith("public,")
    assert api.get("/v1/staff/log").status_code == 403
    assert api.call("POST", "/v1/auth/signout").status_code == 204
    assert api.get("/v1/me/messages").status_code in (401, 403)


def test_legacy_browser_action_still_replays_after_scope_change(api: Api) -> None:
    path = "/v1/search-impressions"
    key = "browser-action"
    body = {"filters": "type=seat"}
    assert api.call("POST", path, body, key=key).status_code == 204
    legacy = f"s:{api.client.session.session_key}"
    record = IdempotencyRecord.objects.get(key=key)
    assert record.scope.startswith("browser:")
    IdempotencyRecord.objects.filter(pk=record.pk).update(scope=legacy)
    assert api.call("POST", path, body, key=key).status_code == 204
    assert api.call("POST", path, {"filters": "type=flat"}, key=key).status_code == 422
    assert IdempotencyRecord.objects.filter(key=key).count() == 1


def test_invalid_or_expired_staff_session_fails_closed(api: Api, settings: Any) -> None:
    settings.STAFF_SECOND_STEP = True
    staff(api, "admin")
    now = timezone.now()
    invalid: object
    for invalid in (
        None,
        "invalid",
        [],
        (now + timedelta(minutes=5)).timestamp(),
        (now - timedelta(hours=12)).timestamp(),
    ):
        session = api.client.session
        session["second_step_at"] = invalid
        session.save()
        response = api.get("/v1/staff/log")
        assert response.status_code == 403
        assert response.json()["code"] == "SECOND_STEP_NEEDED"


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://user@example.org",
        "https://[bad",
        "https://example.org:bad",
        "https://example.org/path",
    ],
)
def test_live_checks_require_safe_origins_and_staff_access(settings: Any, url: str) -> None:
    settings.SITE_STAGE = "live"
    settings.SITE_URL = url
    settings.ALLOWED_HOSTS = ["*"]
    settings.STAFF_SECOND_STEP = False
    settings.SMS_BACKEND = "console"
    assert {e.id for e in live_configuration()} == {
        "identity.E002",
        "identity.E003",
        "identity.E004",
        "identity.E005",
    }
    settings.ALLOWED_HOSTS = ["example.org", "api"]
    settings.SITE_URL = "https://example.org"
    settings.DEBUG = False
    settings.STAFF_SECOND_STEP = True
    settings.ALLOW_CONSOLE_SMS = False
    settings.SMS_BACKEND = "disabled"
    assert not live_configuration()
