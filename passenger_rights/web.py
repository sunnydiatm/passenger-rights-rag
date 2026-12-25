"""The web page: uv run -m passenger_rights.web"""

import json
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from passenger_rights.answer import Answer, answer_steps
from passenger_rights.model import (
    Model,
    ask_model,
    authorization,
    chosen_model,
    patient,
)
from passenger_rights.search import Search, load_search

PAGE = Path(__file__).with_name("page.html")
PORT = 8020
WAITS = (2, 4)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load the search models once, when the page starts."""
    app.state.search = load_search()
    app.state.model = patient(ask_model, WAITS, only_overloaded=True)
    yield


app = FastAPI(title="Passenger rights", lifespan=lifespan)


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/")
def page() -> FileResponse:
    """Show the page."""
    return FileResponse(PAGE)


def explain(error: httpx.HTTPError) -> str:
    """Say what went wrong with the model, for the person asking."""
    if isinstance(error, httpx.HTTPStatusError):
        if error.response.status_code == httpx.codes.TOO_MANY_REQUESTS:
            return (
                "The model's request limit is reached. Try again in a minute, "
                "or tomorrow if it is the daily limit."
            )
        if error.response.status_code == httpx.codes.SERVICE_UNAVAILABLE:
            return "The model is busy. Try again soon."
        return "The model returned an error."
    return "The model can't be reached. Check that it is running."


def events(question: str, search: Search, model: Model) -> Iterator[str]:
    """Write each step, then the answer or an error, as one line of JSON each."""
    try:
        for step in answer_steps(question, search, model, fall_back=True):
            kind = "answer" if isinstance(step, Answer) else "progress"
            yield json.dumps({kind: asdict(step)}) + "\n"
    except (httpx.HTTPStatusError, httpx.TransportError) as error:
        yield json.dumps({"error": explain(error)}) + "\n"


@app.post("/api/ask")
def ask(body: Ask, request: Request) -> StreamingResponse:
    """Answer a question, with its citations and the passages behind it.

    The status is 200 even if the model fails, because the reply has started by then.
    """
    state = request.app.state
    lines = events(body.question, state.search, state.model)
    return StreamingResponse(lines, media_type="application/x-ndjson")


def main() -> None:
    """Start the page, unless the model isn't set up."""
    authorization(*chosen_model())
    print(f"Open http://localhost:{PORT}")
    uvicorn.run(app, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
