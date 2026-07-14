"""Task schemas and request models."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator


class TaskPriority(str, Enum):
    """Allowed task priority values."""

    high = "High"
    medium = "Medium"
    low = "Low"


class TaskExtractionRequest(BaseModel):
    """Incoming payload from the browser UI."""

    meeting_notes: str = Field(
        ..., min_length=1, max_length=12000, description="Raw meeting notes to analyze."
    )

    @field_validator("meeting_notes", mode="before")
    @classmethod
    def normalize_meeting_notes(cls, value: object) -> str:
        if not isinstance(value, str):
            raise TypeError("meeting_notes must be a string")
        notes = value.strip()
        if not notes:
            raise ValueError("Meeting notes cannot be empty.")
        return notes


class TaskItem(BaseModel):
    """A single extracted action item."""

    model_config = ConfigDict(extra="forbid")

    task_name: str = Field(default="", max_length=200)
    assignee: str = Field(default="", max_length=120)
    priority: TaskPriority = Field(default=TaskPriority.medium)
    deadline: str = Field(default="", max_length=120)

    @field_validator("task_name", "assignee", "deadline", mode="before")
    @classmethod
    def strip_text_fields(cls, value: object) -> object:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("priority", mode="before")
    @classmethod
    def normalize_priority(cls, value: object) -> TaskPriority:
        if value in (None, ""):
            return TaskPriority.medium
        if isinstance(value, TaskPriority):
            return value
        if isinstance(value, str):
            normalized = value.strip().title()
            for priority in TaskPriority:
                if priority.value == normalized:
                    return priority
        raise ValueError("priority must be High, Medium, or Low.")


class TaskList(RootModel[list[TaskItem]]):
    """Root model matching the JSON array returned by the LLM."""


class TaskExtractionResponse(BaseModel):
    """Consistent success envelope returned by the API."""

    tasks: list[TaskItem]
    count: int = 0
    status: str = "success"
