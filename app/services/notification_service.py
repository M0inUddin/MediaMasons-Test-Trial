import logging
import smtplib
from email.message import EmailMessage

import httpx

from app.core.config import Settings
from app.core.exceptions import ExternalServiceError
from app.repositories.notifications import NotificationsRepository

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, settings: Settings, repository: NotificationsRepository) -> None:
        self.settings = settings
        self.repository = repository

    def notify_review_needed(
        self,
        *,
        book_id: str,
        event_type: str,
        subject: str,
        body: str,
        recipient: str | None = None,
    ) -> None:
        destination = recipient or self.settings.editor_notification_email
        try:
            if destination:
                logger.info(
                    "Sending email notification event_type=%s recipient=%s",
                    event_type,
                    destination,
                )
                self._send_email(destination, subject, body)
            if self.settings.teams_webhook_url:
                logger.info("Sending Teams notification event_type=%s", event_type)
                self._send_teams_message(subject, body)
            self.repository.create(
                {
                    "book_id": book_id,
                    "event_type": event_type,
                    "destination": destination,
                    "status": "sent",
                }
            )
        except Exception as exc:
            logger.exception(
                "Notification failed book_id=%s event_type=%s destination=%s",
                book_id,
                event_type,
                destination,
            )
            try:
                self.repository.create(
                    {
                        "book_id": book_id,
                        "event_type": event_type,
                        "destination": destination,
                        "status": "error",
                        "error": str(exc),
                    }
                )
            except Exception:
                logger.exception(
                    "Failed to record notification failure book_id=%s event_type=%s",
                    book_id,
                    event_type,
                )
            raise ExternalServiceError(
                "Notification delivery failed.",
                details={"event_type": event_type, "destination": destination},
            ) from exc

    def _send_email(self, recipient: str, subject: str, body: str) -> None:
        if not self.settings.smtp_username or not self.settings.smtp_password:
            raise RuntimeError("SMTP credentials are not configured.")

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = (
            f"{self.settings.smtp_from_name} <{self.settings.smtp_from_email}>"
        )
        message["To"] = recipient
        message.set_content(body)

        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port) as smtp:
            if self.settings.smtp_use_tls:
                smtp.starttls()
            smtp.login(self.settings.smtp_username, self.settings.smtp_password)
            smtp.send_message(message)

    def _send_teams_message(self, subject: str, body: str) -> None:
        response = httpx.post(
            self.settings.teams_webhook_url,
            json={"text": f"**{subject}**\n\n{body}"},
            timeout=10,
        )
        response.raise_for_status()
