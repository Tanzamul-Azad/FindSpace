import json
from datetime import timedelta
from io import StringIO
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from conftest import MakeListing
from modules.discovery import insights
from modules.discovery.models import DiscoverableUnit

pytestmark = pytest.mark.django_db


def _report(*args: str) -> dict[str, Any]:
    out = StringIO()
    call_command("market_insights", *args, stdout=out)
    result: dict[str, Any] = json.loads(out.getvalue())
    return result


def _cohort(size: int = 30, listers: int = 5) -> None:
    now = timezone.now()
    DiscoverableUnit.objects.bulk_create(
        [
            DiscoverableUnit(
                public_id=f"r-{n:02}",
                lister=f"owner-{n % listers}",
                area="rampura",
                category="seat",
                block="east-rampura",
                gender="any",
                monthly_total=5100 + (n // 2) * 100,
                monthly_is_partial=False,
                available_from=timezone.localdate(),
                confirmed_at=now,
                evidence_until=now + timedelta(days=1),
                card={"photoUrl": f"https://img.test/{n}.jpg"},
            )
            for n in range(size)
        ]
    )


def test_empty_areas_and_market_band_use_one_aggregate(django_assert_num_queries: Any) -> None:
    _cohort()
    with django_assert_num_queries(1):
        data = insights.coverage(insights.population(timezone.now()), {"rampura", "mirpur"})
    assert len(data) == 8
    assert data[0]["visible"] == 0
    assert data[0]["monthly_asking_bdt"] is None
    seat = data[4]
    assert seat["visible"] == seat["complete"] == 30
    assert seat["listers"] == 5
    assert seat["monthly_asking_bdt"] == {"p25": 5400, "median": 5800, "p75": 6200}
    assert "owner-" not in str(data)


@pytest.mark.parametrize(("size", "listers", "floor"), [(29, 6, 3), (40, 4, 30), (30, 5, 31)])
def test_weak_local_evidence_is_suppressed(
    settings: Any, size: int, listers: int, floor: int
) -> None:
    settings.RENT_GUIDE_MIN = floor
    _cohort(size, listers)
    rows = insights.population(timezone.now())
    assert insights.coverage(rows, {"rampura"})[0]["monthly_asking_bdt"] is None


def test_samples_never_supply_missing_real_evidence(
    make_listing: MakeListing, settings: Any
) -> None:
    _cohort(29)
    make_listing(public_id="s-001")
    make_listing(service_charge=None)
    make_listing(public_id="expired")
    make_listing(public_id="revoked")
    DiscoverableUnit.objects.filter(pk="expired").update(evidence_until=timezone.now())
    DiscoverableUnit.objects.filter(pk="revoked").update(consent_until=timezone.now())
    args = ("--area", "rampura", "--category", "seat")
    report = _report(*args)
    seat = report["coverage"][0]
    assert seat["visible"] == 30
    assert seat["complete"] == 29
    assert seat["monthly_asking_bdt"] is None
    preview = _report(*args, "--samples-only")
    assert preview["population"] == "samples"
    assert [m["listing"] for m in preview["matches"]] == ["s-001"]
    settings.SITE_STAGE = "live"
    with pytest.raises(CommandError, match="preview only"):
        _report("--samples-only")


def test_hard_filters_precede_soft_preferences_and_report_explains_each_point(
    make_listing: MakeListing,
) -> None:
    make_listing(category="flat", options=["family"], public_id="second")
    make_listing(category="flat", options=["family"], features=["wifi"], public_id="first")
    make_listing(category="flat", features=["wifi"])
    make_listing(category="flat", options=["family"], service_charge=None)
    make_listing(category="flat", options=["family"], commute=("ewu", 31))
    make_listing(category="flat", options=["family"], rent=5001)
    report = _report(
        "--area",
        "rampura",
        "--category",
        "flat",
        "--family",
        "--near",
        "ewu",
        "--budget",
        "6000",
        "--prefer",
        "wifi",
        "--prefer",
        "wifi",
    )
    assert report["coverage"][0]["family_flats"] == 5
    matches = report["matches"]
    assert [m["listing"] for m in matches] == ["first", "second"]
    assert matches[0]["points"] == {"wifi": 4, "recent_72h": 1, "complete_monthly": 1}
    assert all(m["score"] == sum(m["points"].values()) for m in matches)


def test_ranking_stable_and_bounded_with_reply_signal() -> None:
    _cohort()
    DiscoverableUnit.objects.filter(pk="r-29").update(detail={"lister": {"repliesWithinHours": 24}})
    report = _report("--area", "rampura", "--category", "seat", "--limit", "2")
    assert [m["listing"] for m in report["matches"]] == ["r-29", "r-00"]
    assert report["matches"][0]["points"]["reply_within_day"] == 1


def test_review_excludes_owner_and_never_discloses_or_decides(make_listing: MakeListing) -> None:
    _cohort()
    subject = make_listing(rent=1000, public_id="subject")
    make_listing(rent=99000)
    DiscoverableUnit.objects.filter(pk="r-01").update(
        card={"photoUrl": "https://img.test/subject/0.jpg"}
    )
    report = _report("--target", subject.public_id)["manual_review"]
    assert report["other_listers"]["complete"] == 30
    assert report["review_signals"] == ["cover_url_shared_across_listers", "low_monthly_total"]
    assert "https" not in str(report)
    assert subject.lister not in str(report)
    assert DiscoverableUnit.objects.count() == 32
    DiscoverableUnit.objects.filter(pk="r-01").update(monthly_is_partial=True, card={})
    report = _report("--target", subject.public_id)["manual_review"]
    assert report["other_listers"]["monthly_asking_bdt"] is None
    assert report["review_signals"] == []


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--area", "nowhere"), "Unknown area"),
        (("--budget", "100"), "require"),
        (("--area", "rampura", "--category", "seat", "--family"), "flat"),
        (("--area", "rampura", "--category", "flat", "--budget", "0"), "Invalid monthly"),
        (("--target", "missing"), "eligible"),
        (("--target", "id", "--category", "room"), "separately"),
    ],
)
def test_invalid_options_do_not_broaden_scope(args: tuple[str, ...], message: str) -> None:
    with pytest.raises(CommandError, match=message):
        _report(*args)


def test_suggestions_refine_only_eligible_homes_and_keep_required_features(
    make_listing: MakeListing,
) -> None:
    for features in (["ips", "wifi"], ["ips", "wifi"], ["ips"], ["lift"], ["lift"]):
        make_listing(features=features)
    args = ("--area", "rampura", "--category", "seat", "--require", "ips")
    result = _report(*args)
    assert result["eligible"] == 3
    assert result["suggestions"] == [{"feature": "wifi", "available": 2}]
    assert _report(*args, "--prefer", "wifi")["suggestions"] == []
    assert _report(*args, "--by", "2000-01-01")["matches"] == []
    area = result["catalogue"]["rampura"]
    assert area["registered_blocks"] >= area["blocks_near_landmark"] > 0


def test_catalogue_flags_areas_far_from_existing_landmarks() -> None:
    from modules.geo import services as geo

    remote = geo.BlockInfo("synthetic", "candidate", "", "", 91.82, 22.36)
    area = geo.AreaInfo("candidate", "", "", (remote,))
    assert area.blocks_near_landmark(30) == 0
