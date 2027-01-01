from unittest.mock import patch

import pytest
from django.test import override_settings

from conftest import Api

pytestmark = pytest.mark.django_db
URL = "/v1/client-errors"


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "screen-events",
        }
    }
)
def test_folds_repeats_per_screen_and_throttles_reports(api: Api) -> None:
    with patch("common.client_errors.logger.warning") as warning:
        for screen in ("search", "search", "page"):
            assert api.call("POST", URL, {"screen": screen}).status_code == 204
        assert warning.call_count == 2
        assert api.call("POST", URL, {"screen": "page"}).status_code == 429


def test_requires_csrf_and_disallows_free_text(api: Api) -> None:
    assert (
        api.client.post(URL, {"screen": "page"}, content_type="application/json").status_code == 403
    )
    with patch("common.client_errors.logger.warning") as warning:
        for body in ({"screen": "search", "url": "private"}, {"screen": "private"}, ["search"], {}):
            assert api.call("POST", URL, body).status_code == 400
        warning.assert_not_called()
