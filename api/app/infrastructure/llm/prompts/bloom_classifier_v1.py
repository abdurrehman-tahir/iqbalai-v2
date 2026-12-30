"""Bloom's taxonomy classifier typed prompt — T-273 (Flow 9 §3.3 / ARCH §8.6)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.infrastructure.llm.types import PromptCall

PROMPT_VERSION = "bloom_classifier.v1"

BloomLabel = Literal["remember", "understand", "apply", "analyse", "evaluate", "create"]


class BloomClassifierInput(BaseModel):
    question_text: str = Field(min_length=1, max_length=8000)
    target_language: Literal["en", "ur", "sd", "ps"] = "en"


class BloomClassifierOutput(BaseModel):
    bloom_level: BloomLabel
    rationale: str = Field(default="", max_length=1000)


SYSTEM = """You classify a secondary-school question into one Bloom level.

Return ONLY valid JSON:
{{
  "bloom_level": "remember" | "understand" | "apply" | "analyse" | "evaluate" | "create",
  "rationale": "brief reason"
}}

Definitions:
- remember — recall a fact or term
- understand — explain or interpret
- apply — use a rule in a new situation
- analyse — break into parts or compare
- evaluate — judge with criteria
- create — produce a new artefact or plan

Rules:
- Pick exactly one level.
- Respond with rationale in {target_language}.
- No markdown fences or commentary — JSON only.
"""


def render(inp: BloomClassifierInput) -> PromptCall:
    """Render a PromptCall for Bloom classification (pure, no I/O)."""
    system = SYSTEM.format(target_language=inp.target_language)
    user = f"Question: {inp.question_text}\n"
    return PromptCall(
        version=PROMPT_VERSION,
        system=system,
        user=user,
        temperature=0.1,
        max_tokens=256,
    )
