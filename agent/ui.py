"""The local web app.

    python -m agent ui

One page, top to bottom:
  1. Your code          paste it or upload a .py file, plus any helper files it imports
  2. What it should do  inputs, output, purpose, special cases, in plain English
  3. Tests and results  every test with its result, per-requirement status, report
  4. Ask for changes    tell the model what to add, change or remove; it re-runs

Bound to 127.0.0.1 with Gradio analytics off. Nothing leaves this machine except
the calls to the local Ollama server.
"""

from __future__ import annotations

import os

# Before gradio is imported anywhere: no usage analytics, no version check.
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import ast  # noqa: E402
import html  # noqa: E402
import queue  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import threading  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import gradio as gr  # noqa: E402

from . import state as st  # noqa: E402
from .config import (DEFAULT_ATTEMPTS, DEFAULT_HOST, DEFAULT_MODEL,  # noqa: E402
                     DEFAULT_REVIEW_PORT, REPORTS_ROOT, REVIEW_HOST, WORK_ROOT,
                     Config, report_dir_for, work_dir_for)
from .generator import ask_for_changes  # noqa: E402
from .io_utils import read_text, write_text  # noqa: E402
from .llm import LLMError  # noqa: E402
from .reporting import build_report, write_outputs  # noqa: E402
from .requirements_doc import parse_requirement_lines  # noqa: E402
from .review import KIND_CHOICES, UNCLASSIFIED, Session  # noqa: E402
from .theme import CSS, FORCE_DARK_JS, kira_theme  # noqa: E402
from .testfile import ParsedTestFile, TestBlock, case_of, parse_test_file, tag_of  # noqa: E402

_REQ_LABEL = {st.STATUS_PASS: "✔ pass", st.STATUS_FAIL: "✖ fail",
              st.STATUS_NOT_COVERED: "○ not covered"}
_RESULT_LABEL = {"passed": "✔ pass", "failed": "✖ fail", "error": "⚠ error",
                 "skipped": "– skipped", "not run": "… not run"}



def _step(n: str, title: str, hint: str = "") -> str:
    hint_html = f'<div class="hint">{html.escape(hint)}</div>' if hint else ""
    return (f'<div class="k-step"><div class="lbl">// {int(n):02d}</div>'
            f'<div class="ttl">{html.escape(title)}</div>{hint_html}</div>')


def _available_models(host: str) -> list[str]:
    names: list[str] = []
    try:
        from ollama import Client
        tags = Client(host=host).list()
        names = sorted({m.get("model") or m.get("name") for m in (tags.get("models") or [])}
                       - {None, ""})
    except Exception:
        pass
    if DEFAULT_MODEL in names:
        names.remove(DEFAULT_MODEL)
    return [DEFAULT_MODEL, *names]


def _run_names() -> list[str]:
    return [name for name, _ in st.list_runs()]


def _functions_in(code: str) -> list[str]:
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return []
    return [n.name for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and not n.name.startswith("_")]


def _module_filename(name: str) -> str:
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


def _stream(source, doc, cfg, name, extra, result: dict):
    """Run the pipeline in a thread and yield its progress lines as they come.
    Puts the final state, or the exception, into `result`."""
    from .pipeline import run_pipeline, summarise

    q: queue.Queue = queue.Queue()

    def work():
        try:
            result["state"] = run_pipeline(source, doc, cfg, name=name, on_step=q.put,
                                           import_paths=extra)
        except Exception as exc:
            result["error"] = exc
        finally:
            q.put(None)

    threading.Thread(target=work, daemon=True).start()
    while True:
        item = q.get()
        if item is None:
            break
        yield str(item)
    if "state" in result:
        yield summarise(result["state"])


class App:
    """The run being looked at. One local user, so one shared session."""

    def __init__(self, host: str, model_override: str | None):
        self.host = host
        self.model_override = model_override
        self.sess: Session | None = None

    def open(self, name: str | None) -> None:
        self.sess = Session(name, self.model_override, self.host) if name else None


# ---------------------------------------------------------------- rendering

