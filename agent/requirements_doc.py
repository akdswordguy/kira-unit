"""Turn a requirements document into (id, text) pairs.

Two kinds of document are accepted:

1. Plain English. Paragraphs that describe what the function does, the way a
   person would explain it. The model reads the prose and writes it out as a
   numbered list of testable requirements (REQ-001, REQ-002, ...). That list is
   saved next to the run and shown in the report, so a human can check that
   nothing was invented or dropped.

2. Requirement lines, for anyone who already has them:
       REQ-001: An empty list returns 0.
       - REQ-002 - The total is the sum of all prices.
       * SR-12: ...
   Markdown bullets, bold markers and heading hashes are tolerated. These are
   used as written; the model is not involved.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .io_utils import read_text

_LINE = re.compile(
    r"""^\s*
        (?:[#>*\-+]\s*)*                 # markdown bullet / heading noise
        (?:\d+[.)]\s*)?                  # "1." or "1)" list numbering
        \**\s*
        (?P<id>[A-Za-z][A-Za-z0-9_]*-\d+)
        \s*\**
        \s*[:\u2013\u2014-]\s*
        (?P<text>\S.*?)
        \s*$
    """,
    re.VERBOSE,
)

SOURCE_LINES = "requirement lines"
SOURCE_PROSE = "plain English"

MODE_AUTO = "auto"
MODE_LINES = "lines"
MODE_PROSE = "prose"


@dataclass(frozen=True)
class Requirement:
    id: str
    text: str
    line_no: int

    def __str__(self) -> str:
        return f"{self.id}: {self.text}"


def parse_requirement_lines(raw: str) -> list[Requirement]:
    """Every `ID-nnn: text` line in `raw`, first occurrence of each ID wins."""
    found: list[Requirement] = []
    seen: set[str] = set()
    for i, line in enumerate(raw.splitlines(), start=1):
        m = _LINE.match(line)
        if not m:
            continue
        rid = m.group("id").upper()
        if rid in seen:
            continue
        seen.add(rid)
        text = m.group("text").strip().rstrip("*").strip()
        found.append(Requirement(id=rid, text=text, line_no=i))
    return found


def parse_requirements(path: str | Path) -> list[Requirement]:
    """Requirement lines only. Raises if the document has none."""
    found = parse_requirement_lines(read_text(path))
    if not found:
        raise ValueError(
            f"No requirement lines found in {path}. "
            'Expected one per line, like "REQ-001: An empty list returns 0."'
        )
    return found


def extract_requirements(llm, doc_text: str, surface: str) -> list[Requirement]:
    """Ask the model to turn a plain-English description into numbered requirements.

    The model's own IDs are thrown away and the list is renumbered REQ-001,
    REQ-002, ... in the order it wrote them, so the IDs are always clean.
    """
    from .prompts import EXTRACT, EXTRACT_SYSTEM

    reply = llm.chat(EXTRACT_SYSTEM, EXTRACT.format(description=doc_text.strip(),
                                                    surface=surface))
    raw = parse_requirement_lines(reply)
    if not raw:
        raise ValueError(
            "The model did not return any requirements from the description. "
            "Try rewording the document, or write it as REQ-001: ... lines."
        )
    return [Requirement(id=f"REQ-{i:03d}", text=r.text, line_no=0)
            for i, r in enumerate(raw, start=1)]


def load_requirements(path: str | Path, surface: str, get_llm,
                      mode: str = MODE_AUTO) -> tuple[list[Requirement], str]:
    """Read a requirements document in whichever form it is written.

    Returns the requirements and where they came from (SOURCE_LINES or
    SOURCE_PROSE). `get_llm` is only called when the model is needed.

    In auto mode a document that contains at least one `ID-nnn:` line is
    treated as requirement lines; anything else is plain English.
    """
    raw = read_text(path)
    if not raw.strip():
        raise ValueError(f"The requirements document {path} is empty.")

    if mode != MODE_PROSE:
        lines = parse_requirement_lines(raw)
        if lines:
            return lines, SOURCE_LINES
        if mode == MODE_LINES:
            raise ValueError(
                f"No requirement lines found in {path}. "
                'Expected one per line, like "REQ-001: An empty list returns 0."'
            )

    return extract_requirements(get_llm(), raw, surface), SOURCE_PROSE


def as_prompt_block(reqs: list[Requirement]) -> str:
    return "\n".join(f"{r.id}: {r.text}" for r in reqs)


def as_document(reqs: list[Requirement], origin: str) -> str:
    """The extracted list as a requirements file that `run` accepts directly."""
    head = [
        f"<!-- Requirements extracted by the model from {origin}.",
        "     Check them against the description. To correct one, edit this file and",
        "     pass it to `python -m agent run` instead of the original. -->",
        "",
    ]
    return "\n".join(head + [str(r) for r in reqs]) + "\n"


_ABSOLUTES = ("regardless", "always", "never", "in all cases", "in every case", "no matter")


def check_against_description(llm, reqs: list[Requirement], description: str) -> dict[str, str]:
    """Requirements that may add or drop a rule, with the reason: {id: reason}.

    Two checks. A plain word check: an absolute like "regardless" or "always"
    that the description never uses. Then the model reads both side by side.
    """
    from .prompts import EXTRACT_SYSTEM, VERIFY

    known = {r.id for r in reqs}
    desc_low = description.lower()
    warnings: dict[str, str] = {}
    for r in reqs:
        for word in _ABSOLUTES:
            if word in r.text.lower() and word not in desc_low:
                warnings[r.id] = (f'uses "{word}", a word your description does not use. '
                                  f'Check it says what you meant.')
                break
    if llm is not None:
        try:
            reply = llm.chat(EXTRACT_SYSTEM, VERIFY.format(description=description.strip(),
                                                           requirements=as_prompt_block(reqs)))
        except Exception:
            reply = ""
        for found in parse_requirement_lines(reply):
            rid = found.id
            if rid not in known:
                m = re.match(r"^([A-Z][A-Z0-9_]*)-0*(\d+)$", rid)
                if m:
                    rid = next((k for k in known if k.startswith(m.group(1) + "-")
                                and int(k.split("-")[-1]) == int(m.group(2))), rid)
            if rid in known and rid not in warnings:
                warnings[rid] = found.text
    return warnings
