from typing import Literal

from pydantic import BaseModel, Field

ReviewStatusValue = Literal["yes", "no", "no_notes_needed"]


class OutlineReviewUpdate(BaseModel):
    """Human review update for a generated outline."""

    status_outline_notes: ReviewStatusValue = Field(
        ...,
        description="'no_notes_needed' approves the outline; 'yes' means notes are provided; 'no' pauses the workflow.",
    )
    notes_on_outline_after: str | None = Field(
        default=None,
        description="Editor notes to store after reviewing the outline.",
    )
    regenerate: bool = Field(
        default=False,
        description="When true with status 'yes', regenerate the outline using notes_on_outline_after.",
    )


class ChapterReviewUpdate(BaseModel):
    """Human review update for a generated chapter."""

    chapter_notes_status: ReviewStatusValue = Field(
        ...,
        description="'no_notes_needed' approves the chapter; 'yes' means notes are provided; 'no' returns it to pending.",
    )
    chapter_notes: str | None = Field(
        default=None,
        description="Editor notes to store for this chapter.",
    )
    regenerate: bool = Field(
        default=False,
        description="When true with status 'yes', regenerate the chapter using chapter_notes.",
    )


class FinalReviewUpdate(BaseModel):
    """Final manuscript review gate before compilation."""

    final_review_notes_status: ReviewStatusValue = Field(
        ...,
        description="'no_notes_needed' allows compilation; 'yes' records final notes; 'no' pauses output generation.",
    )
    final_review_notes: str | None = Field(
        default=None,
        description="Optional final manuscript notes before compiling outputs.",
    )
