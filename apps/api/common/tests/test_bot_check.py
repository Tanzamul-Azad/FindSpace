import json
from typing import Any
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs

import pytest
from django.test import override_settings

from common.bot_check import _verify, check_turnstile
from common.problems import ApiProblem
from conftest import Api

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def keys(settings: Any) -> None:
    settings.TURNSTILE_SITE_KEY = "public-fixture"
    settings.TURNSTILE_SECRET_KEY = "private-fixture"
    settings.SITE_URL = "https://example.org"


@pytest.mark.parametrize(
    ("path", "action"),
    [
        ("/v1/auth/otp/request", "otp"),
        ("/v1/auth/password", "password"),
        ("/v1/auth/social/google", "google"),
        ("/v1/questions", "help"),
        ("/v1/advertising-proposals", "advertise"),
    ],
)
def test_challenge_is_required_before_public_form_writes(api: Api, path: str, action: str) -> None:
    with patch("common.bot_check.build_opener") as opener:
        response = api.call("POST", path, {})
        assert response.status_code == 403
        assert response.json() == {
            "code": "CHECK_REQUIRED",
            "status": 403,
            "action": action,
            "siteKey": "public-fixture",
        }
        opener.assert_not_called()
        assert (
            api.client.post(path, {}, content_type="application/json").json()["code"]
            == "CSRF_FAILED"
        )


def test_siteverify_receives_no_user_data_and_allows_the_request(api: Api) -> None:
    result = MagicMock(status=200)
    result.read.return_value = b'{"success":true,"hostname":"example.org","action":"otp"}'
    with patch("common.bot_check.build_opener") as opener:
        opener.return_value.open.return_value.__enter__.return_value = result
        reply = api.client.post(
            "/v1/auth/otp/request",
            {"channel": "sms", "to": "01812345678"},
            content_type="application/json",
            headers={
                "X-Turnstile-Token": "single-use",
                "X-CSRFToken": api.client.cookies["csrftoken"].value,
                "Idempotency-Key": "challenge-test",
            },
        )
        assert reply.status_code == 200
        request = opener.return_value.open.call_args.args[0]
        assert parse_qs(request.data.decode()) == {
            "secret": ["private-fixture"],
            "response": ["single-use"],
        }
        assert opener.return_value.open.call_args.kwargs["timeout"] == 5
        assert api.call("POST", "/v1/auth/otp/verify", {}).status_code == 400


@pytest.mark.parametrize(
    "change", [{"success": 1}, {"hostname": "other.org"}, {"action": "help"}, {"success": False}]
)
def test_rejects_mismatched_or_expired_challenge(change: dict[str, Any]) -> None:
    result = MagicMock(status=200)
    result.read.return_value = json.dumps(
        {"success": True, "hostname": "example.org", "action": "otp", **change}
    ).encode()
    with patch("common.bot_check.build_opener") as opener:
        opener.return_value.open.return_value.__enter__.return_value = result
        with pytest.raises(ApiProblem) as exc:
            _verify("response", "otp")
    assert exc.value.status_code == 403


def test_bounds_and_transient_failure() -> None:
    with patch("common.bot_check.build_opener") as opener:
        for bad in ("", "x" * 2049, "a b"):
            with pytest.raises(ApiProblem):
                _verify(bad, "otp")
        opener.assert_not_called()
        opener.return_value.open.side_effect = TimeoutError
        with pytest.raises(ApiProblem) as exc:
            _verify("response", "otp")
        assert exc.value.status_code == 503


@override_settings(TURNSTILE_SITE_KEY="")
def test_partial_configuration_fails_closed(api: Api) -> None:
    assert check_turnstile()[0].id == "common.E001"
    assert api.call("POST", "/v1/questions", {}).status_code == 503
