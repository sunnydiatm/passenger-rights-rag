"""The language model, reached through OpenRouter."""

import hashlib
import os
from collections.abc import Callable

import httpx
from dotenv import load_dotenv

from passenger_rights.search import CACHE

URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-6-luna"

# A model takes its instructions and a message, and returns its reply.
Model = Callable[[str, str], str]


def model_name() -> str:
    """Return the model named in MODEL_NAME, or the default."""
    load_dotenv()
    return os.getenv("MODEL_NAME") or DEFAULT_MODEL


def openrouter(instructions: str, message: str) -> str:
    """Ask the model on OpenRouter."""
    name = model_name()
    response = httpx.post(
        URL,
        headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
        json={
            "model": name,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": message},
            ],
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"] or ""


def cached(model: Model) -> Model:
    """Keep replies on disk, so a scoring run can stop and carry on later."""

    def ask(instructions: str, message: str) -> str:
        text = "\n".join([model_name(), instructions, message])
        key = hashlib.sha256(text.encode()).hexdigest()[:16]
        path = CACHE / "replies" / f"{key}.txt"
        if not path.exists():
            reply = model(instructions, message)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(reply, encoding="utf-8")
        return path.read_text(encoding="utf-8")

    return ask
