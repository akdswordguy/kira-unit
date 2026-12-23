"""Paths, model settings and the UTF-8 environment used for subprocesses."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

ENCODING = "utf-8"

# Where runs and reports are written. From source: the project folder. As a packaged
# .exe (PyInstaller sets sys.frozen): the folder holding the .exe, because the bundle's
# own folder is temporary. KIRA_UNIT_HOME overrides both.
if os.environ.get("KIRA_UNIT_HOME"):
    PROJECT_ROOT = Path(os.environ["KIRA_UNIT_HOME"]).resolve()
elif getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORK_ROOT = PROJECT_ROOT / ".agent_work"
REPORTS_ROOT = PROJECT_ROOT / "reports"

DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = os.environ.get("AGENT_MODEL", "qwen2.5-coder:7b")
DEFAULT_ATTEMPTS = 3
DEFAULT_REVIEW_PORT = 7860

# Gradio must never be reachable from outside this machine.
REVIEW_HOST = "127.0.0.1"


@dataclass
class Config:
    model: str = DEFAULT_MODEL
    host: str = DEFAULT_HOST
    max_attempts: int = DEFAULT_ATTEMPTS
    temperature: float = 0.1


def utf8_env(extra_paths: list[str] | None = None) -> dict[str, str]:
    """A copy of os.environ that forces UTF-8 I/O on Windows."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    if extra_paths:
        existing = env.get("PYTHONPATH", "")
        parts = [p for p in extra_paths if p]
        if existing:
            parts.append(existing)
        env["PYTHONPATH"] = os.pathsep.join(parts)
    return env


def work_dir_for(name: str) -> Path:
    return WORK_ROOT / name


def report_dir_for(name: str) -> Path:
    return REPORTS_ROOT / name
