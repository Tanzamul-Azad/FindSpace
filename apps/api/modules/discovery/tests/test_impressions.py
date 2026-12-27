from datetime import timedelta
from unittest.mock import patch

from django.utils import timezone

from common.models import IdempotencyRecord
from conftest import Api
from modules.analytics.models import SearchDay

PATH = "/v1/search-impressions"


def show(api: Api, filters: str, key: str | None = None) -> None:
    assert api.call("POST", PATH, {"filters": filters}, key=key).status_code == 204


def test_reload_sort_and_back_share_a_window_not_a_browser_history(api: Api) -> None:
    show(api, "sort=price")
    assert not SearchDay.objects.exists()
    show(api, "type=flat,seat&max=08000")
    show(api, "max=8000&type=seat,flat&sort=price")
    show(api, "type=room")
    show(api, "type=seat,flat&max=8000")
    assert SearchDay.objects.get().searches == 2
    show(Api(), "type=seat,flat&max=8000")
    assert SearchDay.objects.get().searches == 3
    scopes = list(IdempotencyRecord.objects.values_list("scope", flat=True))
    assert all(
        s.startswith("browser:") and str(api.client.session.session_key) not in s for s in scopes
    )


def test_expired_window_counts_again_but_transport_retry_does_not(api: Api) -> None:
    api.sign_in()
    show(api, "type=seat", "first-view")
    markers = IdempotencyRecord.objects.filter(key__startswith=":")
    start = markers.get().created_at
    show(api, "type=seat")
    assert markers.get().created_at == start
    markers.update(created_at=timezone.now() - timedelta(minutes=5))
    show(api, "type=seat", "first-view")
    assert SearchDay.objects.get().searches == 1
    show(api, "type=seat")
    assert SearchDay.objects.get().searches == 2
    assert markers.count() == 1


def test_failed_count_releases_the_marker(api: Api) -> None:
    with patch("modules.discovery.services.count", side_effect=RuntimeError):
        assert api.call("POST", PATH, {"filters": "type=seat"}).status_code == 500
    assert not IdempotencyRecord.objects.filter(key__startswith=":").exists()
    show(api, "type=seat")
    assert SearchDay.objects.get().searches == 1
