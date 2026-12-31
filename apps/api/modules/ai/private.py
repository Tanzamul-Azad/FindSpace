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


# Apply the same Unicode form to the patterns and the question. In Bengali,
# letters such as ড় can be encoded as one character or a base plus a nukta.
_PRIVATE = re.compile(
    _screen(
        r"\b(?:pin|password|passcode|nid|passport|cvv|"
        r"one[ -]?time (?:code|password)|verification code|o[ .-]*t[ .-]*p|"
        r"address|api[_ -]?key)\b|\b(?:house|flat|holding)\s*(?:no\b|number\b|#)|"
        r"ও[ .-]*টি[ .-]*পি|ঠিকানা|পাসওয়ার্ড|এন[ .-]*আই[ .-]*ডি|জাতীয়\s*পরিচয়|"
        r"(?:বাড়ি|বাসা|ফ্ল্যাট|হোল্ডিং)\s*(?:নম্বর|নাম্বার|নং|#)"
    ),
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
