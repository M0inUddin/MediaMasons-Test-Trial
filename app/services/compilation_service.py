import logging
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.core.exceptions import WorkflowError

logger = logging.getLogger(__name__)


class CompilationService:
    def compile(
        self, *, book: dict, chapters: list[dict], output_dir: Path, formats: list[str]
    ) -> list[Path]:
        if not chapters:
            raise WorkflowError(
                "Cannot compile final draft because no chapters exist.",
                details={"book_id": book.get("id")},
            )

        book_dir = output_dir / str(book["id"])
        try:
            book_dir.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            logger.exception("Failed to create output directory path=%s", book_dir)
            raise WorkflowError(
                "Could not create output directory for final draft.",
                details={"book_id": book.get("id"), "output_dir": str(book_dir)},
            ) from exc

        ordered_chapters = sorted(
            chapters, key=lambda chapter: chapter["chapter_number"]
        )
        paths: list[Path] = []

        try:
            if "txt" in formats:
                paths.append(self._write_txt(book, ordered_chapters, book_dir))
            if "docx" in formats:
                paths.append(self._write_docx(book, ordered_chapters, book_dir))
            if "pdf" in formats:
                paths.append(self._write_pdf(book, ordered_chapters, book_dir))
        except Exception as exc:
            logger.exception(
                "Failed to compile final draft book_id=%s formats=%s",
                book.get("id"),
                formats,
            )
            raise WorkflowError(
                "Final draft file generation failed.",
                details={"book_id": book.get("id"), "formats": formats},
            ) from exc

        if not paths:
            raise WorkflowError(
                "No supported output formats were requested.",
                details={"book_id": book.get("id"), "formats": formats},
            )

        return paths

    def _write_txt(self, book: dict, chapters: list[dict], book_dir: Path) -> Path:
        path = book_dir / "final_draft.txt"
        content = [book["title"], ""]
        for chapter in chapters:
            content.extend(
                [
                    chapter.get("chapter_title")
                    or f"Chapter {chapter['chapter_number']}",
                    "",
                    chapter.get("content") or "",
                    "",
                ]
            )
        path.write_text("\n".join(content), encoding="utf-8")
        return path

    def _write_docx(self, book: dict, chapters: list[dict], book_dir: Path) -> Path:
        path = book_dir / "final_draft.docx"
        document = Document()
        document.add_heading(book["title"], level=0)
        for chapter in chapters:
            document.add_heading(
                chapter.get("chapter_title") or f"Chapter {chapter['chapter_number']}",
                level=1,
            )
            for paragraph in (chapter.get("content") or "").split("\n\n"):
                if paragraph.strip():
                    document.add_paragraph(paragraph.strip())
        document.save(path)
        return path

    def _write_pdf(self, book: dict, chapters: list[dict], book_dir: Path) -> Path:
        path = book_dir / "final_draft.pdf"
        styles = getSampleStyleSheet()
        story = [Paragraph(book["title"], styles["Title"]), Spacer(1, 18)]

        for chapter in chapters:
            title = (
                chapter.get("chapter_title") or f"Chapter {chapter['chapter_number']}"
            )
            story.extend([Paragraph(title, styles["Heading1"]), Spacer(1, 12)])
            for paragraph in (chapter.get("content") or "").split("\n\n"):
                if paragraph.strip():
                    story.extend(
                        [
                            Paragraph(paragraph.strip(), styles["BodyText"]),
                            Spacer(1, 10),
                        ]
                    )

        document = SimpleDocTemplate(str(path), pagesize=letter)
        document.build(story)
        return path
