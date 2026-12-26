"""Score the written answers: right citations, and refusing what isn't covered."""

import argparse
import json
from collections.abc import Callable
from pathlib import Path

from evals.questions import SPLITS, Question, load_questions
from passenger_rights.answer import (
    Answer,
    answer,
    answer_from_all,
    answer_with_retry,
    whole_rules,
)
from passenger_rights.model import Model, ask_model, cached, model_name, patient
from passenger_rights.search import load_search


def designs() -> dict[str, Callable[[str, Model], Answer]]:
    """Return the ways to answer: from a search, all the rules, or a search first."""
    search, rules = load_search(), whole_rules()
    return {
        "search": lambda question, model: answer(question, search, model),
        "all": lambda question, model: answer_from_all(question, rules, model),
        "retry": lambda question, model: answer_with_retry(
            question, search, rules, model
        ),
    }


def is_right(question: Question, result: Answer) -> bool:
    """A covered question needs a citation for each need. Others need a refusal."""
    if not question.needs:
        return result.status == "not_covered"
    cited = {piece.section for piece in result.citations}
    return all(cited & set(need) for need in question.needs)


def main() -> None:
    """Print the scores of each run, then every answer for a person to read."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=SPLITS, default="tuning")
    parser.add_argument("--runs", type=int, default=1, help="times to ask each one")
    parser.add_argument(
        "--design", choices=["search", "all", "retry"], default="search"
    )
    parser.add_argument("--save", type=Path, help="write the answers here, to grade")
    options = parser.parse_args()
    split = options.split
    questions = [q for q in load_questions() if q.split == split]
    ask = designs()[options.design]
    runs = []
    for run in range(1, options.runs + 1):
        model = cached(patient(ask_model), run)
        runs.append([ask(q.question, model) for q in questions])
    if options.save:
        rows = [
            {
                "id": q.id,
                "design": options.design,
                "run": run,
                "status": result.status,
                "sections": [piece.section for piece in result.citations],
                "answer": result.text,
                "grade": "",
                "why": "",
            }
            for run, results in enumerate(runs, 1)
            for q, result in zip(questions, results, strict=True)
        ]
        text = json.dumps(rows, indent=1, ensure_ascii=False)
        options.save.write_text(text + "\n", encoding="utf-8")
    print(f"{model_name()}, {split} questions, {options.design} design\n")
    for run, results in enumerate(runs, 1):
        scored = list(zip(questions, results, strict=True))
        covered = [is_right(q, result) for q, result in scored if q.needs]
        refused = [is_right(q, result) for q, result in scored if not q.needs]
        print(f"Run {run}")
        print(f"Right citations: {sum(covered)} of {len(covered)}")
        print(f"Right refusals: {sum(refused)} of {len(refused)}\n")
    for q, *results in zip(questions, *runs, strict=True):
        print(f"{q.id}: {q.question}")
        for result in results:
            sections = ", ".join(piece.section for piece in result.citations) or "none"
            mark = "right" if is_right(q, result) else "WRONG"
            print(f"  {mark} ({result.status}, cites {sections})")
            print(f"    {result.text}")
        print()


if __name__ == "__main__":
    main()
