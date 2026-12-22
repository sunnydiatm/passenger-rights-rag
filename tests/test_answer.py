import json

import httpx
import pytest

from passenger_rights import model
from passenger_rights.answer import NOT_COVERED, answer, read_reply, rephrase
from passenger_rights.evaluate_answers import is_right
from passenger_rights.questions import Question
from tests.test_search import PIECES, SEARCH


def reply(covered=True, text="You are paid.", sections=("1.1",)):
    return json.dumps({"covered": covered, "answer": text, "sections": list(sections)})


def test_an_answer_carries_its_citations():
    seen = []

    def stub(instructions, message):
        seen.append(message)
        return reply()

    result = answer("my bag is lost", SEARCH, stub)
    assert (result.status, result.text) == ("answered", "You are paid.")
    assert [piece.section for piece in result.citations] == ["1.1"]
    assert "[1.1] Bags\nA lost bag is paid for." in seen[0]


def test_a_question_the_rules_do_not_cover_is_refused():
    result = read_reply(reply(False, "", []), PIECES)
    assert (result.status, result.text) == ("not_covered", NOT_COVERED)


@pytest.mark.parametrize(
    "text",
    [
        reply(sections=["9.9"]),
        reply(sections=["1.1", "9.9"]),
        reply(sections=[]),
        reply(text=""),
        "You are owed $500.",
        '{"covered": true, "answer": ',
        "{not json}",
    ],
)
def test_an_answer_that_cannot_be_backed_up_is_rejected(text):
    result = read_reply(text, PIECES)
    assert result.status == "unverified"
    assert result.citations == []


def test_a_reply_wrapped_in_other_text_is_read():
    text = f"Here you go:\n```json\n{reply(sections=['§ 1.1', '1.1'])}\n```"
    assert [p.section for p in read_reply(text, PIECES).citations] == ["1.1"]


def test_rephrasing_keeps_the_original_question():
    assert rephrase("My suitcase?", lambda *_: " baggage\n") == "My suitcase? baggage"


def test_scoring_needs_every_citation_or_a_refusal():
    both = Question("Q", "tuning", "?", [{"1.1": "a"}, {"1.3": "b"}])
    neither = Question("Q", "tuning", "?", [], "Not covered.")
    one, two = reply(sections=["1.1"]), reply(sections=["1.1", "1.3"])
    refusal = reply(False, "", [])
    assert not is_right(both, read_reply(one, PIECES))
    assert is_right(both, read_reply(two, PIECES))
    assert is_right(neither, read_reply(refusal, PIECES))
    assert not is_right(neither, read_reply(one, PIECES))
    assert not is_right(neither, read_reply("nonsense", PIECES))


def test_the_model_request(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("MODEL_NAME", "some/model")
    sent = {}

    def post(url, **request):
        sent.update(request)
        body = {"choices": [{"message": {"content": "Hello"}}]}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    assert model.openrouter("Be brief.", "Hi") == "Hello"
    assert sent["json"]["model"] == "some/model"
    assert sent["headers"]["Authorization"] == "Bearer test-key"


def test_replies_are_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(model, "CACHE", tmp_path)
    calls = []
    ask = model.cached(lambda *message: calls.append(message) or "Hello")
    assert [ask("a", "b"), ask("a", "b"), ask("a", "c")] == ["Hello"] * 3
    assert len(calls) == 2
