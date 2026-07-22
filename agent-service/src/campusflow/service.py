from __future__ import annotations

from datetime import datetime, timedelta

from .extractor import RuleBasedExtractor
from .models import ActionItem, ActionStatus, Capture


class CampusFlowService:
    def __init__(self, extractor: RuleBasedExtractor | None = None) -> None:
        self.extractor = extractor or RuleBasedExtractor()
        self._actions: dict[str, ActionItem] = {}

    def ingest(self, content: str, source: str = "manual", captured_at: datetime | None = None) -> ActionItem:
        capture = Capture(content=content, source=source, captured_at=captured_at or datetime.now())
        action = self.extractor.extract(capture)
        self._detect_conflicts(action)
        self._actions[action.id] = action
        return action

    def confirm(self, action_id: str) -> ActionItem:
        action = self._require(action_id)
        if action.clarification_questions:
            raise ValueError("存在未解决的澄清问题，不能确认行动卡。")
        action.status = ActionStatus.CONFIRMED
        return action

    def list_actions(self) -> list[ActionItem]:
        return sorted(
            self._actions.values(),
            key=lambda item: item.due_at or datetime.max,
        )

    def _require(self, action_id: str) -> ActionItem:
        try:
            return self._actions[action_id]
        except KeyError as exc:
            raise KeyError(f"未找到行动卡：{action_id}") from exc

    def _detect_conflicts(self, candidate: ActionItem) -> None:
        if candidate.due_at is None:
            return
        for existing in self._actions.values():
            if existing.due_at is None or existing.status == ActionStatus.DISMISSED:
                continue
            if abs(existing.due_at - candidate.due_at) <= timedelta(minutes=30):
                candidate.warnings.append(f"与“{existing.title}”时间接近，请确认是否冲突。")

