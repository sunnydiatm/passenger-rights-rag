"""The rules, as sections and as the pieces that search works on."""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path

RULES = Path(__file__).parents[1] / "data" / "rules"
AS_OF = "2026-12-18"
DEFINITIONS = {"250.1", "253.3", "254.3", "259.3", "260.2", "382.3"}
PARTS = ["250", "253", "254", "259", "260", "382"]
MAX_WORDS = 250
# Our own notes on wording that the model misreads, keyed by the words they follow.
# Only the model sees them. Passages shown to a passenger keep the official text.
NOTES = {
    "for at least twenty-four hours after the reservation is made if the reservation "
    "is made one week or more prior to a flight's departure;": (
        "the airline chooses which of these two it offers, so a passenger who has "
        "already paid may not be able to cancel for free."
    ),
    "Accept any voucher, credit, or other form of compensation offered by the air "
    "carrier or foreign air carrier pursuant to paragraph (c) of this section.": (
        'when you explain this refund, don\'t write "if you choose not to", which can '
        "be misread. Write: you get this refund unless you accept the changed flight, "
        "a rebooking, a voucher or a credit."
    ),
    "unless a passenger files a Mishandled Baggage Report (MBR) for the lost or "
    "delayed bag with the carrier that operated the flight, or for multiple-carrier "
    "itineraries, the carrier that operated the last segment of the consumer's "
    "itinerary.": (
        "this report is a condition for the refund of the bag fee only. Being repaid "
        "for other expenses doesn't depend on it."
    ),
    "carriers must refund the highest per bag fee or fees charged for the multiple "
    "bags.": (
        "when you explain this, also say that the passenger must file a Mishandled "
        "Baggage Report first."
    ),
    "to an amount less than $4,700 for each passenger.": (
        "the airline must cover losses and reasonable expenses that the passenger can "
        'prove, up to any limit it sets, so don\'t write that it "may" cover them.'
    ),
    "shall be the original purchase price of the device.": (
        "when you explain this for a wheelchair or scooter, also say that the airline "
        "must pay to repair or replace it, and that the passenger can choose to use "
        "their own vendor."
    ),
    "(6) For POCs, the requirement of § 382.23(b)(1)(ii) to present to the operating "
    "carrier at the airport a physician's statement (medical certificate).": (
        "if the passenger uses an oxygen machine, tell them that the airline can ask "
        "for this statement and for enough charged batteries for 150% of the longest "
        "expected flight time, and can deny boarding without them."
    ),
}
# Amendment history and approval numbers are not part of the rule itself.
NOT_RULES = {"HEAD", "CITA", "APPRO"}
# A full stop that ends a sentence, and not one inside "U.S." or "e.g.,".
SENTENCE_END = re.compile(r"(?<=[a-z0-9)”])\.[”)*]*(?=\s+[A-Z(“*]|$)")
FINISHED = re.compile(r"\.[”)*]*$")


@dataclass(frozen=True)
class Section:
    number: str
    title: str
    paragraphs: list[str]

    @property
    def url(self) -> str:
        return f"https://www.ecfr.gov/on/{AS_OF}/title-14/section-{self.number}"

    @property
    def text(self) -> str:
        return " ".join(self.paragraphs)


@dataclass(frozen=True)
class Piece:
    section: str
    title: str
    url: str
    text: str


@dataclass(frozen=True)
class Definition:
    terms: tuple[str, ...]
    piece: Piece


def clean(element: ET.Element) -> str:
    """Return an element's text on one line."""
    return " ".join("".join(element.itertext()).split())


def paragraphs(section: ET.Element) -> list[str]:
    """Return a section's paragraphs, including those inside a quoted notice."""
    found = []
    for child in section:
        if child.tag not in NOT_RULES:
            found += [clean(e) for e in (child if child.tag == "EXTRACT" else [child])]
    return [paragraph for paragraph in found if paragraph]


def load_sections() -> list[Section]:
    """Read every section of the saved rules."""
    sections = []
    for part in PARTS:
        for element in ET.parse(RULES / f"{part}.xml").iter("DIV8"):
            heading = clean(element.find("HEAD"))
            number = element.attrib["N"]
            title = heading.removeprefix(f"§ {number}").strip()
            sections.append(Section(number, title, paragraphs(element)))
    return sections


