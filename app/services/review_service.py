import logging

from app.core.exceptions import RecordNotFoundError, WorkflowPausedError
from app.models.workflow import BookOutputStatus, ChapterStatus
from app.repositories.books import BooksRepository
from app.repositories.chapters import ChaptersRepository
from app.services.chapter_service import ChapterService
from app.services.outline_service import OutlineService

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(
        self,
        *,
        books: BooksRepository,
        chapters: ChaptersRepository,
        outline_service: OutlineService,
        chapter_service: ChapterService,
    ) -> None:
        self.books = books
        self.chapters = chapters
        self.outline_service = outline_service
        self.chapter_service = chapter_service

    def update_outline_review(
        self,
        *,
        book_id: str,
        status: str,
        notes: str | None,
        regenerate: bool,
    ) -> dict:
        payload: dict = {"status_outline_notes": status}
        if notes is not None:
            payload["notes_on_outline_after"] = notes

        if status == "no_notes_needed":
            payload["book_output_status"] = BookOutputStatus.CHAPTERS_IN_PROGRESS.value
        elif status in {"yes", "no"}:
            payload["book_output_status"] = BookOutputStatus.PAUSED.value

        logger.info(
            "Updating outline review book_id=%s status=%s regenerate=%s notes_present=%s",
            book_id,
            status,
            regenerate,
            bool(notes),
        )
        book = self.books.update(book_id, payload)

        if status == "yes" and regenerate:
            if not notes:
                raise WorkflowPausedError(
                    "Outline regeneration requested but notes_on_outline_after is empty.",
                    details={"book_id": book_id, "required_field": "notes_on_outline_after"},
                )
            return self.outline_service.generate_outline(book_id)

        return book

    def update_chapter_review(
        self,
        *,
        book_id: str,
        chapter_number: int,
        status: str,
        notes: str | None,
        regenerate: bool,
    ) -> dict:
        chapter = self.chapters.get_by_number(book_id, chapter_number)
        if not chapter:
            raise RecordNotFoundError(
                "Chapter not found.",
                details={"book_id": book_id, "chapter_number": chapter_number},
            )

        payload: dict = {"chapter_notes_status": status}
        if notes is not None:
            payload["chapter_notes"] = notes

        if status == "no_notes_needed":
            payload["status"] = ChapterStatus.APPROVED.value
        elif status == "yes":
            payload["status"] = ChapterStatus.WAITING_FOR_NOTES.value
        else:
            payload["status"] = ChapterStatus.PENDING.value

        logger.info(
            "Updating chapter review book_id=%s chapter_number=%s status=%s regenerate=%s notes_present=%s",
            book_id,
            chapter_number,
            status,
            regenerate,
            bool(notes),
        )
        updated = self.chapters.update(chapter["id"], payload)

        if status == "yes" and regenerate:
            if not notes:
                raise WorkflowPausedError(
                    "Chapter regeneration requested but chapter_notes is empty.",
                    details={
                        "book_id": book_id,
                        "chapter_number": chapter_number,
                        "required_field": "chapter_notes",
                    },
                )
            return self.chapter_service.generate_chapter(
                book_id=book_id,
                chapter_number=chapter_number,
                chapter_title=updated.get("chapter_title"),
            )

        return updated

    def update_final_review(
        self,
        *,
        book_id: str,
        status: str,
        notes: str | None,
    ) -> dict:
        payload: dict = {"final_review_notes_status": status}
        if notes is not None:
            payload["final_review_notes"] = notes

        if status == "no_notes_needed" or notes:
            payload["book_output_status"] = BookOutputStatus.READY_TO_COMPILE.value
        else:
            payload["book_output_status"] = BookOutputStatus.PAUSED.value

        logger.info(
            "Updating final review book_id=%s status=%s notes_present=%s",
            book_id,
            status,
            bool(notes),
        )
        return self.books.update(book_id, payload)
