import re
import time
from dataclasses import dataclass, asdict
from datetime import date, datetime

import requests
from bs4 import BeautifulSoup, Tag

from config import HTTP_HEADERS, REQUEST_TIMEOUT


KONTRAMARKA_HOSTS: list[tuple[str, str]] = [
    ("kontramarka.ua", "Київ"),
    ("lviv.kontramarka.ua", "Львів"),
    ("odesa.kontramarka.ua", "Одеса"),
]

AJAX_HEADERS_BASE = {
    **HTTP_HEADERS,
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
}

PAGE_DELAY = 0.6
MAX_PAGES = 25


@dataclass(frozen=True)
class Event:
    title:      str
    theater:    str
    city:       str
    show_date:  str
    show_time:  str
    address:    str
    url:        str
    price_low:  str = ""
    price_high: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _format_date_for_api(d: date) -> str:
    return d.strftime("%d-%m-%Y")


def _itemprop(card: Tag, name: str) -> str:
    el = card.select_one(f'[itemprop="{name}"]')
    if not el:
        return ""
    return (el.get("content") or el.get_text(" ", strip=True)).strip()


def _normalize_title(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return text
    # ALL CAPS Ukrainian titles look harsh in TTS, soften to Sentence case
    if text == text.upper() and any("А" <= c <= "Я" or c in "ЄІЇҐ" for c in text):
        text = text[0] + text[1:].lower()
    return text


def _clean_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _extract_event(card: Tag) -> Event | None:
    title = _itemprop(card, "name")
    start = _itemprop(card, "startDate")
    if not (title and start):
        return None
    try:
        dt = datetime.fromisoformat(start)
    except ValueError:
        return None

    location = card.select_one('[itemprop="location"]')
    theater = ""
    address = ""
    if location:
        name_el = location.select_one('[itemprop="name"]')
        addr_el = location.select_one('[itemprop="address"]')
        theater = (name_el.get("content") or name_el.get_text(strip=True)) if name_el else ""
        address = (addr_el.get("content") or addr_el.get_text(strip=True)) if addr_el else ""

    city_el = card.select_one(".block-info__city")
    city_text = city_el.get_text(strip=True) if city_el else ""
    city = city_text.split("(")[0].strip() if city_text else ""

    url_el = card.select_one('a[itemprop="url"]')
    url = url_el.get("href", "") if url_el else ""

    low_el = card.select_one('[itemprop="lowPrice"]')
    high_el = card.select_one('[itemprop="highPrice"]')

    return Event(
        title=_normalize_title(title),
        theater=_clean_whitespace(theater),
        city=_clean_whitespace(city),
        show_date=dt.date().isoformat(),
        show_time=dt.strftime("%H:%M"),
        address=_clean_whitespace(address),
        url=url,
        price_low=(low_el.get("content") or low_el.get_text(strip=True)) if low_el else "",
        price_high=(high_el.get("content") or high_el.get_text(strip=True)) if high_el else "",
    )


def _fetch_page(host: str, fallback_city: str,
                target_date: date, page: int) -> tuple[list[Event], int]:
    api_date = _format_date_for_api(target_date)
    url = f"https://{host}/uk/theatre"
    params = {
        "page":  page,
        "date":  f"{api_date},{api_date}",
        "genre": "",
        "rnd":   f"0.{int(time.time())%1000000}",
    }
    headers = {**AJAX_HEADERS_BASE, "Referer": url}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
    except Exception as e:
        print(f"[WARN] Fetch failed {host} page={page}: {e}")
        return [], 0

    body = r.json()
    html = body.get("html") or ""
    total = int(body.get("eventsCount") or 0)
    soup = BeautifulSoup(html, "html.parser")
    events: list[Event] = []
    for card in soup.select(".cat_item.show-item"):
        ev = _extract_event(card)
        if not ev or ev.show_date != target_date.isoformat():
            continue
        if not ev.city:
            ev = Event(**{**ev.to_dict(), "city": fallback_city})
        events.append(ev)
    return events, total


def _scrape_host(host: str, fallback_city: str, target_date: date) -> list[Event]:
    collected: list[Event] = []
    seen_urls: set[str] = set()
    total_expected = 0

    for page in range(MAX_PAGES):
        events, total_expected = _fetch_page(host, fallback_city, target_date, page)
        if not events:
            break
        new_count = 0
        for ev in events:
            if ev.url not in seen_urls:
                seen_urls.add(ev.url)
                collected.append(ev)
                new_count += 1
        if new_count == 0 or len(collected) >= total_expected:
            break
        time.sleep(PAGE_DELAY)

    print(f"[OK] {host}: {len(collected)}/{total_expected} events on {target_date}")
    return collected


def scrape_kontramarka(target_date: date) -> list[Event]:
    all_events: list[Event] = []
    seen_urls: set[str] = set()
    for host, fallback_city in KONTRAMARKA_HOSTS:
        for ev in _scrape_host(host, fallback_city, target_date):
            if ev.url not in seen_urls:
                seen_urls.add(ev.url)
                all_events.append(ev)
    print(f"[OK] kontramarka total: {len(all_events)} events on {target_date.isoformat()}")
    return all_events
