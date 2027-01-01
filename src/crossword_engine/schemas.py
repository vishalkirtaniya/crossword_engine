"""Pydantic models for what the LLM produces and what we save."""

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from crossword_engine.enums import PersonaName


class DraftModel(BaseModel):
    """Base for everything the LLM must produce."""

    # WHY forbid extra fields: a reply in the wrong shape is retried, not half-read.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class FrozenModel(DraftModel):
    """Base for records that never change once created."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class MoveDraft(DraftModel):
    word: str = Field(min_length=2, description="The clue id, for example 3A")
    guess: str = Field(default="", description="The answer, or empty if unknown")

    @field_validator("word")
    @classmethod
    def _upper_id(cls, value: str) -> str:
        return value.upper()

    @field_validator("guess", mode="before")
    @classmethod
    def _letters_only(cls, value: object) -> str:
        # WHY clean rather than reject: "new delhi" is a right answer badly typed.
        return re.sub(r"[^A-Z]", "", str(value or "").upper())


class Attempt(FrozenModel):
    word: str
    guess: str


class Play(FrozenModel):
    """One persona's game, in the shape of the puzzle file."""

    persona: PersonaName
    attempts: list[Attempt]
    gave_up: bool
    words_solved: int = Field(ge=0, le=8)
