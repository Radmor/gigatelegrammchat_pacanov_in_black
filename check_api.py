"""Проверка API конкурса: квота, список моделей, чат, вызов инструментов, синтез и распознавание речи.
Запуск: python check_api.py   (ключ берётся из файла .env, переменная TEAM_KEY)
"""
import os

import httpx
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
BASE_URL = "https://contest.ctai.dev/v1"
KEY = os.environ["TEAM_KEY"]
client = OpenAI(base_url=BASE_URL, api_key=KEY)


def step(title, fn):
    print(f"\n=== {title}")
    try:
        fn()
    except Exception as e:
        print(f"  ОШИБКА: {e}")


def usage():
    r = httpx.get(f"{BASE_URL}/usage", headers={"Authorization": f"Bearer {KEY}"}, timeout=30)
    print("  ", r.json())


chat_models = []


def models():
    for m in client.models.list().data:
        print("  ", m.id)
        if not any(x in m.id for x in ("Embeddings", "ASR", "SaluteSpeech")):
            chat_models.append(m.id)


def chat():
    model = os.getenv("MODEL", "ai-sage/GigaChat3-10B-A1.8B")
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Привет! Ответь одним предложением, кто ты."}],
        max_tokens=64,
    )
    print(f"  [{model}] {r.choices[0].message.content}")


TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_calendar_events",
        "description": "Получить события из календарей пользователя",
        "parameters": {
            "type": "object",
            "properties": {
                "period": {"type": "string", "enum": ["today", "tomorrow", "week"]},
                "calendars": {"type": "array", "items": {"type": "string", "enum": ["work", "family"]}},
            },
            "required": ["period"],
        },
    },
}]


def tools():
    # Проверяем каждую чат-модель: умеет ли она сама вызывать инструменты
    for model in chat_models:
        try:
            r = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Какие у меня планы на завтра по работе?"}],
                tools=TOOLS,
                max_tokens=200,
            )
            msg = r.choices[0].message
            if msg.tool_calls:
                c = msg.tool_calls[0].function
                print(f"  OK   {model}: {c.name}({c.arguments})")
            else:
                print(f"  НЕТ  {model}: ответила текстом: {(msg.content or '')[:80]}")
        except Exception as e:
            print(f"  ОШИБКА {model}: {e}")


def tts():
    with client.audio.speech.with_streaming_response.create(
        model="GigaChat/SaluteSpeech",
        voice="Bab-Freespeech",
        input="Привет! Поставь будильник на семь утра.",
        response_format="wav",
    ) as resp:
        resp.stream_to_file("speech.wav")
    print("  Сохранено в speech.wav")


def stt():
    with open("speech.wav", "rb") as f:
        r = client.audio.transcriptions.create(model="GigaChat/GigaASR", file=f)
    print(f"  Распознано: {r.text}")


step("1. Квота (/usage)", usage)
step("2. Доступные модели", models)
step("3. Обычный запрос к модели", chat)
step("4. Вызов инструментов (tools) по всем чат-моделям", tools)
step("5. Синтез речи (SaluteSpeech)", tts)
step("6. Распознавание речи (GigaASR) того же файла", stt)
step("7. Квота после проверки", usage)
