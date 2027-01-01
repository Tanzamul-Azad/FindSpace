"""Short-lived sign-in delivery and scheduled identity clean-up."""

from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from . import security, services
from .models import CodeChallenge


@shared_task(autoretry_for=(OSError,), retry_backoff=True, retry_backoff_max=30, max_retries=6)
def deliver_code(reference: int, code: str, lang: services.Lang) -> None:
    services.deliver_current_code(reference, code, lang, timezone.now())


@shared_task
def purge_old_records() -> int:
    """Sign-in codes after a day (only the hourly limit reads them) and the security log after
    180 days."""
    now = timezone.now()
    codes = CodeChallenge.objects.filter(created_at__lt=now - timedelta(days=1)).delete()[0]
    return codes + security.purge(now)
