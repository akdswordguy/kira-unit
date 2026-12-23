"""Split a generated test module into a preamble plus one block per test."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

_REQ_CALL = re.compile(r"""req\(\s*["']([^"']+)["']""")
_CASE_CALL = re.compile(r"""\bcase\(\s*["']([^"']+)["']""")


@dataclass
class TestBlock:
    name: str
    code: str
    reqs: list[str] = field(default_factory=list)
    case: str = ""


@dataclass
class ParsedTestFile:
    preamble: str
    blocks: list[TestBlock] = field(default_factory=list)

    def render(self, blocks: list[TestBlock] | None = None) -> str:
        chosen = self.blocks if blocks is None else blocks
        parts = [self.preamble.rstrip()] if self.preamble.strip() else []
        parts += [b.code.rstrip() for b in chosen]
        return "\n\n\n".join(parts).rstrip() + "\n"


def _reqs_of(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    reqs: list[str] = []
    for dec in node.decorator_list:
        text = ast.unparse(dec)
        if ".req(" in text or text.startswith("req("):
            for rid in _REQ_CALL.findall(text):
                if rid.upper() not in reqs:
                    reqs.append(rid.upper())
    return reqs


def _case_of(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    for dec in node.decorator_list:
        found = _CASE_CALL.findall(ast.unparse(dec))
        if found:
            return found[0].lower()
    return ""


def case_of(code: str) -> str:
    found = _CASE_CALL.findall(code)
    return found[0].lower() if found else ""


def parse_test_file(source: str) -> ParsedTestFile:
    tree = ast.parse(source)
    lines = source.splitlines()

    blocks: list[TestBlock] = []
    test_spans: list[tuple[int, int]] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not node.name.startswith("test"):
            continue
        start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
        end = node.end_lineno or node.lineno
        code = "\n".join(lines[start:end]).rstrip()
        blocks.append(TestBlock(name=node.name, code=code, reqs=_reqs_of(node),
                                case=_case_of(node)))
        test_spans.append((start, end))

    keep = [True] * len(lines)
    for start, end in test_spans:
        for i in range(start, min(end, len(lines))):
            keep[i] = False
    preamble = "\n".join(ln for ln, k in zip(lines, keep) if k).strip()
    return ParsedTestFile(preamble=preamble + "\n" if preamble else "", blocks=blocks)


def tag_of(code: str) -> list[str]:
    return [m.upper() for m in _REQ_CALL.findall(code)]
