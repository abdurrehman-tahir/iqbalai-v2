"""Formal Flow 9 misconception vs knowledge-gap detector — T-271.

Shares the T-157 ``question_classifier_v1`` prompt family. LLM path goes
through ``app.infrastructure.llm.client.chat``; heuristic fallback keeps the
collected row if the provider fails. Lecture in-session classification is
unchanged (M-12 T-157).
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal, cast

import structlog

from app.features.intelligence.models import (
    CollectionClassification,
    IndependentCollectedQuestion,
    SchoolCollectedQuestion,
)
from app.features.student_questions.classifier import classify_question
from app.infrastructure.llm.client import chat
from app.infrastructure.llm.prompts.question_classifier_v1 import (
    PROMPT_VERSION,
    QuestionClassifierInput,
    QuestionClassifierOutput,
    render,
)

logger = structlog.get_logger(__name__)

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)

CollectedRow = SchoolCollectedQuestion | IndependentCollectedQuestion


def _parse_output(raw: str) -> QuestionClassifierOutput:
    text = _JSON_FENCE_RE.sub("", raw.strip()).strip()
    payload = json.loads(text)
    if not isinstance(payload, dict):
        raise ValueError("classifier output must be a JSON object")
    return QuestionClassifierOutput.model_validate(payload)


def _to_collection(
    label: Literal["misconception", "knowledge_gap"],
) -> CollectionClassification:
    if label == "misconception":
        return CollectionClassification.MISCONCEPTION
    return CollectionClassification.KNOWLEDGE_GAP


async def classify_collected_text(
    *,
    question_text: str,
    highlight_text: str | None = None,
    lecture_excerpt: str = "",
    target_language: str = "en",
) -> tuple[CollectionClassification, str, str]:
    """Return (label, prompt_version, source) — source is ``llm`` or ``heuristic``."""
    lang: Literal["en", "ur", "sd", "ps"] = (
        cast(Literal["en", "ur", "sd", "ps"], target_language)
        if target_language in {"en", "ur", "sd", "ps"}
        else "en"
    )
    inp = QuestionClassifierInput(
        question_text=question_text,
        highlight_text=highlight_text,
        lecture_excerpt=lecture_excerpt,
        target_language=lang,
    )
    prompt = render(inp)
    try:
        raw = await chat(
            messages=[
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": prompt.user},
            ],
            task="student_qa",
            temperature=prompt.temperature,
            max_tokens=prompt.max_tokens,
        )
        parsed = _parse_output(raw)
        logger.info(
            "intelligence_classifier_llm",
            prompt_version=PROMPT_VERSION,
            classification=parsed.classification,
        )
        return _to_collection(parsed.classification), PROMPT_VERSION, "llm"
    except Exception as exc:
        fallback = classify_question(
            question_text=question_text,
            highlight_text=highlight_text,
            lecture_excerpt=lecture_excerpt,
            target_language=lang,
        )
        logger.warning(
            "intelligence_classifier_fallback",
            prompt_version=PROMPT_VERSION,
            error=str(exc),
            classification=fallback.classification,
        )
        label: Literal["misconception", "knowledge_gap"] = (
            "misconception" if fallback.classification == "misconception" else "knowledge_gap"
        )
        return _to_collection(label), PROMPT_VERSION, "heuristic"


async def apply_classification(
    row: CollectedRow,
    *,
    highlight_text: str | None = None,
    lecture_excerpt: str = "",
) -> CollectedRow:
    """Persist the formal label on an already-collected question row."""
    label, version, source = await classify_collected_text(
        question_text=row.question_text,
        highlight_text=highlight_text,
        lecture_excerpt=lecture_excerpt,
    )
    row.classification = label
    row.classifier_prompt_version = version
    logger.info(
        "intelligence_classification_persisted",
        collected_id=row.id,
        classification=label.value,
        prompt_version=version,
        source=source,
    )
    return row


def classification_payload(row: CollectedRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "classification": row.classification.value,
        "classifier_prompt_version": row.classifier_prompt_version,
    }
