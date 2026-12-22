from collections import Counter

from passenger_rights.rules import MAX_WORDS, load_pieces, load_sections, split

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
