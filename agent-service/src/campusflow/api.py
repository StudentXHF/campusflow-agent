from __future__ import annotations

from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .service import CampusFlowService


app = FastAPI(title="CampusFlow Agent API", version="0.1.0")
service = CampusFlowService()


class CaptureRequest(BaseModel):
    content: str = Field(min_length=2, max_length=20_000)
    source: str = Field(default="manual", max_length=120)
    captured_at: datetime | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/actions")
def list_actions() -> list[dict]:
    return [item.to_dict() for item in service.list_actions()]


@app.post("/api/v1/captures", status_code=201)
def create_capture(payload: CaptureRequest) -> dict:
    return service.ingest(
        content=payload.content,
        source=payload.source,
        captured_at=payload.captured_at,
    ).to_dict()


@app.post("/api/v1/actions/{action_id}/confirm")
def confirm_action(action_id: str) -> dict:
    try:
        return service.confirm(action_id).to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

