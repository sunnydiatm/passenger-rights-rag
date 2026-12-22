import json

import httpx
import pytest
from fastapi.testclient import TestClient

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


def test_an_empty_question_is_refused():
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
