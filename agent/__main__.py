"""CLI entry point.

    python -m agent ui
    python -m agent run examples/order.py examples/order_plain.md
    python -m agent review
    python -m agent list
"""

from __future__ import annotations

import argparse
import sys

from . import state as st
from .config import (Config, DEFAULT_ATTEMPTS, DEFAULT_HOST, DEFAULT_MODEL,
                     DEFAULT_REVIEW_PORT)
from .llm import LLMError


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m agent",
        description="Generate, run and review pytest tests from a requirements document, "
                    "using a local Ollama model.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="generate tests, run them, map results to requirements")
    run.add_argument("source", help="Python file under test")
    run.add_argument("requirements",
                     help="requirements document: plain English describing the function, "
                          "or one REQ-nnn: line per requirement")
    run.add_argument("--model", default=DEFAULT_MODEL, help=f"Ollama model (default: {DEFAULT_MODEL})")
    run.add_argument("--host", default=DEFAULT_HOST, help=f"Ollama host (default: {DEFAULT_HOST})")
    run.add_argument("--attempts", type=int, default=DEFAULT_ATTEMPTS,
                     help=f"repair attempts if the test file will not import (default: {DEFAULT_ATTEMPTS})")
    run.add_argument("--temperature", type=float, default=0.1)
    run.add_argument("--name", default=None, help="run name (default: the source file stem)")
    run.add_argument("--import-path", action="append", default=[], metavar="FOLDER",
                     help="another folder the code imports from (helpers in other files); "
                          "repeat for more. Files next to the source are found automatically")
    run.add_argument("--doc-format", choices=["auto", "prose", "lines"], default="auto",
                     help="how to read the requirements document: 'prose' has the model "
                          "extract requirements from plain English, 'lines' expects "
                          "REQ-nnn: lines, 'auto' (default) uses lines if there are any")

    ui = sub.add_parser("ui", help="open the app: add code and a description, run, review")
    ui.add_argument("--port", type=int, default=DEFAULT_REVIEW_PORT)
    ui.add_argument("--model", default=None, help="override the model used for rewrites")
    ui.add_argument("--host", default=DEFAULT_HOST)
    ui.add_argument("--no-browser", action="store_true", help="do not open a browser window")

    review = sub.add_parser("review", help="open the app on the review tab for a run")
    review.add_argument("--name", default=None, help="run to review (default: the most recent)")
    review.add_argument("--port", type=int, default=DEFAULT_REVIEW_PORT)
    review.add_argument("--model", default=None, help="override the model used for rewrites")
    review.add_argument("--host", default=DEFAULT_HOST)
    review.add_argument("--no-browser", action="store_true", help="do not open a browser window")

    sub.add_parser("list", help="list stored runs")
    return p


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # The runner starts pytest as `<python> -m pytest ...`. In a packaged .exe,
    # <python> is the .exe itself, so that call arrives here: hand it to pytest.
    if argv[:2] == ["-m", "pytest"]:
        import pytest
        return int(pytest.main(argv[2:]))
    args = _build_parser().parse_args(argv)

    if args.command == "list":
        runs = st.list_runs()
        if not runs:
            print("No runs yet.")
            return 0
        print(f"{'run':<24} {'last updated':<20} status")
        for name, updated in runs:
            s = st.load(name)
            reviewed = sum(1 for t in s["tests"] if t.get("decision"))
            print(f"{name:<24} {updated:<20} {reviewed}/{len(s['tests'])} tests reviewed")
        return 0

    if args.command == "run":
        from .pipeline import run_pipeline, summarise
        cfg = Config(model=args.model, host=args.host,
                     max_attempts=max(1, args.attempts), temperature=args.temperature)
        try:
            state = run_pipeline(args.source, args.requirements, cfg, name=args.name,
                                 mode=args.doc_format, import_paths=args.import_path)
        except LLMError as exc:
            print(f"\nOllama error: {exc}", file=sys.stderr)
            return 2
        except (FileNotFoundError, ValueError) as exc:
            print(f"\nError: {exc}", file=sys.stderr)
            return 2
        print(summarise(state))
        print(f"\nNext: python -m agent review --name {state['name']}")
        return 0

    if args.command == "ui":
        from .ui import launch
        launch(None, port=args.port, model=args.model, host=args.host,
               open_browser=not args.no_browser)
        return 0

    if args.command == "review":
        from .ui import launch
        try:
            name = args.name or st.latest_run()
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        launch(name, port=args.port, model=args.model, host=args.host,
               open_browser=not args.no_browser, tab="review")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
