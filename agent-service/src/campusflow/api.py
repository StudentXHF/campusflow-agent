from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .llm import HybridExtractor
from .models import ActionStatus
from .repository import SQLiteActionRepository
from .service import CampusFlowService


DATA_PATH = Path(
    os.getenv(
        "CAMPUSFLOW_DATA_PATH",
        str(Path(__file__).resolve().parents[2] / "data" / "campusflow.db"),
    )
)
extractor = HybridExtractor()
service = CampusFlowService(
    extractor=extractor,
    repository=SQLiteActionRepository(DATA_PATH),
)

app = FastAPI(
    title="CampusFlow Agent API",
    version="0.2.0",
    description="把校园碎片通知转换为可追溯、需确认、可跨端同步的行动卡。",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CaptureRequest(BaseModel):
    content: str = Field(min_length=2, max_length=20_000)
    source: str = Field(default="manual", min_length=1, max_length=120)
    captured_at: datetime | None = None


class ClarificationRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=80)
    due_at: datetime | None = None
    location: str | None = Field(default=None, max_length=120)
    materials: list[str] | None = Field(default=None, max_length=30)


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "version": app.version,
        "extractor": "hybrid" if extractor.enabled else "rules-safe-fallback",
        "storage": "sqlite",
    }


@app.get("/api/v1/overview")
def overview() -> dict[str, int]:
    return service.overview()


@app.get("/api/v1/actions")
def list_actions(
    status: ActionStatus | None = Query(default=None),
) -> list[dict]:
    return [item.to_dict() for item in service.list_actions(status=status)]


@app.get("/api/v1/actions/{action_id}")
def get_action(action_id: str) -> dict:
    try:
        return service.get_action(action_id).to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/captures", status_code=201)
async def create_capture(request: Request) -> dict:
    try:
        # HarmonyOS NetworkKit can send a JSON string without a Content-Type
        # header. Parse the raw body so the capture flow stays interoperable.
        payload = CaptureRequest.model_validate_json(await request.body())
        return service.ingest(
            content=payload.content,
            source=payload.source,
            captured_at=payload.captured_at,
        ).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/actions/{action_id}/clarify")
async def clarify_action(action_id: str, request: Request) -> dict:
    try:
        # Keep clarification compatible with HarmonyOS NetworkKit requests that
        # provide JSON text without a Content-Type header.
        payload = ClarificationRequest.model_validate_json(await request.body())
        return service.clarify(
            action_id,
            title=payload.title,
            due_at=payload.due_at,
            location=payload.location,
            materials=payload.materials,
        ).to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def _transition(action_id: str, operation: str) -> dict:
    try:
        handler = getattr(service, operation)
        return handler(action_id).to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/v1/actions/{action_id}/confirm")
def confirm_action(action_id: str) -> dict:
    return _transition(action_id, "confirm")


@app.post("/api/v1/actions/{action_id}/complete")
def complete_action(action_id: str) -> dict:
    return _transition(action_id, "complete")


@app.post("/api/v1/actions/{action_id}/dismiss")
def dismiss_action(action_id: str) -> dict:
    return _transition(action_id, "dismiss")
