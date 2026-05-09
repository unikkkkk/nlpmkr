from __future__ import annotations

from datetime import date

from config import UA_MONTHS_GENITIVE, UA_WEEKDAYS
from aggregator import aggregate
from llm_remote import generate_announcement


def format_date_ua(d: date) -> str:
    return f"{d.day} {UA_MONTHS_GENITIVE[d.month]}, {UA_WEEKDAYS[d.weekday()]}"


def _show_word(n: int) -> str:
    if n % 100 in (11, 12, 13, 14):
        return "вистав"
    last = n % 10
    if last == 1:
        return "виставу"
    if last in (2, 3, 4):
        return "вистави"
    return "вистав"


def _city_phrase(cities: list[str]) -> str:
    if not cities:
        return ""
    if len(cities) == 1:
        return f"у місті {cities[0]}"
    if len(cities) == 2:
        return f"у містах {cities[0]} та {cities[1]}"
    return f"у {len(cities)} містах: {', '.join(cities[:-1])} та {cities[-1]}"


def _theater_block(theater: str, city: str, items: list[dict]) -> str:
    items.sort(key=lambda e: e.get("show_time", ""))
    head = f"{theater}, місто {city}"
    if len(items) == 1:
        ev = items[0]
        return f"{head} – о {ev['show_time']} «{ev['title']}»."
    if all(e["show_time"] == items[0]["show_time"] for e in items):
        descs = "; ".join(f"«{e['title']}»" for e in items)
        return (f"{head} – о {items[0]['show_time']} одночасно "
                f"{len(items)} {_show_word(len(items))}: {descs}.")
    descs = "; ".join(f"о {e['show_time']} «{e['title']}»" for e in items)
    return f"{head} – {descs}."


def build_template_announcement(target: date, events: list[dict]) -> str:
    if not events:
        return f"На {format_date_ua(target)} {target.year} року виступів не заплановано."

    cities = sorted({e.get("city") or "" for e in events if e.get("city")})
    n_theaters = len({e.get("theater") for e in events})

    by_theater: dict[str, tuple[str, list[dict]]] = {}
    for ev in events:
        bucket = by_theater.setdefault(ev["theater"], (ev.get("city") or "", []))
        bucket[1].append(ev)

    lines = [
        f"Сьогодні, {format_date_ua(target)} {target.year} року.",
        f"Загалом {len(events)} {_show_word(len(events))} у "
        f"{n_theaters} театрах, {_city_phrase(cities)}.",
    ]
    for theater, (city, items) in by_theater.items():
        lines.append(_theater_block(theater, city, items))
    return " ".join(lines)


def build_announcement(target: date, events: list[dict]) -> str:
    if not events:
        return build_template_announcement(target, events)

    agg = aggregate(target, events)
    try:
        return generate_announcement(agg)
    except Exception as e:
        print(f"[WARN] LLM недоступний ({e}); fallback на шаблонний анонс")
        return build_template_announcement(target, events)
