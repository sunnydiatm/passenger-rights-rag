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
    """Print the scores, then every answer for a person to read."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--held-back", action="store_true", help="the final score")
    split = "held_back" if parser.parse_args().held_back else "tuning"
    questions = [q for q in load_questions() if q.split == split]
    search, model = load_search(), cached(patient(ask_model))
    results = [(q, answer(q.question, search, model)) for q in questions]
    covered = [is_right(q, result) for q, result in results if q.needs]
    refused = [is_right(q, result) for q, result in results if not q.needs]
    print(f"{model_name()}, {split} questions\n")
    print(f"Right citations: {sum(covered)} of {len(covered)}")
    print(f"Right refusals: {sum(refused)} of {len(refused)}\n")
    for q, result in results:
        sections = ", ".join(piece.section for piece in result.citations) or "none"
        mark = "right" if is_right(q, result) else "WRONG"
        print(f"{q.id} {mark} ({result.status}, cites {sections}): {q.question}")
        print(f"    {result.text}\n")


if __name__ == "__main__":
    main()
