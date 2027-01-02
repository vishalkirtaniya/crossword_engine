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
    others: list[str] = Field(
        default_factory=list, description="Other possible answers"
    )

    @field_validator("word")
    @classmethod
    def _upper_id(cls, value: str) -> str:
        return value.upper()

    @field_validator("guess", mode="before")
    @classmethod
    def _letters_only(cls, value: object) -> str:
        # WHY clean rather than reject: "new delhi" is a right answer badly typed.
        return re.sub(r"[^A-Z]", "", str(value or "").upper())

    @field_validator("others", mode="before")
    @classmethod
    def _clean_others(cls, value: object) -> list[str]:
        return [cls._letters_only(v) for v in (value or [])][:4]


class Attempt(FrozenModel):
    word: str
    guess: str


class Play(FrozenModel):
    """One persona's game, in the shape of the puzzle file."""

    persona: PersonaName
    attempts: list[Attempt]
    gave_up: bool
    words_solved: int = Field(ge=0, le=8)


class CandidateDraft(DraftModel):
    article: int = Field(description="Number of the article the answer comes from")
    answer: str
    evidence: str = Field(
        description="Sentence copied from that article, containing the answer"
    )
    easy_clue: str
    hard_clue: str

    @field_validator("answer")
    @classmethod
    def _capitals(cls, value: str) -> str:
        return value.upper()  # length and letters are filtered in code, item by item


class CandidateList(DraftModel):
    candidates: list[CandidateDraft]


class Verdict(DraftModel):
    id: int
    supported: bool


class VerdictList(DraftModel):
    verdicts: list[Verdict]


class Strategy(FrozenModel):
    """Everything the creator may change between rounds."""

    version: int = Field(ge=0)
    hard_clue_share: float = Field(ge=0, le=1)
    max_headline_answers: int = Field(ge=0, le=8)
    topic_limits: dict[str, int]
    clue_rules: list[str]
    # learned from play logs; empty in version 0
    solve_counts: dict[str, list[int]] = Field(default_factory=dict)
    reason: str = ""


class RuleUpdate(DraftModel):
    """What the reflector may propose after a round."""

    add: str = ""  # empty means no new rule
    replace: int | None = None  # number of a learned rule to swap out
    reason: str = ""
