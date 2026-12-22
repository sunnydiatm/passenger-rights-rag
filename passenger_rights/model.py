"""The language model, on OpenRouter or on this computer."""

import hashlib
import os
from typing import Protocol

import httpx
from dotenv import load_dotenv

from passenger_rights.search import CACHE

OPENROUTER = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"


class Model(Protocol):
    """Takes instructions and a message, and returns the reply."""

    def __call__(
        self, instructions: str, message: str, as_json: bool = False, think: bool = True
    ) -> str: ...


def model_name() -> str:
    """Return the model named in MODEL_NAME, or the default."""
    load_dotenv()
    return os.getenv("MODEL_NAME") or DEFAULT_MODEL


def ask_model(
    instructions: str, message: str, as_json: bool = False, think: bool = True
) -> str:
    """Ask the model at MODEL_URL, or on OpenRouter by default."""
    name = model_name()
    url = os.getenv("MODEL_URL") or OPENROUTER
    headers = {}
    if url == OPENROUTER:
        headers["Authorization"] = f"Bearer {os.environ['OPENROUTER_API_KEY']}"
    response = httpx.post(
        f"{url}/chat/completions",
        headers=headers,
        json={
            "model": name,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": message},
            ],
            "temperature": 0,
            **({} if think else {"reasoning_effort": "none"}),
            **({"response_format": {"type": "json_object"}} if as_json else {}),
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"] or ""


def cached(model: Model) -> Model:
    """Keep replies on disk, so a scoring run can stop and carry on later."""

    def ask(
        instructions: str, message: str, as_json: bool = False, think: bool = True
    ) -> str:
        text = "\n".join([model_name(), str(think), instructions, message])
        key = hashlib.sha256(text.encode()).hexdigest()[:16]
        path = CACHE / "replies" / f"{key}.txt"
        if not path.exists():
            reply = model(instructions, message, as_json, think)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(reply, encoding="utf-8")
        return path.read_text(encoding="utf-8")

    return ask
