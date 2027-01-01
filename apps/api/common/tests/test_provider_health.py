from collections.abc import Iterator
from email.message import Message
from unittest.mock import patch
from urllib.error import HTTPError

import pytest
from django.core.cache import cache
from django.test import override_settings

from common.provider_health import service_window

pytestmark = pytest.mark.usefixtures("cooldowns")


@pytest.fixture
def cooldowns() -> Iterator[None]:
    with override_settings(
        CACHES={
            "default": {
                "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                "LOCATION": "provider-tests",
            }
        }
    ):
        cache.clear()
        yield
        cache.clear()


def test_isolates_outages_and_lets_only_one_worker_probe() -> None:
    for _ in range(3):
        with pytest.raises(TimeoutError), service_window("sms"):
            raise TimeoutError
    with pytest.raises(OSError, match="temporarily"), service_window("sms"):
        pytest.fail("unexpected network call")
    with service_window("checkout"):
        pass
    cache.delete("service:v1:sms:open")
    with service_window("sms"), pytest.raises(OSError, match="temporarily"), service_window("sms"):
        pytest.fail("parallel recovery")
    with service_window("sms"):
        pass


def test_rejection_is_not_an_outage() -> None:
    for _ in range(4):
        with pytest.raises(HTTPError), service_window("google"):
            raise HTTPError("https://example.invalid", 400, "invalid", Message(), None)
    with service_window("google"):
        pass


def test_cache_loss_does_not_repeat_or_mask_provider_results() -> None:
    with patch.object(cache, "get_many", side_effect=OSError), service_window("checkout"):
        pass
    with (
        patch.object(cache, "add", side_effect=OSError),
        pytest.raises(TimeoutError),
        service_window("checkout"),
    ):
        raise TimeoutError
