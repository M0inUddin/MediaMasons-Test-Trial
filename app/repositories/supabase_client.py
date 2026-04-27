import logging

from supabase import Client, create_client

from app.core.config import Settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


def build_supabase_client(settings: Settings) -> Client:
    try:
        return create_client(settings.supabase_url, settings.supabase_service_role_key)
    except Exception as exc:
        logger.exception("Failed to initialize Supabase client url=%s", settings.supabase_url)
        raise ExternalServiceError(
            "Could not initialize Supabase client. Check SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY.",
            details={"supabase_url": settings.supabase_url},
        ) from exc
