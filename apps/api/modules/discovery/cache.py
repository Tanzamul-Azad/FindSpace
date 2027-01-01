"""Bound shared and browser freshness by one TTL for public search answers."""

import hashlib
import logging
import secrets
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from datetime import time as day_time
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from redis.exceptions import RedisError
from rest_framework.request import Request
from rest_framework.response import Response

VERSION_KEY = "discovery:version"
logger = logging.getLogger(__name__)


def _bump() -> None:
    try:
        cache.set(VERSION_KEY, secrets.token_hex(12), None)
    except (RedisError, OSError):
        # The write is already committed. Do not tell a lister to repeat it.
        logger.warning("Search invalidation delayed until the short cache TTL expires")


def projection_changed() -> None:
    transaction.on_commit(_bump)


def public_answer(
    request: Request, build: Callable[[], Any], *, variant: object = None
) -> Response:
    seconds = min(25, int(settings.SEARCH_CACHE_SECONDS))
    if seconds <= 0:
        return Response(build(), headers={"Cache-Control": "no-store"})
    # Only opt in with the complete parsed input to the builder. The route
    # remains part of the key even if the same filters produce several shapes.
    source = request.get_full_path() if variant is None else repr((request.path, variant))
    digest = hashlib.sha256(source.encode()).hexdigest()
    local = timezone.localtime()
    midnight = datetime.combine(local.date() + timedelta(days=1), day_time.min, local.tzinfo)
    deadline = midnight.timestamp()
    try:
        # A missing version must never resurrect a surviving old entry.
        version = cache.get_or_set(VERSION_KEY, lambda: secrets.token_hex(12), None)
        key = f"public:v3:{settings.SITE_STAGE}:{local.date()}:{version}:{digest}"
        entry = cache.get(key)
    except (RedisError, OSError):
        return Response(build(), headers={"Cache-Control": "no-store"})

    started = time.time()
    if entry is None or entry[0] <= started:
        # Spend the same freshness budget on computing and serving the answer.
        expires = min(deadline, started + seconds)
        body = build()
        try:
            if expires <= time.time() or cache.get(VERSION_KEY) != version:
                return Response(body, headers={"Cache-Control": "no-store"})
            cache.set(key, (expires, body), seconds)
        except (RedisError, OSError):
            return Response(body, headers={"Cache-Control": "no-store"})
    else:
        expires, body = entry
    # A near-expired Redis hit cannot start a fresh full browser cache period.
    remaining = max(0, min(seconds, int(expires - time.time())))
    return Response(
        body, headers={"Cache-Control": f"public, max-age={remaining}, must-revalidate"}
    )
