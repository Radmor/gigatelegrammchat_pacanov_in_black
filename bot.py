"""Минимальный бот: отвечает через GigaChat на текст и голосовые.
Запуск: python bot.py   (нужны TEAM_KEY и BOT_TOKEN в файле .env)
"""
import asyncio
import logging
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()
llm = AsyncOpenAI(base_url="https://contest.ctai.dev/v1", api_key=os.environ["TEAM_KEY"])
MODEL = os.getenv("MODEL", "ai-sage/GigaChat3-10B-A1.8B")
TZ = ZoneInfo("Asia/Yakutsk")
WEEKDAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]

dp = Dispatcher()


async def ask_llm(text: str) -> str:
    now = datetime.now(TZ)
    system = (
        "Ты персональный ассистент в Telegram. Отвечай кратко и по-русски. "
        f"Сейчас {WEEKDAYS[now.weekday()]}, {now:%d.%m.%Y %H:%M} (часовой пояс Якутска)."
    )
    r = await llm.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": text}],
    )
    return r.choices[0].message.content or "(пустой ответ модели)"


async def reply(m: Message, text: str):
    try:
        await m.answer(await ask_llm(text))
    except Exception as e:
        logging.exception("LLM error")
        await m.answer(f"Ошибка при обращении к модели: {e}")


@dp.message(CommandStart())
async def cmd_start(m: Message):
    await m.answer("Привет! Я твой ассистент. Напиши сообщение или отправь голосовое.")


@dp.message(Command("help"))
async def cmd_help(m: Message):
    await m.answer("Пока я умею просто отвечать через GigaChat. Скоро добавятся календарь, почта и списки.")


@dp.message(F.voice)
async def on_voice(m: Message):
    data = await m.bot.download(m.voice)  # голосовые Telegram приходят в формате OGG
    try:
        tr = await llm.audio.transcriptions.create(
            model="GigaChat/GigaASR",
            file=("voice.ogg", data.read(), "audio/ogg"),
        )
    except Exception as e:
        logging.exception("STT error")
        await m.answer(f"Не удалось распознать голос: {e}")
        return
    await m.answer(f"🎤 Распознал: {tr.text}")
    await reply(m, tr.text)


@dp.message(F.text)
async def on_text(m: Message):
    await reply(m, m.text)


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(os.environ["BOT_TOKEN"])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
