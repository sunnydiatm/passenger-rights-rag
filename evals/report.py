"""Write evals/README.md from the graded answers: uv run -m evals.report"""

import json
from pathlib import Path

from evals.questions import Question, load_questions

HERE = Path(__file__).parent
RESULTS = HERE / "results" / "held_back_3.json"
REPORT = HERE / "README.md"
GRADES = ("right", "incomplete", "wrong", "no answer")
DESIGNS = {
    "search": "**Search** (what the page uses now)",
    "retry": "**Search, then all the rules** if no answer is found",
    "all": "**All the rules** in one prompt, with no search",
}
INTRO = """# How well does it work?

Made from `results/held_back_3.json` by `uv run -m evals.report`.

{questions} new questions were asked {runs} times with each of three designs: {covered}
that the rules answer, and {refusals} that they don't. The designs were fixed before any
of these questions were used.

Scored on {date} with `{model}`, at commit `{commit}`.
"""
NOTES = """
- **Right:** the direct answer is correct, nothing in it is false, and it doesn't leave
  out a condition that changes the answer or a step that the passenger must take.
- **Cited:** it cites a section that answers the question. This is easier to pass.
- **Refused:** it says that the rules don't cover a question that they don't cover.
- **Time** is rough: the typical time of each step, added up, on a busy laptop. A retry
  adds about 5 seconds.
"""
TRUST = """## How far to trust this

- **The set is small.** The {covered} questions were each asked {runs} times, so the
  answers aren't {total} separate tests. A gap of one or two questions means little.
- **Claude wrote the questions and graded the answers.** The project's owner approved
  the questions and their right answers first. The grading hid which design wrote each
  answer, but nobody else has checked it. Every grade is in `results/`.
- **All three designs read the same hand-written notes** on seven rules that the model
  used to misread.
- **These questions are now used up.** Another change needs new ones.

## Run it

| Command | What it does |
|---|---|
| `uv run -m evals.search --rephrase` | Scores the search on the tuning questions |
| `uv run -m evals.answers --design retry` | Scores a design's citations and refusals |
| `uv run -m evals.answers --save FILE` | Also saves the answers, ready to be graded |
| `uv run -m evals.report` | Rebuilds this page from the graded answers |

`questions.json` holds every question, with the sentence that proves its answer. The
[readable version](../docs/QUESTIONS.md) is easier to review. Earlier results, and what
was tried, are in [docs/RESULTS.md](../docs/RESULTS.md).
"""


def is_cited(question: Question, row: dict) -> bool:
    """Check that an answer cites a section for each thing it needs."""
    return all(set(row["sections"]) & set(need) for need in question.needs)


def report() -> str:
    """Write the results page."""
    saved = json.loads(RESULTS.read_text(encoding="utf-8"))
    questions = {q.id: q for q in load_questions() if q.split == saved["split"]}
    covered = [q.id for q in questions.values() if q.needs]
    rows = saved["answers"]
    runs = max(row["run"] for row in rows)
    refusals = len(questions) - len(covered)
    counts = {"covered": len(covered), "refusals": refusals, "runs": runs}
    lines = [
        INTRO.format(questions=len(questions), **counts, **saved),
        "| Design | Right answers | Each run | Cited | Refused | Time |",
        "|---|---|---|---|---|---|",
    ]
    answered = {
        d: [r for r in rows if r["design"] == d and r["id"] in covered] for d in DESIGNS
    }
    for design, name in DESIGNS.items():
        mine = answered[design]
        right = [row for row in mine if row["grade"] == "right"]
        each = ", ".join(
            str(sum(row["run"] == run for row in right)) for run in range(1, runs + 1)
        )
        cited = sum(is_cited(questions[row["id"]], row) for row in mine)
        refused = [r for r in rows if r["design"] == design and r["id"] not in covered]
        kept = sum(row["grade"] == "right" for row in refused)
        lines.append(
            f"| {name} | **{len(right)} of {len(mine)}** "
            f"({len(right) / len(mine):.0%}) | {each} of {len(covered)} "
            f"| {cited} of {len(mine)} "
            f"| {kept} of {len(refused)} | about {saved['seconds'][design]} s |"
        )
    lines += [NOTES, "## What went wrong", ""]
    lines += [
        "| Design | " + " | ".join(grade.capitalize() for grade in GRADES) + " |",
        "|---|" + "---|" * len(GRADES),
    ]
    for design, name in DESIGNS.items():
        tally = [sum(r["grade"] == g for r in answered[design]) for g in GRADES]
        lines.append(f"| {name} | " + " | ".join(map(str, tally)) + " |")
    lines += [
        "",
        f"Every question that any design missed, with right answers out of {runs}:",
        "",
        "| Question | Search | Retry | All | What went wrong |",
        "|---|---|---|---|---|",
    ]
    for id in covered:
        mine = [row for row in rows if row["id"] == id]
        if all(row["grade"] == "right" for row in mine):
            continue
        marks = [
            sum(r["grade"] == "right" for r in mine if r["design"] == design)
            for design in DESIGNS
        ]
        reasons = dict.fromkeys(row["why"] for row in mine if row["why"])
        lines.append(
            f"| {id}. {questions[id].question} | "
            + " | ".join(map(str, marks))
            + f" | {' '.join(reasons)} |"
        )
    return "\n".join([*lines, "", TRUST.format(total=len(covered) * runs, **counts)])


if __name__ == "__main__":
    REPORT.write_text(report(), encoding="utf-8")
    print(f"Wrote {REPORT}")
