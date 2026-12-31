import json
from typing import Any

import pytest
from django.conf import settings as config
from django.core.cache import cache
from django.utils import timezone

from conftest import Api, MakeListing
from modules.ai import gemini, openai, wire
from modules.ai.private import redact, unsafe_reply

pytestmark = pytest.mark.django_db

Call = tuple[str, dict[str, Any]]


def google_says(*calls: Call, text: str = "") -> dict[str, Any]:
    parts: list[dict[str, Any]] = [
        {"functionCall": {"id": f"c{n}", "name": name, "args": args}, "thoughtSignature": "signed"}
        for n, (name, args) in enumerate(calls)
    ]
    if text:
        parts.append({"text": text})
    return {"candidates": [{"content": {"role": "model", "parts": parts}}]}


def openai_says(*calls: Call, text: str = "") -> dict[str, Any]:
    output: list[dict[str, Any]] = [{"type": "reasoning", "id": "r", "encrypted_content": "x"}]
    output += [
        {"type": "function_call", "call_id": f"c{n}", "name": name, "arguments": json.dumps(args)}
        for n, (name, args) in enumerate(calls)
    ]
    if text:
        output.append({"type": "message", "content": [{"type": "output_text", "text": text}]})
    return {"output": output}


class Model:
    """The answers a company will give, in order, and the requests it was sent."""

    def __init__(self, says: Any) -> None:
        self.says = says
        self.answers: list[Any] = []
        self.sent: list[Any] = []

    def send(self, _company: str, _url: str, _headers: Any, body: dict[str, Any]) -> dict[str, Any]:
        self.sent.append(json.loads(json.dumps(body)))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        result: dict[str, Any] = answer
        return result


@pytest.fixture(autouse=True)
def quota(settings: Any) -> None:
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "ai-tests",
        }
    }
    cache.clear()


@pytest.fixture
def google(monkeypatch: pytest.MonkeyPatch, settings: Any) -> Model:
    settings.GEMINI_API_KEY = "test"
    settings.ASSISTANT_PROVIDER = "gemini"
    found = Model(google_says)
    monkeypatch.setattr(gemini, "send", found.send)
    return found


@pytest.fixture
def other(monkeypatch: pytest.MonkeyPatch, settings: Any) -> Model:
    settings.OPENAI_API_KEY = "test"
    settings.ASSISTANT_PROVIDER = "gemini+openai" if settings.GEMINI_API_KEY else "openai"
    found = Model(openai_says)
    monkeypatch.setattr(openai, "send", found.send)
    return found


@pytest.fixture(params=["google", "other"])
def model(request: pytest.FixtureRequest) -> Model:
    found: Model = request.getfixturevalue(request.param)
    return found


def post(api: Api, text: str) -> dict[str, Any]:
    response = api.call(
        "POST",
        "/v1/assistant",
        {"turns": [{"who": "person", "text": text}], "external": config.ASSISTANT_PROVIDER},
    )
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


SEARCH: Call = (
    "search_homes",
    {"types": ["room"], "areas": ["rampura", "atlantis"], "max_monthly_total": 7000},
)


def test_the_model_searches_and_words_the_answer(
    api: Api, make_listing: MakeListing, model: Model
) -> None:
    make_listing(public_id="r", category="room", rent=5000)
    model.answers += [model.says(SEARCH), model.says(text="One **room** fits, Tk 6,000 in all.")]
    body = post(api, "a room in rampura under 7000, call me on 01712 345678")
    assert body["text"] is None  # The structured card renders the amount.
    assert body["search"]["params"] == "type=room&area=rampura&max=7000"
    assert [card["id"] for card in body["places"]] == ["r"]
    # Contact details stay here.
    assert "[number]" in str(model.sent[0])
    assert "345678" not in str(model.sent)
    assert "photoUrl" not in str(model.sent)


def test_a_turn_goes_back_as_it_came(
    api: Api, make_listing: MakeListing, google: Model, other: Model
) -> None:
    make_listing(public_id="r", category="room", rent=5000)
    google.answers += [google_says(SEARCH), google_says(text="One room fits.")]
    post(api, "room in rampura")
    said, result = google.sent[1]["contents"][1:]
    assert said["parts"] == google_says(SEARCH)["candidates"][0]["content"]["parts"]
    assert result["parts"][0]["functionResponse"]["id"] == "c0"

    google.answers.append(wire.NoAnswerError("google answered 429"))
    other.answers += [openai_says(SEARCH), openai_says(text="One room fits.")]
    assert post(api, "room in rampura")["text"] == "One room fits."
    again = other.sent[1]["input"]
    assert again[1:3] == openai_says(SEARCH)["output"]
    assert (again[3]["type"], again[3]["call_id"]) == ("function_call_output", "c0")
    assert all(body["store"] is False for body in other.sent)


