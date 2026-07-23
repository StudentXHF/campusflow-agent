from __future__ import annotations

import re
from datetime import datetime, timedelta
from uuid import uuid4

from .models import ActionEvent, ActionItem, ActionStatus, Capture, Evidence


DATE_PATTERNS = (
    re.compile(
        r"(?P<year>20\d{2})\s*[年\-/\.]\s*(?P<month>\d{1,2})\s*[月\-/\.]\s*(?P<day>\d{1,2})\s*[日号]?"
        r"(?:\s*(?P<hour>\d{1,2})\s*[:：点时]\s*(?P<minute>\d{1,2})?)?"
    ),
    re.compile(
        r"(?P<month>\d{1,2})\s*[月\-/\.]\s*(?P<day>\d{1,2})\s*[日号]?"
        r"(?:\s*(?P<hour>\d{1,2})\s*[:：点时]\s*(?P<minute>\d{1,2})?)?"
    ),
)
RELATIVE_DATE_PATTERN = re.compile(
    r"(?P<relative>今天|明天|后天)"
    r"(?:\s*(?P<hour>\d{1,2})\s*[:：点时]\s*(?P<minute>\d{1,2})?)?"
)
LOCATION_PATTERN = re.compile(
    r"(?:地点|地址|会场|教室)\s*[：:]\s*([^\n，。；;]{2,40}?)"
    r"(?=\s*(?:材料|需提交|提交内容|携带|准备|截止|时间)\s*[：:]|[\n，。；;]|$)"
)
MATERIAL_PATTERN = re.compile(r"(?:材料|需提交|提交内容|携带|准备)\s*[：:]\s*([^\n。；;]{2,160})")
AMBIGUOUS_TIME_PATTERN = re.compile(r"(本周|下周|月底|近期|尽快|稍后|周[一二三四五六日天])")


class RuleBasedExtractor:
    """Deterministic evidence-first extractor used by default and as LLM fallback."""

    def extract(self, capture: Capture) -> ActionItem:
        content = capture.content.strip()
        if not content:
            raise ValueError("采集内容不能为空。")
        action = ActionItem(
            id=str(uuid4()),
            title=self._title(content),
            source=capture.source,
            raw_content=content,
            created_at=capture.captured_at,
            updated_at=capture.captured_at,
            history=[ActionEvent(event="captured", at=capture.captured_at, actor="user")],
        )
        action.due_at = self._extract_due_at(action, capture)
        action.location = self._extract_location(action, capture)
        action.materials = self._extract_materials(action, capture)

        ambiguous = AMBIGUOUS_TIME_PATTERN.search(content)
        if ambiguous and action.due_at is None:
            action.clarification_questions.append(f"“{ambiguous.group(1)}”具体对应哪一天、几点？")
        if action.due_at is None and not action.clarification_questions:
            action.clarification_questions.append("这项事务的截止时间是什么？")

        self._add_deadline_warning(action, capture.captured_at)
        resolved = 1 + int(action.due_at is not None) + int(action.location is not None)
        resolved += int(bool(action.materials))
        evidence_coverage = min(1.0, len(action.evidence) / max(1, resolved - 1))
        action.confidence = round(min(0.96, 0.38 + 0.13 * resolved + 0.06 * evidence_coverage), 2)
        action.status = (
            ActionStatus.NEEDS_CLARIFICATION
            if action.clarification_questions
            else ActionStatus.PENDING_CONFIRMATION
        )
        return action

    @staticmethod
    def _title(content: str) -> str:
        first_line = next((line.strip() for line in content.splitlines() if line.strip()), "待处理事务")
        first_line = re.sub(r"^(?:通知|提醒|事项)\s*[：:]\s*", "", first_line)
        first_line = first_line.strip("【】[] ")
        first_line = re.split(
            r"\s*(?:截止|时间|地点|地址|材料|需提交)\s*[：:]", first_line, maxsplit=1
        )[0].strip()
        return first_line[:36] or "待处理事务"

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

    @staticmethod
    def _build_datetime(
        year: int, month: int, day: int, hour_text: str | None, minute_text: str | None
    ) -> datetime:
        hour = int(hour_text or 23)
        minute = int(minute_text or (59 if hour_text is None else 0))
        if hour == 24 and minute == 0:
            return datetime(year, month, day) + timedelta(days=1)
        return datetime(year, month, day, hour, minute)

    def _extract_due_at(self, action: ActionItem, capture: Capture) -> datetime | None:
        for pattern in DATE_PATTERNS:
            match = pattern.search(capture.content)
            if not match:
                continue
            groups = match.groupdict()
            try:
                due_at = self._build_datetime(
                    int(groups.get("year") or capture.captured_at.year),
                    int(groups["month"]),
                    int(groups["day"]),
                    groups.get("hour"),
                    groups.get("minute"),
                )
            except ValueError:
                action.clarification_questions.append(f"无法确认日期“{match.group(0)}”，请重新输入。")
                return None
            self._add_evidence(action, "due_at", match, capture)
            return due_at

        match = RELATIVE_DATE_PATTERN.search(capture.content)
        if match:
            offset = {"今天": 0, "明天": 1, "后天": 2}[match.group("relative")]
            target = capture.captured_at.date() + timedelta(days=offset)
            try:
                due_at = self._build_datetime(
                    target.year,
                    target.month,
                    target.day,
                    match.group("hour"),
                    match.group("minute"),
                )
            except ValueError:
                action.clarification_questions.append(f"无法确认时间“{match.group(0)}”，请重新输入。")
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
        return [
            part.strip(" 、,，")
            for part in re.split(r"[、,，]", match.group(1))
            if part.strip(" 、,，")
        ]

    @staticmethod
    def _add_deadline_warning(action: ActionItem, captured_at: datetime) -> None:
        if action.due_at is None:
            return
        remaining = action.due_at - captured_at
        if remaining.total_seconds() < 0:
            action.warnings.append("识别到的截止时间已过去，请核对通知版本。")
        elif remaining <= timedelta(days=3):
            hours = max(1, int(remaining.total_seconds() // 3600))
            action.warnings.append(f"距离截止约 {hours} 小时，建议尽快确认并开始处理。")