def _summary_html(sess: Session) -> str:
    state = sess.state
    counts = st.listed_status_counts(state)
    n_req = len(state["requirements"])
    met = counts[st.STATUS_PASS]
    failing = counts[st.STATUS_FAIL]
    uncovered = counts[st.STATUS_NOT_COVERED]
    passed = sum(1 for t in sess.tests if t["outcome"] == "passed")
    bad = sum(1 for t in sess.tests if t["outcome"] in ("failed", "error"))
    cov = state.get("coverage_percent")

    def card(key: str, value: str, sub: str = "", tone: str = "") -> str:
        return (f'<div class="k-card {tone}"><div class="k">{html.escape(key)}</div>'
                f'<div class="v">{html.escape(value)}</div>'
                f'<div class="s">{html.escape(sub)}</div></div>')

    banners = []
    if state.get("collection_error"):
        banners.append('<div class="k-banner k-err"><span class="tagp">Check</span><span><b>The generated test file never '
                       'loaded</b>, so the failures below are not a verdict on your code. '
                       'Try again, or pick a larger model in Settings.</span></div>')
    if state.get("requirements_source") == "plain English":
        banners.append(f'<div class="k-banner k-info"><span class="tagp">Note</span><span>The model turned your description '
                       f'into {n_req} numbered requirements (see <b>Requirements</b>). Check '
                       f'them: every result is measured against that list.</span></div>')
    warnings = state.get("requirement_warnings") or {}
    if warnings:
        ids = ", ".join(html.escape(r) for r in warnings)
        banners.append(f'<div class="k-banner k-err"><span class="tagp">Check</span><span>'
                       f'<b>{len(warnings)} requirement{"s" if len(warnings) > 1 else ""} may not '
                       f'match your description</b> ({ids}). Open <b>Requirements</b>, fix the '
                       f'list and regenerate, or the tests may check the wrong rule.</span></div>')
    if state.get("helper_modules"):
        mods = ", ".join(f"<code>{html.escape(m)}</code>" for m in state["helper_modules"])
        banners.append(f'<div class="k-banner k-info"><span class="tagp">Note</span><span>Also used code from other files: '
                       f'{mods}.</span></div>')

    cards = "".join([
        card("Requirements met", f"{met} / {n_req}", "every test passes",
             "k-ok" if n_req and met == n_req else ""),
        card("Failing", str(failing), "requirements with a failing test",
             "k-bad" if failing else ""),
        card("Not covered", str(uncovered), "no test checks these",
             "k-warn" if uncovered else ""),
        card("Tests", f"{passed} passed", f"{bad} failed or errored, {len(sess.tests)} total"),
        card("Coverage", f"{cov}%" if cov is not None else "n/a", "lines of your code run"),
    ])
    return "".join(banners) + f'<div class="k-cards">{cards}</div>'


def _req_rows(sess: Session | None) -> list[list[str]]:
    if sess is None:
        return []
    matrix = st.case_matrix(sess.state)
    rows = []
    for e in st.requirement_status(sess.state).values():
        row = matrix.get(e["id"], {})
        warn = (sess.state.get("requirement_warnings") or {}).get(e["id"])
        rows.append([e["id"], _REQ_LABEL.get(e["status"], e["status"]), e["text"],
                     *(st.case_cell(row.get(k, [])) for k in st.CASE_KINDS),
                     f"⚠ {warn}" if warn else "✔"])
    return rows


def _req_list_text(sess: Session | None) -> str:
    if sess is None:
        return ""
    return "\n".join(f"{r['id']}: {r['text']}" for r in sess.state["requirements"])


def _test_rows(sess: Session | None) -> list[list[Any]]:
    if sess is None:
        return []
    rows = []
    for i, t in enumerate(sess.tests):
        result = _RESULT_LABEL.get(t["outcome"], t["outcome"])
        if st.cases_label(t):
            result += f" ({st.cases_label(t)})"
        decision = {"keep": "kept", "edit": "edited", "reject": "rejected"}.get(
            t.get("decision") or "", "—")
        rows.append([i + 1, result, t["name"],
                     ", ".join(st.canonical_reqs(t["reqs"], sess.state)) or "untagged",
                     t.get("case") or "—", decision])
    return rows


