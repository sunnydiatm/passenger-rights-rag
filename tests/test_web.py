import json

import httpx
import pytest
from fastapi.testclient import TestClient

from passenger_rights import model, web
from passenger_rights.web import app
from tests.test_search import SEARCH

client = TestClient(app)


def use(model):
    app.state.search, app.state.model = SEARCH, model


def test_the_page_opens():
    response = client.get("/")
    assert response.status_code == 200
    assert "Not legal advice" in response.text


def test_an_answer_comes_with_citations_and_passages():
    record = {"covered": True, "answer": "You are paid.", "sections": ["1.1"]}
    use(lambda *args, **options: json.dumps(record))
    body = client.post("/api/ask", json={"question": "my bag is lost"}).json()
    assert (body["status"], body["text"]) == ("answered", "You are paid.")
    assert [piece["section"] for piece in body["citations"]] == ["1.1"]
    assert len(body["passages"]) == 3


@pytest.mark.parametrize(
    ("status", "message"),
    [(429, "daily limit"), (503, "is busy"), (500, "returned an error")],
)
def test_a_model_error_is_explained(status, message):
    def fail(*args, **options):
        request = httpx.Request("POST", "http://model")
        httpx.Response(status, request=request).raise_for_status()

    use(fail)
    response = client.post("/api/ask", json={"question": "my bag is lost"})
    assert response.status_code == 503
    assert message in response.json()["detail"]


def test_a_missing_model_is_explained():
    def fail(*args, **options):
        raise httpx.ConnectError("refused")

    use(fail)
    response = client.post("/api/ask", json={"question": "my bag is lost"})
    assert "Check that it is running" in response.json()["detail"]


def test_a_failed_rewording_still_gets_an_answer():
    record = {"covered": True, "answer": "You are paid.", "sections": ["1.1"]}

    def ask_model(instructions, message, as_json=False, think=True):
        if not as_json:
            request = httpx.Request("POST", "http://model")
            httpx.Response(503, request=request).raise_for_status()
        return json.dumps(record)

    use(ask_model)
    response = client.post("/api/ask", json={"question": "my bag is lost"})
    assert (response.status_code, response.json()["status"]) == (200, "answered")


@pytest.mark.parametrize(("key", "starts"), [("", False), ("g", True)])
def test_the_page_starts_only_with_a_key(monkeypatch, key, starts):
    started = []
    monkeypatch.setenv("MODEL", "gemini:gemini-3.8-flash")
    monkeypatch.setenv("GEMINI_API_KEY", key)
    monkeypatch.setattr(web.uvicorn, "run", lambda *a, **options: started.append(a))
    if starts:
        web.main()
    else:
        with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
            web.main()
    assert bool(started) == starts


def test_an_empty_question_is_refused():
    assert client.post("/api/ask", json={"question": ""}).status_code == 422


@pytest.mark.parametrize(
    ("error", "failures", "calls", "status"),
    [(503, 1, 3, 200), (503, 9, 6, 503), (429, 9, 2, 503), ("timeout", 9, 1, 503)],
)
def test_the_page_retries_only_an_overloaded_model(
    monkeypatch, error, failures, calls, status
):
    asked = []

    def ask_model(*args, **options):
        asked.append(args)
        if len(asked) > failures:
            return json.dumps({"covered": False})
        if error == "timeout":
            raise httpx.ReadTimeout("slow")
        request = httpx.Request("POST", "http://model")
        httpx.Response(error, request=request).raise_for_status()

    monkeypatch.setattr(model.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(web, "ask_model", ask_model)
    monkeypatch.setattr(web, "load_search", lambda: SEARCH)
    with TestClient(app) as started:
        response = started.post("/api/ask", json={"question": "my bag is lost"})
    assert (response.status_code, len(asked)) == (status, calls)
