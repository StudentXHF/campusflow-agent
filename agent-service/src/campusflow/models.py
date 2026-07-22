from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class ActionStatus(StrEnum):
    DRAFT = "draft"
    NEEDS_CLARIFICATION = "needs_clarification"
    PENDING_CONFIRMATION = "pending_confirmation"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    DISMISSED = "dismissed"


@dataclass(slots=True)
class Evidence:
    field_name: str
    quote: str
    source: str
    start: int
    end: int


@dataclass(slots=True)
class ActionItem:
    id: str
    title: str
    source: str
    raw_content: str
    created_at: datetime
    due_at: datetime | None = None
    location: str | None = None
    materials: list[str] = field(default_factory=list)
    confidence: float = 0.0
    evidence: list[Evidence] = field(default_factory=list)
    clarification_questions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    status: ActionStatus = ActionStatus.DRAFT

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["created_at"] = self.created_at.isoformat()
        value["due_at"] = self.due_at.isoformat() if self.due_at else None
        value["status"] = self.status.value
        return value


@dataclass(slots=True)
class Capture:
    content: str
    source: str = "manual"
    captured_at: datetime = field(default_factory=datetime.now)

