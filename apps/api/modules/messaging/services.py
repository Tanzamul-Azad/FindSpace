"""The messaging module's public interface: conversations about places, and phone reveals."""

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from statistics import median
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Exists, Max, OuterRef, Q, QuerySet, Subquery, Window
from django.utils import timezone

from common import locks, paging
from common.days import per_day
from common.problems import ApiProblem
from modules.discovery import services as discovery
from modules.identity import services as identity
from modules.inventory import services as inventory
from modules.notifications import services as notifications
from modules.notifications import templates

from .models import Conversation, Message, Reveal
from .models import VisitState as VisitState
from .signals import warnings

# A useful conversation: the lister answered within a day (MASTER_PLAN §2.3, the north star).
QUALIFIED_WITHIN = timedelta(hours=24)
_REPLY_WINDOW = timedelta(days=90)
_REPLIES_NEEDED = 3
# Visits are in daylight or early evening, Dhaka time, and soon enough to still be about this place.
_VISIT_HOURS = range(8, 20)
_VISIT_WITHIN = timedelta(days=30)


def _iso(moment: datetime | None) -> str | None:
    return moment.isoformat() if moment else None


def _named(account: str) -> identity.Lister:
    """The sender's public name; without one the other person would not know who is writing."""
    person = identity.lister(account)
    if person is None:
        raise ApiProblem(403, "PROFILE_NEEDED")
    return person


def _own(account: str, public_id: str, *, lock: bool = False) -> Conversation:
    """The person's own conversation, or 404: others are not revealed to exist."""
    rows = Conversation.objects.filter(Q(renter=account) | Q(lister=account), public_id=public_id)
    found = (rows.select_for_update() if lock else rows).first()
    if found is None:
        raise ApiProblem(404, "NOT_FOUND")
    return found


def _other(conversation: Conversation, account: str) -> str:
    return conversation.lister if conversation.renter == account else conversation.renter


def _read_field(conversation: Conversation, account: str) -> str:
    return "renter_read_at" if conversation.renter == account else "lister_read_at"


def _place(public_id: str, now: datetime) -> dict[str, Any]:
    facts = inventory.glimpses([public_id], complete_only=True).get(public_id, {})
    return {
        "id": public_id,
        "category": facts.get("category"),
        "block": facts.get("block"),
        "photoUrl": facts.get("photo"),
        # A place that left search has no page to open.
        "shown": discovery.is_shown(public_id, now),
    }


def _person_json(person: identity.Lister | None) -> dict[str, Any] | None:
    if person is None:
        return None
    return {
        "firstName": {"bn": person.first_name_bn, "en": person.first_name_en},
        "avatarPath": person.avatar_path,
        "sinceYear": person.since_year,
    }


def _message_json(message: Message, account: str) -> dict[str, Any]:
    mine = message.sender == account
    return {
        "id": message.pk,
        "text": message.text,
        "visit": message.visit_at
        and {
            "at": _iso(message.visit_at),
            "state": message.visit_state,
            "answer": message.visit_of_id is not None,
            "replyTo": message.visit_of_id,
        },
        "mine": mine,
        "at": _iso(message.sent_at),
        # The sender is not told their words raised a warning.
        "warnings": [] if mine else message.warnings,
    }


def _summary(
    conversation: Conversation, account: str, now: datetime, page: list[Message], before: int
) -> dict[str, Any]:
    last = conversation.messages.last() if before else (page[0] if page else None)
    seen: datetime | None = getattr(conversation, _read_field(conversation, account))
    if before or len(page) > 50:
        unread = conversation.messages.exclude(sender=account)
        if seen:
            unread = unread.filter(sent_at__gt=seen)
        count = unread.count()
    else:
        count = sum(1 for row in page if row.sender != account and (not seen or row.sent_at > seen))
    blocked = conversation.blocked_by
    place = _place(conversation.listing, now)
    other = _other(conversation, account)
    person = identity.lister(other) if other else None
    whatsapp = False
    if (
        conversation.renter == account
        and not blocked
        and place["shown"]
        and person
        and person.has_phone
    ):
        choice = inventory.contact_choice(conversation.listing)
        whatsapp = bool(choice and choice.lister == other and choice.reveal and choice.whatsapp)
    return {
        "id": conversation.public_id,
        "role": "renter" if conversation.renter == account else "lister",
        "place": place,
        "whatsapp": whatsapp,
        "with": _person_json(person),
        "last": _message_json(last, account) if last else None,
        "unread": count,
        "blocked": None if not blocked else "you" if blocked == account else "them",
    }


