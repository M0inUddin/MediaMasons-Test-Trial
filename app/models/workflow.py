from enum import Enum


class ReviewStatus(str, Enum):
    YES = "yes"
    NO = "no"
    NO_NOTES_NEEDED = "no_notes_needed"


class BookOutputStatus(str, Enum):
    PAUSED = "paused"
    OUTLINE_READY = "outline_ready"
    CHAPTERS_IN_PROGRESS = "chapters_in_progress"
    READY_TO_COMPILE = "ready_to_compile"
    COMPILED = "compiled"
    ERROR = "error"


class ChapterStatus(str, Enum):
    PENDING = "pending"
    GENERATED = "generated"
    WAITING_FOR_NOTES = "waiting_for_notes"
    APPROVED = "approved"
    ERROR = "error"
