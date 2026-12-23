"""The `run` half: requirements -> tests -> pytest -> mapped results."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import state as st
from .config import Config, work_dir_for
from .generator import generate_tests
from .llm import LLM
from .reporting import build_report
from .io_utils import read_text, write_json, write_text
from .config import report_dir_for
from .requirements_doc import (MODE_AUTO, SOURCE_PROSE, as_document,
                               check_against_description, load_requirements)
from .runner import run_pytest, write_harness
from .signatures import extract_surface, helper_surface, public_names
from .testfile import parse_test_file


def run_pipeline(source: str | Path, req_doc: str | Path, cfg: Config,
                 name: str | None = None, on_step=print,
                 mode: str = MODE_AUTO,
                 import_paths: list[str | Path] | None = None) -> dict[str, Any]:
    source = Path(source).resolve()
    req_doc = Path(req_doc).resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Source file not found: {source}")
    if not req_doc.is_file():
        raise FileNotFoundError(f"Requirements file not found: {req_doc}")

    name = name or source.stem
    module = source.stem
    src_dir = source.parent
    work_dir = work_dir_for(name)

    on_step(f"[1/5] Reading the public API of {source.name} (signatures only)")
    surface = extract_surface(source)
    names = public_names(source)
    on_step(f"      exposed: {', '.join(names)}")
    extra = [str(Path(p).resolve()) for p in (import_paths or []) if str(p).strip()]
    helpers, helper_mods = helper_surface(source, [src_dir, *extra])
    if helpers:
        surface += ("\n# Functions it uses from other files (signatures only):\n" + helpers)
        on_step(f"      uses code from other files: {', '.join(helper_mods)}")
    write_json(work_dir / "import_paths.json", extra)

    llm_box: list[LLM] = []

    def get_llm() -> LLM:
        if not llm_box:
            llm = LLM(cfg)
            llm.check()
            llm_box.append(llm)
        return llm_box[0]

    on_step(f"[2/5] Reading requirements from {req_doc.name}")
    warnings: dict[str, str] = {}
    reqs, req_source = load_requirements(req_doc, surface, get_llm, mode=mode)
    if req_source == SOURCE_PROSE:
        extracted_path = write_text(work_dir / "requirements_extracted.md",
                                    as_document(reqs, req_doc.name))
        on_step(f"      plain-English description; {cfg.model} extracted "
                f"{len(reqs)} requirements:")
        for r in reqs:
            on_step(f"        {r}")
        on_step(f"      saved to {extracted_path}")
        on_step("      checking them against your description")
        warnings = check_against_description(get_llm(), reqs, read_text(req_doc))
        if warnings:
            on_step(f"      ⚠ {len(warnings)} may not match your description:")
            for rid, why in warnings.items():
                on_step(f"        {rid}: {why}")
        else:
            on_step("      they match the description")
    else:
        on_step(f"      {len(reqs)} requirements: {', '.join(r.id for r in reqs)}")

    on_step(f"[3/5] Asking {cfg.model} for tests")
    llm = get_llm()
    gen = generate_tests(llm, cfg, reqs, surface, module, names[0],
                         work_dir, src_dir, on_step=on_step)
    parsed = parse_test_file(gen.code)
    on_step(f"      {len(parsed.blocks)} tests written in {gen.attempts} attempt(s)")

    on_step("[4/5] Running pytest with coverage")
    write_harness(work_dir, src_dir, gen.code)
    outcome = run_pytest(work_dir, src_dir, module)
    if outcome.collection_error:
        on_step("      the test file still does not import after "
                f"{cfg.max_attempts} attempts; see {work_dir / 'generated_tests.py'}")

    by_name = {r.name: r for r in outcome.results}
    tests: list[dict[str, Any]] = []
    for block in parsed.blocks:
        res = by_name.get(block.name)
        tests.append(st.new_test_record(
            name=block.name,
            nodeid=res.nodeid if res else f"generated_tests.py::{block.name}",
            code=block.code,
            reqs=list(dict.fromkeys(
                st.canonical_id(x, [r.id for r in reqs])
                for x in (block.reqs or (res.reqs if res else [])))),
            outcome=res.outcome if res else "error",
            longrepr=(res.longrepr if res else outcome.collection_error),
            case=block.case or (res.case if res else ""),
            params_total=res.params_total if res else 0,
            params_failed=res.params_failed if res else 0,
        ))

    state: dict[str, Any] = {
        "name": name,
        "source": str(source),
        "requirements_doc": str(req_doc),
        "module": module,
        "src_dir": str(src_dir),
        "work_dir": str(work_dir),
        "model": cfg.model,
        "host": cfg.host,
        "created": st.now(),
        "surface": surface,
        "helper_modules": helper_mods,
        "import_paths": extra,
        "preamble": parsed.preamble,
        "requirements": [{"id": r.id, "text": r.text} for r in reqs],
        "requirements_source": req_source,
        "requirement_warnings": warnings,
        "requirements_doc_text": read_text(req_doc) if req_source == SOURCE_PROSE else "",
        "tests": tests,
        "coverage_percent": outcome.coverage_percent,
        "missing_lines": outcome.missing_lines,
        "collection_error": outcome.collection_error,
        "generation_log": gen.log,
        "pytest_stdout": outcome.stdout[-8000:],
    }
    st.save(state)

    on_step("[5/5] Mapping results to requirements")
    report_dir = report_dir_for(name)
    if req_source == SOURCE_PROSE:
        write_text(report_dir / "requirements_extracted.md", as_document(reqs, req_doc.name))
    report_path = write_text(report_dir / "report.md", build_report(state))
    on_step(f"      draft report: {report_path}")
    return state


def summarise(state: dict[str, Any]) -> str:
    statuses = st.requirement_status(state)
    width = max([len(e["id"]) for e in statuses.values()] + [11])
    lines = ["", "Requirement status", "-" * (width + 46)]
    for entry in statuses.values():
        tests = ", ".join(t["name"] for t in entry["tests"]) or "-"
        lines.append(f"  {entry['id']:<{width}}  {entry['status']:<12}  {tests}")
    cov = state.get("coverage_percent")
    lines.append("-" * (width + 46))
    passed = sum(1 for t in state["tests"] if t["outcome"] == "passed")
    failed = sum(1 for t in state["tests"] if t["outcome"] in ("failed", "error"))
    lines.append(f"  tests: {passed} passed, {failed} failed/error, "
                 f"{len(state['tests'])} total")
    lines.append(f"  coverage: {cov}%" if cov is not None else "  coverage: not measured")
    untagged = st.untagged_tests(state)
    if untagged:
        lines.append("  untagged tests: " + ", ".join(t["name"] for t in untagged))
    return "\n".join(lines)
