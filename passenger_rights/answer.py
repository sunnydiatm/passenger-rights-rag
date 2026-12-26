"""Answer a question from the rules, with citations that are checked."""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import Literal

import httpx

from passenger_rights.model import Model
from passenger_rights.rules import (
    Piece,
    add_definitions,
    add_notes,
    finish_sentences,
    load_sections,
)
from passenger_rights.search import Search

PASSAGES = 5
NOT_COVERED = "The rules I have don't cover this."
UNVERIFIED = "I couldn't find an answer that I can back up with the rules."
INSTRUCTIONS = """You answer questions from airline passengers about US rules.

Use only the passages you are given. Do not use anything else you know.
The rules cover only flights to, from or within the United States. For any other
flight, reply that the question is not covered.

Reply with JSON and nothing else:
{"covered": true, "answer": "...", "sections": ["260.6"]}

- covered: true only if the passages answer the question. If they are about the same
  subject but don't answer it, use false, with an empty answer and no sections.
- answer: two to four sentences of plain English for a passenger. Start with the
  direct answer, such as yes, no or the amount, then the reason. Give the amounts,
  deadlines and conditions that apply to this passenger, and leave out the ones that
  don't, such as international limits for a domestic flight. If it depends on
  something the passenger didn't say, explain what it depends on.
- sections: the number of every section the answer relies on."""
REPHRASE = """Rewrite an airline passenger's question in the wording that US federal
regulations would use, so that a search of the regulations finds the right section.
Give three versions, one per line, that differ in the terms they use.
Do not name a part or section number. Do not answer the question.
Reply with the three lines and nothing else."""
REWORDINGS = 3


@dataclass(frozen=True)
class Answer:
    status: Literal["answered", "not_covered", "unverified"]
    text: str
    citations: list[Piece] = field(default_factory=list)
    passages: list[Piece] = field(default_factory=list)


@dataclass(frozen=True)
class Progress:
    """A step that is starting, with the passages once they are found."""

    step: Literal["rewording", "searching", "writing"]
    passages: list[Piece] = field(default_factory=list)


def rephrase(question: str, model: Model) -> list[str]:
    """Put a question in the rules' own wording, a few ways, for the search."""
    lines = model(REPHRASE, question, think=False).splitlines()
    versions = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip() for line in lines]
    return [version for version in versions if version][:REWORDINGS]


def section_numbers(value: object) -> list[str]:
    """Read the cited section numbers, or none if any citation has no number.

    A paragraph, as in 260.6(a), counts as a citation of its section.
    """
    cited = value if isinstance(value, list) else [value]
    # Some sections end in a letter, such as 250.2b.
    numbers = [re.findall(r"\d+\.\d+[a-z]?", str(citation)) for citation in cited]
    return [n for found in numbers for n in found] if all(numbers) else []


def read_reply(reply: str, passages: list[Piece]) -> Answer:
    """Turn the model's reply into an answer, unless it can't be backed up."""
    unverified = Answer("unverified", UNVERIFIED, passages=passages)
    found = re.search(r"\{.*\}", reply, re.DOTALL)
    try:
        # Numbers stay as text, or section 250.10 would become 250.1.
        record = json.loads(found.group(), parse_float=str) if found else {}
    except json.JSONDecodeError:
        return unverified
    if str(record.get("covered")).lower() == "false":
        return Answer("not_covered", NOT_COVERED, passages=passages)
    text = record.get("answer")
    sections = section_numbers(record.get("sections"))
    sources = {piece.section: piece for piece in reversed(passages)}
    if not isinstance(text, str) or not text:
        return unverified
    if not sections or any(section not in sources for section in sections):
        return unverified
    citations = [sources[section] for section in dict.fromkeys(sections)]
    return Answer("answered", text, citations, passages)


def write_answer(question: str, passages: list[Piece], model: Model) -> Answer:
    """Answer from the passages, and check the citations."""
    context = "\n\n".join(
        f"[{p.section}] {p.title}\n{add_notes(p.text)}" for p in passages
    )
    message = f"Passages:\n\n{context}\n\nQuestion: {question}"
    return read_reply(model(INSTRUCTIONS, message, as_json=True), passages)


def whole_rules() -> list[Piece]:
    """Return every section whole, for a model that reads all the rules at once."""
    return [Piece(s.number, s.title, s.url, s.text) for s in load_sections()]


def answer_from_all(question: str, rules: list[Piece], model: Model) -> Answer:
    """Answer from all the rules, without a search."""
    result = write_answer(question, rules, model)
    return replace(result, passages=result.citations)


def answer_with_retry(
    question: str, search: Search, rules: list[Piece], model: Model
) -> Answer:
    """Answer from the search, and from all the rules if that finds no answer."""
    result = answer(question, search, model)
    if result.status == "answered":
        return result
    retried = answer_from_all(question, rules, model)
    return retried if retried.status == "answered" else result


def answer_steps(
    question: str, search: Search, model: Model, fall_back: bool = False
) -> Iterator[Progress | Answer]:
    """Find the best passages and answer from them, reporting each step first.

    With fall_back, a model error while rewording leaves only the question to search
    with. Scoring doesn't use it, so that a score never mixes two kinds of search.
    """
    yield Progress("rewording")
    try:
        rewordings = rephrase(question, model)
    except httpx.HTTPStatusError:
        if not fall_back:
            raise
        rewordings = []
    yield Progress("searching")
    ranking = search.reranked(question, rewordings)[:PASSAGES]
    found = finish_sentences(ranking, search.pieces)
    passages = add_definitions(found, search.definitions)
    yield Progress("writing", passages)
    yield write_answer(question, passages, model)


def answer(
    question: str, search: Search, model: Model, fall_back: bool = False
) -> Answer:
    """Answer a question without reporting the steps."""
    *_, result = answer_steps(question, search, model, fall_back)
    return result
