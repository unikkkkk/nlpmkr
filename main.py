import argparse
import json
import sys
import time
from datetime import date, datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import DATA_DIR, OUTPUT_DIR, OUTPUT_FILES, CACHE_FILE, CACHE_TTL_SECONDS
from scrapers import scrape_kontramarka
from announcer import build_announcement, format_date_ua
from tts import text_to_speech
from normalizer import normalize_date


def _parse_date_arg(s: str) -> date:
    today = date.today()
    parsed = normalize_date(s, today.year)
    if parsed:
        return parsed
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError as e:
        raise argparse.ArgumentTypeError(
            f"Не розпізнав дату '{s}'. Приклади: 2026-05-15, 15.05.2026, 15 травня"
        ) from e


def _ask_target_date() -> date:
    today = date.today()
    print()
    print(f"Введіть дату виступу. Приклади: '{today.isoformat()}', '15.05.2026', '15 травня'")
    print("Натисніть Enter, щоб обрати сьогодні.")
    while True:
        raw = input("Дата: ").strip()
        if not raw:
            return today
        parsed = normalize_date(raw, today.year)
        if parsed:
            return parsed
        print(f"Не розпізнав дату '{raw}'. Спробуйте ще раз.")


def _cache_key(target: date, city_filter: str) -> str:
    return f"{target.isoformat()}::{city_filter or 'all'}"


def _load_or_scrape(target: date, city_filter: str, force_refresh: bool) -> list[dict]:
    key = _cache_key(target, city_filter)
    if (not force_refresh) and CACHE_FILE.exists():
        meta = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        age = time.time() - meta.get("ts", 0)
        if age < CACHE_TTL_SECONDS and meta.get("key") == key:
            print(f"[OK] Loaded {len(meta['events'])} events from cache (age {int(age)}s)")
            return meta["events"]

    print(f"[INFO] Scraping kontramarka.ua for {target.isoformat()}...")
    events = [e.to_dict() for e in scrape_kontramarka(target)]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(
        json.dumps({"ts": time.time(), "key": key, "events": events},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return events


def _filter_city(events: list[dict], city: str) -> list[dict]:
    if not city or city.lower() == "all":
        return events
    return [e for e in events if (e.get("city") or "").lower() == city.lower()]


def _save_full_csv(events: list[dict]) -> None:
    if not events:
        pd.DataFrame(columns=["title", "theater", "city", "show_date",
                              "show_time", "address", "url"]).to_csv(
            str(OUTPUT_FILES["raw_csv"]), sep=";", index=False, encoding="utf-8")
        return
    df = pd.DataFrame(events).sort_values(["city", "show_time", "theater"])
    df.to_csv(str(OUTPUT_FILES["raw_csv"]), sep=";", index=False, encoding="utf-8")
    print(f"[OK] Saved {OUTPUT_FILES['raw_csv']} ({len(df)} rows)")


def _save_filtered(events: list[dict], target: date, city: str) -> None:
    payload = {
        "date":   target.isoformat(),
        "city":   city or "all",
        "count":  len(events),
        "events": events,
    }
    OUTPUT_FILES["filtered_json"].write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(f"[OK] Saved {OUTPUT_FILES['filtered_json']}")


def _plot_events_per_city(events: list[dict]) -> None:
    if not events:
        return
    df = pd.DataFrame(events)
    counts = df["city"].value_counts()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(counts.index, counts.values, color=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"])
    ax.set_ylabel("Кількість вистав")
    ax.set_title("Розподіл вистав за містами")
    for i, v in enumerate(counts.values):
        ax.text(i, v + 0.5, str(v), ha="center")
    fig.tight_layout()
    fig.savefig(str(OUTPUT_FILES["events_chart"]), dpi=150)
    plt.close(fig)
    print(f"[OK] Saved {OUTPUT_FILES['events_chart']}")


def _plot_top_theaters(events: list[dict], top_n: int = 12) -> None:
    if not events:
        return
    df = pd.DataFrame(events)
    counts = df["theater"].value_counts().head(top_n).iloc[::-1]
    labels = [_short_theater_name(n) for n in counts.index]
    fig, ax = plt.subplots(figsize=(11, max(4, 0.4 * len(counts))))
    ax.barh(labels, counts.values, color="#3a7bd5")
    ax.set_xlabel("Кількість вистав")
    ax.set_title(f"Топ-{len(counts)} театрів за кількістю вистав")
    for i, v in enumerate(counts.values):
        ax.text(v + 0.05, i, str(v), va="center")
    fig.tight_layout()
    fig.savefig(str(OUTPUT_FILES["calendar_chart"]), dpi=150)
    plt.close(fig)
    print(f"[OK] Saved {OUTPUT_FILES['calendar_chart']}")


def _short_theater_name(name: str, max_chars: int = 55) -> str:
    name = name.strip()
    return name if len(name) <= max_chars else name[:max_chars - 1] + "…"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Голосове представлення репертуару театрів України на заданий день"
    )
    parser.add_argument("--date", type=_parse_date_arg, default=None,
                        help="Дата (YYYY-MM-DD або 15.05.2026 або '15 травня'). "
                             "Якщо не вказано – запитає інтерактивно.")
    parser.add_argument("--city", default="all", choices=["all", "Київ", "Львів", "Одеса"],
                        help="Місто для фільтрації (default: all)")
    parser.add_argument("--no-cache", action="store_true",
                        help="Ігнорувати кеш і знову скрапити")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    target = args.date or _ask_target_date()
    print(f"[INFO] Цільова дата: {target.isoformat()} ({format_date_ua(target)})")
    print(f"[INFO] Місто: {args.city}")

    events_all = _load_or_scrape(target, args.city, force_refresh=args.no_cache)
    events_city = _filter_city(events_all, args.city)
    print(f"[INFO] Знайдено {len(events_city)} вистав "
          f"(всього скраплено {len(events_all)})")

    _save_full_csv(events_all)
    _save_filtered(events_city, target, args.city)
    _plot_events_per_city(events_all)
    _plot_top_theaters(events_all)

    announcement = build_announcement(target, events_city)
    OUTPUT_FILES["announcement_txt"].write_text(announcement, encoding="utf-8")
    print(f"[OK] Saved {OUTPUT_FILES['announcement_txt']}")
    text_to_speech(announcement, OUTPUT_FILES["announcement_mp3"])

    print("\nSummary")
    print(f"  Date: {target.isoformat()} | city: {args.city}")
    print(f"  Total events scraped: {len(events_all)}")
    print(f"  Events after city filter: {len(events_city)}")
    print("Output files:")
    for key, path in OUTPUT_FILES.items():
        if isinstance(path, Path) and path.exists():
            print(f"  [OK] {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
