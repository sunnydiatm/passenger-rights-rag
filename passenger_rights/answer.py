"""Answer a question from the rules, with citations that are checked."""

import json
import re
from dataclasses import dataclass, field
from typing import Literal

from passenger_rights.model import Model
from passenger_rights.rules import Piece, add_definitions, add_notes, finish_sentences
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


def rephrase(question: str, model: Model) -> list[str]:
    """Put a question in the rules' own wording, a few ways, for the search."""
    lines = model(REPHRASE, question, think=False).splitlines()
    versions = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip() for line in lines]
    return [version for version in versions if version][:REWORDINGS]


def read_reply(reply: str, passages: list[Piece]) -> Answer:
    """Turn the model's reply into an answer, unless it can't be backed up."""
    unverified = Answer("unverified", UNVERIFIED, passages=passages)
    found = re.search(r"\{.*\}", reply, re.DOTALL)
    try:
        record = json.loads(found.group()) if found else {}
    except json.JSONDecodeError:
        return unverified
    if record.get("covered") is False:
        return Answer("not_covered", NOT_COVERED, passages=passages)
    text = record.get("answer")
    sections = [str(s).strip("§ ") for s in record.get("sections") or []]
    sources = {piece.section: piece for piece in reversed(passages)}
    if not text or not sections or any(s not in sources for s in sections):
        return unverified
    citations = [sources[section] for section in dict.fromkeys(sections)]
    return Answer("answered", text, citations, passages)


def answer(question: str, search: Search, model: Model) -> Answer:
    """Find the best passages and answer from them."""
    ranking = search.reranked(question, rephrase(question, model))[:PASSAGES]
    found = finish_sentences(ranking, search.pieces)
    passages = add_definitions(found, search.definitions)
    context = "\n\n".join(
        f"[{p.section}] {p.title}\n{add_notes(p.text)}" for p in passages
    )
    message = f"Passages:\n\n{context}\n\nQuestion: {question}"
    reply = model(INSTRUCTIONS, message, as_json=True)
    return read_reply(reply, passages)
