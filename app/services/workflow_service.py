import logging
from pathlib import Path

from app.core.config import Settings
from app.core.exceptions import WorkflowPausedError
from app.models.workflow import BookOutputStatus
from app.repositories.books import BooksRepository
from app.repositories.chapters import ChaptersRepository
from app.repositories.storage import StorageRepository
from app.services.compilation_service import CompilationService
from app.services.input_service import InputWorkbookService
from app.services.notification_service import NotificationService
from app.services.outline_service import OutlineService

logger = logging.getLogger(__name__)


class WorkflowService:
    def __init__(
        self,
        *,
        settings: Settings,
        books: BooksRepository,
        chapters: ChaptersRepository,
        storage: StorageRepository,
        input_workbook: InputWorkbookService,
        outline_service: OutlineService,
        compilation_service: CompilationService,
        notification_service: NotificationService,
    ) -> None:
        self.settings = settings
        self.books = books
        self.chapters = chapters
        self.storage = storage
        self.input_workbook = input_workbook
        self.outline_service = outline_service
        self.compilation_service = compilation_service
        self.notification_service = notification_service

    def import_books_from_excel(self, path: Path | None = None) -> list[dict]:
        resolved_path = path or self.settings.input_excel_path
        logger.info("Importing books from Excel path=%s", resolved_path)
        rows = self.input_workbook.read_books(
            resolved_path,
            max_bytes=self.settings.input_excel_max_bytes,
        )
        imported = []
        for row in rows:
            existing = self.books.find_duplicate(
                title=row["title"],
                notes_on_outline_before=row.get("notes_on_outline_before"),
            )
            if existing:
                logger.info(
                    "Skipping duplicate Excel row row_number=%s existing_book_id=%s title=%s",
                    row.get("source_row_number"),
                    existing.get("id"),
                    row["title"],
                )
                existing["import_status"] = "skipped_existing"
                imported.append(existing)
                continue

            payload = {
                "title": row["title"],
                "notes_on_outline_before": row.get("notes_on_outline_before"),
                "status_outline_notes": row.get("status_outline_notes"),
                "notes_on_outline_after": row.get("notes_on_outline_after"),
                "final_review_notes_status": row.get(
                    "final_review_notes_status"
                ),
                "final_review_notes": row.get("final_review_notes"),
                "requested_output_formats": row.get("requested_output_formats")
                or self.settings.output_formats,
                "editor_email": row.get("editor_email"),
                "research_mode": row.get("research_mode") or "none",
                "book_output_status": BookOutputStatus.PAUSED.value,
            }
            created = self.books.create(payload)
            created["import_status"] = "created"
            imported.append(
                created
            )
        logger.info("Imported books count=%s path=%s", len(imported), resolved_path)
        return imported

    def run_outline_stage(self, book_id: str) -> dict:
        logger.info("Running outline stage book_id=%s", book_id)
        book = self.outline_service.generate_outline(book_id)
        self.notification_service.notify_review_needed(
            book_id=book_id,
            event_type="outline_ready",
            subject=f"Outline ready: {book['title']}",
            body=f"The outline for '{book['title']}' is ready for review.",
            recipient=book.get("editor_email"),
        )
        return book

    def compile_final_draft(self, book_id: str) -> list[dict]:
        logger.info("Compiling final draft book_id=%s", book_id)
        book = self.books.get(book_id)
        if book.get("final_review_notes_status") != "no_notes_needed" and not book.get(
            "final_review_notes"
        ):
            self.books.update(
                book_id, {"book_output_status": BookOutputStatus.PAUSED.value}
            )
            raise WorkflowPausedError(
                "Final draft cannot compile until final review is approved or notes are present.",
                details={
                    "book_id": book_id,
                    "required_status": "final_review_notes_status=no_notes_needed",
                    "alternative_required_field": "final_review_notes",
                },
            )

        chapters = self.chapters.list_for_book(book_id)
        paths = self.compilation_service.compile(
            book=book,
            chapters=chapters,
            output_dir=self.settings.output_dir,
            formats=book.get("requested_output_formats")
            or self.settings.output_formats,
        )
        records = []
        for path in paths:
            storage_path = f"{book_id}/{path.name}"
            uploaded_storage_path = self.storage.upload_file(
                local_path=path,
                storage_path=storage_path,
            )
            records.append(
                self.books.insert_output(
                    {
                        "book_id": book_id,
                        "format": path.suffix.lstrip("."),
                        "file_path": str(path),
                        "storage_path": uploaded_storage_path,
                    }
                )
            )
        self.books.update(
            book_id, {"book_output_status": BookOutputStatus.COMPILED.value}
        )
        self.notification_service.notify_review_needed(
            book_id=book_id,
            event_type="final_compiled",
            subject=f"Final draft compiled: {book['title']}",
            body=f"The final draft for '{book['title']}' has been compiled.",
            recipient=book.get("editor_email"),
        )
        logger.info("Final draft compiled book_id=%s output_count=%s", book_id, len(records))
        return records