def _downloads(sess: Session | None) -> dict[str, Any]:
    def button(path: Path | None):
        if path is not None and path.is_file():
            return gr.DownloadButton(value=str(path), visible=True)
        return gr.DownloadButton(value=None, visible=False)

    if sess is None:
        return {"report": button(None), "final": button(None), "generated": button(None)}
    name = sess.state["name"]
    return {"report": button(report_dir_for(name) / "report.md"),
            "final": button(report_dir_for(name) / "tests_final.py"),
            "generated": button(work_dir_for(name) / "generated_tests.py")}


def _detail_md(sess: Session, idx: int) -> str:
    t = sess.tests[idx]
    extra = " · ".join(x for x in (t.get("case"), st.cases_label(t)) if x)
    lines = [f"#### {_RESULT_LABEL.get(t['outcome'], t['outcome'])} · `{t['name']}`"
             + (f" · {extra}" if extra else ""), ""]
    if t["reqs"]:
        for rid in st.canonical_reqs(t["reqs"], sess.state):
            lines += [f"**{rid}** — {sess.req_text(rid)}", ""]
    else:
        lines += ["**No requirement tag.** Add `@pytest.mark.req(\"REQ-nnn\")` or reject it.", ""]
    if t.get("rewritten"):
        lines += ["_Changed by the model on request._", ""]
    return "\n".join(lines)


def _form_for(sess: Session | None) -> dict[str, Any]:
    """What was typed into sections 1 and 2 for this run, to refill them."""
    if sess is None:
        return {}
    form = dict(sess.state.get("form") or {})
    if "code" not in form:
        try:
            form["code"] = read_text(sess.state["source"])
        except OSError:
            form["code"] = ""
    form.setdefault("filename", Path(sess.state["source"]).name)
    if not any(form.get(k) for k in ("inputs", "output", "behaviour", "special")):
        try:
            form["behaviour"] = read_text(sess.state["requirements_doc"])
        except OSError:
            pass
    return form


# ---------------------------------------------------------------- the app

