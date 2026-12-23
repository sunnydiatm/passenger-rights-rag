"""Score the written answers: right citations, and refusing what isn't covered."""

import argparse

from passenger_rights.answer import Answer, answer
from passenger_rights.model import ask_model, cached, model_name, patient
from passenger_rights.questions import Question, load_questions
from passenger_rights.search import load_search


def is_right(question: Question, result: Answer) -> bool:
    """A covered question needs a citation for each need. Others need a refusal."""
    if not question.needs:
        return result.status == "not_covered"
    cited = {piece.section for piece in result.citations}
    return all(cited & set(need) for need in question.needs)


def main() -> None:
    """Print the scores of each run, then every answer for a person to read."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--held-back", action="store_true", help="the final score")
    parser.add_argument("--runs", type=int, default=1, help="times to ask each one")
    options = parser.parse_args()
    split = "held_back" if options.held_back else "tuning"
    questions = [q for q in load_questions() if q.split == split]
    search = load_search()
    runs = []
    for run in range(1, options.runs + 1):
        model = cached(patient(ask_model), run)
        runs.append([answer(q.question, search, model) for q in questions])
    print(f"{model_name()}, {split} questions\n")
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
