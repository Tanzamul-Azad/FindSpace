"""The assistant without a language model: the search reader, the help topics and our own data.

It answers when no model is set up, when the model is slow, over its limit or says something our
data does not back. Free, instant and always there.
"""

import re
from dataclasses import asdict, replace
from datetime import datetime
from urllib.parse import parse_qsl, urlencode

from django.utils import timezone

from common.words import clean, word
from modules.discovery import services as discovery
from modules.geo import services as geo

from .reply import MAX_PLACES, TOPICS, Ask, Found, Reply, Topic
from .topics import ABOUT_MORE, PAGES_FOR, page_asked, topic_of

assert set(PAGES_FOR) <= set(TOPICS)

# Filters that make a sentence a search by themselves; the others only refine one.
_ANCHORS = {"area", "near", "max", "type"}
_AFRESH = re.compile(word("new search", "start over", "reset", "notun kore", "নতুন করে", "শুরু থেকে"))
_ALL = re.compile(
    f"{_AFRESH.pattern}|"
    + word("show all", "show me all", "everything", "sob dekhao", "shob dekhao", "সব দেখাও", "সবগুলো")
)
_ANYWHERE = re.compile(
    word("anywhere", "any area", "all areas", "all dhaka", "jekono elaka", "pura dhaka",
         "যেকোনো এলাকা", "সব এলাকা", "পুরো ঢাকা")
)  # fmt: skip
_ORDER = [
    re.compile(word("first", "1st", "prothom", "prothomta", "প্রথম", "১ম", "1 no", "1 number")),
    re.compile(word("second", "2nd", "ditiyo", "ditiyota", "দ্বিতীয়", "২য়", "2 no", "2 number")),
    re.compile(word("third", "3rd", "tritiyo", "tritiyota", "তৃতীয়", "৩য়", "3 no", "3 number")),
]
_FLOOR = re.compile(
    word("first floor", "second floor", "third floor", "প্রথম তলা", "দ্বিতীয় তলা", "তৃতীয় তলা")
)
_THIS = re.compile(
    word("this one", "this place", "this home", "this room", "this flat", "it", "eta", "eita",
         "ei basa", "এটা", "এইটা", "এটার", "এই বাসা", "এই রুম", "এই সিট")
)  # fmt: skip
# Asked about a home rather than about how the site works.
_OF_A_PLACE: frozenset[Topic] = frozenset({"total", "advance", "fresh", "address", "visit"})


_NO_BUDGET = re.compile(
    r"(?:remove|drop|no|without|ignore) (?:the |my )?(?:budget|price limit|max)|"
    r"(?:বাজেট|budget) (?:বাদ|নেই|লাগবে না|bad|lagbe na)"
)
_NO_DATE = re.compile(
    clean(r"(?:remove|drop|ignore) (?:the )?(?:date|move-in date)|(?:তারিখ|tarikh) (?:বাদ|bad)")
)


def is_correction(text: str, removed: tuple[str, ...]) -> bool:
    return bool(
        removed or _NO_BUDGET.search(text) or _NO_DATE.search(text) or _ANYWHERE.search(text)
    )


def merged(
    before: str, said: list[tuple[str, str]], text: str, removed: tuple[str, ...] | None = None
) -> dict[str, str]:
    """The earlier search with what was just said on top, unless it is a search of its own."""
    new = dict(said)
    if _AFRESH.search(text) or ("type" in new and ("area" in new or "near" in new)):
        return new
    kept = discovery.known_params(dict(parse_qsl(before)), geo.area_slugs())
    if _NO_BUDGET.search(text):
        kept.pop("max", None)
        kept.pop("unknown", None)
    if removed is None:
        removed = discovery.understand(text, [], timezone.localdate()).removed
    if _NO_DATE.search(text):
        kept.pop("by", None)
    if removed:
        left = [item for item in kept.pop("has", "").split(",") if item and item not in removed]
        if left:
            kept["has"] = ",".join(left)
    if _ANYWHERE.search(text):
        kept.pop("area", None)
        kept.pop("near", None)
    if "women" in new:
        kept.pop("men", None)
    if "men" in new:
        kept.pop("women", None)
    if "has" in new and "has" in kept:
        new["has"] = ",".join(sorted({*kept["has"].split(","), *new["has"].split(",")}))
    if "area" in new:
        kept.pop("near", None)
    if "near" in new:
        kept.pop("area", None)
    return {**kept, **new}


def search(params: dict[str, str], unused: list[str], now: datetime) -> Reply:
    address = urlencode(params)
    query = discovery.read_query(address, geo.area_slugs())
    page = discovery.search(query, now, 0, MAX_PLACES)
    return Reply(
        search=Found(address, page.total, unused),
        places=page.cards,
        offer_alert=query.is_filtered,
    )


def _pointed_at(ask: Ask, text: str) -> str | None:
    """The home meant by "the second one" or "this one"."""
    if _FLOOR.search(text):
        return None
    for place, name in zip(ask.shown, _ORDER, strict=False):
        if name.search(text):
            return place
    if _THIS.search(text):
        return ask.listing or (ask.shown[0] if len(ask.shown) == 1 else None)
    return None


def place(public_id: str, now: datetime, topic: Topic | None = None) -> Reply:
    """One home, with the answer to what was asked about it."""
    found = discovery.card(public_id, now)
    if found is None:
        return Reply(topic="gone", pages=PAGES_FOR["gone"])
    return Reply(topic=topic or "place", places=[found])