def test_a_price_nobody_gave_is_never_shown(
    api: Api, make_listing: MakeListing, model: Model
) -> None:
    make_listing(public_id="r", category="room", rent=5000)
    model.answers += [model.says(SEARCH), model.says(text="A room for only Tk 3,500!")]
    body = post(api, "room in rampura under 7000")
    assert body["text"] is None
    assert body["search"]["total"] == 1


@pytest.mark.parametrize(
    "broken",
    [
        wire.NoAnswerError("answered 429"),
        {},
        {"candidates": [], "output": []},
        {"candidates": [{"content": {"parts": []}}], "output": None},
    ],
)
def test_the_rules_answer_when_the_model_cannot(
    api: Api, make_listing: MakeListing, model: Model, broken: Any
) -> None:
    make_listing(public_id="r", category="room")
    model.answers.append(broken)
    assert post(api, "room in rampura")["search"]["total"] == 1


def test_a_refused_company_is_left_alone_for_a_while(
    api: Api, make_listing: MakeListing, google: Model, settings: Any
) -> None:
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    make_listing(public_id="r", category="room")
    cache.set("ai:google:resting", True, 60)
    try:
        assert post(api, "room in rampura")["search"]["total"] == 1
        assert google.sent == []
    finally:
        cache.clear()


def test_it_cannot_leave_the_site_or_act(api: Api, model: Model) -> None:
    model.answers += [
        model.says(
            ("point_to_page", {"page": "https://evil.example"}),
            ("delete_account", {}),
            ("point_to_page", {"page": "saved", "open_now": True}),
            ("offer_alert", {}),
        ),
        model.says(text="Opening your saved homes."),
    ]
    body = post(api, "open saved")
    assert (body["go"], body["pages"], body["offerAlert"]) == ("saved", [], False)


def test_malformed_arguments_fall_back(api: Api, model: Model) -> None:
    malformed: Any = []
    model.answers.append(model.says(("search_homes", malformed)))
    assert post(api, "room in rampura")["text"] is None


def test_numbers_need_a_tool(api: Api, model: Model) -> None:
    model.answers.append(model.says(text="Tk 5000 rent and a 12 minute walk."))
    assert post(api, "budget 5000")["text"] is None


def test_contact_details_are_taken_out() -> None:
    assert redact("call 017.1234.5678") == "call [number]"
    assert redact("রুম ৬,০০০ টাকায়, ফোন ০১৭১২-৩৪৫৬৭৮") == "রুম ৬,০০০ টাকায়, ফোন [number]"
    assert redact("mail rafi@example.com, budget 12000 to 15000") == (
        "mail [email], budget 12000 to 15000"
    )


@pytest.mark.parametrize(
    "words",
    [
        "Visit https://example.invalid",
        "Visit example.invalid",
        "Guar\u200banteed vacancy",
        "Guaranteed vacancy",
    ],
)
def test_model_cannot_send_the_user_outside_or_guarantee_a_home(
    api: Api, make_listing: MakeListing, model: Model, words: str
) -> None:
    make_listing(category="room")
    model.answers += [model.says(SEARCH), model.says(text=words)]
    body = post(api, "room in rampura under 7000")
    assert body["text"] is None
    assert body["search"]["total"] == 1


def test_preserve_budget_when_model_changes_it(
    api: Api, make_listing: MakeListing, model: Model
) -> None:
    make_listing(category="room")
    model.answers += [model.says(SEARCH), model.says(text="Here are your rooms.")]
    body = post(api, "room in rampura under 4000")
    assert body["search"]["total"] == 0
    assert "max=4000" in body["search"]["params"]


def test_keys_alone_do_not_enable_external_answers(api: Api, google: Model, settings: Any) -> None:
    body = {"turns": [{"who": "person", "text": "a room"}]}
    assert api.get("/v1/assistant").json() == {"model": True, "provider": "gemini"}
    for approval in ("", "openai"):
        assert api.call("POST", "/v1/assistant", {**body, "external": approval}).status_code == 200
    for text in ("my password is 1234", "ওটিপি ১২৩৪৫৬", "my house number is 51"):
        post(api, text)
    for mode in ("rules", "unknown", "openai"):
        settings.ASSISTANT_PROVIDER = mode
        assert api.get("/v1/assistant").json() == {"model": False}
        post(api, "room in rampura")
    settings.ASSISTANT_PROVIDER = "gemini"
    settings.SITE_STAGE = "live"
    assert api.get("/v1/assistant").json() == {"model": False}
    post(api, "room in rampura")
    assert not google.sent


