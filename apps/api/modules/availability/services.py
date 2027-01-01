"""The availability module's public interface: "still vacant?" reminders and one-tap answers.

A reminder carries a signed link that works without signing in. The link names one place at one
version, so it can only answer for that place, and stops working after any change to it.
"""

from datetime import datetime, timedelta
from itertools import batched
from typing import Any

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone

from common.jobs import run_later
from common.problems import ApiProblem
from modules.geo import services as geo
from modules.identity import services as identity
from modules.inventory import services as inventory
from modules.notifications import services as notifications
from modules.notifications import templates

from .models import Reminder

# Days after a confirmation. The place leaves search at LISTING_CONFIRM_WINDOW (14 days).
STAGES = (timedelta(days=7), timedelta(days=10), timedelta(days=13))
_SALT = "availability.answer"


def _token(public_id: str, version: int) -> str:
    return signing.dumps([public_id, version], salt=_SALT, compress=True)


def _open(token: str) -> tuple[inventory.Vacancy, int]:
    """The place a link is about, or why the link no longer works."""
    try:
        public_id, version = signing.loads(
            token, salt=_SALT, max_age=settings.LISTING_CONFIRM_WINDOW
        )
    except signing.BadSignature as error:
        raise ApiProblem(410, "LINK_EXPIRED") from error
    place = inventory.vacancy(public_id)
    if place is None:
        raise ApiProblem(410, "LINK_EXPIRED")
    if place.version != version:
        raise ApiProblem(409, "LINK_USED")
    return place, version


def _place_json(place: inventory.Vacancy) -> dict[str, Any]:
    return {
        "category": place.category,
        "block": place.block,
        "rent": place.rent,
        "photoUrl": place.photo_url,
        "confirmedAt": place.confirmed_at.isoformat() if place.confirmed_at else None,
    }


def look(token: str) -> dict[str, Any]:
    """What the link is about, so the lister sees which place they answer for."""
    place, _ = _open(token)
    return _place_json(place)


@transaction.atomic
def answer(token: str, action: str, now: datetime) -> None:
    """ "Still vacant" or "rented", from the link alone."""
    place, version = _open(token)
    inventory.change_availability(
        place.lister, place.public_id, version, inventory.Change(action=action, at=now)
    )


def _stage(age: timedelta) -> int:
    return sum(age >= after for after in STAGES)


def send_due(now: datetime) -> int:
    """Remind listers whose confirmation is growing old. Count scheduled handoffs."""
    sent = 0
    oldest = now - settings.LISTING_CONFIRM_WINDOW
    places = inventory.confirmed_between(oldest, now - STAGES[0])
    # Skip rows already handed off. A pending or competing reservation still
    # goes through the unique key and row lock below before any delivery.
    pending = []
    for group in batched(places, 500, strict=False):
        delivered = set(
            Reminder.objects.filter(
                listing__in=[p.public_id for p in group],
                confirmed_at__gt=oldest,
                sent_at__isnull=False,
            )
            .order_by()
            .values_list("listing", "confirmed_at", "stage")
        )
        for place in group:
            assert place.confirmed_at is not None
            stage = _stage(now - place.confirmed_at)
            if (place.public_id, place.confirmed_at, stage) not in delivered:
                pending.append((place, stage))
    if not pending:
        return 0
    contacts = identity.contacts({place.lister for place, _ in pending})
    blocks = {block.slug: block for area in geo.areas() for block in area.blocks}
    for place, stage in pending:
        with transaction.atomic():
            reservation, new = Reminder.objects.select_for_update().get_or_create(
                listing=place.public_id,
                confirmed_at=place.confirmed_at,
                stage=stage,
            )
            if new:
                notifications.notify(place.lister, "availability", place.public_id, now)
            if reservation.sent_at is None and _remind(
                place, contacts.get(place.lister), blocks.get(place.block)
            ):
                reservation.sent_at = now
                reservation.save(update_fields=["sent_at"])
                sent += 1
    return sent


def _remind(
    place: inventory.Vacancy, contact: identity.Contact | None, block: geo.BlockInfo | None
) -> bool:
    if contact is None or block is None:
        return False
    from . import tasks

    if contact.email and notifications.email_available():
        channel, destination = "email", contact.email
    elif contact.phone and notifications.sms_available():
        channel, destination = "sms", contact.phone
    else:
        return False
    run_later(
        tasks.deliver_reminder,
        place.public_id,
        place.version,
        channel,
        notifications.route_key(channel, destination),
    )
    return True


def deliver_reminder(listing: str, version: int, channel: str, route: str) -> None:
    """Only mint a link for a current vacancy and the intended recipient."""
    place = inventory.vacancy(listing)
    if (
        not place
        or place.version != version
        or place.confirmed_at is None
        or place.confirmed_at <= timezone.now() - settings.LISTING_CONFIRM_WINDOW
        or channel not in {"email", "sms"}
    ):
        return
    contact = identity.contacts({place.lister}).get(place.lister)
    if not contact:
        return
    destination = contact.email if channel == "email" else contact.phone
    if not destination or notifications.route_key(channel, destination) != route:
        return
    block = geo.block(place.block)
    if block is None:
        return
    lang = contact.lang
    # After "#", so the token never reaches a server log or another site.
    link = f"{settings.SITE_URL}/{lang}/confirm#{_token(place.public_id, place.version)}"
    names = {
        "place": templates.CATEGORY[lang][place.category],
        "block": block.name_bn if lang == "bn" else block.name_en,
    }
    text = templates.VACANT_TEXT[lang].format(link=link, **names)
    if channel == "email":
        subject = templates.VACANT_SUBJECT[lang].format(**names)
        notifications.deliver_email(destination, subject, text, "still_vacant")
    else:
        notifications.deliver_sms(destination, text, "still_vacant")
