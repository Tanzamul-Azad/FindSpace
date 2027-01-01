"""A short shared cooldown for temporary provider failures. Never retry a write here."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from http.client import HTTPException
from smtplib import SMTPRecipientsRefused, SMTPResponseException
from typing import Literal
from urllib.error import HTTPError

from django.core.cache import cache
from redis.exceptions import RedisError

Provider = Literal["sms", "mail", "checkout", "google", "turnstile"]
_CACHE_ERRORS = (OSError, ValueError, RedisError)
_WINDOW = 60
_COOLDOWN = 20
_THRESHOLD = 3
logger = logging.getLogger(__name__)


def _temporary(exc: Exception) -> bool:
    if isinstance(exc, HTTPError):
        return exc.code in (408, 429) or exc.code >= 500
    if isinstance(exc, SMTPRecipientsRefused):
        return False
    if isinstance(exc, SMTPResponseException):
        return 400 <= exc.smtp_code < 500
    return isinstance(exc, (OSError, HTTPException))


def _failed(key: str, provider: Provider, probing: bool) -> None:
    try:
        cache.add(key, 0, _WINDOW)
        if (probing or cache.incr(key) >= _THRESHOLD) and cache.add(key + ":open", True, _COOLDOWN):
            cache.set(key + ":recover", True, _COOLDOWN + _WINDOW)
            logger.warning("Temporary provider cooldown service=%s", provider)
    except _CACHE_ERRORS:
        # Losing the cache must not change a payment or delivery outcome.
        return


@contextmanager
def service_window(provider: Provider) -> Iterator[None]:
    """Limit the next attempt to one worker after a cooldown. Each call still has a timeout."""
    key = "service:v1:" + provider
    try:
        state = cache.get_many([key + ":open", key + ":recover"])
        probing = bool(state.get(key + ":recover"))
        blocked = state.get(key + ":open") or (probing and not cache.add(key + ":probe", True, 10))
    except _CACHE_ERRORS:
        probing = blocked = False
    if blocked:
        raise OSError("Provider temporarily unavailable")
    try:
        yield
    except Exception as exc:
        if _temporary(exc):
            _failed(key, provider, probing)
        raise
    else:
        if probing:
            with suppress(*_CACHE_ERRORS):
                cache.delete_many([key, key + ":recover", key + ":probe"])
