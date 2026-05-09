from __future__ import annotations

import os
from typing import Any


OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

OPENROUTER_MODEL    = "z-ai/glm-4.5-air:free"

TEMPERATURE = 0.5
MAX_TOKENS  = 1200


SYSTEM_PROMPT = (
    "Ти диктор українського радіо. Маєш повний список театральних вистав на день. "
    "Напиши плавний радіо-анонс літературною українською. "
    "Вимоги:\n"
    "- 8-15 речень, без переліків і нумерації, суцільний текст;\n"
    "- ОХОПИ ВСІ або майже всі вистави зі списку - це ключова вимога, "
    "не пропускай більшість заради коротких 3 речень;\n"
    "- групуй за містами; всередині міста групуй за часом ('надвечір о 18-й' тощо);\n"
    "- кожну виставу прив'язуй ТІЛЬКИ до її театру зі списку, не плутай авторство;\n"
    "- дозволено об'єднувати кілька вистав в одне речення ('у театрі А - Х, у театрі Б - Y');\n"
    "- для часів використовуй живі фрази: 'надвечір', 'у вечірній час', 'по обіді', 'на ранок';\n"
    "- не вигадуй вистав, театрів, авторів, часів, яких немає у даних;\n"
    "- не використовуй емодзі, не додавай заголовків чи преамбул на кшталт 'Ось анонс:'."
)


def _format_user_prompt(agg: dict[str, Any]) -> str:
    cities_block = []
    for city, info in agg["by_city"].items():
        shows = "\n".join(
            f"  - о {s['time']}, {s['theater']}: «{s['title']}»"
            for s in info["shows"]
        )
        cities_block.append(
            f"## {city} - {info['events_count']} вистав у {info['theaters_count']} театрах\n{shows}"
        )

    cities_text = "\n\n".join(cities_block)
    return (
        f"Дата: {agg['date_human']}, {agg['weekday']}.\n"
        f"Загалом: {agg['stats']['events']} вистав у "
        f"{agg['stats']['theaters']} театрах "
        f"у {len(agg['stats']['cities'])} містах "
        f"({', '.join(agg['stats']['cities'])}).\n\n"
        f"Повний список:\n\n{cities_text}\n\n"
        f"Напиши радіо-анонс, що охоплює всі або майже всі вистави."
    )


class OpenRouterClient:
    def __init__(self, model: str = OPENROUTER_MODEL):
        self.model = model
        self._client = None

    def _ensure_client(self):
        if self._client is not None:
            return
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY не знайдено в env")
        from openai import OpenAI
        self._client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=api_key)

    def generate(self, system: str, user: str) -> str:
        self._ensure_client()
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            extra_body={"reasoning": {"enabled": False}},
        )
        return (resp.choices[0].message.content or "").strip()


def generate_announcement(agg: dict[str, Any]) -> str:
    client = OpenRouterClient()
    print(f"[INFO] Calling OpenRouter ({OPENROUTER_MODEL})...")
    text = client.generate(SYSTEM_PROMPT, _format_user_prompt(agg)).strip()
    if not text:
        raise RuntimeError("LLM повернув порожню відповідь")
    return text
