import logging
from datetime import UTC, datetime
from typing import Any

from supabase import Client

from app.core.exceptions import ConflictError, ExternalServiceError

logger = logging.getLogger(__name__)


class UsersRepository:
    def __init__(self, client: Client) -> None:
        self.client = client

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            existing = self.get_by_email(payload["email"])
            if existing:
                raise ConflictError("A user with this email already exists.")

            response = self.client.table("app_users").insert(payload).execute()
            return response.data[0]
        except ConflictError:
            raise
        except Exception as exc:
            logger.exception("Failed to create app user email=%s", payload.get("email"))
            raise ExternalServiceError(
                "Could not create app user in Supabase.",
                details={"table": "app_users", "operation": "insert"},
            ) from exc

    def get_by_email(self, email: str) -> dict[str, Any] | None:
        try:
            response = (
                self.client.table("app_users")
                .select("*")
                .eq("email", email.lower())
                .limit(1)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as exc:
            logger.exception("Failed to fetch app user by email=%s", email)
            raise ExternalServiceError(
                "Could not fetch app user from Supabase.",
                details={"table": "app_users", "operation": "select"},
            ) from exc

    def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        try:
            response = (
                self.client.table("app_users")
                .select("*")
                .eq("id", user_id)
                .limit(1)
                .execute()
            )
            return response.data[0] if response.data else None
        except Exception as exc:
            logger.exception("Failed to fetch app user by id=%s", user_id)
            raise ExternalServiceError(
                "Could not fetch app user from Supabase.",
                details={"table": "app_users", "operation": "select"},
            ) from exc

    def mark_login(self, user_id: str) -> None:
        try:
            (
                self.client.table("app_users")
                .update({"last_login_at": datetime.now(UTC).isoformat()})
                .eq("id", user_id)
                .execute()
            )
        except Exception:
            logger.exception("Failed to update last login user_id=%s", user_id)