INBOX_SIZE = 50


@dataclass(frozen=True)
class InboxPage:
    conversations: list[dict[str, Any]]
    next_cursor: str | None


def _unseen(account: str, field: str) -> QuerySet[Message]:
    return (
        Message.objects.filter(conversation=OuterRef("pk"))
        .exclude(sender=account)
        .filter(Q(**{f"conversation__{field}__isnull": True}) | Q(sent_at__gt=OuterRef(field)))
    )


def inbox(account: str, now: datetime, offset: int = 0, after: str | None = None) -> InboxPage:
    """Fetch a sentinel row for continuation without loading its private detail."""
    threads = Conversation.objects.filter(Q(renter=account) | Q(lister=account))
    scope = f"inbox:{account}"
    if after is not None:
        stamp, pk = paging.position(scope, after)
        at = datetime.fromisoformat(stamp)
        threads = threads.filter(Q(last_at__lt=at) | Q(last_at=at, pk__lt=pk))
        offset = 0
    incoming = Message.objects.filter(conversation=OuterRef("pk")).exclude(sender=account)
    waiting = (
        incoming.filter(
            (
                Q(conversation__renter=account)
                & (
                    Q(conversation__renter_read_at__isnull=True)
                    | Q(sent_at__gt=OuterRef("renter_read_at"))
                )
            )
            | (
                Q(conversation__lister=account)
                & (
                    Q(conversation__lister_read_at__isnull=True)
                    | Q(sent_at__gt=OuterRef("lister_read_at"))
                )
            )
        )
        .order_by()
        .values("conversation")
        .annotate(n=Count("pk"))
        .values("n")
    )
    newest = Message.objects.filter(conversation=OuterRef("pk")).order_by("-sent_at", "-pk")
    rows = list(
        threads.annotate(last_id=Subquery(newest.values("id")[:1]), waiting=Subquery(waiting[:1]))[
            offset : offset + INBOX_SIZE + 1
        ]
    )
    more = len(rows) > INBOX_SIZE
    rows = rows[:INBOX_SIZE]
    token = paging.cursor(scope, rows[-1].last_at.isoformat(), rows[-1].pk) if more else None
    ids = [row.listing for row in rows]
    places = inventory.glimpses(ids)
    shown = discovery.shown_ids(ids, now)
    whatsapp = inventory.whatsapp_ids(ids) & shown
    people = identity.listers({_other(row, account) for row in rows})
    latest = Message.objects.in_bulk([row.last_id for row in rows if row.last_id])
    result = []
    for row in rows:
        facts = places.get(row.listing, {})
        with_person = people.get(_other(row, account))
        last = latest.get(row.last_id)
        blocked = row.blocked_by
        result.append(
            {
                "id": row.public_id,
                "role": "renter" if row.renter == account else "lister",
                "place": {
                    "id": row.listing,
                    "category": facts.get("category"),
                    "block": facts.get("block"),
                    "photoUrl": facts.get("photo"),
                    "shown": row.listing in shown,
                },
                "whatsapp": bool(
                    row.renter == account
                    and not blocked
                    and row.listing in whatsapp
                    and with_person
                    and with_person.has_phone
                ),
                "with": _person_json(with_person),
                "last": _message_json(last, account) if last else None,
                "unread": row.waiting or 0,
                "blocked": None if not blocked else "you" if blocked == account else "them",
            }
        )
    return InboxPage(result, token)


def unread(account: str) -> int:
    """Use existence probes rather than counting every message in each thread."""
    return Conversation.objects.filter(
        Q(renter=account) & Exists(_unseen(account, "renter_read_at"))
        | Q(lister=account) & Exists(_unseen(account, "lister_read_at"))
    ).count()


