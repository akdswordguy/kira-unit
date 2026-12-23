"""Run generated tests under pytest + pytest-cov and read the results back."""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .conftest_template import CONFTEST
from .config import utf8_env
from .io_utils import read_json, read_jsonl, write_text

TEST_FILENAME = "generated_tests.py"


@dataclass
class TestResult:
    name: str
    nodeid: str
    outcome: str  # passed | failed | skipped | error
    reqs: list[str] = field(default_factory=list)
    longrepr: str = ""
    case: str = ""
    params_total: int = 0   # parametrized cases run; 0 for a plain test
    params_failed: int = 0


@dataclass
class RunOutcome:
    results: list[TestResult]
    collection_error: str
    coverage_percent: float | None
    missing_lines: list[int]
    stdout: str
    returncode: int

    @property
    def ok(self) -> bool:
        """True when the file imported and collected, whatever the tests said."""
        return not self.collection_error and bool(self.results)


def write_harness(work_dir: Path, src_dir: Path, test_code: str) -> Path:
    work_dir.mkdir(parents=True, exist_ok=True)
    write_text(work_dir / "conftest.py", CONFTEST.format(src_dir=str(src_dir)))
    return write_text(work_dir / TEST_FILENAME, test_code)


def run_pytest(work_dir: Path, src_dir: Path, module: str, timeout: int = 300) -> RunOutcome:
    cov_json = work_dir / "coverage.json"
    for stale in (cov_json, work_dir / "results.jsonl"):
        stale.unlink(missing_ok=True)

    cmd = [
        sys.executable, "-m", "pytest", TEST_FILENAME,
        "-q", "--no-header", "-p", "no:cacheprovider",
        f"--cov={module}",
        f"--cov-report=json:{cov_json.name}",
        "--cov-report=",
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(work_dir),
        env=utf8_env([str(src_dir)]),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    stdout = (proc.stdout or "") + (proc.stderr or "")

    rows = read_jsonl(work_dir / "results.jsonl")
    collection_error = ""
    phases: dict[str, list[dict]] = {}
    for row in rows:
        if row.get("kind") == "collect":
            collection_error = row.get("longrepr") or "collection failed"
            continue
        phases.setdefault(row["nodeid"], []).append(row)

    # One outcome per pytest item (a parametrized test has one item per case) ...
    items: list[dict] = []
    for nodeid, group in phases.items():
        reqs: list[str] = []
        for g in group:
            for r in g.get("reqs", []):
                if r not in reqs:
                    reqs.append(r)
        bad = [g for g in group if g["outcome"] == "failed"]
        skipped = [g for g in group if g["outcome"] == "skipped"]
        if bad:
            setup_failed = any(g["when"] == "setup" for g in bad)
            outcome = "error" if setup_failed else "failed"
            longrepr = bad[0].get("longrepr", "")
        elif skipped:
            outcome, longrepr = "skipped", skipped[0].get("longrepr", "")
        else:
            outcome, longrepr = "passed", ""
        first = group[0]
        items.append({
            "func": first.get("func") or first.get("name") or nodeid.rsplit("::", 1)[-1],
            "nodeid": nodeid.split("[", 1)[0],
            "param": first.get("param", ""),
            "case": first.get("case", ""),
            "reqs": reqs, "outcome": outcome, "longrepr": longrepr,
        })

    # ... folded back into one result per test function, which is what the
    # reviewer sees and what the requirements are mapped from.
    by_func: dict[str, list[dict]] = {}
    for it in items:
        by_func.setdefault(it["func"], []).append(it)
    results: list[TestResult] = []
    for func, group in by_func.items():
        outcomes = [g["outcome"] for g in group]
        if "failed" in outcomes:
            outcome = "failed"
        elif "error" in outcomes:
            outcome = "error"
        elif all(o == "skipped" for o in outcomes):
            outcome = "skipped"
        else:
            outcome = "passed"
        param = any(g["param"] for g in group)
        bad = [g for g in group if g["outcome"] in ("failed", "error")]
        if param:
            longrepr = "\n\n".join(f"--- case [{g['param']}] ---\n{g['longrepr']}" for g in bad)
        else:
            longrepr = bad[0]["longrepr"] if bad else (group[0]["longrepr"] if outcome == "skipped" else "")
        reqs: list[str] = []
        for g in group:
            for r in g["reqs"]:
                if r not in reqs:
                    reqs.append(r)
        results.append(TestResult(
            name=func, nodeid=group[0]["nodeid"], outcome=outcome, reqs=reqs,
            longrepr=longrepr, case=group[0]["case"],
            params_total=len(group) if param else 0,
            params_failed=len(bad) if param else 0))
    results.sort(key=lambda r: r.name)

    if not results and not collection_error and proc.returncode not in (0, 1):
        collection_error = stdout.strip()[-4000:] or f"pytest exited {proc.returncode}"

    percent, missing = _read_coverage(cov_json)
    return RunOutcome(
        results=results,
        collection_error=collection_error,
        coverage_percent=percent,
        missing_lines=missing,
        stdout=stdout,
        returncode=proc.returncode,
    )


def _read_coverage(cov_json: Path) -> tuple[float | None, list[int]]:
    if not cov_json.exists():
        return None, []
    try:
        data = read_json(cov_json)
    except Exception:
        return None, []
    totals = data.get("totals") or {}
    percent = totals.get("percent_covered")
    missing: list[int] = []
    for info in (data.get("files") or {}).values():
        missing.extend((info.get("missing_lines") or []))
    return (round(float(percent), 1) if percent is not None else None), sorted(set(missing))


def collect_only(work_dir: Path, src_dir: Path, timeout: int = 120) -> tuple[bool, str]:
    """Cheap syntax/import gate before a full run."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", TEST_FILENAME, "--collect-only", "-q",
         "--no-header", "-p", "no:cacheprovider"],
        cwd=str(work_dir),
        env=utf8_env([str(src_dir)]),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if proc.returncode == 0:
        return True, ""
    return False, ((proc.stdout or "") + (proc.stderr or "")).strip()[-4000:]
