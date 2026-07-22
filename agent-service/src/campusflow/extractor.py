from __future__ import annotations

import re
from datetime import datetime, timedelta
from uuid import uuid4

from .models import ActionItem, ActionStatus, Capture, Evidence


DATE_PATTERNS = (
    re.compile(
        r"(?P<year>20\d{2})\s*年\s*(?P<month>\d{1,2})\s*月\s*(?P<day>\d{1,2})\s*[日号]?"
        r"(?:\s*(?P<hour>\d{1,2})\s*[:：点时]\s*(?P<minute>\d{1,2})?)?"
    ),
    re.compile(
        r"(?P<month>\d{1,2})\s*月\s*(?P<day>\d{1,2})\s*[日号]?"
        r"(?:\s*(?P<hour>\d{1,2})\s*[:：点时]\s*(?P<minute>\d{1,2})?)?"
    ),
)

LOCATION_PATTERN = re.compile(r"(?:地点|地址|会场)\s*[：:]\s*([^\n，。；;]{2,30})")
MATERIAL_PATTERN = re.compile(r"(?:材料|需提交|提交内容|携带)\s*[：:]\s*([^\n。；;]{2,100})")
AMBIGUOUS_TIME_PATTERN = re.compile(r"(今天|明天|后天|本周|下周|月底|近期|尽快|稍后)")


class RuleBasedExtractor:
    """A deterministic baseline and safety fallback for the LLM extractor."""

    def extract(self, capture: Capture) -> ActionItem:
        content = capture.content.strip()
        action = ActionItem(
            id=str(uuid4()),
            title=self._title(content),
            source=capture.source,
            raw_content=content,
            created_at=capture.captured_at,
        )

        action.due_at = self._extract_due_at(action, capture)
        action.location = self._extract_location(action, capture)
        action.materials = self._extract_materials(action, capture)

        ambiguous = AMBIGUOUS_TIME_PATTERN.search(content)
        if ambiguous and action.due_at is None:
            action.clarification_questions.append(
                f"“{ambiguous.group(1)}”具体对应哪一天、几点？"
            )

        if action.due_at is None:
            action.clarification_questions.append("这项事务的截止时间是什么？")

        resolved_fields = 1 + int(action.due_at is not None) + int(action.location is not None)
        resolved_fields += int(bool(action.materials))
        action.confidence = round(min(0.95, 0.35 + 0.15 * resolved_fields), 2)
        action.status = (
            ActionStatus.NEEDS_CLARIFICATION
            if action.clarification_questions
            else ActionStatus.PENDING_CONFIRMATION
        )
        return action

    @staticmethod
    def _title(content: str) -> str:
        first_line = next((line.strip() for line in content.splitlines() if line.strip()), "待处理事务")
        first_line = re.sub(r"^[【\[]|[】\]]$", "", first_line)
        return first_line[:36]

    @staticmethod
    def _add_evidence(action: ActionItem, field_name: str, match: re.Match[str], capture: Capture) -> None:
        action.evidence.append(
            Evidence(
                field_name=field_name,
                quote=match.group(0),
                source=capture.source,
                start=match.start(),
                end=match.end(),
            )
        )

    def _extract_due_at(self, action: ActionItem, capture: Capture) -> datetime | None:
        for pattern in DATE_PATTERNS:
            match = pattern.search(capture.content)
            if not match:
                continue
            groups = match.groupdict()
            year = int(groups.get("year") or capture.captured_at.year)
            month = int(groups["month"])
            day = int(groups["day"])
            hour = int(groups.get("hour") or 23)
            minute = int(groups.get("minute") or (59 if groups.get("hour") is None else 0))
            try:
                if hour == 24 and minute == 0:
                    # Competition notices commonly use 24:00 to mean the end of
                    # that calendar day; normalize it to next-day 00:00.
                    due_at = datetime(year, month, day) + timedelta(days=1)
                else:
                    due_at = datetime(year, month, day, hour, minute)
            except ValueError:
                action.clarification_questions.append(f"无法确认日期“{match.group(0)}”，请重新输入。")
                return None
            self._add_evidence(action, "due_at", match, capture)
            return due_at
        return None

    def _extract_location(self, action: ActionItem, capture: Capture) -> str | None:
        match = LOCATION_PATTERN.search(capture.content)
        if not match:
            return None
        self._add_evidence(action, "location", match, capture)
        return match.group(1).strip()

    def _extract_materials(self, action: ActionItem, capture: Capture) -> list[str]:
        match = MATERIAL_PATTERN.search(capture.content)
        if not match:
            return []
        self._add_evidence(action, "materials", match, capture)
        raw = match.group(1)
        return [part.strip(" 、,，") for part in re.split(r"[、,，]", raw) if part.strip()]
