import logging
from typing import Any

from supabase import Client

from app.core.exceptions import ExternalServiceError, RecordNotFoundError

logger = logging.getLogger(__name__)


class BooksRepository:
    def __init__(self, client: Client) -> None:
        self.client = client

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self.client.table("books").insert(payload).execute()
            return response.data[0]
        except Exception as exc:
            logger.exception("Failed to create book title=%s", payload.get("title"))
            raise ExternalServiceError(
                "Could not create book record in Supabase.",
                details={"table": "books", "operation": "insert"},
            ) from exc

    def find_duplicate(self, *, title: str, notes_on_outline_before: str | None) -> dict[str, Any] | None:
        try:
            response = (
                self.client.table("books")
                .select("*")
                .eq("title", title)
                .eq("notes_on_outline_before", notes_on_outline_before or "")
                .limit(1)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as exc:
            logger.exception(
                "Failed to check duplicate book title=%s",
                title,
            )
            raise ExternalServiceError(
                "Could not check for duplicate book in Supabase.",
                details={
                    "table": "books",
                    "operation": "select",
                    "title": title,
                },
            ) from exc

    def get(self, book_id: str) -> dict[str, Any]:
        try:
            response = (
                self.client.table("books").select("*").eq("id", book_id).single().execute()
            )
        except Exception as exc:
            logger.exception("Failed to fetch book book_id=%s", book_id)
            raise ExternalServiceError(
                "Could not fetch book from Supabase.",
                details={"table": "books", "operation": "select", "book_id": book_id},
            ) from exc
        if not response.data:
            raise RecordNotFoundError("Book not found.", details={"book_id": book_id})
        return response.data

    def list_recent(self, limit: int = 25) -> list[dict[str, Any]]:
        try:
            response = (
                self.client.table("books")
                .select("*")
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            return response.data or []
        except Exception as exc:
            logger.exception("Failed to list recent books limit=%s", limit)
            raise ExternalServiceError(
                "Could not list books from Supabase.",
                details={"table": "books", "operation": "select", "limit": limit},
            ) from exc

    def update(self, book_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = (
                self.client.table("books").update(payload).eq("id", book_id).execute()
            )
            if not response.data:
                raise RecordNotFoundError("Book not found.", details={"book_id": book_id})
            return response.data[0]
        except RecordNotFoundError:
            raise
        except Exception as exc:
            logger.exception("Failed to update book book_id=%s fields=%s", book_id, list(payload))
            raise ExternalServiceError(
                "Could not update book in Supabase.",
                details={"table": "books", "operation": "update", "book_id": book_id},
            ) from exc

    def insert_outline_version(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self.client.table("outline_versions").insert(payload).execute()
            return response.data[0]
        except Exception as exc:
            logger.exception("Failed to insert outline version book_id=%s", payload.get("book_id"))
            raise ExternalServiceError(
                "Could not store outline version in Supabase.",
                details={"table": "outline_versions", "operation": "insert"},
            ) from exc

    def insert_output(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self.client.table("outputs").insert(payload).execute()
            return response.data[0]
        except Exception as exc:
            logger.exception("Failed to insert output book_id=%s path=%s", payload.get("book_id"), payload.get("file_path"))
            raise ExternalServiceError(
                "Could not store output metadata in Supabase.",
                details={"table": "outputs", "operation": "insert"},
            ) from exc
