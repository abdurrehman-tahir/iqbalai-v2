"""JSONB shapes for Flow 9 intelligence tables (T-268) — validated on write."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class QueueContext(BaseModel):
    """Task-specific metadata stored in ``student_question_queue.context`` (ARCH §4.10)."""

    model_config = ConfigDict(extra="forbid")

    source_event_id: str | None = Field(default=None, max_length=64)
    flashcard_id: str | None = Field(default=None, max_length=36)
    collected_question_id: str | None = Field(default=None, max_length=36)
    topic_id: str | None = Field(default=None, max_length=64)
    note: str | None = Field(default=None, max_length=500)

    def to_jsonb(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_jsonb(cls, raw: object) -> QueueContext:
        if raw is None:
            return cls()
        if isinstance(raw, dict):
            return cls.model_validate(raw)
        raise ValueError("student_question_queue.context must be a JSON object")


class QuestionBankAnswerPayload(BaseModel):
    """Answer payload stored in ``question_bank.answer_jsonb``.

    Quiz ingest copies MCQ keys; collected/generated items may carry free-text.
    """

    model_config = ConfigDict(extra="forbid")

    text: str | None = Field(default=None, max_length=8000)
    correct_key: str | None = Field(default=None, max_length=16)
    options: list[dict[str, str]] | None = None

    def to_jsonb(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude_none=True)

    @classmethod
    def from_jsonb(cls, raw: object) -> QuestionBankAnswerPayload:
        if isinstance(raw, dict):
            return cls.model_validate(raw)
        raise ValueError("question_bank.answer_jsonb must be a JSON object")
