"""Keep one current notice per subject. A replacement gets a new ID so an old
'mark all read' or dismissal cannot consume a newer event."""

from datetime import datetime, timedelta

from django.db import transaction

from common import locks

from .models import Kind, MutedKind, Notice

RETENTION = timedelta(days=30)


@transaction.atomic
def notify(account: str, kind: str, ref: str, now: datetime) -> None:
    if not account:
        return
    kind = Kind(kind)
    locks.until_commit(f"notice:{account}:{kind}:{ref}")
    if MutedKind.objects.filter(account=account, kind=kind).exists():
        return
    previous = Notice.objects.filter(account=account, kind=kind, ref=ref)
    if previous.filter(at__gt=now).exists():
        return
    previous.delete()
    Notice.objects.create(account=account, kind=kind, ref=ref, at=now)


def read_thread(account: str, ref: str) -> None:
    Notice.objects.filter(
        account=account, ref=ref, kind__in=[Kind.MESSAGE, Kind.VISIT], read=False
    ).update(read=True)


def discard_threads(refs: list[str]) -> None:
    Notice.objects.filter(kind__in=[Kind.MESSAGE, Kind.VISIT], ref__in=refs).delete()


def resolve_match(account: str, ref: str, *, remove: bool = False) -> None:
    rows = Notice.objects.filter(account=account, ref=ref, kind=Kind.MATCH)
    if remove:
        rows.delete()
    else:
        rows.update(read=True)


def forget(account: str) -> None:
    Notice.objects.filter(account=account).delete()
    MutedKind.objects.filter(account=account).delete()


def expire(now: datetime) -> None:
    Notice.objects.filter(at__lt=now - RETENTION).delete()
