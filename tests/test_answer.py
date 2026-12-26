import json

import httpx
import pytest

from passenger_rights import model, rules
from passenger_rights.answer import (
    NOT_COVERED,
    answer,
    answer_from_all,
    answer_with_retry,
    read_reply,
    rephrase,
    section_numbers,
    whole_rules,
)
from passenger_rights.evaluate_answers import is_right
from passenger_rights.questions import Question
from passenger_rights.rules import Piece
from tests.test_search import PIECES, SEARCH


def reply(covered=True, text="You are paid.", sections=("1.1",)):
    return json.dumps({"covered": covered, "answer": text, "sections": list(sections)})


def test_an_answer_carries_its_citations():
    seen = []

    def stub(instructions, message, as_json=False, think=True):
        seen.append(message)
        return reply()

    result = answer("my bag is lost", SEARCH, stub)
    assert (result.status, result.text) == ("answered", "You are paid.")
    assert [piece.section for piece in result.citations] == ["1.1"]
    assert "[1.1] Bags\nA lost bag is paid for." in seen[1]
    assert seen[1].endswith("Question: my bag is lost")


def test_only_the_model_sees_our_notes(monkeypatch):
    monkeypatch.setattr(rules, "NOTES", {"A lost bag is paid for.": "in cash."})
    seen = []

    def stub(instructions, message, as_json=False, think=True):
        seen.append(message)
        return reply()

    result = answer("my bag is lost", SEARCH, stub)
    assert "A lost bag is paid for. [Note: in cash.]" in seen[1]
    assert not any("[Note:" in piece.text for piece in result.passages)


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


NUMBERS = ("250.1", "250.2", "250.2b", "250.6", "250.10")


def test_every_section_number_can_be_cited():
    for section in rules.load_sections():
        assert section_numbers([f"§ {section.number}(a)"]) == [section.number]


@pytest.mark.parametrize(
    ("sections", "cited"),
    [
        ('["250.6(a)"]', ["250.6"]),
        ('["§ 250.6(b)(1)", "250.10"]', ["250.6", "250.10"]),
        ('"250.6"', ["250.6"]),
        ("250.6", ["250.6"]),
        ("[250.10]", ["250.10"]),
        ('["250.2b(a)"]', ["250.2b"]),
        ('["250.6", "the refund rule"]', []),
        ('["250.60"]', []),
        ("null", []),
        ("250", []),
    ],
)
def test_citations_are_read_however_they_are_written(sections, cited):
    passages = [Piece(n, "Rule", "url", "") for n in NUMBERS]
    text = f'{{"covered": true, "answer": "Yes.", "sections": {sections}}}'
    result = read_reply(text, passages)
    assert [piece.section for piece in result.citations] == cited
    assert result.status == ("answered" if cited else "unverified")


def test_a_refusal_written_as_text_is_still_a_refusal():
    assert read_reply(reply("false"), PIECES).status == "not_covered"


def test_an_answer_that_is_not_text_is_rejected():
    assert read_reply(reply(text={"amount": 5}), PIECES).status == "unverified"


def test_scoring_stops_when_rewording_fails():
    def fail(*args, **options):
        request = httpx.Request("POST", "http://model")
        httpx.Response(503, request=request).raise_for_status()

    with pytest.raises(httpx.HTTPStatusError):
        answer("my bag is lost", SEARCH, fail)


def test_a_reply_wrapped_in_other_text_is_read():
    text = f"Here you go:\n```json\n{reply(sections=['§ 1.1', '1.1'])}\n```"
    assert [p.section for p in read_reply(text, PIECES).citations] == ["1.1"]


def test_rephrasing_is_quick_and_tidy():
    def stub(instructions, message, as_json=False, think=True):
        return f" {message} baggage {think}\n"

    assert rephrase("My suitcase?", stub) == ["My suitcase? baggage False"]


def test_rewordings_are_read_one_per_line():
    text = "1. Lost baggage?\n\n- 14 days late?\n* Damaged baggage?\nA fourth?"
    found = rephrase("My suitcase?", lambda *args, **options: text)
    assert found == ["Lost baggage?", "14 days late?", "Damaged baggage?"]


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


