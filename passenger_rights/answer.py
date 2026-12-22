"""Answer a question from the rules, with citations that are checked."""

import json
import re
from dataclasses import dataclass, field
from typing import Literal

from passenger_rights.model import Model
from passenger_rights.rules import Piece
from passenger_rights.search import Search

PASSAGES = 5
NOT_COVERED = "The rules I have don't cover this."
UNVERIFIED = "I couldn't find an answer that I can back up with the rules."
INSTRUCTIONS = """You answer questions from airline passengers about US rules.

Use only the passages you are given. Do not use anything else you know.

Reply with JSON and nothing else:
{"covered": true, "answer": "...", "sections": ["260.6"]}

- covered: true only if the passages answer the question. If they are about the same
  subject but don't answer it, use false, with an empty answer and no sections.
- answer: two to four sentences of plain English for a passenger. Give the amounts,
  times and conditions that matter. If it depends on something the passenger didn't
  say, explain what it depends on.
- sections: the number of every section the answer relies on."""
REPHRASE = """Rewrite an airline passenger's question in the wording that US federal
regulations would use, so that a search of the regulations finds the right section.
For example, a regulation says "baggage" for a suitcase. Do not answer the question.
Reply with one sentence and nothing else."""


@dataclass(frozen=True)
class Answer:
    status: Literal["answered", "not_covered", "unverified"]
    text: str
    citations: list[Piece] = field(default_factory=list)
    passages: list[Piece] = field(default_factory=list)


def rephrase(question: str, model: Model) -> str:
    """Add the rules' own wording to a question before searching."""
    return f"{question} {model(REPHRASE, question).strip()}"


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
    ranking = search.reranked(question)[:PASSAGES]
    passages = [search.pieces[index] for index in ranking]
    context = "\n\n".join(f"[{p.section}] {p.title}\n{p.text}" for p in passages)
    reply = model(INSTRUCTIONS, f"Passages:\n\n{context}\n\nQuestion: {question}")
    return read_reply(reply, passages)