def test_history_stays_local(api: Api, google: Model) -> None:
    google.answers.append(google_says(text="No results"))
    api.call(
        "POST",
        "/v1/assistant",
        {
            "external": "gemini",
            "turns": [
                {"who": "person", "text": "secret-history"},
                {"who": "person", "text": "room in rampura"},
            ],
        },
    )
    assert google.sent
    assert "secret-history" not in str(google.sent)


def test_spend_limit_shared_and_fails_closed(settings: Any) -> None:
    settings.ASSISTANT_CALLS_PER_DAY = 1
    now = timezone.now()
    wire.spend("google", now)
    with pytest.raises(wire.NoAnswerError):
        wire.spend("openai", now)
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}
    with pytest.raises(wire.NoAnswerError):
        wire.spend("openai", now)


def test_unavailable_shared_cache_cannot_send_a_prompt(
    api: Api, google: Model, monkeypatch: pytest.MonkeyPatch
) -> None:
    from redis.exceptions import RedisError

    def offline(*args: Any, **kwargs: Any) -> None:
        raise RedisError("unavailable")

    with monkeypatch.context() as guard:
        guard.setattr(cache, "incr", offline)
        post(api, "room in rampura")
    assert not google.sent


@pytest.mark.parametrize(
    ("question", "topic", "page"),
    [
        ("How much would it cost to boost a room in Rampura?", "boost", "host"),
        ("বুস্ট করতে কি ২০০ টাকা লাগে?", "boost", "host"),
        ("Owner Pro costs 999?", "owner_pro", "pro"),
        ("ওনার প্রো বন্ধ করতে চাই", "owner_pro", "pro"),
        ("How can my business post a video ad?", "advertise", "advertise"),
        ("ব্র্যান্ডের বিজ্ঞাপন দিতে কী লাগে?", "advertise", "advertise"),
        ("An owner asks me to send an advance before a boost", "scam", "report"),
    ],
)
def test_product_and_safety_answers_always_use_local_facts(
    api: Api, google: Model, question: str, topic: str, page: str
) -> None:
    answer = post(api, question)
    assert answer["topic"] == topic
    assert answer["pages"][0] == page
    assert answer["search"] is None
    assert answer["go"] is None
    assert not google.sent


@pytest.mark.parametrize("question", ["my O\u200bTP is 123456", "ও টি পি ১২৩৪৫৬", "one-time code"])
def test_private_codes_stay_local(api: Api, google: Model, question: str) -> None:
    post(api, question)
    assert not google.sent


def test_hidden_separators_do_not_expose_numbers_or_domains() -> None:
    assert not unsafe_reply("ভাড়ার তথ্য নিচে দেখুন।")
    assert redact("call 01712\u2060/345678, 9000 rent") == "call [number], 9000 rent"
    assert redact("shop.ex\u200bample/path") == "[link]"


def test_model_cannot_fetch_unrelated_homes_or_unbounded_tool_batches(
    api: Api, make_listing: MakeListing, model: Model
) -> None:
    make_listing(public_id="unrelated", category="room", rent=9500)
    model.answers.append(model.says(("look_at_home", {"id": "unrelated"})))
    assert post(api, "room in rampura under 4000")["places"] == []
    assert len(model.sent) == 1
    model.answers.append(model.says(*([SEARCH] * 5)))
    assert post(api, "room in rampura under 4000")["places"] == []
    assert len(model.sent) == 2


def test_model_can_still_look_up_its_current_result(
    api: Api, make_listing: MakeListing, model: Model
) -> None:
    make_listing(public_id="found", category="room", rent=5000)
    model.answers += [
        model.says(SEARCH),
        model.says(("look_at_home", {"id": "found"})),
        model.says(text="This room fits your search."),
    ]
    assert post(api, "room in rampura under 7000")["text"] == "This room fits your search."


@pytest.mark.parametrize(
    "question",
    [
        "বাড়ি নম্বর ১২",
        "বাড়ি নম্বর ১২",
        "জাতীয় পরিচয়",
        "জাতীয় পরিচয়",
        "পাসওয়ার্ড",
        "বাসা নং ১২",
        "বাড়ি নং ১২",
        "এন আই ডি",
        "house # 12",
    ],
)
def test_private_address_and_identity_spellings_cannot_route_externally(
    api: Api, google: Model, question: str
) -> None:
    post(api, question)
    assert not google.sent
