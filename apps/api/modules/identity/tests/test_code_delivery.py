from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from typing import Any
from unittest.mock import patch

import pytest
from django.db import connections
from django.utils import timezone

from common.models import PendingJob
from common.problems import ApiProblem

from .. import services, tasks
from ..models import Account, CodeChallenge


@pytest.mark.django_db
@pytest.mark.parametrize("reason", ["replaced", "used", "expired", "locked", "wrong"])
def test_worker_only_forwards_a_current_code(
    settings: Any, django_capture_on_commit_callbacks: Any, reason: str
) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = False
    settings.AUTH_TEST_CODE = "123456"
    now = timezone.now()
    email = "rina@example.org"
    with (
        patch.object(tasks.deliver_code, "apply_async") as enqueue,
        django_capture_on_commit_callbacks(execute=True),
    ):
        services.request_code("email", email, "en", now)
        assert not PendingJob.objects.exists()
        enqueue.assert_not_called()
    options = enqueue.call_args.kwargs
    assert options["argsrepr"] == "(redacted)"
    assert options["expires"] == settings.AUTH_CODE_TTL
    pk, code, lang = options["args"]
    assert email not in options["args"]
    if reason == "replaced":
        now += timedelta(seconds=settings.AUTH_CODE_RESEND)
        services.request_code("email", email, "en", now)
    elif reason == "used":
        services.verify_code("email", email, code, "en", now)
    elif reason == "expired":
        now += timedelta(seconds=settings.AUTH_CODE_TTL)
    elif reason == "locked":
        CodeChallenge.objects.update(attempts_left=0, locked_until=now + timedelta(minutes=5))
    else:
        code = "000000"
    with patch("modules.notifications.services.deliver_email") as send:
        services.deliver_current_code(pk, code, lang, now)
        send.assert_not_called()


@pytest.mark.django_db(transaction=True)
def test_simultaneous_requests_and_verifications_share_one_challenge(settings: Any) -> None:
    settings.AUTH_TEST_CODE = "123456"
    start = Barrier(2, timeout=15)

    def attempt(number: str, verify: bool) -> str:
        try:
            start.wait()
            if verify:
                services.verify_code("sms", number, "123456", "en", timezone.now())
            else:
                services.request_code("sms", number, "en", timezone.now())
            return "OK"
        except ApiProblem as error:
            return error.problem_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        for verify, expected in ((False, "RATE_LIMITED"), (True, "CODE_EXPIRED")):
            replies = pool.map(attempt, ["01712345678", "+8801712345678"], [verify, verify])
            assert set(replies) == {"OK", expected}
    assert CodeChallenge.objects.get().used_at
    assert Account.objects.filter(phone="01712345678").count() == 1
