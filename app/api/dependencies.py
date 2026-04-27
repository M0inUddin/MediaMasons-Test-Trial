from functools import lru_cache

from fastapi import Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.repositories.books import BooksRepository
from app.repositories.chapters import ChaptersRepository
from app.repositories.notifications import NotificationsRepository
from app.repositories.storage import StorageRepository
from app.repositories.supabase_client import build_supabase_client
from app.repositories.users import UsersRepository
from app.services.ai.openai_responses import OpenAIResponsesService
from app.services.chapter_service import ChapterService
from app.services.compilation_service import CompilationService
from app.services.input_service import InputWorkbookService
from app.services.notification_service import NotificationService
from app.services.outline_service import OutlineService
from app.services.review_service import ReviewService
from app.services.workflow_service import WorkflowService

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache
def get_supabase_client():
    return build_supabase_client(get_settings())


@lru_cache
def get_ai_service() -> OpenAIResponsesService:
    return OpenAIResponsesService(get_settings())


def get_chapters_repository() -> ChaptersRepository:
    return ChaptersRepository(get_supabase_client())


def get_books_repository() -> BooksRepository:
    return BooksRepository(get_supabase_client())


def get_notifications_repository() -> NotificationsRepository:
    return NotificationsRepository(get_supabase_client())


def get_users_repository() -> UsersRepository:
    return UsersRepository(get_supabase_client())


def get_storage_repository() -> StorageRepository:
    settings = get_settings()
    return StorageRepository(
        get_supabase_client(),
        settings.supabase_storage_bucket,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> dict:
    if credentials is None:
        raise AuthenticationError("Missing bearer token.")

    payload = decode_access_token(credentials.credentials, get_settings())
    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise AuthenticationError("Access token is missing a subject.")

    user = get_users_repository().get_by_id(user_id)
    if not user or not user.get("is_active", True):
        raise AuthenticationError("User is not authorized.")
    return user


def get_outline_service() -> OutlineService:
    return OutlineService(get_books_repository(), get_ai_service())


def get_chapter_service() -> ChapterService:
    return ChapterService(
        get_books_repository(), get_chapters_repository(), get_ai_service()
    )


def get_review_service() -> ReviewService:
    books = get_books_repository()
    chapters = get_chapters_repository()
    ai = get_ai_service()
    return ReviewService(
        books=books,
        chapters=chapters,
        outline_service=OutlineService(books, ai),
        chapter_service=ChapterService(books, chapters, ai),
    )


def get_workflow_service() -> WorkflowService:
    settings = get_settings()
    books = get_books_repository()
    chapters = get_chapters_repository()
    notifications = get_notifications_repository()
    ai = get_ai_service()
    return WorkflowService(
        settings=settings,
        books=books,
        chapters=chapters,
        storage=get_storage_repository(),
        input_workbook=InputWorkbookService(),
        outline_service=OutlineService(books, ai),
        compilation_service=CompilationService(),
        notification_service=NotificationService(settings, notifications),
    )
