from datetime import date

import pytest

from modules.discovery.describe import understand
from modules.geo import services as geo

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("phrase", "expected"),
    [
        (
            "রামপুরায় সাড়ে সাত হাজারের মধ্যে রুম বা সিট, ওয়াই ফাই সহ",
            {"type": "room,seat", "area": "rampura", "max": "7500", "has": "wifi"},
        ),
        (
            "seat ba room rampurate sare choy hajar, wi fi",
            {"type": "room,seat", "area": "rampura", "max": "6500", "has": "wifi"},
        ),
        ("room share 6k", {"type": "room", "max": "6000"}),
        ("এক লাখে ফ্ল্যাট", {"type": "flat", "max": "100000"}),
        (
            "flat under 1.2 lakh from 2027-02-28, deposit 150000",
            {"type": "flat", "max": "120000", "by": "2027-02-28"},
        ),
        ("room from tomorrow for 6\u20138k", {"type": "room", "max": "8000", "by": "2027-01-01"}),
        ("কাল নয় আগামীকাল সিট সাত হাজার পাঁচশো", {"type": "seat", "max": "7500", "by": "2027-01-01"}),
        ("seat from 2027-02-30 01712-345678", {"type": "seat"}),
        (
            "room in Uttara under eight thousand, advance 16000",
            {"type": "room", "area": "uttara", "max": "8000"},
        ),
    ],
)
def test_compound_search(phrase: str, expected: dict[str, str]) -> None:
    assert dict(understand(phrase, geo.areas(), date(2026, 12, 31)).params) == expected
