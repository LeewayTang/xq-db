import hashlib
from dataclasses import dataclass
from pathlib import Path

import yaml

from .encoding import decode_bytes
from .ids import edition_id, slugify_title, work_id
from .parse import (
    ParsedSection,
    parse_daizhige_text,
    parse_wikisource_text,
)
from .simhash import simhash64


@dataclass(frozen=True)
class NormalizeResult:
    edition_id: str
    work_id: str
    title: str
    path: Path
    char_count: int
    sha256: str
    simhash: str
    sections: list


def _render_body(sections) -> str:
    blocks: list[str] = []
    for section in sections:
        marker = "#" * (section.level + 1)
        blocks.append(f"{marker} {section.title}")
        if section.lines:
            blocks.append("\n".join(section.lines))
    return "\n\n".join(blocks) + "\n"


def normalize_file(
    raw: Path,
    rel_path: str,
    source: str,
    corpus_dir: Path,
    *,
    work_suffix: str | None = None,
) -> NormalizeResult:
    data = raw.read_bytes()
    decoded = decode_bytes(data)
    title = Path(rel_path).stem
    if source == "wikisource":
        parsed = parse_wikisource_text(decoded.text, title)
    else:
        parsed = parse_daizhige_text(decoded.text, title)

    sections = list(parsed.sections)
    if parsed.front_matter:
        sections.insert(0, ParsedSection(
            title="卷首", level=1, lines=list(parsed.front_matter)))

    wid = work_id(title)
    if work_suffix:
        wid = f"{wid}-{work_suffix}"
    eid = edition_id(wid, source)
    sha = hashlib.sha256(data).hexdigest()
    body = _render_body(sections)
    char_count = sum(1 for ch in body if not ch.isspace())
    digest = simhash64(body)

    out_path = corpus_dir / source / (
        f"{slugify_title(title)}-"
        f"{hashlib.sha1(rel_path.encode('utf-8')).hexdigest()[:8]}.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    meta = {
        "id": eid,
        "work_id": wid,
        "title": title,
        "source": source,
        "source_path": rel_path,
        "encoding": decoded.encoding,
        "had_bom": decoded.had_bom,
        "char_count": char_count,
        "sha256": sha,
        "simhash": digest,
        "sections": len(sections),
    }
    header = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False)
    out_path.write_text(f"---\n{header}---\n\n{body}", encoding="utf-8")

    return NormalizeResult(
        edition_id=eid,
        work_id=wid,
        title=title,
        path=out_path,
        char_count=char_count,
        sha256=sha,
        simhash=digest,
        sections=sections,
    )
