"""Turn spoken budget and date expressions into unambiguous search inputs."""

import re
from datetime import date, timedelta

from common.words import clean, word

# Only expand number words next to a unit of money, never in a room or floor count.
_NUMBERS = {
    1: "এক|ek|one",
    2: "দুই|dui|two",
    3: "তিন|tin|three",
    4: "চার|char|four",
    5: "পাঁচ|পাচ|pach|panch|five",
    6: "ছয়|ছয়|choy|chhoy|six",
    7: "সাত|sat|saat|seven",
    8: "আট|aath|aat|eight",
    9: "নয়|নয়|noy|nine",
    10: "দশ|dosh|ten",
    11: "এগারো|egaro|eleven",
    12: "বারো|baro|twelve",
    13: "তেরো|তের|tero|thirteen",
    14: "চৌদ্দ|choddo|chouddo|fourteen",
    15: "পনেরো|পনের|ponero|fifteen",
    16: "ষোল|ষোলো|sholo|sixteen",
    17: "সতেরো|সতের|shotero|seventeen",
    18: "আঠারো|আঠার|atharo|eighteen",
    19: "উনিশ|unish|nineteen",
    20: "বিশ|bish|twenty",
    21: "একুশ|ekush",
    22: "বাইশ|baish",
    23: "তেইশ|teish",
    24: "চব্বিশ|chobbish",
    25: "পঁচিশ|pochish",
    26: "ছাব্বিশ|chabbish",
    27: "সাতাশ|সাতাইশ|shatash",
    28: "আটাশ|আঠাশ|atash",
    29: "ঊনত্রিশ|উনত্রিশ|unotrish",
    30: "ত্রিশ|trish|thirty",
    35: "পঁয়ত্রিশ|poytrish|thirty five",
    40: "চল্লিশ|chollish|forty",
    45: "পঁয়তাল্লিশ|poytallish|forty five",
    50: "পঞ্চাশ|ponchash|fifty",
    60: "ষাট|sixty",
    70: "সত্তর|shottor|seventy",
    80: "আশি|ashi|eighty",
    90: "নব্বই|nobboi|ninety",
}
_VALUES = {clean(alias): str(n) for n, aliases in _NUMBERS.items() for alias in aliases.split("|")}
# Treat "twenty-two thousand" as one amount, not the last two thousand.
for multiple in range(20, 100, 10):
    tens = _NUMBERS[multiple].split("|")[-1]
    for digit in range(1, 10):
        ones = _NUMBERS[digit].split("|")[-1]
        for separator in (" ", "-"):
            _VALUES[tens + separator + ones] = str(multiple + digit)
_UNIT = r"(?:thousand|ha[zj]ar|হাজার|lakh|lac|লক্ষ|লাখ)"
_SPOKEN = re.compile(
    r"(?<!\w)("
    + "|".join(sorted(_VALUES, key=len, reverse=True))
    + rf")(?=\s*(?:{_UNIT}|শো|শত|sho|hundred))"
)
_HALF = re.compile(clean(r"(?:সাড়ে|সাড়ে|sare|saare)\s*(\d{1,2})\s*(?=হাজার|hajar|hazar|k\b)"))
_HUNDREDS = re.compile(r"(\d{1,2})\s*(?:হাজার|hajar|hazar|thousand)\s*(\d)\s*(?:শত|শো|sho|hundred)")
_PHONE = re.compile(r"(?<!\d)(?:\+?88[ -]?)?01[3-9](?:[ .-]?\d){8}(?!\d)")
_DEPOSIT = re.compile(
    clean(
        r"(?:deposit|advance|ogrim|অগ্রিম|জামানত)\s*(?:of |is |[:=]\s*)?"
        r"(?:tk\.?|bdt|৳)?\s*\d[\d,.]*\s*(?:k\b|হাজার|hajar|hazar|thousand|lakh|lac|লাখ|লক্ষ)?"
    )
)
_DATE = re.compile(r"(?<!\d)(20\d\d)-(\d{1,2})-(\d{1,2})(?!\d)")
# Day first for Bangladesh. Match one separator consistently, never a budget range.
_LOCAL_DAY = re.compile(r"(?<!\d)(\d{1,2})([/.-])(\d{1,2})\2(20\d\d)(?!\d)")
_TOMORROW = re.compile(word("tomorrow", "আগামীকাল", "আগামিকাল", "agamikal", "kalke"))


def normalize(text: str) -> str:
    text = re.sub(r"\s+", " ", clean(text).replace("\u2013", "-").replace("—", "-"))
    text = _PHONE.sub(" ", text)
    text = _SPOKEN.sub(lambda m: _VALUES[m[1]], text)
    text = _HUNDREDS.sub(r"\g<1>\g<2>00", text)
    text = _HALF.sub(r"\1.5 ", text)
    return _DEPOSIT.sub(" ", text)


def explicit_day(text: str, today: date) -> tuple[str, date | None]:
    text = _LOCAL_DAY.sub(r"\4-\3-\1", text)
    match = _DATE.search(text)
    if match:
        text = _DATE.sub(" ", text)
        try:
            return text, max(today, date(int(match[1]), int(match[2]), int(match[3])))
        except ValueError:
            # A malformed date must not turn its year into a budget.
            return text, None
    if _TOMORROW.search(text):
        return _TOMORROW.sub(" ", text), today + timedelta(days=1)
    return text, None
