"""OpenAI-compatible Groq integration."""

from __future__ import annotations

import logging
from typing import Any

from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    AsyncOpenAI,
    BadRequestError,
    RateLimitError,
)
from pydantic import ValidationError

from app.config import Settings
from app.models.task import TaskList
from app.services.prompts import SYSTEM_PROMPT, build_user_prompt
from app.utils.json_helpers import ensure_json_array, extract_json_payload

logger = logging.getLogger(__name__)


class LLMServiceError(RuntimeError):
    """Raised when the LLM request or response cannot be processed safely."""


class LLMService:
    """Encapsulates the Groq client and extraction workflow."""

    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None) -> None:
        self.settings = settings
        self.client = client or AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.groq_api_key,
            timeout=settings.llm_timeout_seconds,
        )

    def build_messages(self, meeting_notes: str) -> list[dict[str, str]]:
        """Create the chat messages sent to Groq."""
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(meeting_notes)},
        ]

    def _completion_kwargs(self, meeting_notes: str) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "model": self.settings.model_name,
            "messages": self.build_messages(meeting_notes),
            "temperature": 0,
        }
        if self.settings.enable_json_mode:
            kwargs["response_format"] = {"type": "json_object"}
            # JSON mode lowers the risk of non-JSON model output.
        return kwargs

    async def extract_tasks(self, meeting_notes: str) -> TaskList:
        """Call Groq and validate the returned task list."""

        if not meeting_notes.strip():
            raise LLMServiceError("Meeting notes cannot be empty.")

        if len(meeting_notes) > self.settings.max_notes_chars:
            raise LLMServiceError(
                f"Meeting notes exceed the maximum allowed length of {self.settings.max_notes_chars} characters."
            )

        try:
            response = await self.client.chat.completions.create(
                **self._completion_kwargs(meeting_notes)
            )
        except AuthenticationError as exc:
            logger.exception("Groq authentication failed")
            raise LLMServiceError(
                "Invalid Groq API key or authentication credentials."
            ) from exc
        except APITimeoutError as exc:
            logger.exception("Groq request timed out")
            raise LLMServiceError("Groq request timed out. Please try again.") from exc
        except APIConnectionError as exc:
            logger.exception("Unable to connect to Groq API")
            raise LLMServiceError(
                "Unable to connect to the Groq API. Check your network and base URL."
            ) from exc
        except BadRequestError as exc:
            logger.exception("Groq rejected the request payload")
            raise LLMServiceError(
                "Groq rejected the request. Check the model name and request format."
            ) from exc
        except RateLimitError as exc:
            logger.exception("Groq reported a rate limit error")
            raise LLMServiceError("The Groq API is busy. Please retry shortly.") from exc
        except Exception as exc:  # pragma: no cover - runtime failures vary by environment.
            logger.exception("Unexpected Groq request failure")
            raise LLMServiceError(f"Unexpected Groq failure: {exc}") from exc

        choices = getattr(response, "choices", [])
        if not choices:
            raise LLMServiceError("The model returned no choices.")

        content = (choices[0].message.content or "").strip()
        if not content:
            raise LLMServiceError("The model returned an empty response.")

        try:
            payload = extract_json_payload(content)
            task_items = ensure_json_array(payload)
            return TaskList.model_validate(task_items)
        except (ValueError, ValidationError) as exc:
            logger.exception("Model response failed JSON validation")
            raise LLMServiceError(f"Invalid task JSON returned by the model: {exc}") from exc
