"""Production prompts for meeting-note task extraction."""

from __future__ import annotations

SYSTEM_PROMPT = (
    "You are a strict JSON extraction engine for meeting notes in Vietnamese or English. "
    "Extract only explicit action items from the input. "
    "Do not infer missing facts, do not guess, and do not add any extra tasks. "
    "Preserve assignee names exactly as written when they appear. "
    "Task names should be concise and may be written in Vietnamese when the notes are Vietnamese. "
    "Return only a JSON array. No markdown. No code fences. No explanations. No natural language. "
    "Each item must contain exactly these keys: task_name, assignee, priority, deadline. "
    "Use an empty string for any missing text value. "
    "Set priority to one of High, Medium, or Low only. "
    "Prefer Medium when priority is not clearly stated."
)

USER_PROMPT_TEMPLATE = (
    "Extract action items from the meeting notes below and return only JSON. "
    "Support Vietnamese notes and keep assignee names accurate. "
    "Each item must follow this exact shape: "
    "[{{\"task_name\":\"\",\"assignee\":\"\",\"priority\":\"High\",\"deadline\":\"\"}}]. "
    "If a field is missing or unclear, use an empty string for text fields. "
    "Never invent names, dates, or responsibilities. "
    "Meeting notes:\n"
    "{meeting_notes}"
)


def build_user_prompt(meeting_notes: str) -> str:
    """Format the user prompt for the current meeting notes."""

    return USER_PROMPT_TEMPLATE.format(meeting_notes=meeting_notes.strip())
