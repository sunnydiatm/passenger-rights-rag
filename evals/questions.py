"""The test questions, and the page for reviewing them."""

import json
from dataclasses import dataclass
from pathlib import Path

from passenger_rights.rules import load_sections

ROOT = Path(__file__).parents[1]
QUESTIONS = Path(__file__).with_name("questions.json")
REVIEW = ROOT / "docs" / "QUESTIONS.md"
SPLITS = {
    "tuning": "Tuning",
    "held_back": "Held back, scored on December 23, 2026",
    "tuning_2": "Second tuning set",
    "held_back_2": "Second held-back set",
    "held_back_3": "Third held-back set, scored on December 26, 2026",
}
INTRO = """# The test questions

Made from `evals/questions.json` by `uv run -m evals.questions`.

A question with two needs is only fully answered by finding both. Where a need lists
several sections, any one of them is enough.
"""


@dataclass(frozen=True)
class Question:
    id: str
    split: str
    question: str
    # Each need maps the sections that can meet it to the sentence that proves it.
    needs: list[dict[str, str]]
    why_not: str = ""
    # What a right answer has to say, for scoring more than its citations.
    expected: str = ""


def load_questions() -> list[Question]:
    """Read the test questions."""
    records = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    return [Question(**record) for record in records]


def review_page() -> str:
    """Write every question with its proof, for a person to check."""
    urls = {section.number: section.url for section in load_sections()}
    lines = [INTRO]
    for split, heading in SPLITS.items():
        lines.append(f"## {heading}\n")
        for question in [q for q in load_questions() if q.split == split]:
            lines.append(f"**{question.id}. {question.question}**\n")
            for number, need in enumerate(question.needs, 1):
                label = f"Need {number}: " if len(question.needs) > 1 else ""
                for section, quote in need.items():
                    link = f"[§ {section}]({urls[section]})"
                    lines.append(f'- {label}{link}: "{quote}"')
            if question.expected:
                lines.append(f"- A right answer: {question.expected}")
            if question.why_not:
                lines.append(f"- Not covered. {question.why_not}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    REVIEW.write_text(review_page(), encoding="utf-8")
    print(f"Wrote {REVIEW}")
