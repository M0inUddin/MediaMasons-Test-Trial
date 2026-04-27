from pydantic import BaseModel


class ChapterRecord(BaseModel):
    id: str
    book_id: str
    chapter_number: int
    chapter_title: str | None = None
    content: str | None = None
    summary: str | None = None
    chapter_notes_status: str | None = None
    chapter_notes: str | None = None
    status: str | None = None
