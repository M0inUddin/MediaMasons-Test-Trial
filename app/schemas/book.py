from typing import Literal

from pydantic import BaseModel, EmailStr, Field

OutputFormat = Literal["docx", "pdf", "txt"]
ResearchMode = Literal["none", "web", "byod"]


class BookCreate(BaseModel):
    """Request body for creating a book workflow record."""

    title: str = Field(
        ...,
        min_length=1,
        description="Book title used in outline, chapter, and output generation.",
        examples=["Practical AI Automation for Small Businesses"],
    )
    notes_on_outline_before: str = Field(
        ...,
        min_length=1,
        description="Editor notes required before the first outline can be generated.",
        examples=["Create a practical, non-technical business book."],
    )
    requested_output_formats: list[OutputFormat] = Field(
        default_factory=lambda: ["docx", "pdf", "txt"],
        description="Final draft output formats to generate during compilation.",
    )
    editor_email: EmailStr | None = Field(
        default=None,
        description="Optional notification recipient for this book.",
    )
    research_mode: ResearchMode = Field(
        default="none",
        description="Use 'web' to enable OpenAI web search for generation, or 'none' for prompt-only generation.",
    )


class BookRecord(BaseModel):
    id: str
    title: str
    notes_on_outline_before: str | None = None
    outline: str | None = None
    status_outline_notes: str | None = None
    notes_on_outline_after: str | None = None
    final_review_notes_status: str | None = None
    final_review_notes: str | None = None
    book_output_status: str | None = None


class WorkflowResult(BaseModel):
    book_id: str
    status: str
    message: str
