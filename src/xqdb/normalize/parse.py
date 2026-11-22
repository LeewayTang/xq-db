import re
from dataclasses import dataclass, field

HEADING = re.compile(r"^==+\s*(.+?)\s*==+$")

JUAN = re.compile(
    r"^卷(?:[之第]?[一二三四五六七八九十百千0-9]+|[上中下首末])")
NUMERAL = r"[一二三四五六七八九十百千0-9]+"
HUI = re.compile(rf"^第{NUMERAL}[回卷章节篇]")
SENTENCE_PUNCT = re.compile(r"[。！？；，]")

MIN_BODY_CHARS = 12


@dataclass
class ParsedSection:
    title: str
    level: int
    lines: list[str] = field(default_factory=list)


@dataclass
class ParsedWork:
    title: str
    front_matter: list[str]
    sections: list[ParsedSection]


def strip_indent(line: str) -> str:
    return line.lstrip("　 \t")


def classify_heading(line: str) -> tuple[str, str] | None:
    """Return (kind, title) when a line is an explicit section marker.

    Covers the markers used by the daizhige corpus: 卷 volumes, 第X回
    chapters, and ○/◎/◇ entry markers. Lines that look like prose are
    rejected so that bullet-style ○ markers do not become headings.
    """
    if not line:
        return None

    if line[0] == "◇":
        return ("diamond", line[1:].strip())

    if JUAN.match(line) and len(line) <= 40:
        return ("juan", line)

    match = HUI.match(line)
    if match and len(line) <= 60:
        rest = line[match.end():]
        if not rest or rest[0].isspace():
            return ("hui", line)

    if line[0] in "○◎":
        title = line[1:].strip()
        if 0 < len(title) <= 30 and not SENTENCE_PUNCT.search(title):
            return ("circle", title)

    return None


def _effective_chars(lines: list[str]) -> int:
    return sum(len(line.strip()) for line in lines)


def parse_daizhige_text(text: str, fallback_title: str) -> ParsedWork:
    """Split on explicit markers, with a body check to reject TOC entries.

    A candidate is buffered until the next candidate (or EOF). It becomes
    a section only when it is a 卷/◇ marker or the buffered body has at
    least MIN_BODY_CHARS non-space characters. Otherwise the marker line
    is kept as ordinary text, so a table of contents does not turn into
    hundreds of empty sections.
    """
    lines = [strip_indent(raw).rstrip() for raw in text.splitlines()]
    candidates = [classify_heading(line) for line in lines]

    front_matter: list[str] = []
    sections: list[ParsedSection] = []
    pending: tuple[str, str, str, int] | None = None
    buffer: list[str] = []
    blank_pending = False
    juan_seen = False

    def flush() -> None:
        nonlocal pending, buffer
        if pending is None:
            return
        kind, title, raw, level = pending
        body = list(buffer)
        accepted = kind in ("juan", "diamond") or (
            _effective_chars(body) >= MIN_BODY_CHARS)
        if accepted:
            sections.append(
                ParsedSection(title=title, level=level, lines=body))
        else:
            target = sections[-1].lines if sections else front_matter
            target.append(raw)
            target.extend(body)
        pending = None
        buffer = []

    for line, heading in zip(lines, candidates):
        if not line:
            blank_pending = True
            continue

        if heading is not None:
            flush()
            kind, title = heading
            level = 1 if kind == "juan" else (2 if juan_seen else 1)
            if kind == "juan":
                juan_seen = True
            pending = (kind, title or fallback_title, line, level)
            blank_pending = False
            continue

        if pending is None:
            front_matter.append(line)
        else:
            if blank_pending and buffer:
                buffer.append("")
            buffer.append(line)
        blank_pending = False

    flush()

    if not sections:
        body = list(front_matter)
        front_matter = []
        sections = [ParsedSection(title=fallback_title, level=1, lines=body)]

    return ParsedWork(
        title=fallback_title,
        front_matter=front_matter,
        sections=sections,
    )


def parse_wikisource_text(text: str, fallback_title: str) -> ParsedWork:
    front_matter: list[str] = []
    sections: list[ParsedSection] = []
    current: ParsedSection | None = None
    blank_pending = False

    for raw in text.splitlines():
        line = raw.strip()
        heading = HEADING.match(line)
        if heading:
            current = ParsedSection(title=heading.group(1), level=1)
            sections.append(current)
            blank_pending = False
            continue

        if not line:
            blank_pending = True
            continue

        if current is None:
            front_matter.append(line)
        else:
            if blank_pending and current.lines:
                current.lines.append("")
            current.lines.append(line)
        blank_pending = False

    if not sections:
        return parse_daizhige_text(text, fallback_title)

    return ParsedWork(
        title=fallback_title,
        front_matter=front_matter,
        sections=sections,
    )
