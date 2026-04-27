import logging
from typing import Any

from supabase import Client

from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class NotificationsRepository:
    def __init__(self, client: Client) -> None:
        self.client = client

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self.client.table("notifications").insert(payload).execute()
            return response.data[0]
        except Exception as exc:
            logger.exception(
                "Failed to insert notification book_id=%s event_type=%s",
                payload.get("book_id"),
                payload.get("event_type"),
            )
            raise ExternalServiceError(
                "Could not store notification record in Supabase.",
                details={"table": "notifications", "operation": "insert"},
            ) from exc
