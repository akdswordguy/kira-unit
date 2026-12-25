"""Runs the KIRA.UNIT agent inside a browser tab (Pyodide).

The `agent` package is used unchanged. Two things a browser cannot do are swapped out:

* Calling Ollama from Python. The page owns the model, so `ReplayLLM` answers from the
  replies collected so far and raises `NeedReply` when it runs out. The page gets that
  prompt, asks the model, and calls again with one more reply. The steps between two
  model calls are quick and repeatable, so replaying them is cheap.
* Starting pytest as a subprocess. `InProcess.run` runs it in this interpreter.

Every operation takes the whole run as JSON and returns it, so the page can kill a tab
worker that is stuck in an endless loop and carry on in a fresh one.
"""

from __future__ import annotations

import ast
import contextlib
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

HOME = Path(os.environ.setdefault("KIRA_UNIT_HOME", "/tmp/kira"))
SOURCE_ROOT = HOME / "code"

sys.dont_write_bytecode = True  # files are rewritten within the same second

from agent import pipeline, runner, session  # noqa: E402
from agent import state as st  # noqa: E402
from agent.config import Config, work_dir_for  # noqa: E402
from agent.io_utils import write_text  # noqa: E402
from agent.reporting import build_final_tests, build_report  # noqa: E402
from agent.requirements_doc import MODE_LINES, MODE_PROSE, parse_requirement_lines  # noqa: E402
from agent.session import Session, compose_description, module_filename  # noqa: E402


class NeedReply(BaseException):
    """The model has to answer this prompt first. Not an Exception, so the agent's own
    `except Exception` around optional model calls does not swallow it."""

    def __init__(self, system: str, user: str):
        super().__init__("model reply needed")
        self.system = system
        self.user = user


class ReplayLLM:
    replies: list[str] = []

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._next = 0

    def check(self) -> None:
        pass

    def chat(self, system: str, user: str) -> str:
        if self._next >= len(self.replies):
            raise NeedReply(system, user)
        self._next += 1
        return self.replies[self._next - 1]


def _forget_run_modules() -> None:
    """Drop modules imported from a run's folders, so the next run sees fresh code."""
    root = str(HOME)
    for name, mod in list(sys.modules.items()):
        origin = getattr(mod, "__file__", None) or ""
        if origin.startswith(root):
            del sys.modules[name]
    importlib.invalidate_caches()


class InProcess:
    """Stands in for the `subprocess` module in agent.runner."""

    TimeoutExpired = subprocess.TimeoutExpired

    @staticmethod
    def run(cmd: list[str], cwd: str, env: dict[str, str], **_: Any) -> SimpleNamespace:
        import coverage
        import pytest

        args = cmd[cmd.index("pytest") + 1:]
        module = next((a.split("=", 1)[1] for a in args if a.startswith("--cov=")), "")
        cov_file = next((a.split("json:", 1)[1] for a in args
                         if a.startswith("--cov-report=json:")), "")
        args = [a for a in args if not a.startswith("--cov")]
        args += ["--capture=sys", "-p", "no:faulthandler", f"--rootdir={cwd}"]

        old_path, old_cwd, old_env = list(sys.path), os.getcwd(), dict(os.environ)
        paths = [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]
        out = io.StringIO()
        cov = None
        _forget_run_modules()
        try:
            os.chdir(cwd)
            sys.path[:0] = paths
            if module and cov_file:
                sources = [str(Path(p) / f"{module}.py") for p in paths]
                cov = coverage.Coverage(data_file=None, include=sources, config_file=False)
                cov.start()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = int(pytest.main(args))
            if cov is not None:
                cov.stop()
                with contextlib.suppress(coverage.CoverageException), \
                        contextlib.redirect_stdout(out):
                    cov.json_report(outfile=cov_file)
        finally:
            if cov is not None:
                cov.stop()
            sys.path[:] = old_path
            os.chdir(old_cwd)
            os.environ.clear()
            os.environ.update(old_env)
            _forget_run_modules()
        return SimpleNamespace(returncode=code, stdout=out.getvalue(), stderr="")


pipeline.LLM = ReplayLLM
session.LLM = ReplayLLM
runner.subprocess = InProcess


# ------------------------------------------------------------------ files

def _write_source(form: dict[str, Any]) -> tuple[Path, list[str]]:
    """Put the submitted code and helper files on disk. Returns the source file and
    the import folders."""
    shutil.rmtree(SOURCE_ROOT, ignore_errors=True)
    fname = module_filename(form.get("filename", ""))
    source = write_text(SOURCE_ROOT / "main" / fname, form["code"].rstrip() + "\n")
    helpers = form.get("helpers") or []
    for h in helpers:
        write_text(SOURCE_ROOT / "helpers" / module_filename(h["name"]), h["text"])
    return source, [str(SOURCE_ROOT / "helpers")] if helpers else []


def _open(state: dict[str, Any]) -> Session:
    _write_source(state["form"])
    st.save(state)
    return Session(state["name"], None, state["host"])


