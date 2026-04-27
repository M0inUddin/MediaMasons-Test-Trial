from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Health check",
    description=(
        "Public liveness endpoint. It confirms the API process is running and "
        "returns the configured application name and OpenAI model."
    ),
    response_description="Service health information.",
)
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "model": settings.openai_model,
    }
