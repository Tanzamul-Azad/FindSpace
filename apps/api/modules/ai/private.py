"""Takes contact details out of what people write before it leaves for a model."""

import re

_PATTERNS = (
    (re.compile(r"[^\s@]+@[^\s@]+\.[^\s@,;]+"), "[email]"),
    # Phone, NID, card and account numbers, however they are spaced; never a rent.
    (re.compile(r"\+?[\d০-৯](?:[\s.()\u2010-\u2015\u200b-]*[\d০-৯]){8,}"), "[number]"),
    (re.compile(r"(?:https?://|www\.)\S+", re.I), "[link]"),
)


def redact(text: str) -> str:
    for pattern, mark in _PATTERNS:
        text = pattern.sub(mark, text)
    return text


_PRIVATE = re.compile(
    r"\b(?:otp|pin|password|passcode|nid|passport|cvv|"
    r"house\s*(?:no|number|#)|address|api[_ -]?key)\b|"
    r"ঠিকানা|পাসওয়ার্ড|পাসওয়ার্ড|ওটিপি|এনআইডি|জাতীয় পরিচয়|বাড়ি নম্বর|বাসা নম্বর",
    re.I,
)


def keep_local(text: str) -> bool:
    return bool(_PRIVATE.search(text))