# ------------------------------------------------------------------ operations

def functions_in(code: str) -> dict[str, Any]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {"error": f"{exc.msg} (line {exc.lineno})", "names": []}
    names = [n.name for n in tree.body
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
             and not n.name.startswith("_")]
    return {"error": "", "names": names}


def run(form: dict[str, Any], model: str, host: str, attempts: int,
        requirements: str = "") -> dict[str, Any]:
    found = functions_in(form["code"])
    if found["error"]:
        raise ValueError(f"Your code does not parse: {found['error']}.")
    if not found["names"]:
        raise ValueError("No public function or class found in your code.")
    source, extra = _write_source(form)
    name = source.stem
    shutil.rmtree(work_dir_for(name), ignore_errors=True)
    if requirements.strip():
        if not parse_requirement_lines(requirements):
            raise ValueError("No lines like \"REQ-001: ...\" found. Keep one requirement per line.")
        doc_text, mode = requirements.strip() + "\n", MODE_LINES
    else:
        doc_text = compose_description(form.get("func", ""), form.get("inputs", ""),
                                       form.get("output", ""), form.get("behaviour", ""),
                                       form.get("special", ""))
        mode = MODE_PROSE
    doc = write_text(HOME / "docs" / "description.md", doc_text)
    state = pipeline.run_pipeline(source, doc, Config(model=model, host=host,
                                                      max_attempts=attempts),
                                  name=name, on_step=LOG.append, mode=mode, import_paths=extra)
    state["form"] = form
    state["source"], state["requirements_doc"] = source.name, doc.name
    return {"state": state}


def decide(state: dict[str, Any], index: int, decision: str, code: str, kind: str,
           note: str) -> dict[str, Any]:
    sess = _open(state)
    stored = sess.decide(index, decision, code, kind, note)
    message = {"keep": "Kept.", "edit": "Edit saved and tests re-run.", "reject": "Rejected."}[stored]
    if stored == "edit":
        ran = sess.rebuild_and_run()
        if ran.startswith("The test file does not import"):
            message = ran
    return {"state": sess.state, "message": message}


def change(state: dict[str, Any], text: str, model: str, host: str) -> dict[str, Any]:
    sess = _open({**state, "model": model, "host": host})
    message, focus = sess.apply_changes(text)
    return {"state": sess.state, "message": message, "focus": focus}


OPS = {"functions_in": functions_in, "run": run, "decide": decide, "change": change}
LOG: list[str] = []


# ------------------------------------------------------------------ what the page shows

def view(state: dict[str, Any]) -> dict[str, Any]:
    """The run, ready to draw: no status logic is repeated in JavaScript."""
    matrix = st.case_matrix(state)
    warnings = state.get("requirement_warnings") or {}
    counts = st.listed_status_counts(state)
    index = {id(t): i for i, t in enumerate(state["tests"])}
    requirements = [{
        "id": e["id"], "text": e["text"], "status": e["status"],
        "warning": warnings.get(e["id"], ""),
        "tests": [index[id(t)] for t in e["tests"]],
        "cases": {k: ("none" if not row else
                      "fail" if any(t["outcome"] in ("failed", "error") for t in row) else "pass")
                  for k in st.CASE_KINDS for row in [matrix.get(e["id"], {}).get(k, [])]},
    } for e in st.requirement_status(state).values()]
    return {
        "module": state["module"], "model": state["model"], "created": state["created"],
        "source": state["requirements_source"],
        "collection_error": state.get("collection_error") or "",
        "counts": {"met": counts[st.STATUS_PASS], "failing": counts[st.STATUS_FAIL],
                   "uncovered": counts[st.STATUS_NOT_COVERED],
                   "total": len(state["requirements"])},
        "coverage": state.get("coverage_percent"),
        "requirements": requirements,
        "tests": [{
            "name": t["name"], "code": st.effective_code(t), "outcome": t["outcome"],
            "reqs": st.canonical_reqs(t["reqs"], state), "case": t.get("case") or "",
            "cases": st.cases_label(t), "output": t.get("longrepr") or "",
            "decision": t.get("decision") or "", "kind": t.get("failure_kind") or "",
            "note": t.get("note") or "", "rewritten": bool(t.get("rewritten")),
        } for t in state["tests"]],
    }


def call(request_json: str) -> str:
    """One request from the page: {op, args, replies}. Returns JSON with either `need`
    (a prompt to answer) or the result, plus the progress log so far."""
    request = json.loads(request_json)
    ReplayLLM.replies = request.get("replies") or []
    LOG.clear()
    try:
        result = OPS[request["op"]](**request["args"])
    except NeedReply as need:
        result = {"need": {"system": need.system, "user": need.user}}
    except Exception as exc:
        result = {"error": str(exc) or type(exc).__name__}
    if "state" in result:
        state = result["state"]
        result["view"] = view(state)
        result["files"] = {"report": build_report(state), "tests": build_final_tests(state)}
    result["log"] = list(LOG)
    return json.dumps(result)
