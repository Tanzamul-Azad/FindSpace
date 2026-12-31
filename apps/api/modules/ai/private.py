"""Takes contact details out of what people write before it leaves for a model."""

import re
import unicodedata

_PATTERNS = (
    (re.compile(r"[^\s@]+@[^\s@]+\.[^\s@,;]+"), "[email]"),
    # Phone, NID, card and account numbers, however they are spaced; never a rent.
    (re.compile(r"\+?[\d০-৯](?:[\s./()\u2010-\u2015\u200b-]*[\d০-৯]){8,}"), "[number]"),
    (re.compile(r"(?:https?://|www\.)\S+|\b[a-z0-9-]+\.[a-z]{2,}\b\S*", re.I), "[link]"),
)


def _screen(text: str) -> str:
    """Only the provider copy is normalised. Strip hidden separators before matching."""
    normalized = unicodedata.normalize("NFKC", text)
    return "".join(c for c in normalized if unicodedata.category(c) != "Cf")


def redact(text: str) -> str:
    text = _screen(text)
    for pattern, mark in _PATTERNS:
        text = pattern.sub(mark, text)
    return text


_PRIVATE = re.compile(
    r"\b(?:pin|password|passcode|nid|passport|cvv|"
    r"one[ -]?time (?:code|password)|verification code|o[ .-]*t[ .-]*p|"
    r"house\s*(?:no|number|#)|address|api[_ -]?key)\b|"
    r"ও[ .-]*টি[ .-]*পি|ঠিকানা|পাসওয়ার্ড|পাসওয়ার্ড|এনআইডি|জাতীয় পরিচয়|বাড়ি নম্বর|বাসা নম্বর",
    re.I,
)


def unsafe_reply(text: str) -> bool:
    # Normalisation alone is not a reason to reject a Bengali answer.
    visible = _screen(text)
    return any(pattern.search(visible) for pattern, _ in _PATTERNS) or bool(
        re.search(r"www\.|\bguarantee(?:d)?\b|নিশ্চয়তা দিচ্ছি", visible, re.I)
    )


def keep_local(text: str) -> bool:
    return bool(_PRIVATE.search(_screen(text)))
