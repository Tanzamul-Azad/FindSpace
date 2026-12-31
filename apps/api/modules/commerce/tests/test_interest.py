import pytest

from conftest import Api

from .. import services
from ..models import Entry, Fee, ProInterest, ProInterestMonth


@pytest.mark.django_db
def test_interest_is_private_reversible_and_never_bills(api: Api) -> None:
    path = "/v1/me/pro-interest"
    assert api.get(path).status_code in (401, 403)
    owner = api.sign_in()["user"]["id"]
    assert api.get(path).json() == {"interested": False}
    for ambiguous in (1, "yes", "on", "false", None):
        assert api.call("POST", path, {"interested": ambiguous}).status_code == 400
    assert not ProInterestMonth.objects.exists()
    for key in ["test-pro-100", "test-pro-100", "test-pro-200"]:
        assert api.call("POST", path, {"interested": True}, key=key).json() == {"interested": True}
    assert ProInterest.objects.count() == 1
    other = Api()
    other.sign_in("01712345678")
    assert other.get(path).json() == {"interested": False}
    assert api.call("POST", path, {"interested": False}).json() == {"interested": False}
    assert not ProInterest.objects.exists()
    services.interest(owner, True)
    services.forget(owner)
    assert not ProInterest.objects.exists()
    assert not services.interest(owner, False)
    counts = ProInterestMonth.objects.get()
    assert counts.joined == 2
    assert counts.withdrawn == 1
    assert not Fee.objects.exists()
    assert not Entry.objects.exists()
