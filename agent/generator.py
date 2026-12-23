"""Ask the model for tests, then repair them until pytest can collect them."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from .config import Config
from .llm import LLM, extract_code
from .prompts import FEEDBACK, GENERATE, REPAIR, REWRITE, SYSTEM
from .requirements_doc import Requirement, as_prompt_block
from .runner import collect_only, write_harness


@dataclass
class GenerationResult:
    code: str
    attempts: int
    log: list[str]


def _syntax_error(code: str) -> str:
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return f"SyntaxError: {exc.msg} (line {exc.lineno})\n{exc.text or ''}"
    return ""


def generate_tests(
    llm: LLM,
    cfg: Config,
    reqs: list[Requirement],
    surface: str,
    module: str,
    first_name: str,
    work_dir: Path,
    src_dir: Path,
    on_step=print,
) -> GenerationResult:
    req_block = as_prompt_block(reqs)
    prompt = GENERATE.format(
        requirements=req_block, surface=surface, module=module, first_name=first_name
    )
    log: list[str] = []

    code = extract_code(llm.chat(SYSTEM, prompt))
    for attempt in range(1, cfg.max_attempts + 1):
        err = _syntax_error(code)
        if not err:
            write_harness(work_dir, src_dir, code)
            ok, collect_err = collect_only(work_dir, src_dir)
            if ok:
                log.append(f"attempt {attempt}: collected cleanly")
                return GenerationResult(code=code, attempts=attempt, log=log)
            err = collect_err

        log.append(f"attempt {attempt}: {err.splitlines()[0] if err else 'unknown error'}")
        if attempt == cfg.max_attempts:
            break
        on_step(f"  test file did not import; asking the model to repair it "
                f"(attempt {attempt + 1} of {cfg.max_attempts})")
        code = extract_code(
            llm.chat(SYSTEM, REPAIR.format(
                error=err[-3000:], code=code, requirements=req_block, surface=surface))
        )

    write_harness(work_dir, src_dir, code)
    return GenerationResult(code=code, attempts=cfg.max_attempts, log=log)


def rewrite_test(
    llm: LLM,
    code: str,
    requirement: str,
    note: str,
    failure_kind: str,
    surface: str,
    module: str,
) -> str:
    reply = llm.chat(SYSTEM, REWRITE.format(
        requirement=requirement or "(no requirement tagged)",
        note=note or "(no note given)",
        failure_kind=failure_kind or "(not classified)",
        code=code,
        surface=surface,
        module=module,
    ))
    return extract_code(reply).strip()


def ask_for_changes(llm: LLM, instruction: str, code: str, requirements: str,
                    surface: str, module: str) -> str:
    """The model's added or changed tests for a reviewer's free-text request."""
    reply = llm.chat(SYSTEM, FEEDBACK.format(
        instruction=instruction.strip(), requirements=requirements, surface=surface,
        module=module, code=code))
    return extract_code(reply)
