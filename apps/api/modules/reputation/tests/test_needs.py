"""Synthetic data only. No API exposes another renter's name, address, ID or exact count."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from django.utils import timezone

from conftest import Api, MakeListing, person
from modules.identity.models import Account
from modules.reputation import needs, services, tasks
from modules.reputation.models import HousingNeed

pytestmark = pytest.mark.django_db

URL = "/v1/me/housing-need"
WITHDRAW = URL + "/withdraw"
DEMAND = "/v1/me/housing-demand/"
EMPTY: dict[str, Any] = {"need": None, "roommateBand": None, "places": []}


@pytest.fixture(autouse=True)
def _preview(settings: Any, make_listing: MakeListing) -> None:
    settings.DEBUG = True
    settings.SITE_STAGE = "preview"
    settings.HOUSING_NEEDS_PREVIEW = True


def body(**changes: Any) -> dict[str, Any]:
    return {
        "area": "rampura",
        "category": "seat",
        "maxMonthly": 6000,
        "moveBy": (timezone.localdate() + timedelta(days=20)).isoformat(),
        "owners": True,
        "roommates": True,
        "expectedVersion": 0,
        **changes,
    }


def candidate(index: int, **changes: Any) -> HousingNeed:
    values = {
        "account": person(f"u-candidate-{index}", "Asha"),
        "area": "rampura",
        "category": "seat",
        "max_monthly": 6000,
        "move_by": timezone.localdate() + timedelta(days=20),
        "owners": True,
        "roommates": True,
        "expires_at": timezone.now() + timedelta(days=14),
        **changes,
    }
    return HousingNeed.objects.create(**values)


def test_local_switch_checks_permissions_and_cannot_replay_after_disable(
    api: Api, settings: Any
) -> None:
    assert api.get(URL).status_code == 401
    assert api.get(DEMAND + "x").status_code == 401
    api.sign_in()
    assert api.call("PUT", URL, body(), key="housing-sample").status_code == 204
    settings.HOUSING_NEEDS_PREVIEW = False
    assert api.get(URL).status_code == 404
    assert api.call("PUT", URL, body(), key="housing-sample").status_code == 404
    settings.HOUSING_NEEDS_PREVIEW = True
    settings.DEBUG = False
    assert api.get(URL).status_code == 404
    settings.DEBUG = True
    settings.SITE_STAGE = "launch"
    assert api.get(URL).status_code == 404


@pytest.mark.parametrize(
    "changes",
    [
        {"roommates": False, "owners": False},
        {"owners": "true"},
        {"roommates": 1},
        {"category": "flat"},
        {"category": "other"},
        {"area": "not-an-area"},
        {"phone": "private"},
        {"account": "u-someone-else"},
        {"maxMonthly": 0},
        {"maxMonthly": "6000"},
        {"maxMonthly": 1_000_001},
        {"expectedVersion": False},
    ],
)
def test_consent_and_structured_fields_only(api: Api, changes: dict[str, Any]) -> None:
    api.sign_in()
    assert api.call("PUT", URL, body(**changes)).status_code == 400
    assert api.get(URL).json() == EMPTY


def test_local_date_window_and_expiry_boundary(api: Api) -> None:
    account = api.sign_in()["user"]["id"]
    today = timezone.localdate()
    for days in (-1, 91):
        invalid = body(moveBy=(today + timedelta(days=days)).isoformat())
        assert api.call("PUT", URL, invalid).status_code == 400
    assert api.call("PUT", URL, body(moveBy=today.isoformat())).status_code == 204
    end = HousingNeed.objects.get().expires_at
    local_end = timezone.localtime(end)
    assert local_end.date() == today + timedelta(days=1)
    assert local_end.hour == 0
    assert needs.own(account, end - timedelta(seconds=1))["need"] is not None
    assert needs.own(account, end) == EMPTY
    assert services.overdue_needs(end) == 1
    assert services.purge_expired_needs(end) == 1
    assert services.overdue_needs(end) == 0


def test_replace_withdraw_replay_and_account_erasure(api: Api, settings: Any) -> None:
    api.sign_in()
    before = timezone.now()
    assert api.call("PUT", URL, body(), key="housing-create").status_code == 204
    assert api.call("PUT", URL, body(), key="housing-create").status_code == 204
    saved = api.get(URL).json()["need"]
    end = datetime.fromisoformat(saved["expiresAt"])
    assert before <= end - timedelta(days=14) <= timezone.now()
    assert set(saved) == (set(body()) - {"expectedVersion"}) | {"version", "expiresAt"}
    change = body(owners=False, expectedVersion=saved["version"])
    assert api.call("PUT", URL, change, key="housing-create").status_code == 422
    assert api.call("PUT", URL, change).status_code == 204
    assert api.call("PUT", URL, change).status_code == 409
    assert api.call("POST", WITHDRAW, {"expectedVersion": saved["version"]}).status_code == 409
    edited = api.get(URL).json()["need"]
    assert edited["owners"] is False
    remove = {"expectedVersion": edited["version"]}
    assert api.call("POST", WITHDRAW, {**remove, "other": 1}).status_code == 400
    assert api.call("POST", WITHDRAW, remove, key="remove-house").status_code == 204
    assert api.get(URL).json() == EMPTY
    assert api.call("PUT", URL, body()).status_code == 204
    assert api.call("POST", WITHDRAW, remove, key="remove-house").status_code == 204
    assert api.call("POST", WITHDRAW, remove).status_code == 409
    assert HousingNeed.objects.count() == 1
    settings.HOUSING_NEEDS_PREVIEW = False
    assert api.call("DELETE", "/v1/me").status_code == 204
    assert not HousingNeed.objects.exists()


def test_roommate_band_censors_small_groups_and_applies_mutual_consent(api: Api) -> None:
    api.sign_in()
    assert api.call("PUT", URL, body()).status_code == 204
    candidate(0, max_monthly=5000)
    candidate(1, max_monthly=7200)
    candidate(2, max_monthly=4999)
    candidate(3, max_monthly=7201)
    candidate(4, roommates=False)
    candidate(5, move_by=timezone.localdate() + timedelta(days=28))
    candidate(6, area="mirpur")
    candidate(7, category="mess")
    candidate(8, expires_at=timezone.now())
    hidden = candidate(9)
    user = Account.objects.get(public_id=hidden.account).user
    user.is_active = False
    user.save(update_fields=["is_active"])
    assert api.get(URL).json()["roommateBand"] is None
    candidate(10, move_by=timezone.localdate() + timedelta(days=13))
    assert api.get(URL).json()["roommateBand"] == "3+"
    for index in range(11, 18):
        candidate(index)
    answer = api.get(URL).json()
    assert answer["roommateBand"] == "10+"
    assert set(answer) == set(EMPTY)
    assert "candidate" not in str(answer)
    stop = body(roommates=False, expectedVersion=answer["need"]["version"])
    assert api.call("PUT", URL, stop).status_code == 204
    assert api.get(URL).json()["roommateBand"] is None


def test_suggestions_only_include_fresh_affordable_eligible_homes(
    api: Api, make_listing: MakeListing
) -> None:
    account = api.sign_in()["user"]["id"]
    Account.objects.filter(public_id=account).update(first_name="Nila")
    make_listing(lister=account)
    make_listing(rent=5001)
    make_listing(utilities_estimate=None)
    make_listing(gender="female")
    make_listing(category="flat")
    make_listing(confirmed_at=timezone.now() - timedelta(days=60))
    make_listing(available_from=timezone.localdate() + timedelta(days=21))
    valid = make_listing()
    # An entire page of newer, incompatible listings must not hide a viable home.
    for _ in range(24):
        make_listing(gender="female")
    assert api.call("PUT", URL, body()).status_code == 204
    assert api.get(URL).json()["places"] == [valid.public_id]


def test_owner_can_only_see_bands_for_own_live_compatible_homes(
    api: Api, make_listing: MakeListing
) -> None:
    account = api.sign_in()["user"]["id"]
    Account.objects.filter(public_id=account).update(first_name="Nila")
    assert api.call("PUT", URL, body()).status_code == 204
    own = make_listing(lister=account)
    endpoint = DEMAND + own.public_id
    other = make_listing()
    stale = make_listing(lister=account, confirmed_at=timezone.now() - timedelta(days=60))
    for listing in (other.public_id, stale.public_id, "absent"):
        assert api.get(DEMAND + listing).status_code == 404
    candidate(0)
    candidate(1)
    candidate(2, owners=False)
    candidate(3, max_monthly=5999)
    candidate(4, expires_at=timezone.now())
    assert api.get(endpoint).json() == {"band": None}
    candidate(5, roommates=False)
    assert api.get(endpoint).json() == {"band": "3+"}
    exclusions: list[dict[str, Any]] = [
        {"rent": 5001},
        {"service_charge": None},
        {"gender": "male"},
        {"category": "room"},
        {"available_from": timezone.localdate() + timedelta(days=21)},
    ]
    for options in exclusions:
        excluded = make_listing(lister=account, **options)
        assert api.get(DEMAND + excluded.public_id).json() == {"band": None}
    assert tasks.purge_housing_needs() == 1
    assert tasks.purge_housing_needs() == 0
    assert api.get(endpoint).json() == {"band": "3+"}


def test_session_and_replay_key_required_even_in_the_preview(api: Api) -> None:
    api.sign_in()
    denied = api.client.put(URL, body(), content_type="application/json")
    assert denied.status_code == 403
    missing = api.client.put(
        URL,
        body(),
        content_type="application/json",
        headers={"X-CSRFToken": api.client.cookies["csrftoken"].value},
    )
    assert missing.json()["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert not HousingNeed.objects.exists()


def test_requests_are_private_and_versions_are_scoped_to_the_viewer(api: Api) -> None:
    api.sign_in()
    assert api.call("PUT", URL, body()).status_code == 204
    answer = api.get(URL)
    assert "no-store" in answer["Cache-Control"]
    assert "Cookie" in answer["Vary"]
    other = Api()
    other.sign_in("01998765432")
    assert other.get(URL).json() == EMPTY
    version = answer.json()["need"]["version"]
    assert other.call("POST", WITHDRAW, {"expectedVersion": version}).status_code == 409
    assert other.call("PUT", URL, body(expectedVersion=version)).status_code == 409
    assert api.get(URL).json() == answer.json()


def test_unswept_expired_request_can_be_replaced_without_restoring_its_version(api: Api) -> None:
    api.sign_in()
    assert api.call("PUT", URL, body()).status_code == 204
    previous = api.get(URL).json()["need"]["version"]
    HousingNeed.objects.update(expires_at=timezone.now())
    assert api.get(URL).json() == EMPTY
    assert api.call("PUT", URL, body(expectedVersion=previous)).status_code == 409
    assert api.call("PUT", URL, body(category="flat", roommates=False)).status_code == 204
    assert api.get(URL).json()["need"]["version"] != previous
    assert tasks.purge_housing_needs() == 0
    assert HousingNeed.objects.count() == 1


def test_interest_count_uses_one_query_for_sparse_candidates(
    django_assert_num_queries: Any,
) -> None:
    base = candidate(1)
    HousingNeed.objects.bulk_create(
        [
            HousingNeed(
                account=f"missing-{index}",
                area=base.area,
                category=base.category,
                max_monthly=base.max_monthly,
                move_by=base.move_by,
                owners=True,
                roommates=True,
                expires_at=base.expires_at,
            )
            for index in range(110)
        ]
    )
    # Only three active peers among more than two batches of unavailable accounts.
    candidate(2)
    candidate(3)
    candidate(4)
    with django_assert_num_queries(1):
        assert needs._band(HousingNeed.objects.order_by("pk"), base.account) == "3+"
