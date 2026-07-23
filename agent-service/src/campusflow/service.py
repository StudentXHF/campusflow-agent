from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .extractor import RuleBasedExtractor
from .models import ActionItem, ActionStatus, Capture, Evidence
from .repository import ActionRepository, MemoryActionRepository


class CampusFlowService:
    def __init__(
        self,
        extractor: Any | None = None,
        repository: ActionRepository | None = None,
    ) -> None:
        self.extractor = extractor or RuleBasedExtractor()
        self.repository = repository or MemoryActionRepository()

    def ingest(
        self, content: str, source: str = "manual", captured_at: datetime | None = None
    ) -> ActionItem:
        capture = Capture(
            content=content,
            source=source.strip() or "manual",
            captured_at=captured_at or datetime.now(),
        )
        action = self.extractor.extract(capture)
        self._detect_conflicts(action)
        self.repository.save(action)
        return action

    def get_action(self, action_id: str) -> ActionItem:
        return self._require(action_id)

    def list_actions(self, status: ActionStatus | None = None) -> list[ActionItem]:
        actions = self.repository.list()
        if status is not None:
            actions = [item for item in actions if item.status == status]
        return sorted(
            actions,
            key=lambda item: (item.due_at is None, item.due_at or datetime.max, item.created_at),
        )

    def clarify(
        self,
        action_id: str,
        *,
        title: str | None = None,
        due_at: datetime | None = None,
        location: str | None = None,
        materials: list[str] | None = None,
    ) -> ActionItem:
        action = self._require(action_id)
        if action.status in {ActionStatus.COMPLETED, ActionStatus.DISMISSED}:
            raise ValueError("已结束的行动卡不能继续修改。")

        changed: list[str] = []
        if title is not None and title.strip():
            action.title = title.strip()[:36]
            changed.append("title")
        if due_at is not None:
            action.due_at = due_at
            self._add_user_evidence(action, "due_at", due_at.isoformat())
            changed.append("due_at")
        if location is not None:
            action.location = location.strip()[:80] or None
            if action.location:
                self._add_user_evidence(action, "location", action.location)
            changed.append("location")
        if materials is not None:
            action.materials = [item.strip()[:80] for item in materials if item.strip()]
            if action.materials:
                self._add_user_evidence(action, "materials", "、".join(action.materials))
            changed.append("materials")
        if not changed:
            raise ValueError("至少提供一个需要补充的字段。")

        action.clarification_questions = (
            [] if action.due_at else ["这项事务的截止时间是什么？"]
        )
        action.status = (
            ActionStatus.NEEDS_CLARIFICATION
            if action.clarification_questions
            else ActionStatus.PENDING_CONFIRMATION
        )
        action.confidence = max(action.confidence, 0.9 if action.due_at else 0.7)
        action.record("clarified", actor="user", note=",".join(changed))
        self._detect_conflicts(action, exclude_id=action.id)
        self.repository.save(action)
        return action

    def confirm(self, action_id: str) -> ActionItem:
        action = self._require(action_id)
        if action.status == ActionStatus.CONFIRMED:
            return action
        if action.status in {ActionStatus.COMPLETED, ActionStatus.DISMISSED}:
            raise ValueError("已结束的行动卡不能确认。")
        if action.clarification_questions:
            raise ValueError("存在未解决的澄清问题，不能确认行动卡。")
        action.status = ActionStatus.CONFIRMED
        action.record("confirmed", actor="user")
        self.repository.save(action)
        return action

    def complete(self, action_id: str) -> ActionItem:
        action = self._require(action_id)
        if action.status != ActionStatus.CONFIRMED:
            raise ValueError("只有已确认的行动卡才能标记完成。")
        action.status = ActionStatus.COMPLETED
        action.record("completed", actor="user")
        self.repository.save(action)
        return action

    def dismiss(self, action_id: str) -> ActionItem:
        action = self._require(action_id)
        if action.status == ActionStatus.COMPLETED:
            raise ValueError("已完成的行动卡不能忽略。")
        action.status = ActionStatus.DISMISSED
        action.record("dismissed", actor="user")
        self.repository.save(action)
        return action

    def overview(self) -> dict[str, int]:
        actions = self.repository.list()
        values = {status.value: 0 for status in ActionStatus}
        for action in actions:
            values[action.status.value] += 1
        values["total"] = len(actions)
        values["attention_required"] = sum(
            action.status == ActionStatus.NEEDS_CLARIFICATION or bool(action.warnings)
            for action in actions
            if action.status not in {ActionStatus.COMPLETED, ActionStatus.DISMISSED}
        )
        return values

    def clear(self) -> None:
        self.repository.clear()

    def _require(self, action_id: str) -> ActionItem:
        action = self.repository.get(action_id)
        if action is None:
            raise KeyError(f"未找到行动卡：{action_id}")
        return action

    @staticmethod
    def _add_user_evidence(action: ActionItem, field_name: str, quote: str) -> None:
        action.evidence = [item for item in action.evidence if item.field_name != field_name]
        action.evidence.append(
            Evidence(
                field_name=field_name,
                quote=quote,
                source="user-confirmation",
                start=-1,
                end=-1,
            )
        )

    def _detect_conflicts(self, candidate: ActionItem, exclude_id: str | None = None) -> None:
        candidate.warnings = [
            warning for warning in candidate.warnings if not warning.startswith("与“")
        ]
        if candidate.due_at is None:
            return
        for existing in self.repository.list():
            if existing.id == exclude_id or existing.due_at is None:
                continue
            if existing.status in {ActionStatus.DISMISSED, ActionStatus.COMPLETED}:
                continue
            if abs(existing.due_at - candidate.due_at) <= timedelta(minutes=30):
                candidate.warnings.append(f"与“{existing.title}”时间接近，请确认是否冲突。")
