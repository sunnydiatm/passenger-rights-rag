import json

from evals.questions import load_questions
from evals.report import DESIGNS, GRADES, REPORT, RESULTS, report

SAVED = json.loads(RESULTS.read_text(encoding="utf-8"))


def test_the_results_page_is_up_to_date():
    assert REPORT.read_text(encoding="utf-8") == report()


def test_every_answer_is_there_and_graded():
    ids = {q.id for q in load_questions() if q.split == SAVED["split"]}
    found = [(row["id"], row["design"], row["run"]) for row in SAVED["answers"]]
    assert sorted(found) == sorted(
        (id, design, run) for id in ids for design in DESIGNS for run in (1, 2, 3)
    )
    for row in SAVED["answers"]:
        assert row["grade"] in GRADES
        assert bool(row["why"]) == (row["grade"] != "right"), row["id"]


def test_the_same_answer_always_gets_the_same_grade():
    grades = {}
    for row in SAVED["answers"]:
        key = (row["id"], row["answer"])
        assert grades.setdefault(key, row["grade"]) == row["grade"]
