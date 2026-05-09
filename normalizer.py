import re
from datetime import date, datetime

from config import UA_MONTHS


_MONTH_PAT = "|".join(sorted(UA_MONTHS.keys(), key=len, reverse=True))


def parse_ua_date_with_month_word(text: str, default_year: int) -> date | None:
    m = re.search(rf"(\d{{1,2}})\s*({_MONTH_PAT})\.?\s*(\d{{4}})?", text, re.IGNORECASE)
    if not m:
        return None
    day = int(m.group(1))
    month = UA_MONTHS[m.group(2).lower()]
    year = int(m.group(3)) if m.group(3) else default_year
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_numeric_date(text: str, default_year: int) -> date | None:
    iso = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text)
    if iso:
        try:
            return date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
        except ValueError:
            return None

    m = re.search(r"\b(\d{1,2})[.\-/](\d{1,2})(?:[.\-/](\d{2,4}))?\b", text)
    if not m:
        return None
    day = int(m.group(1))
    month = int(m.group(2))
    year_token = m.group(3)
    year = default_year
    if year_token:
        year = int(year_token)
        if year < 100:
            year += 2000
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_time(text: str) -> str | None:
    m = re.search(r"(\d{1,2}):(\d{2})", text)
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    if 0 <= hh < 24 and 0 <= mm < 60:
        return f"{hh:02d}:{mm:02d}"
    return None


def normalize_date(any_text: str, default_year: int) -> date | None:
    return (parse_ua_date_with_month_word(any_text, default_year)
            or parse_numeric_date(any_text, default_year))
