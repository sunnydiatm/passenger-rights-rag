from collections import Counter

from passenger_rights.rules import (
    MAX_WORDS,
    NOTES,
    Definition,
    Piece,
    add_definitions,
    add_notes,
    finish_sentences,
    load_definitions,
    load_pieces,
    load_sections,
    split,
)

SECTIONS = load_sections()


def test_every_section_is_loaded():
    counts = Counter(section.number.split(".")[0] for section in SECTIONS)
    assert counts == {
        "250": 12,
        "253": 10,
        "254": 6,
        "259": 9,
        "260": 11,
        "382": 76,
    }
    assert len({section.number for section in SECTIONS}) == 124


def test_every_piece_says_where_it_came_from():
    for piece in load_pieces():
        assert piece.title
        assert piece.url.endswith(f"/title-14/section-{piece.section}")


def test_pieces_join_back_into_the_whole_section():
    for section in SECTIONS:
        assert section.text
        assert " ".join(piece.text for piece in split(section)) == section.text


def test_pieces_are_small_enough_to_search():
    assert max(len(piece.text.split()) for piece in load_pieces()) <= MAX_WORDS


def test_quoted_notices_are_kept_and_history_is_not():
    sections = {section.number: section.text for section in SECTIONS}
    assert "The passenger may insist on the cash/check payment" in sections["250.9"]
    assert "Office of Management and Budget" not in sections["250.9"]


def test_a_definition_keeps_its_numbered_list():
    found = {d.terms: d.piece for d in load_definitions() if d.piece.section == "260.2"}
    changed = found[("Significantly delayed or changed flight",)]
    assert "(7) The consumer who is an individual" in changed.text
    assert "Significantly delayed checked bag means" not in changed.text
    assert ("Cancelled flight", "flight cancellation") in found


def test_one_word_terms_are_left_out():
    terms = [term for d in load_definitions() for term in d.terms]
    assert terms
    assert all(" " in term for term in terms)


def test_definitions_are_added_only_where_they_apply():
    def define(section, term):
        piece = Piece(section, "Definitions.", "url", f"{term} means something.")
        return Definition((term,), piece)

    known = [
        define("1.1", "Late flight"),
        define("1.1", "Lost bag"),
        define("1.1", "Guide dog"),
        define("2.1", "Late flight"),
    ]
    rule = Piece("1.5", "Refunds", "url", "Late flights and a lost bag are refunded.")
    both = "Late flight means something. Lost bag means something."
    added = Piece("1.1", "Definitions.", "url", both)
    assert add_definitions([rule], known) == [rule, added]
    assert add_definitions([rule, added], known) == [rule, added]


def test_a_sentence_that_was_cut_short_is_finished():
    pieces = [
        Piece("1.1", "Refunds", "url", "You are paid if: (1) you say no; or"),
        Piece("1.1", "Refunds", "url", "(2) you don't reply (U.S. flights). More."),
        Piece("1.2", "Bags", "url", "A list with no end;"),
        Piece("1.3", "Animals", "url", "Another section."),
    ]
    whole = "You are paid if: (1) you say no; or (2) you don't reply (U.S. flights)."
    assert [p.text for p in finish_sentences([0, 2], pieces)] == [whole, pieces[2].text]
    assert finish_sentences([0, 1], pieces) == pieces[:2]
    assert finish_sentences([1, 3], pieces) == [pieces[1], pieces[3]]


def test_every_note_follows_wording_that_is_in_the_rules_once():
    for words, note in NOTES.items():
        matches = [piece.text for piece in load_pieces() if words in piece.text]
        assert len(matches) == 1
        assert f"{words} [Note: {note}]" in add_notes(matches[0])


def test_text_without_that_wording_gets_no_note():
    assert add_notes("A lost bag is paid for.") == "A lost bag is paid for."
