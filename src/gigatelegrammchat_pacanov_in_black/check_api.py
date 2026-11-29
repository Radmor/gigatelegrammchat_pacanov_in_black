"""Проверка API конкурса GigaChat с ключом TEAM_KEY из .env."""

import httpx
from dotenv import load_dotenv
from openai import OpenAI

from .backends import GIGACHAT_ASR_MODEL, GIGACHAT_BASE_URL, gigachat_model, require_env


def step(title, fn, *args):
    print(f"\n=== {title}")
    try:
        fn(*args)
    except Exception as e:
        print(f"  ОШИБКА: {e}")


def usage(key):
    r = httpx.get(
        f"{GIGACHAT_BASE_URL}/usage",
        headers={"Authorization": f"Bearer {key}"},
        timeout=30,
    )
    print("  ", r.json())


def models(client, chat_models):
    for m in client.models.list().data:
        print("  ", m.id)
        if not any(x in m.id for x in ("Embeddings", "ASR", "SaluteSpeech")):
            chat_models.append(m.id)


def chat(client):
    model = gigachat_model()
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


def tools(client, chat_models):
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


def tts(client):
    with client.audio.speech.with_streaming_response.create(
        model="GigaChat/SaluteSpeech",
        voice="Bab-Freespeech",
        input="Привет! Поставь будильник на семь утра.",
        response_format="wav",
    ) as resp:
        resp.stream_to_file("speech.wav")
    print("  Сохранено в speech.wav")


def stt(client):
    with open("speech.wav", "rb") as f:
        r = client.audio.transcriptions.create(model=GIGACHAT_ASR_MODEL, file=f)
    print(f"  Распознано: {r.text}")


def main() -> None:
    load_dotenv(".env")
    try:
        key = require_env("TEAM_KEY")
    except ValueError as error:
        raise SystemExit(str(error)) from None

    chat_models = []
    with OpenAI(base_url=GIGACHAT_BASE_URL, api_key=key) as client:
        step("1. Квота (/usage)", usage, key)
        step("2. Доступные модели", models, client, chat_models)
        step("3. Обычный запрос к модели", chat, client)
        step("4. Вызов инструментов (tools) по всем чат-моделям", tools, client, chat_models)
        step("5. Синтез речи (SaluteSpeech)", tts, client)
        step("6. Распознавание речи (GigaASR) того же файла", stt, client)
        step("7. Квота после проверки", usage, key)


if __name__ == "__main__":
    main()
