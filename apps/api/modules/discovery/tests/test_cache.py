from datetime import UTC, datetime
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


def test_equivalent_filter_links_share_work_without_merging_pages(
    api: Api, make_listing: MakeListing, shared_cache: None, django_assert_num_queries: Any
) -> None:
    cache.clear()
    make_listing(public_id="cheap", rent=3500, features=["wifi", "lift"])
    make_listing(public_id="dear", rent=4800, features=["wifi", "lift"])
    path = "/v1/listings"
    first = api.get(path + "?has=wifi,lift&type=room,seat&limit=1&sort=price").json()
    assert first["results"][0]["id"] == "cheap"
    with django_assert_num_queries(0):
        again = api.get(
            path + "?limit=1&type=seat,room&has=lift,wifi,wifi&sort=price&utm_medium=feed"
        )
        assert again.json() == first
    assert api.get(path + "?sort=price&limit=1&offset=1").json()["results"][0]["id"] == "dear"
    count = api.get(path + "/count?has=wifi&sort=price")
    assert count.json() == {"total": 2}
    with django_assert_num_queries(0):
        assert api.get(path + "/count?sort=fresh&has=wifi").json() == count.json()
    assert api.get(path + "/count?has=gas_line").json() == {"total": 0}
    assert api.get(path + "/summary?has=wifi").json()["availability"]["today"] == 2
    cache.clear()


def test_invalidated_during_build_never_promotes_a_response(shared_cache: None) -> None:
    cache.clear()
    request = Request(RequestFactory().get("/v1/listings/count"))

    def slow() -> int:
        cache.set(VERSION_KEY, "later", None)
        return 1

    assert public_answer(request, slow)["Cache-Control"] == "no-store"
    assert public_answer(request, lambda: 2).data == 2
    cache.clear()


def test_time_spent_building_and_day_boundary_reduce_cache_lifetime(shared_cache: None) -> None:
    cache.clear()
    request = Request(RequestFactory().get("/v1/listings/summary"))
    local = datetime(2027, 1, 1, 23, 59, 55, tzinfo=UTC)
    with (
        patch("modules.discovery.cache.timezone.localtime", return_value=local),
        patch("modules.discovery.cache.time") as clock,
    ):
        clock.time.return_value = local.timestamp()

        def slow() -> dict[str, int]:
            clock.time.return_value += 3
            return {"total": 1}

        assert "max-age=2," in public_answer(request, slow)["Cache-Control"]
    cache.clear()


def test_missing_version_after_build_is_not_cacheable() -> None:
    request = Request(RequestFactory().get("/v1/listings/count"))
    with (
        patch.object(cache, "get_or_set", return_value="prior"),
        patch.object(cache, "get", return_value=None),
    ):
        response = public_answer(request, lambda: {"total": 1})
    assert response.data == {"total": 1}
    assert response["Cache-Control"] == "no-store"
