"""Обработчики Telegram и запуск бота."""

import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from aiogram.utils.token import TokenValidationError
from dotenv import load_dotenv

from .backends import BackendConfig, LLMBackend, require_env

TZ = ZoneInfo("Asia/Yakutsk")
WEEKDAYS = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]

dp = Dispatcher()
logger = logging.getLogger(__name__)


async def reply(m: Message, text: str, backend: LLMBackend) -> None:
    now = datetime.now(TZ)
    system = (
        "Ты персональный ассистент в Telegram. Отвечай кратко и по-русски. "
        f"Сейчас {WEEKDAYS[now.weekday()]}, {now:%d.%m.%Y %H:%M} (часовой пояс Якутска)."
    )
    try:
        await m.answer(await backend.complete(system, text))
    except Exception:
        logger.exception("Ошибка при подготовке или отправке ответа")
        await m.answer("Не удалось отправить ответ. Попробуй ещё раз.")


@dp.message(CommandStart())
async def cmd_start(m: Message) -> None:
    await m.answer("Привет! Я твой ассистент. Напиши сообщение или отправь голосовое.")


@dp.message(Command("help"))
async def cmd_help(m: Message) -> None:
    await m.answer("Отправь текст или голосовое сообщение. На голосовое я пришлю расшифровку и ответ.")


@dp.message(F.voice)
async def on_voice(m: Message, backend: LLMBackend) -> None:
    try:
        data = await m.bot.download(m.voice)
        if data is None:
            raise ValueError("Telegram не вернул файл голосового сообщения")
        with data:
            transcript = await backend.transcribe(data.read())
    except Exception:
        logger.exception("Ошибка при скачивании или распознавании голосового сообщения")
        await m.answer("Не удалось распознать голосовое сообщение. Попробуй ещё раз.")
        return
    if not transcript:
        await m.answer("В голосовом сообщении не удалось разобрать речь.")
        return
    await m.answer(f"🎤 Распознал: {transcript}")
    await reply(m, transcript, backend)


@dp.message(F.text)
async def on_text(m: Message, backend: LLMBackend) -> None:
    await reply(m, m.text, backend)


async def run_bot() -> None:
    load_dotenv(".env")
    try:
        config = BackendConfig.from_env()
        bot = Bot(require_env("BOT_TOKEN"))
    except (ValueError, TokenValidationError) as error:
        raise SystemExit(str(error)) from None
    backend = LLMBackend(config)
    logger.info("Бэкенд %s, модель %s", config.provider, config.chat_model)
    async with backend.client:
        await dp.start_polling(bot, backend=backend)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
