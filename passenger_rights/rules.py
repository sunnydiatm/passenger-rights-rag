"""The rules, as sections and as the pieces that search works on."""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

RULES = Path(__file__).parents[1] / "data" / "rules"
AS_OF = "2026-12-18"
PARTS = ["250", "253", "254", "259", "260", "382"]
MAX_WORDS = 250
# Amendment history and approval numbers are not part of the rule itself.
NOT_RULES = {"HEAD", "CITA", "APPRO"}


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
