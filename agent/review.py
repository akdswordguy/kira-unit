"""Human review UI: keep, edit or reject each test; classify each failure.

Bound to 127.0.0.1 -- this is a local review tool, never a shared service.
"""

from __future__ import annotations

from typing import Any

import gradio as gr

from . import state as st
from .config import REVIEW_HOST
from .generator import rewrite_test
from .llm import LLMError
from .reporting import write_outputs
from .session import OUTCOME_LABEL as _OUTCOME_LABEL, Session
from .testfile import tag_of

UNCLASSIFIED = st.UNCLASSIFIED
DECISION_CHOICES = ["keep", "edit", "reject"]
KIND_CHOICES = [UNCLASSIFIED, *st.FAILURE_KINDS]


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
