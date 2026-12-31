from typing import Any
from unittest.mock import Mock, patch

import pytest
from django.core.cache import cache
from django.test import RequestFactory
from redis.exceptions import ConnectionError as RedisConnectionError
from rest_framework.request import Request

from conftest import Api, MakeListing
from modules.discovery.cache import VERSION_KEY, public_answer

pytestmark = pytest.mark.django_db


@pytest.fixture
def shared_cache(settings: Any) -> None:
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


def test_search_answers_are_cached_until_a_listing_changes(
    api: Api, make_listing: MakeListing, shared_cache: None, django_capture_on_commit_callbacks: Any
) -> None:
    with django_capture_on_commit_callbacks(execute=True):
        make_listing()
    first = api.get("/v1/listings")
    assert first.json()["total"] == 1
    assert first["Cache-Control"].startswith("public, max-age=")

    with django_capture_on_commit_callbacks(execute=True):
        make_listing()
    assert api.get("/v1/listings").json()["total"] == 2


def test_hit_respects_original_deadline_and_stage(shared_cache: None, settings: Any) -> None:
    cache.clear()
    settings.SEARCH_CACHE_SECONDS = 25
    request = Request(RequestFactory().get("/v1/listings/count"))
    build = Mock(side_effect=[{"total": 4}, {"total": 0}, {"total": 9}])
    with patch("modules.discovery.cache.time") as clock:
        clock.time.return_value = 100
        assert public_answer(request, build).data == {"total": 4}
        clock.time.return_value = 123
        hit = public_answer(request, build)
        assert "max-age=2," in hit["Cache-Control"]
        assert hit.data == {"total": 4}
        settings.SITE_STAGE = "live"
        assert public_answer(request, build).data == {"total": 0}
        settings.SITE_STAGE = "preview"
        cache.delete(VERSION_KEY)
        assert public_answer(request, build).data == {"total": 9}
    cache.clear()


@pytest.mark.parametrize("operation", ["get_or_set", "set"])
def test_public_read_survives_cache_outage(operation: str) -> None:
    request = Request(RequestFactory().get("/v1/listings"))
    build = Mock(return_value={"total": 3})
    with patch.object(cache, operation, side_effect=RedisConnectionError("unavailable")):
        response = public_answer(request, build)
    assert response.data == {"total": 3}
    assert response["Cache-Control"] == "no-store"
    build.assert_called_once()


def test_disabled_cache_skips_shared_cache(settings: Any) -> None:
    settings.SEARCH_CACHE_SECONDS = 0
    with patch.object(cache, "get_or_set") as get:
        response = public_answer(Mock(spec=Request), lambda: {"total": 2})
    get.assert_not_called()
    assert response["Cache-Control"] == "no-store"
