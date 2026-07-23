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

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Evidence":
        return cls(**value)


@dataclass(slots=True)
class ActionEvent:
    event: str
    at: datetime
    actor: str = "system"
    note: str | None = None

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ActionEvent":
        return cls(
            event=value["event"],
            at=datetime.fromisoformat(value["at"]),
            actor=value.get("actor", "system"),
            note=value.get("note"),
        )


@dataclass(slots=True)
class ActionItem:
    id: str
    title: str
    source: str
    raw_content: str
    created_at: datetime
    updated_at: datetime
    due_at: datetime | None = None
    location: str | None = None
    materials: list[str] = field(default_factory=list)
    confidence: float = 0.0
    evidence: list[Evidence] = field(default_factory=list)
    clarification_questions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    status: ActionStatus = ActionStatus.DRAFT
    revision: int = 1
    history: list[ActionEvent] = field(default_factory=list)

    def record(self, event: str, *, actor: str = "system", note: str | None = None) -> None:
        now = datetime.now()
        self.updated_at = now
        self.revision += 1
        self.history.append(ActionEvent(event=event, at=now, actor=actor, note=note))

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["created_at"] = self.created_at.isoformat()
        value["updated_at"] = self.updated_at.isoformat()
        value["due_at"] = self.due_at.isoformat() if self.due_at else None
        value["status"] = self.status.value
        for event in value["history"]:
            event["at"] = event["at"].isoformat()
        return value

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "ActionItem":
        return cls(
            id=value["id"],
            title=value["title"],
            source=value["source"],
            raw_content=value["raw_content"],
            created_at=datetime.fromisoformat(value["created_at"]),
            updated_at=datetime.fromisoformat(value.get("updated_at", value["created_at"])),
            due_at=datetime.fromisoformat(value["due_at"]) if value.get("due_at") else None,
            location=value.get("location"),
            materials=list(value.get("materials", [])),
            confidence=float(value.get("confidence", 0.0)),
            evidence=[Evidence.from_dict(item) for item in value.get("evidence", [])],
            clarification_questions=list(value.get("clarification_questions", [])),
            warnings=list(value.get("warnings", [])),
            status=ActionStatus(value.get("status", ActionStatus.DRAFT.value)),
            revision=int(value.get("revision", 1)),
            history=[ActionEvent.from_dict(item) for item in value.get("history", [])],
        )


@dataclass(slots=True)
class Capture:
    content: str
    source: str = "manual"
    captured_at: datetime = field(default_factory=datetime.now)