def rent_guide(category: str, area: str | None, now: datetime) -> Reply:
    guide = discovery.rent_guide(category, area, now)
    if guide is None:
        return Reply(topic="rent_guide", pages=["search"])
    return Reply(topic="rent_guide", pages=["search"], guide={"type": category, **asdict(guide)})


def _follow_up(ask: Ask, text: str) -> bool:
    """An amount or availability question just after showing homes."""
    return bool(
        ask.shown
        and not ask.listing
        and topic_of(text) in {"advance", "total", "fresh"}
        and re.search(
            word(
                "how much",
                "what is the",
                "monthly cost",
                "still vacant",
                "koto",
                "কত",
                "এখনো খালি",
                "এখনও খালি",
            ),
            text,
        )
    )


def _clarified_topic(ask: Ask) -> Topic | None:
    """Carry only the preceding ambiguous question into a home selection."""
    if len(ask.turns) < 3 or ask.turns[-2].who != "assistant" or ask.turns[-3].who != "person":
        return None
    prior = replace(ask, turns=ask.turns[:-2])
    topic = topic_of(prior.text)
    if topic in _OF_A_PLACE and clarification(prior):
        return topic
    return None


def refers_to_home(ask: Ask) -> bool:
    text = clean(ask.text)
    return bool(_pointed_at(ask, text) or _follow_up(ask, text) or clarification(ask))


def clarification(ask: Ask) -> Reply | None:
    """Avoid choosing an arbitrary listing for a question about the last results."""
    text = clean(ask.text)
    positions = [i for i, name in enumerate(_ORDER) if name.search(text)]
    if not positions and not _THIS.search(text) and not _follow_up(ask, text):
        return None
    if _FLOOR.search(text) or re.search(word("cheapest first", "কম ভাড়া আগে"), text):
        return None
    if positions:
        if len(positions) > 1 or positions[0] >= len(ask.shown):
            return Reply(topic="choose_home")
    elif not ask.listing and len(ask.shown) > 1:
        return Reply(topic="choose_home")
    return None


# These answers have approved wording and fixed destinations. A quoted amount
# in a question must never be applied as a new rental budget.
POLICY: frozenset[Topic] = frozenset({"boost", "owner_pro", "advertise", "scam", "report"})


def answer(ask: Ask, now: datetime, parsed: discovery.Described | None = None) -> Reply:
    text = clean(ask.text)
    topic = topic_of(text)
    page = page_asked(text)
    if topic == "compare" and ask.shown and not page:
        # Preserve numbered references. A missing place must never be silently replaced.
        indices = [n for n, match in enumerate(_ORDER) if match.search(text)]
        if indices and max(indices) >= len(ask.shown):
            return Reply(topic="choose_home")
        chosen = [ask.shown[n] for n in indices] if len(indices) > 1 else list(ask.shown)
        if len(set(chosen)) > 1:
            current = discovery.cards(chosen, now)
            if len(current) != len(set(chosen)):
                return Reply(topic="gone", pages=PAGES_FOR["gone"])
            return Reply(topic="compare", places=current, pages=["saved"])
    if topic in POLICY and page not in PAGES_FOR[topic]:
        return Reply(topic=topic, pages=PAGES_FOR[topic])
    if page:
        return Reply(topic="opening", go=page)

    said = parsed or discovery.understand(ask.text, geo.areas(), timezone.localdate(now))
    new = dict(said.params)

    # "This room" names the open listing. A location, price, sort or other
    # explicit filter still starts a search instead of answering about that page.
    referring = topic in _OF_A_PLACE and _THIS.search(text) and set(new) <= {"type"}
    if referring:
        new.pop("type", None)
    if not (_ANCHORS | {"sort"}) & new.keys() and (question := clarification(ask)):
        return question
    if said.multiple_landmarks:
        return Reply(topic="choose_landmark")
    if ask.params and is_correction(text, said.removed):
        return search(merged(ask.params, said.params, text, said.removed), [], now)
    if topic == "rent_guide" and "type" in new:
        area = new.get("area", "").split(",")[0] or None
        return rent_guide(new["type"], area, now)

    # "Cheapest first" and "a seat on the first floor" ask for a search, not for a home.
    pointed = None if (_ANCHORS | {"sort"}) & new.keys() else _pointed_at(ask, text)
    if pointed and (topic is None or topic in _OF_A_PLACE):
        return place(pointed, now, topic or _clarified_topic(ask))
    if len(ask.shown) == 1 and not new and _follow_up(ask, text):
        return place(ask.shown[0], now, topic)
    if topic in _OF_A_PLACE and ask.listing and not _ANCHORS & new.keys():
        return place(ask.listing, now, topic)

    # "Tell me when a room in Uttara is free" is an alert for that search.
    if topic == "alerts" and (_ANCHORS & new.keys() or ask.params):
        reply = search(merged(ask.params, said.params, text, said.removed), [], now)
        reply.topic = "alerts"
        return reply
    # "Hi, a room in Uttara, bills included" describes a home, whatever else it mentions.
    describes = {"area", "near", "max"} & new.keys()
    if topic and (topic in ABOUT_MORE or not describes):
        return Reply(topic=topic, pages=PAGES_FOR.get(topic, []))

    if not new and _ALL.search(text):
        return search({}, [], now)
    if new:
        return search(merged(ask.params, said.params, text, said.removed), said.unused, now)
    return Reply(topic="unclear", pages=["search", "write"])
