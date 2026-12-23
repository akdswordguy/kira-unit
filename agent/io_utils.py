"""Every file touch in this package goes through here, so the encoding is
never left to the Windows cp1252 default."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import ENCODING


def read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding=ENCODING)


def write_text(path: str | Path, text: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding=ENCODING, newline="\n")
    return p


def read_json(path: str | Path) -> Any:
    return json.loads(read_text(path))


def write_json(path: str | Path, data: Any) -> Path:
    return write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def read_jsonl(path: str | Path) -> list[Any]:
    p = Path(path)
    if not p.exists():
        return []
    rows = []
    for line in read_text(p).splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows
