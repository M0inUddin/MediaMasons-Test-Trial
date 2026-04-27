import logging
import re

from app.core.exceptions import WorkflowPausedError
from app.models.workflow import ChapterStatus
from app.repositories.books import BooksRepository
from app.repositories.chapters import ChaptersRepository
from app.services.ai.openai_responses import OpenAIResponsesService
from app.services.ai.prompts import (
    CHAPTER_INSTRUCTIONS,
    SUMMARY_INSTRUCTIONS,
    chapter_prompt,
    summary_prompt,
)

logger = logging.getLogger(__name__)


class ChapterService:
    def __init__(
        self,
        books: BooksRepository,
        chapters: ChaptersRepository,
        ai: OpenAIResponsesService,
    ) -> None:
        self.books = books
        self.chapters = chapters
        self.ai = ai

    def generate_chapter(
        self, book_id: str, chapter_number: int, chapter_title: str | None = None
    ) -> dict:
        book = self.books.get(book_id)
        if not book.get("outline"):
            raise WorkflowPausedError(
                "Chapter generation is paused because the book outline does not exist yet.",
                details={"book_id": book_id, "required_field": "outline"},
            )

        existing = self.chapters.get_by_number(book_id, chapter_number)
        if existing and existing.get("chapter_notes_status") == "yes" and not existing.get("chapter_notes"):
            raise WorkflowPausedError(
                "Chapter regeneration is paused because chapter_notes_status is yes but chapter_notes is empty.",
                details={
                    "book_id": book_id,
                    "chapter_number": chapter_number,
                    "required_field": "chapter_notes",
                },
            )

        chapter_notes = existing.get("chapter_notes") if existing else None
        title = chapter_title or self._infer_chapter_title(
            book["outline"], chapter_number
        )
        previous_summaries = self._previous_summaries(book_id, chapter_number)

        logger.info(
            "Generating chapter book_id=%s chapter_number=%s research_mode=%s previous_summary_chars=%s",
            book_id,
            chapter_number,
            book.get("research_mode"),
            len(previous_summaries),
        )
        prompt = chapter_prompt(
            title=book["title"],
            outline=book["outline"],
            chapter_number=chapter_number,
            chapter_title=title,
            previous_summaries=previous_summaries,
            chapter_notes=chapter_notes,
        )
        content = self.ai.generate_text(
            instructions=CHAPTER_INSTRUCTIONS,
            prompt=prompt,
            use_web_search=book.get("research_mode") == "web",
        )
        summary = self.ai.generate_text(
            instructions=SUMMARY_INSTRUCTIONS,
            prompt=summary_prompt(chapter_number, content),
        )

        chapter = self.chapters.upsert(
            {
                "book_id": book_id,
                "chapter_number": chapter_number,
                "chapter_title": title,
                "content": content,
                "summary": summary,
                "status": ChapterStatus.GENERATED.value,
            }
        )
        self.chapters.insert_version(
            {
                "chapter_id": chapter["id"],
                "content": content,
                "summary": summary,
                "notes_used": chapter_notes,
                "prompt_input": {
                    "chapter_number": chapter_number,
                    "chapter_title": title,
                    "previous_summaries": previous_summaries,
                    "research_mode": book.get("research_mode"),
                },
            }
        )
        logger.info(
            "Chapter generated book_id=%s chapter_number=%s content_chars=%s summary_chars=%s",
            book_id,
            chapter_number,
            len(content),
            len(summary),
        )
        return chapter

    def _previous_summaries(self, book_id: str, chapter_number: int) -> str:
        chapters = self.chapters.list_for_book(book_id)
        summaries = [
            f"Chapter {chapter['chapter_number']}: {chapter.get('summary')}"
            for chapter in chapters
            if chapter["chapter_number"] < chapter_number and chapter.get("summary")
        ]
        return "\n\n".join(summaries)

    def _infer_chapter_title(self, outline: str, chapter_number: int) -> str:
        pattern = re.compile(
            rf"chapter\s+{chapter_number}\s*[:.\-]\s*(.+)", re.IGNORECASE
        )
        for line in outline.splitlines():
            match = pattern.search(line.strip("#* -"))
            if match:
                return match.group(1).strip()
        return f"Chapter {chapter_number}"
