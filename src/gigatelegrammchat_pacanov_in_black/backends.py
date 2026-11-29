"""Настройки и запросы к OpenAI-совместимым API бота."""

import os
from dataclasses import dataclass, field

from openai import AsyncOpenAI

GIGACHAT_BASE_URL = "https://contest.ctai.dev/v1"
GIGACHAT_ASR_MODEL = "GigaChat/GigaASR"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Задайте {name} в .env или в окружении")
    return value


def gigachat_model() -> str:
    return (
        os.getenv("GIGACHAT_MODEL")
        or os.getenv("MODEL")
        or "ai-sage/GigaChat3-10B-A1.8B"
    )


@dataclass(frozen=True)
class BackendConfig:
    provider: str
    base_url: str
    api_key: str = field(repr=False)
    chat_model: str
    transcription_model: str

    @classmethod
    def from_env(cls) -> "BackendConfig":
        provider = (os.getenv("LLM_PROVIDER", "").strip() or "openrouter").lower()
        if provider == "openrouter":
            return cls(
                provider=provider,
                base_url=OPENROUTER_BASE_URL,
                api_key=require_env("OPENROUTER_API_KEY"),
                chat_model=os.getenv("OPENROUTER_MODEL") or "google/gemini-2.5-flash-lite",
                transcription_model=(
                    os.getenv("OPENROUTER_TRANSCRIPTION_MODEL") or "openai/gpt-transcribe"
                ),
            )
        if provider == "gigachat":
            return cls(
                provider=provider,
                base_url=GIGACHAT_BASE_URL,
                api_key=require_env("TEAM_KEY"),
                chat_model=gigachat_model(),
                transcription_model=GIGACHAT_ASR_MODEL,
            )
        raise ValueError("LLM_PROVIDER должен быть openrouter или gigachat")


class LLMBackend:
    def __init__(self, config: BackendConfig):
        self.config = config
        self.client = AsyncOpenAI(base_url=config.base_url, api_key=config.api_key)

    async def complete(self, system: str, text: str) -> str:
        response = await self.client.chat.completions.create(
            model=self.config.chat_model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": text}],
        )
        if response.choices and (content := response.choices[0].message.content):
            return content
        return "(пустой ответ модели)"

    async def transcribe(self, audio: bytes) -> str:
        response = await self.client.audio.transcriptions.create(
            model=self.config.transcription_model,
            file=("voice.ogg", audio, "audio/ogg"),
        )
        return response.text.strip()
