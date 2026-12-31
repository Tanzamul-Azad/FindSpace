from datetime import timedelta

import pytest
from django.utils import timezone

from common.problems import ApiProblem
from conftest import MakeListing
from modules.discovery import services as discovery
from modules.verification import services as verification

from .. import review, services

pytestmark = pytest.mark.django_db


def test_required_evidence_expires_even_without_a_worker(make_listing: MakeListing) -> None:
    listing = make_listing()
    pid = listing.public_id
    now = timezone.now()
    limit = now + timedelta(seconds=60)
    verification.record_check(pid, "owner_permission", True, limit - verification.RECHECK)
    assert discovery.card(pid, limit - timedelta(microseconds=1))
    assert discovery.card(pid, limit) is None
    assert review.recheck_due(limit) == 1
    assert review.recheck_due(limit) == 0
    listing.refresh_from_db()
    assert listing.review == "in_review"
    assert listing.version == 2
    verification.record_check(pid, "owner_permission", True, now - timedelta(days=91))
    with pytest.raises(ApiProblem, match="EVIDENCE_REQUIRED"):
        services.decide_review(pid, listing.version, review.Verdict(True, "u-review", now))
    verification.record_check(pid, "owner_permission", True, now)
    services.decide_review(pid, listing.version, review.Verdict(True, "u-review", now))
    assert discovery.card(pid, timezone.now())


def test_phone_cannot_replace_an_expired_visit_or_future_photo(make_listing: MakeListing) -> None:
    listing = make_listing()
    now = timezone.now()
    pid = listing.public_id
    verification.record_check(pid, "phone", True, now)
    verification.record_check(pid, "photos_on_site", True, now + timedelta(days=1))
    assert not discovery.is_shown(pid, now)
    verification.record_check(pid, "photos_on_site", True, now)
    verification.record_check(pid, "site_visit", True, now - timedelta(days=91))
    assert not discovery.is_shown(pid, now)
    assert review.recheck_due(now) == 1


def test_vacancy_and_evidence_have_separate_deadlines(make_listing: MakeListing) -> None:
    now = timezone.now()
    listing = make_listing(confirmed_at=now - timedelta(days=14))
    assert not discovery.is_shown(listing.public_id, now)
    assert review.recheck_due(now) == 0


def test_sample_and_real_owners_see_distinct_review_states(make_listing: MakeListing) -> None:
    from .. import lister

    sample = make_listing(public_id="s-5050")
    real = make_listing()
    now = timezone.now()
    for place in (real, sample):
        verification.record_check(place.public_id, "site_visit", False, now)
    assert "evidenceUntil" not in lister.view(sample)
    assert lister.view(real)["evidenceUntil"] is None
    assert discovery.is_shown(sample.public_id, now)
    assert not discovery.is_shown(real.public_id, now)


def test_future_vacancy_does_not_enter_the_staff_queue(make_listing: MakeListing) -> None:
    now = timezone.now()
    later = now + timedelta(days=1)
    listing = make_listing(confirmed_at=later)
    verification.record_check(listing.public_id, "site_visit", False, now)
    assert review.recheck_due(now) == 0
    assert review.recheck_due(later) == 1
    assert review.recheck_due(later) == 0


def test_explicit_withdrawal_cannot_reappear_after_clock_catches_up(
    make_listing: MakeListing,
) -> None:
    now = timezone.now()
    listing = make_listing(review="in_review", submitted_at=now)
    pid = listing.public_id
    verification.record_check(pid, "owner_permission", True, now + timedelta(days=1))
    review.change_check(pid, 1, "u-review", "owner_permission", False, now)
    assert verification.checks_for(pid) == []
    with pytest.raises(ApiProblem, match="VERSION_CONFLICT"):
        review.change_check(pid, 1, "u-review", "owner_permission", True, now)
    review.change_check(pid, 2, "u-review", "owner_permission", False, now)
    listing.refresh_from_db()
    assert listing.version == 2
