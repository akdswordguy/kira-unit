"""Thin wrapper over a local Ollama server. No API keys, no network egress."""

from __future__ import annotations

import re

from .config import Config

_FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


class LLMError(RuntimeError):
    pass


class LLM:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        try:
            from ollama import Client
        except ImportError as exc:  # pragma: no cover
            raise LLMError("The 'ollama' package is missing. pip install -r requirements.txt") from exc
        self._client = Client(host=cfg.host)

    def check(self) -> None:
        """Fail early and clearly if Ollama or the model is not there."""
        try:
            tags = self._client.list()
        except Exception as exc:
            raise LLMError(
                f"Cannot reach Ollama at {self.cfg.host}. Start it with 'ollama serve'.\n  {exc}"
            ) from exc
        models = {m.get("model") or m.get("name") for m in (tags.get("models") or [])}
        if self.cfg.model not in models:
            raise LLMError(
                f"Model '{self.cfg.model}' is not pulled. Run: ollama pull {self.cfg.model}\n"
                f"  Available: {', '.join(sorted(m for m in models if m)) or '(none)'}"
            )

    def chat(self, system: str, user: str) -> str:
        try:
            resp = self._client.chat(
                model=self.cfg.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                options={"temperature": self.cfg.temperature},
            )
        except Exception as exc:
            raise LLMError(f"Ollama call failed: {exc}") from exc
        return (resp.get("message") or {}).get("content", "") or ""


def extract_code(reply: str) -> str:
    """Pull the python out of a chat reply, fenced or not."""
    blocks = _FENCE.findall(reply)
    if blocks:
        return max(blocks, key=len).strip() + "\n"
    # Unfenced: drop any leading prose before the first plausible code line.
    lines = reply.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^\s*(import |from |@|def |class |#)", line):
            return "\n".join(lines[i:]).strip() + "\n"
    return reply.strip() + "\n"
