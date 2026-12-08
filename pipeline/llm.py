"""Claude helper: one structured-output call with refusal fallback."""
from __future__ import annotations

from typing import TypeVar

import anthropic
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def ask_structured(cfg: dict, system: str, prompt: str, schema: type[T]) -> T:
    """Ask Claude and get back a validated pydantic object.

    Uses server-side fallbacks so a safety decline on the main model is
    retried on a fallback model inside the same call.
    """
    s = cfg["script"]
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    response = client.beta.messages.parse(
        model=s.get("model", "claude-opus-5-5"),
        max_tokens=s.get("max_tokens", 16000),
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": s.get("effort", "medium")},
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_format=schema,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Claude declined the request: {response.stop_details}")
    if response.parsed_output is None:
        raise RuntimeError(f"No structured output (stop_reason={response.stop_reason})")
    return response.parsed_output
