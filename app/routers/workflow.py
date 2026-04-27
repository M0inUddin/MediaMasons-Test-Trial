from typing import Annotated

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, Field

from app.api.dependencies import (
    get_chapter_service,
    get_current_user,
    get_review_service,
    get_workflow_service,
)
from app.schemas.review import ChapterReviewUpdate, FinalReviewUpdate, OutlineReviewUpdate
from app.services.chapter_service import ChapterService
from app.services.review_service import ReviewService
from app.services.workflow_service import WorkflowService

router = APIRouter(
    prefix="/workflow",
    tags=["workflow"],
    dependencies=[Depends(get_current_user)],
)


class ChapterGenerateRequest(BaseModel):
    """Request body for generating one chapter."""

    chapter_number: int = Field(
        ...,
        ge=1,
        description="Chapter number to generate or regenerate.",
        examples=[1],
    )
    chapter_title: str | None = Field(
        default=None,
        description="Optional explicit chapter title. If omitted, the service tries to infer it from the outline.",
        examples=["Getting Started With Automation"],
    )


@router.post(
    "/import-excel",
    summary="Import book requests from Excel",
    description=(
        "Reads the configured Excel workbook from INPUT_EXCEL_PATH, validates the "
        "`Book Requests` sheet, and creates book workflow records. Duplicate rows "
        "with the same title and outline notes are skipped and returned with "
        "`import_status=skipped_existing`."
    ),
    response_description="Imported or skipped book records.",
)
def import_excel(
    workflow: WorkflowService = Depends(get_workflow_service),
) -> list[dict]:
    return workflow.import_books_from_excel()


@router.post(
    "/books/{book_id}/outline",
    summary="Generate outline",
    description=(
        "Generates or regenerates a book outline with the OpenAI Responses API. "
        "The book must have `notes_on_outline_before`. If `research_mode` is `web`, "
        "the request enables OpenAI web search. The generated outline is saved on "
        "the book and inserted into `outline_versions`."
    ),
    response_description="Updated book record with generated outline.",
)
def generate_outline(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    workflow: WorkflowService = Depends(get_workflow_service),
) -> dict:
    return workflow.run_outline_stage(book_id)


@router.patch(
    "/books/{book_id}/outline-review",
    summary="Update outline review",
    description=(
        "Stores the editor's review decision for the generated outline. "
        "`no_notes_needed` approves the outline and moves the workflow toward "
        "chapter generation. `yes` with `regenerate=true` requires notes and "
        "immediately regenerates the outline. `no` pauses the workflow."
    ),
    response_description="Updated book record, or regenerated outline when requested.",
)
def update_outline_review(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    payload: OutlineReviewUpdate,
    review: ReviewService = Depends(get_review_service),
) -> dict:
    return review.update_outline_review(
        book_id=book_id,
        status=payload.status_outline_notes,
        notes=payload.notes_on_outline_after,
        regenerate=payload.regenerate,
    )


@router.post(
    "/books/{book_id}/chapters",
    summary="Generate chapter",
    description=(
        "Generates one chapter for a book using the saved outline, optional chapter "
        "review notes, and summaries from previous chapters. The generated content "
        "and summary are upserted into `chapters`, and a version is inserted into "
        "`chapter_versions`."
    ),
    response_description="Generated chapter record.",
)
def generate_chapter(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    payload: ChapterGenerateRequest,
    chapters: ChapterService = Depends(get_chapter_service),
) -> dict:
    return chapters.generate_chapter(
        book_id=book_id,
        chapter_number=payload.chapter_number,
        chapter_title=payload.chapter_title,
    )


@router.patch(
    "/books/{book_id}/chapters/{chapter_number}/review",
    summary="Update chapter review",
    description=(
        "Stores the editor's review decision for one chapter. "
        "`no_notes_needed` approves the chapter. `yes` with `regenerate=true` "
        "requires chapter notes and immediately regenerates the chapter. `no` "
        "returns the chapter to pending."
    ),
    response_description="Updated or regenerated chapter record.",
)
def update_chapter_review(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    chapter_number: Annotated[int, Path(ge=1, description="Chapter number being reviewed.")],
    payload: ChapterReviewUpdate,
    review: ReviewService = Depends(get_review_service),
) -> dict:
    return review.update_chapter_review(
        book_id=book_id,
        chapter_number=chapter_number,
        status=payload.chapter_notes_status,
        notes=payload.chapter_notes,
        regenerate=payload.regenerate,
    )


@router.patch(
    "/books/{book_id}/final-review",
    summary="Update final review",
    description=(
        "Stores the final manuscript review decision. `no_notes_needed` or provided "
        "final notes moves the book to `ready_to_compile`; otherwise the workflow "
        "is paused until review is complete."
    ),
    response_description="Updated book record.",
)
def update_final_review(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    payload: FinalReviewUpdate,
    review: ReviewService = Depends(get_review_service),
) -> dict:
    return review.update_final_review(
        book_id=book_id,
        status=payload.final_review_notes_status,
        notes=payload.final_review_notes,
    )


@router.post(
    "/books/{book_id}/compile",
    summary="Compile final draft",
    description=(
        "Compiles approved chapters into the requested DOCX, PDF, and/or TXT files, "
        "writes them under OUTPUT_DIR, uploads them to Supabase Storage, and records "
        "metadata in the `outputs` table. The final review gate must be approved or "
        "contain final review notes."
    ),
    response_description="Output metadata records for generated files.",
)
def compile_final_draft(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    workflow: WorkflowService = Depends(get_workflow_service),
) -> list[dict]:
    return workflow.compile_final_draft(book_id)