def owner_questions(account: str) -> dict[str, Any]:
    """One preview per listing and an exact unread thread count, independent of inbox pages."""
    newest = Message.objects.filter(conversation=OuterRef("pk")).order_by("-sent_at", "-pk")
    rows = list(
        Conversation.objects.filter(lister=account)
        .filter(Exists(_unseen(account, "lister_read_at")))
        .annotate(last_id=Subquery(newest.values("id")[:1]), total=Window(Count("pk")))
        .order_by("listing", "-last_at", "-id")
        .distinct("listing")
        .values("listing", "public_id", "renter", "last_id", "total")
    )
    people = identity.listers({row["renter"] for row in rows if row["renter"]})
    latest = Message.objects.in_bulk([row["last_id"] for row in rows])
    return {
        "total": rows[0]["total"] if rows else 0,
        "questions": [
            {
                "id": row["public_id"],
                "listing": row["listing"],
                "with": _person_json(people.get(row["renter"])),
                "last": _message_json(latest[row["last_id"]], account),
            }
            for row in rows
            if row["last_id"] in latest
        ],
    }


_BOOKED = (VisitState.AGREED, VisitState.RECHECK, VisitState.CONFIRMED)


def thread(account: str, public_id: str, now: datetime, before: int = 0) -> dict[str, Any]:
    conversation = _own(account, public_id)
    page = _message_page(conversation, before)
    # A complete thread already contains every fact needed by the header.
    active = next(
        (
            row
            for row in page
            if not row.visit_of_id
            and row.visit_state in _BOOKED
            and row.visit_at
            and row.visit_at > now
        ),
        None,
    )
    if before or (active is None and len(page) > 50):
        active = conversation.messages.filter(
            visit_of=None, visit_at__gt=now, visit_state__in=_BOOKED
        ).last()
    return {
        "activeVisit": _message_json(active, account) if active else None,
        **_summary(conversation, account, now, page, before),
        "messages": [_message_json(m, account) for m in reversed(page[:50])],
        "hasEarlier": len(page) > 50,
        # When the other person last looked, for "Seen" under the reader's own last message.
        "seenAt": _iso(
            getattr(conversation, _read_field(conversation, _other(conversation, account)))
        ),
    }


def _message_page(conversation: Conversation, before: int) -> list[Message]:
    messages = conversation.messages.order_by("-sent_at", "-id")
    if before:
        pivot = messages.filter(pk=before).first()
        if not pivot:
            raise ApiProblem(404, "NOT_FOUND")
        messages = messages.filter(
            Q(sent_at__lt=pivot.sent_at) | Q(sent_at=pivot.sent_at, pk__lt=before)
        )
    return list(messages[:51])


def _notify(conversation: Conversation, sender: str) -> None:
    """One email per unread stretch: the next one goes only after they have read this one."""
    to = _other(conversation, sender)
    contact = identity.contact(to) if to else None
    if contact is None or not contact.email or not notifications.email_available():
        return
    seen: datetime | None = getattr(conversation, _read_field(conversation, to))
    waiting = conversation.messages.filter(sender=sender)
    if seen:
        waiting = waiting.filter(sent_at__gt=seen)
    if waiting.count() != 1:
        return
    name = getattr(_named(sender), f"first_name_{contact.lang}")
    link = f"{settings.SITE_URL}/{contact.lang}/messages/{conversation.public_id}"
    notifications.send_email(
        contact.email,
        templates.MESSAGE_SUBJECT[contact.lang].format(name=name),
        templates.MESSAGE_TEXT[contact.lang].format(name=name, link=link),
        "new_message",
    )


def _send(conversation: Conversation, sender: str, text: str, now: datetime, **visit: Any) -> None:
    if conversation.blocked_by:
        raise ApiProblem(403, "BLOCKED")
    if not _other(conversation, sender):
        raise ApiProblem(410, "ACCOUNT_GONE")
    Message.objects.create(
        conversation=conversation,
        sender=sender,
        text=text,
        warnings=warnings(text),
        sent_at=now,
        **visit,
    )
    conversation.last_at = now
    # Answering means having read what came before.
    setattr(conversation, _read_field(conversation, sender), now)
    conversation.save()
    notifications.read_thread(sender, conversation.public_id)
    notifications.notify(
        _other(conversation, sender), "visit" if visit else "message", conversation.public_id, now
    )
    _notify(conversation, sender)


