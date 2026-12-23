"""Human review UI: keep, edit or reject each test; classify each failure.

Bound to 127.0.0.1 -- this is a local review tool, never a shared service.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import gradio as gr

from . import state as st
from .config import Config, REVIEW_HOST, work_dir_for
from .generator import rewrite_test
from .llm import LLM, LLMError
from .reporting import write_outputs
from .runner import run_pytest, write_harness
from .testfile import TestBlock, ParsedTestFile, tag_of

UNCLASSIFIED = st.UNCLASSIFIED
DECISION_CHOICES = ["keep", "edit", "reject"]
KIND_CHOICES = [UNCLASSIFIED, *st.FAILURE_KINDS]

_OUTCOME_LABEL = {"passed": "PASS", "failed": "FAIL", "error": "ERROR", "skipped": "SKIP"}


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
            out.append((f"{mark} {_OUTCOME_LABEL.get(t['outcome'], t['outcome'])}  "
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


def _detail(sess: Session, idx: int) -> str:
    t = sess.tests[idx]
    lines = [f"### `{t['name']}` -- {_OUTCOME_LABEL.get(t['outcome'], t['outcome'])}", ""]
    if t["reqs"]:
        for rid in t["reqs"]:
            lines.append(f"**{rid}:** {sess.req_text(rid)}")
            lines.append("")
    else:
        lines.append("**No requirement tag.** Add `@pytest.mark.req(\"REQ-nnn\")` or reject it.")
        lines.append("")
    if t.get("rewritten"):
        lines.append("_This test was rewritten by the model after a rejection._")
        lines.append("")
    return "\n".join(lines)


def _failure(t: dict[str, Any]) -> str:
    if t["outcome"] == "passed":
        return "This test passes."
    return t.get("longrepr") or "(no failure output captured)"


class ReviewUI:
    """The Gradio callbacks, as plain methods so they can be driven in tests."""

    def __init__(self, sess: Session):
        self.sess = sess

    def select(self, idx: int | None):
        sess = self.sess
        if idx is None:
            return "", "", "keep", UNCLASSIFIED, "", ""
        t = sess.tests[int(idx)]
        return (_detail(sess, int(idx)),
                st.effective_code(t),
                t.get("decision") or "keep",
                t.get("failure_kind") or UNCLASSIFIED,
                t.get("note") or "",
                _failure(t))

    def save_decision(self, idx: int | None, code: str, decision: str, kind: str, note: str):
        sess = self.sess
        if idx is None:
            return gr.update(), sess.progress(), "Select a test first.", sess.requirement_table()
        t = sess.tests[int(idx)]
        code = (code or "").strip()
        if decision == "edit":
            t["edited_code"] = code
        if code:
            tags = tag_of(code)
            if tags:
                t["reqs"] = tags
        t["decision"] = decision
        t["failure_kind"] = "" if kind == UNCLASSIFIED else kind
        t["note"] = (note or "").strip()
        sess.save()
        return (gr.update(choices=sess.choices(), value=int(idx)),
                sess.progress(),
                f"Saved '{decision}' for `{t['name']}`.",
                sess.requirement_table())

    def rewrite(self, idx: int | None, note: str, kind: str):
        sess = self.sess
        if idx is None:
            return gr.update(), "Select a test first."
        t = sess.tests[int(idx)]
        rid = t["reqs"][0] if t["reqs"] else ""
        requirement = f"{rid}: {sess.req_text(rid)}" if rid else ""
        try:
            new_code = rewrite_test(
                sess.llm, st.effective_code(t), requirement,
                note or t.get("note", ""),
                (kind if kind != UNCLASSIFIED else t.get("failure_kind", "")),
                sess.state["surface"], sess.state["module"])
        except LLMError as exc:
            return gr.update(), f"Rewrite failed: {exc}"
        if not new_code.strip():
            return gr.update(), "The model returned nothing; try again or edit by hand."
        t["edited_code"] = new_code
        t["rewritten"] = True
        t["decision"] = "edit"
        sess.save()
        return new_code, ("Rewritten. Check it, press **Save decision**, "
                          "then **Re-run tests** to see the new result.")

    def rerun(self):
        sess = self.sess
        msg = sess.rebuild_and_run()
        return (gr.update(choices=sess.choices()), sess.progress(), msg,
                sess.requirement_table())

    def finalize(self):
        sess = self.sess
        final_path, report_path = write_outputs(sess.state)
        undecided = [t["name"] for t in sess.tests if not t.get("decision")]
        msg = [f"Wrote `{final_path}`", f"Wrote `{report_path}`",
               f"{len(st.approved_tests(sess.state))} approved tests exported."]
        if undecided:
            msg.append(f"Not reviewed, so excluded: {', '.join(undecided)}")
        return "\n\n".join(msg)


def build_ui(sess: Session) -> tuple["gr.Blocks", ReviewUI]:
    ui = ReviewUI(sess)
    name = sess.state["name"]

    with gr.Blocks(title=f"Test review -- {name}") as demo:
        gr.Markdown(f"# Test review: `{name}`")
        progress_md = gr.Markdown(sess.progress())

        with gr.Row():
            with gr.Column(scale=2):
                picker = gr.Dropdown(choices=sess.choices(), value=0, label="Tests",
                                     interactive=True)
                detail_md = gr.Markdown()
                failure_box = gr.Textbox(label="Result / failure output", lines=10,
                                         max_lines=22, interactive=False)
            with gr.Column(scale=3):
                code_box = gr.Code(label="Test code (editable)", language="python", lines=18)
                with gr.Row():
                    decision = gr.Radio(DECISION_CHOICES, value="keep", label="Decision")
                    kind = gr.Radio(KIND_CHOICES, value=UNCLASSIFIED, label="If it fails, why?")
                note = gr.Textbox(
                    label="Note to yourself and to the model", lines=3,
                    placeholder="Why you rejected it, or what the test should check instead. "
                                "A rejected test plus this note is what the model rewrites from.")
                with gr.Row():
                    save_btn = gr.Button("Save decision", variant="primary")
                    rewrite_btn = gr.Button("Rewrite with the model")
                    rerun_btn = gr.Button("Re-run tests")
                    final_btn = gr.Button("Finalize: write tests_final.py + report.md",
                                          variant="stop")
        status = gr.Markdown()
        gr.Markdown("## Requirements")
        req_table = gr.Dataframe(
            value=sess.requirement_table(),
            headers=["Requirement", "Status", "Description", "Tests"],
            interactive=False, wrap=True,
        )

        detail_outputs = [detail_md, code_box, decision, kind, note, failure_box]
        picker.change(ui.select, inputs=picker, outputs=detail_outputs)
        save_btn.click(ui.save_decision, inputs=[picker, code_box, decision, kind, note],
                       outputs=[picker, progress_md, status, req_table])
        rewrite_btn.click(ui.rewrite, inputs=[picker, note, kind], outputs=[code_box, status])
        rerun_btn.click(ui.rerun, outputs=[picker, progress_md, status, req_table])
        final_btn.click(ui.finalize, outputs=status)
        demo.load(ui.select, inputs=picker, outputs=detail_outputs)

    return demo, ui


def launch(name: str, port: int = 7860, model: str | None = None,
           host: str = "http://localhost:11434", open_browser: bool = True) -> None:
    sess = Session(name, model, host)
    demo, _ui = build_ui(sess)
    print(f"Review UI for '{name}' -- http://{REVIEW_HOST}:{port}  (local only)")
    demo.launch(server_name=REVIEW_HOST, server_port=port, theme=gr.themes.Soft(),
                inbrowser=open_browser, share=False)
