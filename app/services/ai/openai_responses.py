import logging

from openai import OpenAI

from app.core.config import Settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class OpenAIResponsesService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = OpenAI(api_key=settings.openai_api_key)

    def generate_text(
        self, *, instructions: str, prompt: str, use_web_search: bool = False
    ) -> str:
        kwargs = {
            "model": self.settings.openai_model,
            "instructions": instructions.strip(),
            "input": prompt,
            "max_output_tokens": self.settings.openai_max_output_tokens,
            "reasoning": {"effort": self.settings.openai_reasoning_effort},
        }
        if use_web_search and self.settings.openai_web_search_enabled:
            kwargs["tools"] = [{"type": "web_search"}]
            kwargs["tool_choice"] = "auto"
            kwargs["include"] = ["web_search_call.action.sources"]

        try:
            logger.info(
                "Calling OpenAI Responses API model=%s reasoning_effort=%s max_output_tokens=%s web_search=%s prompt_chars=%s",
                self.settings.openai_model,
                self.settings.openai_reasoning_effort,
                self.settings.openai_max_output_tokens,
                use_web_search and self.settings.openai_web_search_enabled,
                len(prompt),
            )
            response = self.client.responses.create(**kwargs)
            text = getattr(response, "output_text", None)
            if text:
                return text.strip()
            fallback_text = str(response).strip()
            if fallback_text:
                logger.warning(
                    "OpenAI response did not expose output_text; using fallback serialization"
                )
                return fallback_text
            raise ExternalServiceError(
                "OpenAI returned an empty response.",
                details={"model": self.settings.openai_model},
            )
        except ExternalServiceError:
            raise
        except Exception as exc:
            logger.exception(
                "OpenAI Responses API call failed model=%s web_search=%s",
                self.settings.openai_model,
                use_web_search and self.settings.openai_web_search_enabled,
            )
            raise ExternalServiceError(
                "OpenAI text generation failed. Check API key, model access, request size, and web search permissions.",
                details={
                    "model": self.settings.openai_model,
                    "web_search": use_web_search and self.settings.openai_web_search_enabled,
                },
            ) from exc
