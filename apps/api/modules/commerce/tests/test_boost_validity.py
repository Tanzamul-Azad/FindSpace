from datetime import timedelta
from unittest.mock import patch
from uuid import UUID

import pytest
from django.utils import timezone

from common.problems import ApiProblem
from conftest import Api, MakeListing, person
from modules.inventory import services as inventory
from modules.verification import services as verification

from .. import promotion
from ..models import Fee


@pytest.mark.django_db
def test_window_tracks_both_deadlines_and_prevents_an_underserved_order(
    api: Api, make_listing: MakeListing
) -> None:
    person("u-window", "Owner", phone="01812345678")
    owner = api.sign_in()["user"]["id"]
    now = timezone.now()
    place = make_listing(lister=owner, confirmed_at=now - timedelta(days=9))
    pid = place.public_id
    path = f"/v1/me/places/{pid}/boost"
    assert api.get(path).json()["renewals"] == [
        {"days": 3, "checks": []},
        {"days": 7, "checks": ["vacancy"]},
    ]
    draft = promotion.choose(pid, owner, 7, promotion.VERSION, None)
    reference = UUID(draft["order"]["reference"])
    verification.record_check(
        pid, "site_visit", True, now - verification.RECHECK + timedelta(days=2)
    )
    assert api.get(path).json()["renewals"] == [
        {"days": 3, "checks": ["evidence"]},
        {"days": 7, "checks": ["vacancy", "evidence"]},
    ]
    with (
        patch.object(promotion, "selling", return_value=True),
        patch("modules.commerce.checkout.hosted") as hosted,
    ):
        with pytest.raises(ApiProblem, match="NOT_PAYABLE"):
            promotion.pay(pid, owner, reference)
        hosted.assert_not_called()
        assert Fee.objects.get(pk=reference).state == "due"
        verification.record_check(pid, "site_visit", True, now)
        with pytest.raises(ApiProblem, match="NOT_PAYABLE"):
            promotion.pay(pid, owner, reference)
        hosted.assert_not_called()
        shorter = promotion.choose(pid, owner, 3, promotion.VERSION, reference)
        hosted.return_value = "https://example.org/offer"
        assert promotion.pay(pid, owner, UUID(shorter["order"]["reference"])) == hosted.return_value
        hosted.assert_called_once()


def test_end_times_coincide_without_shortening_either_window() -> None:
    now = timezone.now()
    end = now + timedelta(days=3)
    assert promotion._renewals(inventory.PromotionWindow(end, end), 3, now) == []
    assert promotion._renewals(inventory.PromotionWindow(end, None), 7, now) == ["vacancy"]
