from __future__ import annotations

from datetime import date
from typing import Any

from config import UA_MONTHS_GENITIVE, UA_WEEKDAYS


def _city_shows(events: list[dict]) -> list[dict]:
    return sorted(
        ({"theater": e.get("theater", ""),
          "title":   (e.get("title") or "").strip(),
          "time":    e.get("show_time", "")}
         for e in events if (e.get("title") or "").strip()),
        key=lambda x: (x["time"], x["theater"]),
    )


def aggregate(target: date, events: list[dict]) -> dict[str, Any]:
    by_city_raw: dict[str, list[dict]] = {}
    for ev in events:
        by_city_raw.setdefault(ev.get("city") or "-", []).append(ev)

    by_city: dict[str, dict] = {}
    for city, items in by_city_raw.items():
        by_city[city] = {
            "events_count":   len(items),
            "theaters_count": len({e.get("theater") for e in items}),
            "shows":          _city_shows(items),
        }

    return {
        "date_iso":   target.isoformat(),
        "date_human": f"{target.day} {UA_MONTHS_GENITIVE[target.month]}",
        "weekday":    UA_WEEKDAYS[target.weekday()],
        "stats": {
            "events":   len(events),
            "theaters": len({e.get("theater") for e in events}),
            "cities":   sorted(by_city.keys()),
        },
        "by_city": by_city,
    }