def _open(account: str, listing: str, now: datetime) -> Conversation:
    """The renter's conversation about a place: the one they have, or a new one."""
    _named(account)
    place = inventory.contact_choice(listing)
    if place is None:
        raise ApiProblem(404, "NOT_FOUND")
    if place.lister == account:
        raise ApiProblem(403, "OWN_LISTING")
    # Two first messages at once share one conversation, and the daily limit counts both.
    locks.until_commit(f"conversations:{account}")
    found = Conversation.objects.select_for_update().filter(listing=listing, renter=account).first()
    if found is None:
        if not discovery.is_shown(listing, now):
            raise ApiProblem(404, "NOT_FOUND")
        today = Conversation.objects.filter(
            renter=account, created_at__gt=now - timedelta(days=1)
        ).count()
        if today >= settings.NEW_CONVERSATIONS_PER_DAY:
            raise ApiProblem(429, "RATE_LIMITED")
        found = Conversation.objects.create(
            listing=listing, renter=account, lister=place.lister, created_at=now, last_at=now
        )
    return found


@transaction.atomic
def start(account: str, listing: str, text: str, now: datetime) -> dict[str, Any]:
    """A renter's message about a place: opens the conversation, or continues it."""
    conversation = _open(account, listing, now)
    _send(conversation, account, text, now)
    return thread(account, conversation.public_id, now)


@transaction.atomic
def reply(account: str, public_id: str, text: str, now: datetime) -> dict[str, Any]:
    conversation = _own(account, public_id, lock=True)
    _named(account)
    _send(conversation, account, text, now)
    return thread(account, public_id, now)


def _suggest(conversation: Conversation, account: str, at: datetime, now: datetime) -> None:
    """Send a time to visit. A conversation has one visit at a time, so an earlier one gives way."""
    if not discovery.is_shown(conversation.listing, now):
        raise ApiProblem(404, "NOT_FOUND")
    if not now < at <= now + _VISIT_WITHIN or timezone.localtime(at).hour not in _VISIT_HOURS:
        raise ApiProblem(400, "VISIT_TIME")
    conversation.messages.filter(
        visit_of=None, visit_at__gt=now, visit_state__in=[VisitState.ASKED, *_BOOKED]
    ).update(visit_state=VisitState.CHANGED)
    _send(conversation, account, "", now, visit_at=at, visit_state=VisitState.ASKED)


@transaction.atomic
def ask_visit(account: str, listing: str, at: datetime, now: datetime) -> dict[str, Any]:
    """A renter asks to see a place, from its page."""
    conversation = _open(account, listing, now)
    _suggest(conversation, account, at, now)
    return thread(account, conversation.public_id, now)


@transaction.atomic
def suggest_visit(account: str, public_id: str, at: datetime, now: datetime) -> dict[str, Any]:
    """Either person suggests a time, first or instead of the last one."""
    conversation = _own(account, public_id, lock=True)
    _named(account)
    _suggest(conversation, account, at, now)
    return thread(account, public_id, now)


@transaction.atomic
def answer_visit(
    account: str, public_id: str, message: int, state: VisitState, now: datetime
) -> dict[str, Any]:
    """Agree to a time or decline it (the person who was asked), or cancel it (who asked; once it
    is agreed, either)."""
    conversation = _own(account, public_id, lock=True)
    visit = conversation.messages.filter(pk=message, visit_of=None, visit_at__isnull=False).first()
    if visit is None:
        raise ApiProblem(404, "NOT_FOUND")
    if visit.visit_at is None:
        raise ApiProblem(409, "VISIT_OVER")
    if state == VisitState.ATTENDED:
        if account != conversation.renter:
            raise ApiProblem(403, "FORBIDDEN")
        if visit.visit_state not in _BOOKED:
            raise ApiProblem(409, "ALREADY_DECIDED")
        if not now - timedelta(days=7) <= visit.visit_at <= now:
            raise ApiProblem(409, "VISIT_OVER")
    elif visit.visit_at <= now:
        raise ApiProblem(409, "VISIT_OVER")
    elif state in (VisitState.RECHECK, VisitState.CONFIRMED):
        asking = state == VisitState.RECHECK
        if account != (conversation.renter if asking else conversation.lister):
            raise ApiProblem(403, "FORBIDDEN")
        required = VisitState.AGREED if asking else VisitState.RECHECK
        if visit.visit_state != required:
            raise ApiProblem(409, "ALREADY_DECIDED")
        if visit.visit_at > now + timedelta(hours=24):
            raise ApiProblem(409, "RECHECK_EARLY")
    else:
        open_now = visit.visit_state == VisitState.ASKED
        cancelling = state == VisitState.CANCELLED
        if not open_now and not (cancelling and visit.visit_state in _BOOKED):
            raise ApiProblem(409, "ALREADY_DECIDED")
        if open_now and cancelling != (visit.sender == account):
            raise ApiProblem(403, "FORBIDDEN")
    if state in _BOOKED and not discovery.is_shown(conversation.listing, now):
        raise ApiProblem(404, "NOT_FOUND")
    visit.visit_state = state
    visit.save(update_fields=["visit_state"])
    _send(
        conversation, account, "", now, visit_at=visit.visit_at, visit_state=state, visit_of=visit
    )
    return thread(account, public_id, now)


