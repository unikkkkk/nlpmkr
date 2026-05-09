from pathlib import Path

LAB_DIR    = Path(__file__).parent
DATA_DIR   = LAB_DIR / "data"
OUTPUT_DIR = LAB_DIR / "output"

CACHE_FILE = DATA_DIR / "shows_cache.json"
CACHE_TTL_SECONDS = 6 * 60 * 60

REQUEST_TIMEOUT = 15
HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
    "Accept-Language": "uk-UA,uk;q=0.9",
}

UA_MONTHS: dict[str, int] = {
    "січня": 1, "січ": 1, "січень": 1,
    "лютого": 2, "лют": 2, "лютий": 2,
    "березня": 3, "бер": 3, "березень": 3,
    "квітня": 4, "квіт": 4, "квітень": 4,
    "травня": 5, "тра": 5, "травень": 5,
    "червня": 6, "чер": 6, "червень": 6,
    "липня": 7, "лип": 7, "липень": 7,
    "серпня": 8, "сер": 8, "серпень": 8,
    "вересня": 9, "вер": 9, "вересень": 9,
    "жовтня": 10, "жов": 10, "жовтень": 10,
    "листопада": 11, "лис": 11, "листопад": 11,
    "грудня": 12, "гру": 12, "грудень": 12,
}

UA_MONTHS_GENITIVE: dict[int, str] = {
    1: "січня", 2: "лютого", 3: "березня", 4: "квітня",
    5: "травня", 6: "червня", 7: "липня", 8: "серпня",
    9: "вересня", 10: "жовтня", 11: "листопада", 12: "грудня",
}

UA_WEEKDAYS: dict[int, str] = {
    0: "понеділок", 1: "вівторок", 2: "середа", 3: "четвер",
    4: "п'ятниця", 5: "субота", 6: "неділя",
}

OUTPUT_FILES = {
    "raw_csv":           OUTPUT_DIR / "01_shows_full.csv",
    "filtered_json":     OUTPUT_DIR / "02_day_filtered.json",
    "announcement_txt":  OUTPUT_DIR / "03_announcement.txt",
    "announcement_mp3":  OUTPUT_DIR / "04_announcement.mp3",
    "events_chart":      OUTPUT_DIR / "05_events_per_city.png",
    "calendar_chart":    OUTPUT_DIR / "06_top_theaters.png",
}
