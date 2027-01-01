"""The notifications module's public interface: send one SMS or email in bn or en.

SMS goes through the backend named by `SMS_BACKEND`:
- "console" (development) writes the message to the API log;
- "https" requires explicit opt-in, a gateway URL and a bearer token;
- "disabled" (the default until a gateway is chosen) refuses with 503 SMS_UNAVAILABLE.
Email goes through Django's mail backend (`EMAIL_URL`).

Sending is a background job (tasks.py) queued when the caller's transaction commits; a gateway
that is down is retried there with back-off instead of failing the person's request.
"""

import json
import logging
from datetime import datetime, timedelta
from smtplib import SMTPDataError, SMTPRecipientsRefused
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from celery import current_task
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils.crypto import salted_hmac

from common import locks
from common.jobs import PermanentDeliveryError, run_later
from common.problems import ApiProblem
from common.provider_health import service_window

from . import center
from .center import discard_threads as discard_threads
from .center import notify as notify
from .center import read_thread as read_thread
from .center import resolve_match as resolve_match
from .models import Channel, Delivery, Notice

logger = logging.getLogger(__name__)


def route_key(channel: str, destination: str) -> str:
    """Bind a queued notice to its original destination without storing the address."""
    return salted_hmac(f"notification-route:{channel}", destination, algorithm="sha256").hexdigest()


def mask(to: str) -> str:
    """017•••••678 for a number, r•••@example.com for an email."""
    if "@" in to:
        name, _, domain = to.partition("@")
        return f"{name[:1]}•••@{domain}"
    return f"{to[:3]}•••••{to[-3:]}"


def sms_available() -> bool:
    if settings.SMS_BACKEND == "console":
        return bool(settings.ALLOW_CONSOLE_SMS and settings.SITE_STAGE != "live")
    if (
        settings.SMS_BACKEND != "https"
        or not settings.SMS_SEND_ENABLED
        or not settings.SMS_TOKEN
        or not all(33 <= ord(c) <= 126 for c in settings.SMS_TOKEN)
    ):
        return False
    try:
        url = urlsplit(settings.SMS_URL)
        return bool(
            url.scheme == "https"
            and url.hostname
            and url.username is None
            and url.port != 0
            and not url.netloc.endswith(":")
            and not any(char in settings.SMS_URL for char in "\\#")
            and all(33 <= ord(c) <= 126 for c in settings.SMS_URL)
        )
    except ValueError:
        return False


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def email_available() -> bool:
    """Whether emails reach people. The console backend only prints them, which is enough while
    developing."""
    return bool(
        settings.DEBUG
        or str(settings.EMAIL_BACKEND).endswith(("smtp.EmailBackend", "locmem.EmailBackend"))
    )


def send_sms(to: str, text: str, template: str) -> None:
    if not sms_available():
        raise ApiProblem(503, "SMS_UNAVAILABLE")
    from . import tasks

    run_later(tasks.deliver_sms, to, text, template, coalesce=template == "new_matches")


def send_owner_request(to: str, grant: UUID, version: int) -> None:
    """Keep the destination first so account erasure also clears queued invitations."""
    if not sms_available():
        raise ApiProblem(503, "SMS_UNAVAILABLE")
    from . import tasks

    run_later(tasks.deliver_owner_request, to, str(grant), version)


def send_email(
    to: str, subject: str, text: str, template: str, *, reply_to: str | None = None
) -> None:
    from . import tasks

    args = (to, subject, text, template)
    run_later(
        tasks.deliver_email,
        *args,
        *((reply_to,) if reply_to else ()),
        transient=template in ("sign_in_code", "owner_code"),
        coalesce=template == "new_matches",
    )


def _delivery_id() -> UUID | None:
    """Serialize redeliveries, including concurrent workers, until the receipt is durable."""
    raw = current_task.request.id if current_task else None
    if not raw:
        return uuid4()
    try:
        key = UUID(str(raw))
    except ValueError:
        key = uuid5(NAMESPACE_URL, str(raw))
    locks.until_commit(f"delivery:{key}")
    return None if Delivery.objects.filter(job_id=key).exists() else key


@transaction.atomic
def deliver_sms(to: str, text: str, template: str) -> None:
    """Hand one SMS to the gateway. Called by the background job."""
    job = _delivery_id()
    if job is None:
        return
    if not sms_available():
        raise ApiProblem(503, "SMS_UNAVAILABLE")
    if settings.SMS_BACKEND == "console":
        logger.info("SMS to %s: %s", to, text)
    else:
        request = Request(  # noqa: S310 (HTTPS checked above)
            settings.SMS_URL,
            data=json.dumps({"to": to, "text": text, "template": template}).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + settings.SMS_TOKEN,
                "Idempotency-Key": str(job),
            },
        )
        try:
            with (
                service_window("sms"),
                build_opener(_NoRedirect).open(request, timeout=5) as result,
            ):
                if not 200 <= result.status < 300:
                    raise OSError
        except HTTPError as exc:
            exc.close()
            if exc.code in (400, 410, 413, 422):
                raise PermanentDeliveryError("SMS rejected") from None
            raise OSError("SMS gateway unavailable") from None
        except OSError:
            raise OSError("SMS gateway unavailable") from None
    Delivery.objects.create(job_id=job, channel=Channel.SMS, to_masked=mask(to), template=template)


@transaction.atomic
def deliver_email(
    to: str, subject: str, text: str, template: str, reply_to: str | None = None
) -> None:
    """Hand one email to the mail server. Called by the background job."""
    job = _delivery_id()
    if job is None:
        return
    domain = urlsplit(settings.SITE_URL).hostname or "localhost"
    message = EmailMessage(
        subject,
        text,
        to=[to],
        reply_to=[reply_to] if reply_to else [],
        headers={"Message-ID": f"<{job.hex}@{domain}>"},
    )
    try:
        if not email_available():
            raise OSError("Email unavailable")
        with service_window("mail"):
            if message.send() != 1:
                raise OSError("Email unavailable")
    except SMTPRecipientsRefused as exc:
        if exc.recipients and all(500 <= code < 600 for code, _ in exc.recipients.values()):
            raise PermanentDeliveryError("Recipient rejected") from None
        raise OSError("Email unavailable") from None
    except SMTPDataError as exc:
        if 500 <= exc.smtp_code < 600:
            raise PermanentDeliveryError("Email rejected") from None
        raise OSError("Email unavailable") from None
    except OSError:
        raise OSError("Email unavailable") from None
    Delivery.objects.create(
        job_id=job, channel=Channel.EMAIL, to_masked=mask(to), template=template
    )


def purge_log(now: datetime) -> int:
    """The log of sent messages is kept 180 days, as the privacy policy says."""
    center.expire(now)
    return Delivery.objects.filter(sent_at__lt=now - timedelta(days=180)).delete()[0]


def retention_counts(now: datetime) -> dict[str, int]:
    return {
        "notices": Notice.objects.using("default").filter(at__lt=now - center.RETENTION).count(),
        "delivery_receipts": Delivery.objects.using("default")
        .filter(sent_at__lt=now - timedelta(days=180))
        .count(),
    }
