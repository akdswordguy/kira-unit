"""The run record shared between `agent run` and `agent review`."""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path
from typing import Any

from .config import WORK_ROOT, work_dir_for
from .io_utils import read_json, write_json

STATE_FILENAME = "state.json"

DECISIONS = ("keep", "edit", "reject")
FAILURE_KINDS = ("code bug", "wrong test", "unclear requirement")
UNCLASSIFIED = "not classified"

CASE_KINDS = ("typical", "boundary", "edge", "invalid")

STATUS_PASS = "pass"
STATUS_FAIL = "fail"
STATUS_NOT_COVERED = "not covered"


def now() -> str:
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def state_path(name: str) -> Path:
    return work_dir_for(name) / STATE_FILENAME


def save(state: dict[str, Any]) -> Path:
    state["updated"] = now()
    return write_json(state_path(state["name"]), state)


def load(name: str) -> dict[str, Any]:
    p = state_path(name)
    if not p.exists():
        raise FileNotFoundError(
            f"No run found for '{name}'. Run `python -m agent run <source.py> <requirements.md>` first."
        )
    return read_json(p)


def list_runs() -> list[tuple[str, str]]:
    """(name, updated) for every stored run, newest first."""
    if not WORK_ROOT.exists():
        return []
    runs = []
    for child in WORK_ROOT.iterdir():
        p = child / STATE_FILENAME
        if p.is_file():
            try:
                runs.append((child.name, read_json(p).get("updated", "")))
            except Exception:
                continue
    return sorted(runs, key=lambda t: t[1], reverse=True)


def latest_run() -> str:
    runs = list_runs()
    if not runs:
        raise FileNotFoundError(
            "No runs found. Run `python -m agent run <source.py> <requirements.md>` first."
        )
    return runs[0][0]


def new_test_record(name: str, nodeid: str, code: str, reqs: list[str],
                    outcome: str, longrepr: str, case: str = "",
                    params_total: int = 0, params_failed: int = 0) -> dict[str, Any]:
    return {
        "case": case,
        "params_total": params_total,
        "params_failed": params_failed,
        "name": name,
        "nodeid": nodeid,
        "code": code,
        "edited_code": "",
        "reqs": reqs,
        "outcome": outcome,
        "longrepr": longrepr,
        "decision": "",
        "note": "",
        "failure_kind": "",
        "rewritten": False,
    }


def effective_code(test: dict[str, Any]) -> str:
    return (test.get("edited_code") or "").strip() or test["code"]


def approved_tests(state: dict[str, Any]) -> list[dict[str, Any]]:
    return [t for t in state["tests"] if t.get("decision") in ("keep", "edit")]


def counts_as_evidence(test: dict[str, Any]) -> bool:
    """Whether a test still speaks for its requirement.

    A rejected test normally stops counting -- the reviewer threw it out. The
    exception is one rejected after being classified a code bug: the test was
    right and the code is wrong, so the requirement must stay marked failing
    even though the test will not be exported.
    """
    if test.get("decision") != "reject":
        return True
    return test.get("failure_kind") == "code bug"


_ID = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)-0*(\d+)$")


def canonical_id(rid: str, known: list[str] | set[str]) -> str:
    """Map a tag onto a listed requirement ID: REQ-10 -> REQ-010, req-3 -> REQ-003.

    Models often drop leading zeros or change case. Anything that still matches
    no listed ID is returned upper-cased, as written.
    """
    rid = (rid or "").strip().upper()
    if rid in known:
        return rid
    m = _ID.match(rid)
    if m:
        prefix, num = m.group(1), int(m.group(2))
        for k in known:
            km = _ID.match(k)
            if km and km.group(1).upper() == prefix and int(km.group(2)) == num:
                return k
    return rid


def canonical_reqs(reqs: list[str], state: dict[str, Any]) -> list[str]:
    known = [r["id"] for r in state["requirements"]]
    out: list[str] = []
    for rid in reqs or []:
        c = canonical_id(rid, known)
        if c not in out:
            out.append(c)
    return out


def listed_status_counts(state: dict[str, Any]) -> dict[str, int]:
    """Pass / fail / not covered, over the listed requirements only, so the three
    always add up to the number of requirements."""
    statuses = requirement_status(state)
    counts = {STATUS_PASS: 0, STATUS_FAIL: 0, STATUS_NOT_COVERED: 0}
    for r in state["requirements"]:
        counts[statuses[r["id"]]["status"]] += 1
    return counts


def requirement_status(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Per requirement: status plus the tests that touch it."""
    out: dict[str, dict[str, Any]] = {}
    for req in state["requirements"]:
        out[req["id"]] = {"id": req["id"], "text": req["text"],
                          "status": STATUS_NOT_COVERED, "tests": []}

    for test in state["tests"]:
        if not counts_as_evidence(test):
            continue
        for rid in canonical_reqs(test.get("reqs", []), state):
            if rid not in out:
                out[rid] = {"id": rid, "text": "(not in the requirements list)",
                            "status": STATUS_NOT_COVERED, "tests": []}
            out[rid]["tests"].append(test)

    for entry in out.values():
        if not entry["tests"]:
            entry["status"] = STATUS_NOT_COVERED
        elif any(t["outcome"] in ("failed", "error") for t in entry["tests"]):
            entry["status"] = STATUS_FAIL
        elif all(t["outcome"] == "passed" for t in entry["tests"]):
            entry["status"] = STATUS_PASS
        else:
            entry["status"] = STATUS_NOT_COVERED
    return out


def untagged_tests(state: dict[str, Any]) -> list[dict[str, Any]]:
    return [t for t in state["tests"] if not t.get("reqs")]


def case_matrix(state: dict[str, Any]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Per requirement, per kind of case: the tests that still count as evidence."""
    out: dict[str, dict[str, list[dict[str, Any]]]] = {
        r["id"]: {k: [] for k in CASE_KINDS} for r in state["requirements"]}
    for test in state["tests"]:
        if not counts_as_evidence(test):
            continue
        kind = test.get("case") or ""
        for rid in canonical_reqs(test.get("reqs", []), state):
            row = out.setdefault(rid, {k: [] for k in CASE_KINDS})
            row.setdefault(kind or "untagged", []).append(test)
    return out


def case_cell(tests: list[dict[str, Any]]) -> str:
    """'✔ 2' when every test passes, '✖ 1 of 2' when some fail, '—' when none."""
    if not tests:
        return "—"
    bad = sum(1 for t in tests if t["outcome"] in ("failed", "error"))
    return f"✖ {bad} of {len(tests)}" if bad else f"✔ {len(tests)}"


def cases_label(test: dict[str, Any]) -> str:
    total = test.get("params_total") or 0
    if not total:
        return ""
    return f"{total - (test.get('params_failed') or 0)}/{total} cases"
