import re
from collections import Counter

from passenger_rights.questions import REVIEW, SPLITS, load_questions, review_page
from passenger_rights.rules import PARTS, load_sections

QUESTIONS = load_questions()
SECTIONS = {section.number: section.text for section in load_sections()}


def test_the_split_is_even():
    counts = Counter((q.split, bool(q.needs)) for q in QUESTIONS)
    assert counts == {
        ("tuning", True): 16,
        ("tuning", False): 4,
        ("held_back", True): 16,
        ("held_back", False): 4,
        ("tuning_2", True): 24,
        ("tuning_2", False): 6,
        ("held_back_2", True): 24,
        ("held_back_2", False): 6,
        ("held_back_3", True): 30,
        ("held_back_3", False): 10,
    }
    assert len({q.id for q in QUESTIONS}) == 140


def test_every_proof_is_in_the_section_it_names():
    for question in QUESTIONS:
        for need in question.needs:
            for section, quote in need.items():
                assert quote in SECTIONS[section], (question.id, section)


def test_each_question_has_a_proof_or_a_reason():
    assert all(bool(q.needs) != bool(q.why_not) for q in QUESTIONS)


def test_the_newest_questions_say_what_a_right_answer_is():
    newest = [q for q in QUESTIONS if q.split == "held_back_3"]
    assert all(bool(q.expected) == bool(q.needs) for q in newest)


def test_every_set_covers_every_part():
    for split in SPLITS:
        found = {
            section.split(".")[0]
            for q in QUESTIONS
            if q.split == split
            for need in q.needs
            for section in need
        }
        assert found == set(PARTS)


def runs(text, length=5):
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {tuple(words[i : i + length]) for i in range(len(words) - length + 1)}


def test_questions_do_not_copy_the_rules():
    rules = set().union(*(runs(text) for text in SECTIONS.values()))
    assert {q.id: runs(q.question) & rules for q in QUESTIONS} == {
        q.id: set() for q in QUESTIONS
    }


def test_the_review_page_is_up_to_date():
    assert REVIEW.read_text(encoding="utf-8") == review_page()
