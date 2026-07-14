"""Helpers for safely extracting JSON from LLM responses."""

from __future__ import annotations

import json
from typing import Any


def strip_code_fences(raw_text: str) -> str:
    """Remove common Markdown code fences from a model response."""

    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
    return "\n".join(lines).strip() if text.startswith("```") else text


def extract_json_payload(raw_text: str) -> Any:
    """Parse a JSON payload from raw model output."""

    cleaned_text = strip_code_fences(raw_text)
    try:
        return json.loads(cleaned_text)
    except json.JSONDecodeError:
        start_candidates = [index for index in (cleaned_text.find("["), cleaned_text.find("{")) if index != -1]
        if not start_candidates:
            raise
        start_index = min(start_candidates)
        end_index = max(cleaned_text.rfind("]"), cleaned_text.rfind("}"))
        if end_index <= start_index:
            raise
        return json.loads(cleaned_text[start_index : end_index + 1])


def ensure_json_array(payload: Any) -> list[dict[str, Any]]:
    """Normalize an object or list payload into a JSON array of task objects."""

    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("tasks", "items", "data"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
    raise ValueError("Expected a JSON array or an object containing a task list.")