@transaction.atomic
def mark_read(account: str, public_id: str, now: datetime) -> None:
    conversation = _own(account, public_id, lock=True)
    field = _read_field(conversation, account)
    setattr(conversation, field, now)
    conversation.save(update_fields=[field])
    notifications.read_thread(account, public_id)


@transaction.atomic
def set_blocked(account: str, public_id: str, blocked: bool, now: datetime) -> dict[str, Any]:
    """Stop the conversation at once, or open it again. Only the person who stopped it can."""
    conversation = _own(account, public_id, lock=True)
    if conversation.blocked_by and conversation.blocked_by != account:
        raise ApiProblem(403, "BLOCKED")
    conversation.blocked_by = account if blocked else ""
    conversation.save(update_fields=["blocked_by"])
    return thread(account, public_id, now)


@transaction.atomic
def reveal(account: str, listing: str, now: datetime) -> dict[str, Any]:
    """Show a lister's number to a signed-in renter who asked, when the lister agreed to that."""
    _named(account)
    place = inventory.contact_choice(listing)
    if place is None or not discovery.is_shown(listing, now):
        raise ApiProblem(404, "NOT_FOUND")
    if place.lister == account:
        raise ApiProblem(403, "OWN_LISTING")
    contact = identity.contact(place.lister)
    if not place.reveal or contact is None or not contact.phone:
        raise ApiProblem(404, "NO_NUMBER")
    seen = Reveal.objects.filter(renter=account)
    if not seen.filter(listing=listing).exists():
        if seen.filter(at__gt=now - timedelta(days=1)).count() >= settings.REVEALS_PER_DAY:
            raise ApiProblem(429, "REVEAL_LIMIT")
        Reveal.objects.create(listing=listing, renter=account, lister=place.lister, at=now)
    return {"phone": contact.phone, "whatsapp": place.whatsapp, "hours": place.hours}


@transaction.atomic
def forget(account: str) -> None:
    """A deleted account's words go with it; the other person keeps their own side."""
    affected = Conversation.objects.filter(Q(renter=account) | Q(lister=account))
    notifications.discard_threads(list(affected.values_list("public_id", flat=True)))
    Message.objects.filter(sender=account).delete()
    Reveal.objects.filter(Q(renter=account) | Q(lister=account)).delete()
    Conversation.objects.filter(renter=account).update(renter="")
    Conversation.objects.filter(lister=account).update(lister="")
    Conversation.objects.filter(messages__isnull=True).delete()


@dataclass(frozen=True)
class _Answer:
    lister: str
    asked_at: datetime
    # None while the renter still waits.
    answered_at: datetime | None


def _answers(since: datetime) -> list[_Answer]:
    """How each conversation opened since then went: the renter's first message and the lister's
    first reply."""
    opened: dict[int, Conversation] = {
        c.pk: c for c in Conversation.objects.filter(created_at__gte=since).exclude(lister="")
    }
    first: dict[int, datetime] = {}
    for conversation_id, sender, sent_at in (
        Message.objects.filter(conversation__in=opened)
        .order_by("sent_at", "id")
        .values_list("conversation_id", "sender", "sent_at")
    ):
        if sender == opened[conversation_id].lister:
            first.setdefault(conversation_id, sent_at)
    return [_Answer(c.lister, c.created_at, first.get(c.pk)) for c in opened.values()]


def measure_reply_times(now: datetime) -> int:
    """Set each lister's "usually replies within" from what they really did in 90 days. Fewer
    than three answers says too little, so it stays unknown. Returns how many were set."""
    waits: defaultdict[str, list[float]] = defaultdict(list)
    for answer in _answers(now - _REPLY_WINDOW):
        if answer.answered_at is None:
            continue
        until = answer.answered_at
        waits[answer.lister].append((until - answer.asked_at).total_seconds() / 3600)
    identity.expire_reply_times(set(waits))
    for lister, hours in waits.items():
        known = len(hours) >= _REPLIES_NEEDED
        identity.set_reply_time(lister, max(1, math.ceil(median(hours))) if known else None)
    return len(waits)


