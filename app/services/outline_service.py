import logging

from app.core.exceptions import WorkflowPausedError
from app.models.workflow import BookOutputStatus
from app.repositories.books import BooksRepository
from app.services.ai.openai_responses import OpenAIResponsesService
from app.services.ai.prompts import OUTLINE_INSTRUCTIONS, outline_prompt

logger = logging.getLogger(__name__)


class OutlineService:
    def __init__(self, books: BooksRepository, ai: OpenAIResponsesService) -> None:
        self.books = books
        self.ai = ai

    def generate_outline(self, book_id: str) -> dict:
        book = self.books.get(book_id)
        notes = book.get("notes_on_outline_before")
        if not notes:
            self.books.update(
                book_id,
                {"book_output_status": BookOutputStatus.PAUSED.value},
            )
            raise WorkflowPausedError(
                "Outline generation is paused because notes_on_outline_before is missing.",
                details={"book_id": book_id, "required_field": "notes_on_outline_before"},
            )

        logger.info(
            "Generating outline book_id=%s research_mode=%s",
            book_id,
            book.get("research_mode"),
        )
        prompt = outline_prompt(
            title=book["title"],
            notes=notes,
            revision_notes=book.get("notes_on_outline_after"),
        )
        outline = self.ai.generate_text(
            instructions=OUTLINE_INSTRUCTIONS,
            prompt=prompt,
            use_web_search=book.get("research_mode") == "web",
        )
        self.books.insert_outline_version(
            {
                "book_id": book_id,
                "outline": outline,
                "notes_used": book.get("notes_on_outline_after") or notes,
                "prompt_input": {
                    "title": book["title"],
                    "notes_on_outline_before": notes,
                    "notes_on_outline_after": book.get("notes_on_outline_after"),
                    "research_mode": book.get("research_mode"),
                },
            }
        )
        logger.info("Outline generated book_id=%s outline_chars=%s", book_id, len(outline))
        return self.books.update(
            book_id,
            {
                "outline": outline,
                "book_output_status": BookOutputStatus.OUTLINE_READY.value,
            },
        )