def build_app(app: App) -> gr.Blocks:
    models = _available_models(app.host)

    with gr.Blocks(title="KIRA.UNIT", analytics_enabled=False) as demo:
        idx_state = gr.State(0)

        gr.HTML('<div id="k-hero"><span class="pill">✦ A KIRA studio tool</span>'
                '<h1>KIRA<span class="dot">.</span>UNIT</h1>'
                '<div class="tag">Unit tests from plain English.</div>'
                '<div class="sub">Paste your code, say what it should do, and a local model '
                'writes and runs pytest tests for it. Free, and nothing leaves this '
                'computer.</div></div>')
        with gr.Row(equal_height=True):
            with gr.Column(scale=4):
                gr.HTML(_step("0", "New run", "Fill in sections 1 and 2, or open an earlier "
                                               "run on the right."))
            with gr.Column(scale=2, min_width=240):
                runs_dd = gr.Dropdown(choices=_run_names(), value=None, label="Open a past run",
                                      interactive=True)

        # ------------------------------------------------ 1 + 2: inputs
        with gr.Row(equal_height=False):
            with gr.Column(variant="panel", scale=1):
                gr.HTML(_step("1", "Your code"))
                code_box = gr.Code(label="Paste the code to test", language="python",
                                   lines=18, interactive=True)
                with gr.Row():
                    code_upload = gr.UploadButton("Upload a .py file", file_types=[".py"],
                                                  size="sm", scale=1)
                    filename = gr.Textbox(value="my_code.py", label="File name", scale=1,
                                          max_lines=1,
                                          info="Tests import your code by this name.")
                with gr.Accordion("Does it use functions from other files?", open=False):
                    gr.Markdown("Add those files, or give the folder they live in. The model "
                                "sees their signatures, and the tests can import them.")
                    helper_files = gr.File(label="Helper files (.py)", file_count="multiple",
                                           file_types=[".py"], type="filepath", height=110)
                    helper_dir = gr.Textbox(label="…or the folder they are in", max_lines=1,
                                            placeholder=r"C:\path\to\your\project")

            with gr.Column(variant="panel", scale=1):
                gr.HTML(_step("2", "What it should do", "plain English is fine"))
                func_dd = gr.Dropdown(choices=[], label="Function", allow_custom_value=True,
                                      info="Picked up from your code.")
                inputs_box = gr.Textbox(label="Inputs", lines=2,
                                        placeholder="prices: a list of numbers. discount: a "
                                                    "percentage from 0 to 100, default 0.")
                output_box = gr.Textbox(label="Output", lines=2,
                                        placeholder="The amount to pay, as a number rounded "
                                                    "to 2 decimal places.")
                behaviour_box = gr.Textbox(label="What it should do", lines=5,
                                           placeholder="Adds up the prices and takes the "
                                                       "discount off the total.")
                special_box = gr.Textbox(label="Special cases and errors (optional)", lines=3,
                                         placeholder="An empty list returns 0. A discount below "
                                                     "0 or above 100 raises ValueError.")
                doc_upload = gr.UploadButton("…or load a description file (.md / .txt)",
                                             file_types=[".md", ".txt"], size="sm")

        with gr.Row(equal_height=True):
            with gr.Column(scale=3):
                with gr.Accordion("Settings", open=False):
                    with gr.Row():
                        model_dd = gr.Dropdown(choices=models, value=models[0],
                                               label="Ollama model", allow_custom_value=True)
                        attempts = gr.Slider(1, 6, value=DEFAULT_ATTEMPTS, step=1,
                                             label="Retries if the tests will not load")
            with gr.Column(scale=2):
                run_btn = gr.Button("▶ Generate and run tests", variant="primary", size="lg",
                                    elem_id="k-go")
        log_box = gr.Textbox(label="Progress", lines=5, max_lines=14, interactive=False,
                             autoscroll=True, placeholder="Steps appear here while it runs.")

        # ------------------------------------------------ 3: results
        with gr.Column(visible=False, variant="panel") as results_col:
            gr.HTML(_step("3", "Tests and results"))
            summary_html = gr.HTML()
            with gr.Tabs():
                with gr.Tab("Tests"):
                    with gr.Row():
                        with gr.Column(scale=7):
                            tests_df = gr.Dataframe(
                                headers=["#", "Result", "Test", "Req", "Case", "You"],
                                interactive=False, wrap=True, max_height=520,
                                column_widths=["5%", "20%", "39%", "11%", "13%", "12%"])
                            gr.Markdown("Click a test to see it.")
                        with gr.Column(scale=6):
                            detail_md = gr.Markdown()
                            test_code = gr.Code(label="Test (you can edit it)", language="python",
                                                lines=12, interactive=True)
                            with gr.Accordion("pytest output", open=False) as failure_acc:
                                failure_box = gr.Textbox(show_label=False, lines=8, max_lines=20,
                                                         interactive=False)
                            with gr.Row():
                                keep_btn = gr.Button("✔ Keep", size="sm", min_width=80)
                                save_edit_btn = gr.Button("Save my edit", size="sm", min_width=80)
                                reject_btn = gr.Button("✖ Reject", size="sm", min_width=80, variant="stop")
                            with gr.Accordion("If it fails: whose fault? (optional)", open=False):
                                kind = gr.Radio(KIND_CHOICES, value=UNCLASSIFIED, show_label=False)
                                note = gr.Textbox(label="Note", lines=2,
                                                  placeholder="Why, in a sentence. Goes in the "
                                                              "report.")
                            review_msg = gr.Markdown()
                with gr.Tab("Requirements"):
                    reqs_df = gr.Dataframe(
                        headers=["ID", "Status", "Requirement", "Typical", "Boundary", "Edge",
                                 "Invalid", "Matches description?"],
                        interactive=False, wrap=True,
                        column_widths=["8%", "10%", "30%", "8%", "8%", "8%", "8%", "20%"])
                    gr.Markdown("✔ n = n tests of that kind, all passing · ✖ x of n = x failing "
                                "· — = no test of that kind. Not every kind applies to every "
                                "requirement; the report lists the gaps.")
                    with gr.Accordion("Fix the list and regenerate the tests", open=False) as fix_acc:
                        gr.Markdown("Edit, add or delete lines (one `REQ-nnn: text` per line). "
                                    "New tests are written from this list exactly as it stands; "
                                    "the model does not re-read your description.")
                        req_list = gr.Textbox(show_label=False, lines=10, max_lines=30)
                        regen_btn = gr.Button("Regenerate tests from this list", variant="primary")
                        regen_msg = gr.Markdown()
                with gr.Tab("Report"):
                    with gr.Row():
                        export_btn = gr.Button("Export kept tests + report", variant="primary",
                                               scale=2)
                        dl_report = gr.DownloadButton("report.md", visible=False, scale=1)
                        dl_final = gr.DownloadButton("tests_final.py", visible=False, scale=1)
                        dl_generated = gr.DownloadButton("All generated tests", visible=False,
                                                         scale=1)
                    report_msg = gr.Markdown()
                    report_md = gr.Markdown()

            # -------------------------------------------- 4: ask for changes
            gr.HTML(_step("4", "Ask for changes", "the model edits the tests, then re-runs them"))
            with gr.Row(equal_height=True):
                change_box = gr.Textbox(
                    show_label=False, lines=2, scale=5,
                    placeholder="e.g. Add a test for a discount of exactly 50.  ·  Use "
                                "parametrize for the rounding tests.  ·  Remove "
                                "test_single_price.  ·  Mock the clock in the timestamp test.")
                with gr.Column(scale=1, min_width=180):
                    change_btn = gr.Button("Apply and re-run", variant="primary")
                    rerun_btn = gr.Button("Just re-run", size="sm")
            change_msg = gr.Markdown()

        # ---------------------------------------------------- helpers
        def refresh() -> dict:
            sess = app.sess
            dl = _downloads(sess)
            return {
                runs_dd: gr.Dropdown(choices=_run_names(),
                                     value=sess.state["name"] if sess else None),
                results_col: gr.Column(visible=sess is not None),
                summary_html: _summary_html(sess) if sess else "",
                reqs_df: _req_rows(sess),
                tests_df: _test_rows(sess),
                report_md: build_report(sess.state) if sess else "",
                req_list: _req_list_text(sess),
                fix_acc: gr.Accordion(open=bool(sess and sess.state.get("requirement_warnings"))),
                dl_report: dl["report"],
                dl_final: dl["final"],
                dl_generated: dl["generated"],
            }

        def detail(idx: int) -> dict:
            sess = app.sess
            if sess is None or not sess.tests:
                return {idx_state: 0, detail_md: "_No tests yet._", test_code: "",
                        kind: UNCLASSIFIED, note: "", failure_box: "",
                        failure_acc: gr.Accordion(open=False)}
            idx = max(0, min(int(idx), len(sess.tests) - 1))
            t = sess.tests[idx]
            failing = t["outcome"] not in ("passed", "not run")
            return {
                idx_state: idx,
                detail_md: _detail_md(sess, idx),
                test_code: st.effective_code(t),
                kind: t.get("failure_kind") or UNCLASSIFIED,
                note: t.get("note") or "",
                failure_box: (t.get("longrepr") or "(no output captured)") if failing
                else ("This test passes." if t["outcome"] == "passed" else "Not run yet."),
                failure_acc: gr.Accordion(open=failing),
            }

        def form_fill() -> dict:
            form = _form_for(app.sess)
            if not form:
                return {}
            code = form.get("code", "")
            funcs = _functions_in(code)
            return {code_box: code, filename: form.get("filename", "my_code.py"),
                    func_dd: gr.Dropdown(choices=funcs,
                                         value=form.get("func") or (funcs[0] if funcs else None)),
                    inputs_box: form.get("inputs", ""), output_box: form.get("output", ""),
                    behaviour_box: form.get("behaviour", ""),
                    special_box: form.get("special", ""),
                    helper_dir: form.get("helper_dir", "")}

        shown = [runs_dd, results_col, summary_html, reqs_df, tests_df, report_md, req_list,
                 fix_acc, dl_report,
                 dl_final, dl_generated, idx_state, detail_md, test_code, kind, note,
                 failure_box, failure_acc]
        form_parts = [code_box, filename, func_dd, inputs_box, output_box, behaviour_box,
                      special_box, helper_dir]

        # ---------------------------------------------------- callbacks
        def on_load():
            return {**refresh(), **detail(0), **form_fill()}

        def on_open_run(name):
            app.open(name)
            return {**refresh(), **detail(0), **form_fill(), change_msg: "", review_msg: ""}

        def on_code_change(code, current):
            funcs = _functions_in(code)
            if not funcs:
                return gr.Dropdown()
            return gr.Dropdown(choices=funcs, value=current if current in funcs else funcs[0])

        def on_code_upload(file):
            if not file:
                return {}
            path = Path(file if isinstance(file, str) else file.name)
            return {code_box: read_text(path), filename: _module_filename(path.name)}

        def on_doc_upload(file):
            if not file:
                return gr.Textbox()
            path = Path(file if isinstance(file, str) else file.name)
            return read_text(path)

        def on_pick_test(evt: gr.SelectData):
            row = evt.index[0] if isinstance(evt.index, (list, tuple)) else evt.index
            return detail(row)

        def decide(dec: str):
            def handler(idx, code, knd, nt):
                sess = app.sess
                if sess is None or not sess.tests:
                    return {review_msg: "Run some tests first."}
                idx = int(idx)
                t = sess.tests[idx]
                code = (code or "").strip()
                d = dec
                if d == "keep" and code and code != st.effective_code(t).strip():
                    d = "edit"  # changed code is never silently dropped
                if d == "edit":
                    t["edited_code"] = code
                    if tag_of(code):
                        t["reqs"] = tag_of(code)
                    if case_of(code):
                        t["case"] = case_of(code)
                t["decision"] = d
                t["failure_kind"] = "" if knd == UNCLASSIFIED else knd
                t["note"] = (nt or "").strip()
                sess.save()
                following = [i for i in range(idx + 1, len(sess.tests))
                             if not sess.tests[i].get("decision")]
                nxt = following[0] if following else idx
                word = {"keep": "Kept", "edit": "Saved your edit to", "reject": "Rejected"}[d]
                msg = f"{word} `{t['name']}`."
                if d == "edit":
                    msg += " Press **Just re-run** to see how it does now."
                return {**refresh(), **detail(nxt), review_msg: msg}
            return handler

        def on_change_request(text, idx):
            sess = app.sess
            if sess is None:
                return {change_msg: "Run some tests first."}
            if not (text or "").strip():
                return {change_msg: "Type what you want changed first."}
            live = [t for t in sess.tests if st.counts_as_evidence(t)]
            current = ParsedTestFile(preamble=sess.state.get("preamble", "")).render(
                [TestBlock(name=t["name"], code=st.effective_code(t), reqs=t["reqs"])
                 for t in live])
            reqs = "\n".join(f"{r['id']}: {r['text']}" for r in sess.state["requirements"])
            try:
                reply = ask_for_changes(sess.llm, text, current, reqs,
                                        sess.state["surface"], sess.state["module"])
            except LLMError as exc:
                return {change_msg: f"The model could not be reached: {exc}"}

            removed = re.findall(r"#\s*REMOVE:\s*(\w+)", reply)
            try:
                parsed = parse_test_file(reply)
            except SyntaxError as exc:
                return {change_msg: f"The model's reply was not valid Python ({exc.msg}, line "
                                    f"{exc.lineno}). Try rewording the request.\n\n"
                                    f"```python\n{reply[:1500]}\n```"}

            preamble = sess.state.get("preamble", "")
            have = set(preamble.splitlines())
            new_imports = [ln for ln in parsed.preamble.splitlines()
                           if ln.startswith(("import ", "from ")) and ln not in have]
            if new_imports:
                sess.state["preamble"] = (preamble.rstrip() + "\n" + "\n".join(new_imports)
                                          ).strip() + "\n"

            by_name = {t["name"]: t for t in sess.tests}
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
                    sess.tests.append(rec)
                    added.append(block.name)
            for name in removed:
                t = by_name.get(name)
                if t is not None:
                    t["decision"] = "reject"
                    t["note"] = t.get("note") or "Removed on request."
            sess.save()

            if not (changed or added or removed):
                return {change_msg: "The model did not change anything. Try being more "
                                    "specific, for example name the test or the input."}
            try:
                ran = sess.rebuild_and_run()
            except Exception as exc:
                ran = f"Re-run stopped: {exc}"
            bits = []
            if added:
                bits.append(f"added {', '.join(f'`{n}`' for n in added)}")
            if changed:
                bits.append(f"changed {', '.join(f'`{n}`' for n in changed)}")
            if removed:
                bits.append(f"removed {', '.join(f'`{n}`' for n in removed)}")
            focus = next((i for i, t in enumerate(sess.tests)
                          if t["name"] in (added + changed)), int(idx))
            return {**refresh(), **detail(focus),
                    change_msg: "The model " + "; ".join(bits) + f". {ran}",
                    change_box: ""}

        def on_regenerate(text, model, n_attempts):
            sess = app.sess
            if sess is None:
                yield {regen_msg: "Run some tests first."}
                return
            if not parse_requirement_lines(text or ""):
                yield {regen_msg: "No `REQ-nnn: text` lines found. Keep one requirement per line."}
                return
            old = sess.state
            name = old["name"]
            source = Path(old["source"])
            doc = write_text(work_dir_for(name) / "input" / "requirements_edited.md",
                             text.strip() + "\n")
            cfg = Config(model=(model or old.get("model") or DEFAULT_MODEL).strip(),
                         host=app.host, max_attempts=max(1, int(n_attempts)))
            result: dict[str, Any] = {}
            lines: list[str] = ["Regenerating from your edited list…"]
            yield {log_box: lines[0], regen_msg: "Working… progress is shown under Progress.",
                   regen_btn: gr.Button(interactive=False)}
            for line in _stream(source, doc, cfg, name, list(old.get("import_paths") or []),
                                result):
                lines.append(line)
                yield {log_box: "\n".join(lines)}
            if "error" in result:
                yield {log_box: "\n".join(lines + [f"\nStopped: {result['error']}"]),
                       regen_msg: f"Stopped: {result['error']}",
                       regen_btn: gr.Button(interactive=True)}
                return
            app.open(name)
            app.sess.state["form"] = old.get("form") or {}
            app.sess.save()
            yield {**refresh(), **detail(0), log_box: "\n".join(lines),
                   regen_msg: "Done. Tests were rewritten from your list.",
                   regen_btn: gr.Button(interactive=True)}

        def on_rerun(idx):
            sess = app.sess
            if sess is None:
                return {change_msg: "Run some tests first."}
            try:
                msg = sess.rebuild_and_run()
            except Exception as exc:  # e.g. a hung test hitting the timeout
                msg = f"Re-run stopped: {exc}"
            return {**refresh(), **detail(int(idx)), change_msg: msg}

        def on_export():
            sess = app.sess
            if sess is None:
                return {report_msg: "Run some tests first."}
            final_path, report_path = write_outputs(sess.state)
            undecided = [t["name"] for t in sess.tests if not t.get("decision")]
            msg = (f"Wrote `{final_path.name}` with {len(st.approved_tests(sess.state))} kept "
                   f"tests, and `{report_path.name}`.")
            if undecided:
                msg += (f" {len(undecided)} tests you have not kept or rejected are left out; "
                        f"use **All generated tests** to get every test.")
            return {**refresh(), report_msg: msg}

        def on_run(code, fname, func, inputs, output, behaviour, special, helpers, hdir,
                   model, n_attempts):
            if not (code or "").strip():
                yield {log_box: "Step 1 is empty: paste your code or upload a .py file."}
                return
            try:
                ast.parse(code)
            except SyntaxError as exc:
                yield {log_box: f"Your code does not parse: {exc.msg} (line {exc.lineno})."}
                return
            if not any((x or "").strip() for x in (inputs, output, behaviour, special)):
                yield {log_box: "Step 2 is empty: say what the code should do."}
                return

            fname = _module_filename(fname)
            name = Path(fname).stem
            in_dir = work_dir_for(name) / "input"
            in_dir.mkdir(parents=True, exist_ok=True)
            source = write_text(in_dir / fname, code.rstrip() + "\n")
            for h in helpers or []:
                hp = Path(h if isinstance(h, str) else h.name)
                if hp.name != fname:
                    shutil.copyfile(hp, in_dir / hp.name)
            doc = write_text(in_dir / "description.md",
                             compose_description(func, inputs, output, behaviour, special))
            extra = [hdir.strip()] if (hdir or "").strip() else []
            if extra and not Path(extra[0]).is_dir():
                yield {log_box: f"The helper folder does not exist: {extra[0]}"}
                return

            cfg = Config(model=(model or DEFAULT_MODEL).strip(), host=app.host,
                         max_attempts=max(1, int(n_attempts)))
            result: dict[str, Any] = {}
            lines: list[str] = []
            yield {log_box: "", run_btn: gr.Button(interactive=False, value="Working…")}
            for text in _stream(source, doc, cfg, name, extra, result):
                lines.append(text)
                yield {log_box: "\n".join(lines)}

            idle = gr.Button(interactive=True, value="▶ Generate and run tests")
            if "error" in result:
                lines.append(f"\nStopped: {result['error']}")
                yield {log_box: "\n".join(lines), run_btn: idle}
                return

            app.open(name)
            app.sess.state["form"] = {"code": code, "filename": fname, "func": func,
                                      "inputs": inputs, "output": output,
                                      "behaviour": behaviour, "special": special,
                                      "helper_dir": hdir or ""}
            app.sess.save()
            yield {log_box: "\n".join(lines), run_btn: idle, **refresh(), **detail(0),
                   change_msg: "", review_msg: ""}

        # ---------------------------------------------------- wiring
        demo.load(on_load, outputs=[*shown, *form_parts])
        runs_dd.input(on_open_run, inputs=runs_dd,
                      outputs=[*shown, *form_parts, change_msg, review_msg])
        code_box.change(on_code_change, inputs=[code_box, func_dd], outputs=func_dd)
        code_upload.upload(on_code_upload, inputs=code_upload, outputs=[code_box, filename])
        doc_upload.upload(on_doc_upload, inputs=doc_upload, outputs=behaviour_box)
        tests_df.select(on_pick_test, outputs=shown)
        review_in = [idx_state, test_code, kind, note]
        keep_btn.click(decide("keep"), inputs=review_in, outputs=[*shown, review_msg])
        save_edit_btn.click(decide("edit"), inputs=review_in, outputs=[*shown, review_msg])
        reject_btn.click(decide("reject"), inputs=review_in, outputs=[*shown, review_msg])
        change_btn.click(on_change_request, inputs=[change_box, idx_state],
                         outputs=[*shown, change_msg, change_box])
        change_box.submit(on_change_request, inputs=[change_box, idx_state],
                          outputs=[*shown, change_msg, change_box])
        rerun_btn.click(on_rerun, inputs=idx_state, outputs=[*shown, change_msg])
        export_btn.click(on_export, outputs=[*shown, report_msg])
        regen_btn.click(on_regenerate, inputs=[req_list, model_dd, attempts],
                        outputs=[log_box, regen_msg, regen_btn, *shown])
        run_btn.click(on_run,
                      inputs=[code_box, filename, func_dd, inputs_box, output_box,
                              behaviour_box, special_box, helper_files, helper_dir, model_dd,
                              attempts],
                      outputs=[log_box, run_btn, *shown, change_msg, review_msg])

    return demo


def launch(name: str | None = None, port: int = DEFAULT_REVIEW_PORT, model: str | None = None,
           host: str = DEFAULT_HOST, open_browser: bool = True, tab: str | None = None) -> None:
    app = App(host=host, model_override=model)
    if name is None:
        runs = _run_names()
        name = runs[0] if runs else None
    app.open(name)
    demo = build_app(app)
    print(f"KIRA.UNIT -- http://{REVIEW_HOST}:{port}  (local only)")
    demo.launch(server_name=REVIEW_HOST, server_port=port, share=False,
                inbrowser=open_browser, allowed_paths=[str(REPORTS_ROOT), str(WORK_ROOT)],
                theme=kira_theme(), css=CSS, js=FORCE_DARK_JS)