@pytest.mark.parametrize(
    ("choice", "host", "name", "key", "efforts"),
    [
        (
            "gemini:gemini-3.8-flash",
            "googleapis.com",
            "gemini-3.8-flash",
            "g",
            ("medium", "low"),
        ),
        (
            "openrouter:some/model:free",
            "openrouter.ai",
            "some/model:free",
            "o",
            (None, "none"),
        ),
        ("ollama:gemma4:e2b", "localhost", "gemma4:e2b", None, (None, "none")),
    ],
)
def test_each_provider_gets_its_own_request(
    monkeypatch, choice, host, name, key, efforts
):
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("OPENROUTER_API_KEY", "o")
    monkeypatch.setenv("MODEL", choice)
    sent = {}

    def post(url, **request):
        sent.update(request, url=url)
        body = {"choices": [{"message": {"content": "Hello"}}]}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    assert model.ask_model("Be brief.", "Hi") == "Hello"
    assert host in sent["url"] and sent["url"].endswith("/chat/completions")
    assert sent["json"]["model"] == name
    assert sent["headers"] == ({"Authorization": f"Bearer {key}"} if key else {})
    assert "response_format" not in sent["json"]
    assert sent["json"].get("reasoning_effort") == efforts[0]

    model.ask_model("Be brief.", "Hi", as_json=True, think=False)
    assert sent["json"]["reasoning_effort"] == efforts[1]
    assert sent["json"]["response_format"] == {"type": "json_object"}


@pytest.mark.parametrize("choice", ["gemini-3.8-flash", "other:model", "gemini:"])
def test_an_unknown_model_choice_is_explained(monkeypatch, choice):
    monkeypatch.setenv("MODEL", choice)
    with pytest.raises(SystemExit, match="provider:name"):
        model.chosen_model()


def test_a_missing_key_is_explained(monkeypatch):
    monkeypatch.setenv("MODEL", "gemini:gemini-3.8-flash")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        model.ask_model("Be brief.", "Hi")


@pytest.mark.parametrize(("status", "calls"), [(429, 5), (503, 5), (400, 1)])
def test_scoring_waits_only_for_a_busy_model(monkeypatch, status, calls):
    waits, asked = [], []
    monkeypatch.setattr(model.time, "sleep", waits.append)

    def fail(*message):
        asked.append(message)
        request = httpx.Request("POST", "http://model")
        httpx.Response(status, request=request).raise_for_status()

    with pytest.raises(httpx.HTTPStatusError):
        model.patient(fail)("a", "b")
    assert (len(asked), len(waits)) == (calls, calls - 1)


def test_replies_are_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(model, "CACHE", tmp_path)
    calls = []
    ask = model.cached(lambda *message: calls.append(message) or "Hello")
    assert [ask("a", "b"), ask("a", "b"), ask("a", "c")] == ["Hello"] * 3
    assert len(calls) == 2
    again = model.cached(lambda *message: calls.append(message) or "Hi", run=2)
    assert [again("a", "b"), ask("a", "b")] == ["Hi", "Hello"]


def test_every_section_is_in_the_whole_rules():
    assert [p.section for p in whole_rules()] == [
        section.number for section in rules.load_sections()
    ]


def test_answering_from_all_the_rules_keeps_only_the_cited_ones():
    seen = []

    def stub(instructions, message, as_json=False, think=True):
        seen.append(message)
        return reply()

    result = answer_from_all("my bag is lost", PIECES, stub)
    assert [p.section for p in result.passages] == ["1.1"]
    assert len(seen) == 1 and all(f"[{p.section}]" in seen[0] for p in PIECES)


@pytest.mark.parametrize(
    ("replies", "status", "calls"),
    [
        ([reply()], "answered", 2),
        ([reply(False, "", []), reply()], "answered", 3),
        ([reply(sections=["9.9"]), reply()], "answered", 3),
        ([reply(False, "", []), reply(sections=["9.9"])], "not_covered", 3),
        ([reply(False, "", []), reply(False, "", [])], "not_covered", 3),
    ],
)
def test_only_a_missing_answer_is_retried(replies, status, calls):
    asked = []

    def stub(instructions, message, as_json=False, think=True):
        asked.append(as_json)
        return replies[sum(asked) - 1] if as_json else "Lost baggage?"

    result = answer_with_retry("my bag is lost", SEARCH, PIECES, stub)
    assert (result.status, len(asked)) == (status, calls)
