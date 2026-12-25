"""The web page: uv run -m passenger_rights.web"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from passenger_rights.answer import Answer, answer
from passenger_rights.model import ask_model, authorization, chosen_model, patient
from passenger_rights.search import load_search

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


@app.post("/api/ask")
def ask(body: Ask, request: Request) -> Answer:
    """Answer a question, with its citations and the passages behind it."""
    state = request.app.state
    try:
        return answer(body.question, state.search, state.model, fall_back=True)
    except httpx.HTTPStatusError as error:
        if error.response.status_code == httpx.codes.TOO_MANY_REQUESTS:
            raise HTTPException(
                503,
                "The model's request limit is reached. Try again in a minute, "
                "or tomorrow if it is the daily limit.",
            ) from error
        if error.response.status_code == httpx.codes.SERVICE_UNAVAILABLE:
            raise HTTPException(503, "The model is busy. Try again soon.") from error
        raise HTTPException(503, "The model returned an error.") from error
    except httpx.TransportError as error:
        raise HTTPException(
            503, "The model can't be reached. Check that it is running."
        ) from error


def main() -> None:
    """Start the page, unless the model isn't set up."""
    authorization(*chosen_model())
    print(f"Open http://localhost:{PORT}")
    uvicorn.run(app, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
