from celery import shared_task
from django.db.models import F
from django.utils import timezone

from common.problems import ApiProblem

from . import checkout
from .models import Fee


@shared_task
def reconcile() -> int:
    if not checkout.start_date():
        return 0
    failures = 0
    # State only moves forward. Visit paid first so a newly settled pending order
    # cannot be polled a second time in the same sweep.
    for state in ("paid", "pending"):
        batch = Fee.objects.filter(state=state).order_by(
            F("checked_at").asc(nulls_first=True), "pk"
        )[:20]
        for fee in batch:
            try:
                checkout.sync(fee)
            except ApiProblem:
                # Do not overwrite a newer successful reconciliation from a concurrent worker.
                Fee.objects.filter(pk=fee.pk, state=state, checked_at=fee.checked_at).update(
                    checked_at=timezone.now()
                )
                failures += 1
    if failures:
        raise RuntimeError(f"{failures} payments could not be reconciled")
    return 0
