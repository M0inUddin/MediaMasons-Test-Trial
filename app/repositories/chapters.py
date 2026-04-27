import logging
from typing import Any

from supabase import Client

from app.core.exceptions import ExternalServiceError, RecordNotFoundError

logger = logging.getLogger(__name__)


class ChaptersRepository:
    def __init__(self, client: Client) -> None:
        self.client = client

    def list_for_book(self, book_id: str) -> list[dict[str, Any]]:
        try:
            response = (
                self.client.table("chapters")
                .select("*")
                .eq("book_id", book_id)
                .order("chapter_number")
                .execute()
            )
            return response.data or []
        except Exception as exc:
            logger.exception("Failed to list chapters book_id=%s", book_id)
            raise ExternalServiceError(
                "Could not list chapters from Supabase.",
                details={"table": "chapters", "operation": "select", "book_id": book_id},
            ) from exc

    def get_by_number(self, book_id: str, chapter_number: int) -> dict[str, Any] | None:
        try:
            response = (
                self.client.table("chapters")
                .select("*")
                .eq("book_id", book_id)
                .eq("chapter_number", chapter_number)
                .limit(1)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as exc:
            logger.exception("Failed to fetch chapter book_id=%s chapter_number=%s", book_id, chapter_number)
            raise ExternalServiceError(
                "Could not fetch chapter from Supabase.",
                details={
                    "table": "chapters",
                    "operation": "select",
                    "book_id": book_id,
                    "chapter_number": chapter_number,
                },
            ) from exc

    def upsert(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = (
                self.client.table("chapters")
                .upsert(
                    payload,
                    on_conflict="book_id,chapter_number",
                )
                .execute()
            )
            return response.data[0]
        except Exception as exc:
            logger.exception(
                "Failed to upsert chapter book_id=%s chapter_number=%s",
                payload.get("book_id"),
                payload.get("chapter_number"),
            )
            raise ExternalServiceError(
                "Could not store chapter in Supabase.",
                details={"table": "chapters", "operation": "upsert"},
            ) from exc

    def update(self, chapter_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = (
                self.client.table("chapters").update(payload).eq("id", chapter_id).execute()
            )
            if not response.data:
                raise RecordNotFoundError("Chapter not found.", details={"chapter_id": chapter_id})
            return response.data[0]
        except RecordNotFoundError:
            raise
        except Exception as exc:
            logger.exception("Failed to update chapter chapter_id=%s fields=%s", chapter_id, list(payload))
            raise ExternalServiceError(
                "Could not update chapter in Supabase.",
                details={"table": "chapters", "operation": "update", "chapter_id": chapter_id},
            ) from exc

    def insert_version(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self.client.table("chapter_versions").insert(payload).execute()
            return response.data[0]
        except Exception as exc:
            logger.exception("Failed to insert chapter version chapter_id=%s", payload.get("chapter_id"))
            raise ExternalServiceError(
                "Could not store chapter version in Supabase.",
                details={"table": "chapter_versions", "operation": "insert"},
            ) from exc