def split_long(paragraph: str) -> list[str]:
    """Split a paragraph into sentences if it is too long for one piece."""
    if len(paragraph.split()) <= MAX_WORDS:
        return [paragraph]
    return re.split(r"(?<=[.;:])\s+", paragraph)


def split(section: Section) -> list[Piece]:
    """Pack a section's paragraphs, in order, into pieces of up to MAX_WORDS."""
    texts: list[str] = []
    for part in [p for paragraph in section.paragraphs for p in split_long(paragraph)]:
        if texts and len(f"{texts[-1]} {part}".split()) <= MAX_WORDS:
            texts[-1] += f" {part}"
        else:
            texts.append(part)
    return [Piece(section.number, section.title, section.url, text) for text in texts]


def load_pieces() -> list[Piece]:
    """Split every section into pieces."""
    return [piece for section in load_sections() for piece in split(section)]


def finish_sentences(ranking: list[int], pieces: list[Piece]) -> list[Piece]:
    """Return the ranked pieces, finishing any sentence that a split cut short.

    Lists are often split, and a rule can mean something else without its last item.
    """
    finished = []
    for index in ranking:
        piece = pieces[index]
        after = pieces[index + 1] if index + 1 < len(pieces) else None
        cut = after and after.section == piece.section and index + 1 not in ranking
        if cut and not FINISHED.search(piece.text):
            end = SENTENCE_END.search(after.text)
            rest = after.text[: end.end()] if end else after.text
            piece = replace(piece, text=f"{piece.text} {rest}")
        finished.append(piece)
    return finished


def add_notes(text: str) -> str:
    """Add our notes after the wording they explain, marked as notes."""
    for words, note in NOTES.items():
        text = text.replace(words, f"{words} [Note: {note}]")
    return text


def defined_terms(paragraph: ET.Element) -> tuple[str, ...]:
    """Return the terms a paragraph defines, which the rules put in italics."""
    before, means, _ = clean(paragraph).partition(" mean")
    terms = [clean(e) for e in paragraph.iter("I")]
    if not means or not terms or not before.startswith(terms[0]):
        return ()
    return tuple(term for term in terms if term in before)


def load_definitions() -> list[Definition]:
    """Read each defined term with its meaning, including any numbered list.

    One-word terms, such as "carrier" and "safe", are left out: they appear in
    almost every rule, so they would add text without explaining much.
    """
    found: list[tuple[tuple[str, ...], Section]] = []
    for part in PARTS:
        for element in ET.parse(RULES / f"{part}.xml").iter("DIV8"):
            number = element.attrib["N"]
            if number not in DEFINITIONS:
                continue
            title = clean(element.find("HEAD")).removeprefix(f"§ {number}").strip()
            started = False
            for paragraph in element.iter("P"):
                if terms := defined_terms(paragraph):
                    found.append((terms, Section(number, title, [])))
                    started = True
                if started:
                    found[-1][1].paragraphs.append(clean(paragraph))
    return [
        Definition(phrases, Piece(s.number, s.title, s.url, s.text))
        for terms, s in found
        if (phrases := tuple(term for term in terms if " " in term))
    ]


def add_definitions(passages: list[Piece], known: list[Definition]) -> list[Piece]:
    """Add the meaning of every defined term that the passages use.

    A term only has its meaning within its own part of the rules.
    """
    added: dict[str, list[Piece]] = {}
    for definition in known:
        piece = definition.piece
        part = piece.section.split(".")[0]
        texts = [p.text for p in passages if p.section.split(".")[0] == part]
        terms = "|".join(re.escape(term) for term in definition.terms)
        used = any(re.search(rf"\b({terms})s?\b", t, re.IGNORECASE) for t in texts)
        if used and not any(piece.text in text for text in texts):
            added.setdefault(piece.section, []).append(piece)
    return passages + [
        Piece(section, group[0].title, group[0].url, " ".join(p.text for p in group))
        for section, group in added.items()
    ]
