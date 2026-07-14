"""FastAPI routes for the meeting notes task extractor."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import Settings, get_settings
from app.models.task import TaskExtractionRequest, TaskExtractionResponse, TaskItem
from app.services.llm_service import LLMService, LLMServiceError

logger = logging.getLogger(__name__)
router = APIRouter()
templates = Jinja2Templates(directory=str(get_settings().templates_dir))


def get_llm_service(settings: Settings = Depends(get_settings)) -> LLMService:
    """Dependency that creates the LLM service per request."""

    return LLMService(settings=settings)


@router.get("/", response_class=HTMLResponse)
async def index(request: Request, settings: Settings = Depends(get_settings)) -> HTMLResponse:
    """Render the starter UI."""

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "app_description": settings.app_description,
            "environment": settings.environment,
            "model_name": settings.model_name,
            "max_notes_chars": settings.max_notes_chars,
        },
    )


@router.post("/extract", response_model=TaskExtractionResponse)
async def extract_tasks(
    payload: TaskExtractionRequest,
    llm_service: LLMService = Depends(get_llm_service),
) -> TaskExtractionResponse:
    """Extract action items from meeting notes using the configured Groq endpoint."""

    try:
        task_list = await llm_service.extract_tasks(payload.meeting_notes)
        tasks = task_list.root
        return TaskExtractionResponse(tasks=tasks, count=len(tasks))
    except LLMServiceError as exc:
        logger.warning("Task extraction failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc