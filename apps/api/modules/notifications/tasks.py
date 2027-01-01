"""Background delivery and the log's clean-up. A connection failure is retried with back-off (up to
about 10 minutes)."""

from uuid import UUID

from celery import shared_task
from django.utils import timezone

from . import services


@shared_task(autoretry_for=(OSError,), retry_backoff=True, retry_backoff_max=300, max_retries=6)
def deliver_sms(to: str, text: str, template: str) -> None:
    # Pre-upgrade jobs have no grant reference. Never send an unverifiable invitation.
    if template != "owner_request":
        services.deliver_sms(to, text, template)


@shared_task(autoretry_for=(OSError,), retry_backoff=True, retry_backoff_max=300, max_retries=6)
def deliver_owner_request(to: str, reference: str, version: int) -> None:
    from modules.authority import services as authority

    text = authority.invitation_text(to, UUID(reference), version)
    if text:
        services.deliver_sms(to, text, "owner_request")


@shared_task(autoretry_for=(OSError,), retry_backoff=True, retry_backoff_max=300, max_retries=6)
def deliver_email(
    to: str, subject: str, text: str, template: str, reply_to: str | None = None
) -> None:
    services.deliver_email(to, subject, text, template, reply_to)


@shared_task
def purge_delivery_log() -> int:
    return services.purge_log(timezone.now())
