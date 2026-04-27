from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.dependencies import get_books_repository, get_current_user
from app.repositories.books import BooksRepository
from app.schemas.book import BookCreate

router = APIRouter(
    prefix="/books",
    tags=["books"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "",
    summary="Create book workflow",
    description=(
        "Creates a new book record in Supabase. The record stores the title, "
        "editor outline notes, requested output formats, optional editor email, "
        "and research mode. It does not generate content immediately; call the "
        "workflow outline endpoint next."
    ),
    response_description="Created book record.",
)
def create_book(
    payload: BookCreate, books: BooksRepository = Depends(get_books_repository)
) -> dict:
    return books.create(
        {
            "title": payload.title,
            "notes_on_outline_before": payload.notes_on_outline_before,
            "requested_output_formats": payload.requested_output_formats,
            "editor_email": str(payload.editor_email) if payload.editor_email else None,
            "research_mode": payload.research_mode,
        }
    )


@router.get(
    "",
    summary="List recent books",
    description=(
        "Returns recent book workflow records ordered by creation date. "
        "Use the `limit` query parameter to control how many records are returned."
    ),
    response_description="Recent book records.",
)
def list_books(
    limit: Annotated[
        int,
        Query(
            ge=1,
            le=100,
            description="Maximum number of recent books to return.",
        ),
    ] = 25,
    books: BooksRepository = Depends(get_books_repository),
) -> list[dict]:
    return books.list_recent(limit=limit)


@router.get(
    "/{book_id}",
    summary="Get book by ID",
    description=(
        "Fetches a single book workflow record, including outline/review fields "
        "and output status. Returns 404 when the book ID does not exist."
    ),
    response_description="Book workflow record.",
)
def get_book(
    book_id: Annotated[str, Path(description="Supabase UUID of the book record.")],
    books: BooksRepository = Depends(get_books_repository),
) -> dict:
    return books.get(book_id)
