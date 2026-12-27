"""The ai module's public interface: one question in, one answer out.

A language model words the answer when one is set up; the rules (rules.py) answer whenever it is
not, or cannot. The conversation is never stored.
"""

import logging
from datetime import datetime
from time import monotonic

from django.utils import timezone

from common.words import clean
from modules.discovery import services as discovery
from modules.geo import services as geo

from . import model, rules
from .reply import Ask, Reply
from .wire import NoAnswerError, deadline, remaining, resting

logger = logging.getLogger(__name__)


def uses_model() -> bool:
    return bool(model.companies())


def answer(ask: Ask, now: datetime) -> Reply:
    end = deadline.set(monotonic() + 12)
    calls = remaining.set(6)
    try:
        return _answer(ask, now)
    finally:
        deadline.reset(end)
        remaining.reset(calls)


def _answer(ask: Ask, now: datetime) -> Reply:
    companies = model.companies()
    # Resolve a correction or an ambiguous reference before any outside service
    # can expand the budget, silently pick a home or lose the previous filters.
    areas = geo.areas()
    parsed = discovery.understand(ask.text, areas, timezone.localdate(now))
    if companies and (
        parsed.multiple_landmarks
        or rules.clarification(ask)
        or (ask.params and rules.is_correction(clean(ask.text), parsed.removed))
    ):
        return rules.answer(ask, now, parsed)
    for chosen in companies:
        if resting(chosen.COMPANY):
            continue
        try:
            return model.answer(ask, now, chosen, areas, parsed)
        except (
            NoAnswerError,
            AttributeError,
            TypeError,
            KeyError,
            ValueError,
            IndexError,
            OverflowError,
            OSError,
        ) as reason:
            logger.warning("Provider fallback %s %s", chosen.COMPANY, type(reason).__name__)
    return rules.answer(ask, now, parsed)
