"""The language model: Gemini, OpenRouter, or Ollama on this computer."""

import hashlib
import os
import time
from dataclasses import dataclass
from typing import Protocol

import httpx
from dotenv import load_dotenv

from passenger_rights.search import CACHE

DEFAULT_MODEL = "ollama:gemma4:e2b"
WAITS = (15, 30, 60, 60)
BUSY = (httpx.codes.TOO_MANY_REQUESTS, httpx.codes.SERVICE_UNAVAILABLE)


@dataclass(frozen=True)
class Provider:
    url: str
    key: str | None = None
    least_thinking: str = "none"
    thinking: str | None = None

    def effort(self, think: bool) -> str | None:
        """Return how much to think, or None for the model's own default."""
        return self.thinking if think else self.least_thinking


PROVIDERS = {
    # Gemini 3.8 Flash can't turn thinking off, and rejects "minimal" too.
    "gemini": Provider(
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "GEMINI_API_KEY",
        least_thinking="low",
        # At its default, Flash-Lite mixed up whose duty a rule describes.
        thinking="medium",
    ),
    "openrouter": Provider("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "ollama": Provider("http://localhost:11434/v1"),
}


class Model(Protocol):
    """Takes instructions and a message, and returns the reply."""

    def __call__(
        self, instructions: str, message: str, as_json: bool = False, think: bool = True
    ) -> str: ...


def chosen_model() -> tuple[Provider, str]:
    """Read MODEL, such as gemini:gemini-3.8-flash, as a provider and a name."""
    load_dotenv()
    choice = os.getenv("MODEL") or DEFAULT_MODEL
    provider, _, name = choice.partition(":")
    if provider not in PROVIDERS or not name:
        raise SystemExit(
            f"MODEL is {choice!r}. Use provider:name, "
            f"where provider is one of {', '.join(PROVIDERS)}."
        )
    return PROVIDERS[provider], name


def model_name() -> str:
    """Return the chosen model's name, without its provider."""
    return chosen_model()[1]


def authorization(provider: Provider, name: str) -> dict[str, str]:
    """Return the header that carries the provider's key, if it needs one."""
    if not provider.key:
        return {}
    key = os.getenv(provider.key)
    if not key:
        raise SystemExit(f"Add {provider.key} to .env to use {name}.")
    return {"Authorization": f"Bearer {key}"}


def ask_model(
    instructions: str, message: str, as_json: bool = False, think: bool = True
) -> str:
    """Ask the chosen model."""
    provider, name = chosen_model()
    effort = provider.effort(think)
    response = httpx.post(
        f"{provider.url}/chat/completions",
        headers=authorization(provider, name),
        json={
            "model": name,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": message},
            ],
            "temperature": 0,
            **({"reasoning_effort": effort} if effort else {}),
            **({"response_format": {"type": "json_object"}} if as_json else {}),
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"] or ""


def patient(
    model: Model, waits: tuple[int, ...] = WAITS, only_overloaded: bool = False
) -> Model:
    """Wait and try again when the model is busy.

    Scoring can wait out a request limit or a timeout. Someone at the web page
    can't, so there only_overloaded leaves those as errors.
    """
    busy = (httpx.codes.SERVICE_UNAVAILABLE,) if only_overloaded else BUSY

    def ask(
        instructions: str, message: str, as_json: bool = False, think: bool = True
    ) -> str:
        for wait in waits:
            try:
                return model(instructions, message, as_json, think)
            except httpx.HTTPStatusError as error:
                if error.response.status_code not in busy:
                    raise
            except httpx.TimeoutException:
                if only_overloaded:
                    raise
            print(f"The model is busy. Trying again in {wait} seconds.", flush=True)
            time.sleep(wait)
        return model(instructions, message, as_json, think)

    return ask


def cached(model: Model, run: int = 1) -> Model:
    """Keep replies on disk, so a scoring run can stop and carry on later.

    Each run has its own replies, so several runs show how much answers vary.
    """

    def ask(
        instructions: str, message: str, as_json: bool = False, think: bool = True
    ) -> str:
        provider, name = chosen_model()
        thinking = (provider.thinking if think else None) or str(think)
        repeat = [f"run {run}"] if run > 1 else []
        text = "\n".join([name, thinking, *repeat, instructions, message])
        key = hashlib.sha256(text.encode()).hexdigest()[:16]
        path = CACHE / "replies" / f"{key}.txt"
        if not path.exists():
            reply = model(instructions, message, as_json, think)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(reply, encoding="utf-8")
        return path.read_text(encoding="utf-8")

    return ask
