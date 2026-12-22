"""Score the four search approaches on the test questions."""

import argparse
import time
from collections.abc import Callable
from dataclasses import dataclass

from passenger_rights.answer import rephrase
from passenger_rights.model import ask_model, cached, patient
from passenger_rights.questions import Question, load_questions
from passenger_rights.rules import Piece
from passenger_rights.search import load_search

TOP = 5


@dataclass(frozen=True)
class Score:
    section_found: bool
    proof_found: bool
    reciprocal_rank: float


def score(question: Question, ranked: list[Piece]) -> Score:
    """Score one ranking. A question with two needs has to meet both."""
    section_ranks, proof_ranks = [], []
    for need in question.needs:
        section_ranks.append(
            next(rank for rank, p in enumerate(ranked, 1) if p.section in need)
        )
        proof_ranks.append(
            next(
                rank
                for rank, p in enumerate(ranked, 1)
                if p.section in need and need[p.section] in p.text
            )
        )
    return Score(
        section_found=max(section_ranks) <= TOP,
        proof_found=max(proof_ranks) <= TOP,
        reciprocal_rank=sum(1 / rank for rank in proof_ranks) / len(proof_ranks),
    )


def main() -> None:
    """Print the results table and the questions each approach misses."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--held-back", action="store_true", help="the final score")
    parser.add_argument(
        "--rephrase", action="store_true", help="also try a model's rewording"
    )
    options = parser.parse_args()
    split = "held_back" if options.held_back else "tuning"
    questions = [q for q in load_questions() if q.split == split and q.needs]
    search = load_search()
    approaches: dict[str, Callable[[str], list[int]]] = {
        "Keyword": search.keyword,
        "Meaning": search.meaning,
        "Combined": search.combined,
        "Combined and reranked": search.reranked,
    }
    if options.rephrase:
        model = cached(patient(ask_model))
        approaches["Reranked, question rephrased"] = lambda question: search.reranked(
            question, rephrase(question, model)
        )
    print(f"{len(questions)} questions ({split}), top {TOP} pieces\n")
    print("| Approach | Right section | Proof | Rank score | Time per question |")
    print("|---|---|---|---|---|")
    misses: dict[str, list[str]] = {}
    for name, approach in approaches.items():
        approach("warm up")
        started = time.perf_counter()
        rankings = [approach(q.question) for q in questions]
        milliseconds = (time.perf_counter() - started) * 1000 / len(questions)
        scores = [
            score(q, [search.pieces[index] for index in ranking])
            for q, ranking in zip(questions, rankings, strict=True)
        ]
        sections = sum(s.section_found for s in scores)
        proofs = sum(s.proof_found for s in scores)
        rank = sum(s.reciprocal_rank for s in scores) / len(scores)
        print(
            f"| {name} | {sections} of {len(scores)} | {proofs} of {len(scores)} "
            f"| {rank:.2f} | {milliseconds:.0f} ms |"
        )
        for q, s in zip(questions, scores, strict=True):
            if not s.proof_found:
                misses.setdefault(q.id, []).append(name)
    print("\nProof not in the top 5:\n")
    for q in questions:
        if q.id in misses:
            print(f"- {q.id} ({', '.join(misses[q.id])}): {q.question}")


if __name__ == "__main__":
    main()