def started_per_day(since: datetime) -> dict[date, int]:
    return per_day(Conversation.objects.all(), "created_at", since)


def qualified_connections(since: datetime) -> tuple[int, int]:
    """(conversations a lister answered within a day, conversations opened) since then."""
    answers = _answers(since)
    good = [a for a in answers if a.answered_at and a.answered_at - a.asked_at <= QUALIFIED_WITHIN]
    return len(good), len(answers)


def performance(account: str, since: datetime) -> dict[str, dict[str, int | None]]:
    """One opening per conversation. Measure the first reply, not subsequent activity."""
    first = Message.objects.filter(conversation=OuterRef("pk"), sender=account).order_by(
        "sent_at", "id"
    )
    rows = (
        Conversation.objects.filter(lister=account, created_at__gte=since)
        .exclude(renter="")
        .annotate(answered=Subquery(first.values("sent_at")[:1]))
        .values_list("listing", "created_at", "answered")
        .order_by()
    )
    delays: dict[str, list[int]] = defaultdict(list)
    started: dict[str, int] = defaultdict(int)
    for listing, created, answered in rows.iterator():
        started[listing] += 1
        if answered:
            delays[listing].append(max(0, math.ceil((answered - created).total_seconds() / 60)))
    visits = dict(
        Message.objects.filter(
            conversation__lister=account,
            visit_of__isnull=True,
            visit_state__in=[*_BOOKED, VisitState.ATTENDED],
            sent_at__gte=since,
        )
        .order_by()
        .values_list("conversation__listing")
        .annotate(total=Count("pk"))
    )
    attended = dict(
        Message.objects.filter(
            conversation__lister=account,
            visit_of__isnull=False,
            visit_state=VisitState.ATTENDED,
            visit_at__gte=since,
        )
        .order_by()
        .values_list("conversation__listing")
        .annotate(total=Count("sender", distinct=True))
    )
    reveals = dict(
        Reveal.objects.filter(lister=account, at__gte=since)
        .order_by()
        .values_list("listing")
        .annotate(total=Count("pk"))
    )
    return {
        key: {
            "inquiries": started[key],
            "answered": len(delays[key]),
            "minutes": round(median(delays[key])) if delays[key] else None,
            "visits": visits.get(key, 0),
            "attended": attended.get(key, 0),
            "reveals": reveals.get(key, 0),
        }
        for key in started.keys() | visits.keys() | reveals.keys() | attended.keys()
    }


def owner_visit_slots(account: str, shown: set[str], now: datetime) -> list[dict[str, Any]]:
    """Soonest 50 slots. Group tours of one place and flag visits at different places at once."""
    rows = (
        Message.objects.using("default")
        .filter(
            conversation__lister=account,
            conversation__listing__in=shown,
            conversation__blocked_by="",
            visit_of__isnull=True,
            visit_state__in=_BOOKED,
            visit_at__gt=now,
            visit_at__lte=now + _VISIT_WITHIN,
        )
        .exclude(conversation__renter="")
        .values("conversation__listing", "visit_at")
        .annotate(bookings=Count("pk"))
        .order_by("visit_at", "conversation__listing")[:51]
    )
    # One-row lookahead catches a clash at the end of the preview.
    slots = list(rows)
    homes = Counter(row["visit_at"] for row in slots)
    return [
        {
            "listing": row["conversation__listing"],
            "at": row["visit_at"].isoformat(),
            "bookings": row["bookings"],
            "conflict": homes[row["visit_at"]] > 1,
        }
        for row in slots[:50]
    ]


def attended_places(account: str, now: datetime) -> list[str]:
    """Recent attendance recorded by this renter, never inferred from booking or owner claims."""
    recent = (
        Message.objects.using("default")
        .filter(
            conversation__renter=account,
            conversation__blocked_by="",
            sender=account,
            visit_of__isnull=False,
            visit_of__visit_state=VisitState.ATTENDED,
            visit_state=VisitState.ATTENDED,
            visit_at__range=(now - timedelta(days=30), now),
        )
        .exclude(conversation__lister="")
        .values("conversation__listing")
        .annotate(last_seen=Max("visit_at"))
        .order_by("-last_seen", "conversation__listing")[:20]
    )
    return [row["conversation__listing"] for row in recent]
