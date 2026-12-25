"""One run under review: verdicts, edits, re-runs and requested changes.

No UI code here. The Gradio app and the web version both drive this class.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import state as st
from .config import Config, work_dir_for
from .generator import ask_for_changes
from .llm import LLM
from .runner import run_pytest, write_harness
from .testfile import ParsedTestFile, TestBlock, case_of, parse_test_file, tag_of

OUTCOME_LABEL = {"passed": "PASS", "failed": "FAIL", "error": "ERROR", "skipped": "SKIP"}


def module_filename(name: str) -> str:
    stem = Path((name or "").strip() or "my_code.py").stem
    stem = re.sub(r"\W", "_", stem) or "my_code"
    if stem[0].isdigit():
        stem = "m_" + stem
    return stem + ".py"


def compose_description(func: str, inputs: str, output: str, behaviour: str,
                        special: str) -> str:
    """The four description boxes as one plain-English document."""
    parts = [f"# `{func}`" if func else "# The code under test"]
    for title, body in (("Inputs", inputs), ("Output", output),
                        ("What it should do", behaviour),
                        ("Special cases and errors", special)):
        if (body or "").strip():
            parts += ["", f"## {title}", body.strip()]
    return "\n".join(parts) + "\n"


class Session:
    """Everything the UI mutates, kept in one place."""

    def __init__(self, name: str, model: str | None, host: str):
        self.state = st.load(name)
        self.cfg = Config(model=model or self.state.get("model"), host=host)
        self._llm: LLM | None = None

    @property
    def tests(self) -> list[dict[str, Any]]:
        return self.state["tests"]

    @property
    def llm(self) -> LLM:
        if self._llm is None:
            self._llm = LLM(self.cfg)
            self._llm.check()
        return self._llm

    def save(self) -> None:
        st.save(self.state)

    def req_text(self, rid: str) -> str:
        for r in self.state["requirements"]:
            if r["id"] == rid:
                return r["text"]
        return "(not found in the requirements document)"

    def choices(self) -> list[tuple[str, int]]:
        out = []
        for i, t in enumerate(self.tests):
            mark = {"keep": "[keep]", "edit": "[edit]", "reject": "[reject]"}.get(
                t.get("decision") or "", "[ ? ]")
            reqs = ",".join(t["reqs"]) or "untagged"
            out.append((f"{mark} {OUTCOME_LABEL.get(t['outcome'], t['outcome'])}  "
                        f"{t['name']}  ({reqs})", i))
        return out

    def progress(self) -> str:
        done = sum(1 for t in self.tests if t.get("decision"))
        approved = len(st.approved_tests(self.state))
        rejected = sum(1 for t in self.tests if t.get("decision") == "reject")
        cov = self.state.get("coverage_percent")
        statuses = st.requirement_status(self.state)
        not_covered = [e["id"] for e in statuses.values() if e["status"] == st.STATUS_NOT_COVERED]
        bits = [
            f"**Run:** `{self.state['name']}`  |  **Source:** `{Path(self.state['source']).name}`"
            f"  |  **Model:** `{self.cfg.model}`",
            f"**Reviewed:** {done}/{len(self.tests)}  |  **Approved:** {approved}"
            f"  |  **Rejected:** {rejected}"
            f"  |  **Coverage:** {cov if cov is not None else 'n/a'}%",
        ]
        if not_covered:
            bits.append(f"**Not covered:** {', '.join(not_covered)}")
        if self.state.get("requirements_source") == "plain English":
            bits.append("_The requirements below were extracted by the model from a "
                        "plain-English description. Check them before trusting any result._")
        return "\n\n".join(bits)

    def requirement_table(self) -> list[list[str]]:
        statuses = st.requirement_status(self.state)
        return [[e["id"], e["status"], e["text"],
                 ", ".join(t["name"] for t in e["tests"]) or "-"]
                for e in statuses.values()]

    def rebuild_and_run(self) -> str:
        """Re-run every test that has not been rejected, using the edited code."""
        live = [t for t in self.tests if st.counts_as_evidence(t)]
        if not live:
            return "Nothing to run: every test has been rejected."
        parsed = ParsedTestFile(preamble=self.state.get("preamble", ""))
        code = parsed.render([TestBlock(name=t["name"], code=st.effective_code(t), reqs=t["reqs"])
                              for t in live])
        work_dir = work_dir_for(self.state["name"])
        src_dir = Path(self.state["src_dir"])
        write_harness(work_dir, src_dir, code)
        outcome = run_pytest(work_dir, src_dir, self.state["module"])
        if outcome.collection_error:
            return f"The test file does not import:\n\n{outcome.collection_error[:1500]}"
        by_name = {r.name: r for r in outcome.results}
        for t in self.tests:
            res = by_name.get(t["name"])
            if res is None:
                continue
            t["outcome"] = res.outcome
            t["longrepr"] = res.longrepr
            t["params_total"] = res.params_total
            t["params_failed"] = res.params_failed
            if res.case:
                t["case"] = res.case
            if res.reqs:
                t["reqs"] = res.reqs
        self.state["coverage_percent"] = outcome.coverage_percent
        self.state["missing_lines"] = outcome.missing_lines
        self.save()
        passed = sum(1 for r in outcome.results if r.outcome == "passed")
        failed = len(outcome.results) - passed
        return (f"Re-ran {len(outcome.results)} tests: {passed} passed, {failed} failed. "
                f"Coverage {outcome.coverage_percent}%.")

    def decide(self, idx: int, decision: str, code: str, kind: str, note: str) -> str:
        """Record the reviewer's verdict on one test. Returns the decision stored:
        a "keep" with changed code becomes an "edit", so an edit is never dropped."""
        t = self.tests[idx]
        code = (code or "").strip()
        if decision == "keep" and code and code != st.effective_code(t).strip():
            decision = "edit"
        if decision == "edit":
            t["edited_code"] = code
            if tag_of(code):
                t["reqs"] = tag_of(code)
            if case_of(code):
                t["case"] = case_of(code)
        t["decision"] = decision
        t["failure_kind"] = "" if kind == st.UNCLASSIFIED else kind
        t["note"] = (note or "").strip()
        self.save()
        return decision

    def apply_changes(self, text: str) -> tuple[str, int | None]:
        """Ask the model for the changes in `text`, merge them and re-run.

        Returns a message and the index of the first test touched: None when nothing
        changed, -1 when tests were only removed.
        """
        live = [t for t in self.tests if st.counts_as_evidence(t)]
        current = ParsedTestFile(preamble=self.state.get("preamble", "")).render(
            [TestBlock(name=t["name"], code=st.effective_code(t), reqs=t["reqs"])
             for t in live])
        reqs = "\n".join(f"{r['id']}: {r['text']}" for r in self.state["requirements"])
        reply = ask_for_changes(self.llm, text, current, reqs,
                                self.state["surface"], self.state["module"])

        removed = re.findall(r"#\s*REMOVE:\s*(\w+)", reply)
        try:
            parsed = parse_test_file(reply)
        except SyntaxError as exc:
            return (f"The model's reply was not valid Python ({exc.msg}, line {exc.lineno}). "
                    f"Try rewording the request.\n\n```python\n{reply[:1500]}\n```"), None

        preamble = self.state.get("preamble", "")
        have = set(preamble.splitlines())
        new_imports = [ln for ln in parsed.preamble.splitlines()
                       if ln.startswith(("import ", "from ")) and ln not in have]
        if new_imports:
            self.state["preamble"] = (preamble.rstrip() + "\n" + "\n".join(new_imports)
                                      ).strip() + "\n"

        by_name = {t["name"]: t for t in self.tests}
        changed, added = [], []
        for block in parsed.blocks:
            t = by_name.get(block.name)
            if t is not None:
                t["edited_code"] = block.code
                t["rewritten"] = True
                t["decision"] = "" if t.get("decision") != "reject" else "reject"
                if block.reqs:
                    t["reqs"] = block.reqs
                if block.case:
                    t["case"] = block.case
                changed.append(block.name)
            else:
                rec = st.new_test_record(name=block.name,
                                         nodeid=f"generated_tests.py::{block.name}",
                                         code=block.code, reqs=block.reqs,
                                         outcome="not run", longrepr="", case=block.case)
                rec["rewritten"] = True
                self.tests.append(rec)
                added.append(block.name)
        for name in removed:
            t = by_name.get(name)
            if t is not None:
                t["decision"] = "reject"
                t["note"] = t.get("note") or "Removed on request."
        self.save()

        if not (changed or added or removed):
            return ("The model did not change anything. Try being more specific, for example "
                    "name the test or the input."), None
        try:
            ran = self.rebuild_and_run()
        except Exception as exc:
            ran = f"Re-run stopped: {exc}"
        bits = []
        for word, names in (("added", added), ("changed", changed), ("removed", removed)):
            if names:
                bits.append(f"{word} {', '.join(f'`{n}`' for n in names)}")
        focus = next((i for i, t in enumerate(self.tests)
                      if t["name"] in (added + changed)), -1)
        return "The model " + "; ".join(bits) + f". {ran}", focus
