from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any
from urllib import request

from .extractor import RuleBasedExtractor
from .models import ActionItem, ActionStatus, Capture, Evidence


SYSTEM_PROMPT = """???????? Agent???? JSON ?????? Markdown?
???title(string), due_at(ISO 8601?null), location(string?null),
materials(string??), confidence(0?1), evidence(??)?
evidence ???? field_name?quote?quote ??????????
?????????????? due_at=null?"""


class HybridExtractor:
    """Optional OpenAI-compatible extraction with deterministic safe fallback."""

    def __init__(
        self,
        baseline: RuleBasedExtractor | None = None,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 20.0,
    ) -> None:
        self.baseline = baseline or RuleBasedExtractor()
        self.base_url = (base_url or os.getenv("CAMPUSFLOW_LLM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("CAMPUSFLOW_LLM_API_KEY", "")
        self.model = model or os.getenv("CAMPUSFLOW_LLM_MODEL", "")
        self.timeout = timeout

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.api_key and self.model)

    def extract(self, capture: Capture) -> ActionItem:
        action = self.baseline.extract(capture)
        if not self.enabled:
            return action
        try:
            payload = self._request(capture.content)
            self._merge(action, payload)
        except Exception:
            action.warnings.append("????????????????????")
        return action

    def _request(self, content: str) -> dict[str, Any]:
        body = json.dumps(
            {
                "model": self.model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": content},
                ],
            },
            ensure_ascii=False,
        ).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        with request.urlopen(req, timeout=self.timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
        content_value = result["choices"][0]["message"]["content"]
        return json.loads(content_value)

    @staticmethod
    def _parse_due_at(value: Any) -> datetime | None:
        if not value:
            return None
        if not isinstance(value, str):
            raise ValueError("due_at must be a string")
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)

    @staticmethod
    def _validated_evidence(
        raw_content: str, source: str, items: Any
    ) -> list[Evidence]:
        if not isinstance(items, list):
            return []
        result: list[Evidence] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            quote = str(item.get("quote", "")).strip()
            field_name = str(item.get("field_name", "")).strip()
            start = raw_content.find(quote)
            if not quote or not field_name or start < 0:
                continue
            result.append(
                Evidence(
                    field_name=field_name,
                    quote=quote,
                    source=source,
                    start=start,
                    end=start + len(quote),
                )
            )
        return result

    def _merge(self, action: ActionItem, payload: dict[str, Any]) -> None:
        evidence = self._validated_evidence(
            action.raw_content, action.source, payload.get("evidence")
        )
        if not evidence:
            action.warnings.append("??????????????????????")
            return
        title = str(payload.get("title", "")).strip()
        if title:
            action.title = title[:36]
        due_at = self._parse_due_at(payload.get("due_at"))
        if due_at is not None:
            action.due_at = due_at
        location = payload.get("location")
        if isinstance(location, str) and location.strip():
            action.location = location.strip()[:80]
        materials = payload.get("materials")
        if isinstance(materials, list):
            action.materials = [str(item).strip()[:80] for item in materials if str(item).strip()]
        replaced_fields = {item.field_name for item in evidence}
        action.evidence = [
            item for item in action.evidence if item.field_name not in replaced_fields
        ] + evidence
        confidence = float(payload.get("confidence", action.confidence))

        action.confidence = round(max(0.0, min(0.98, confidence)), 2)
        action.clarification_questions = (
            [] if action.due_at else ["这项事务的截止时间是什么？"]
        )
        action.status = (
            ActionStatus.NEEDS_CLARIFICATION
            if action.clarification_questions
            else ActionStatus.PENDING_CONFIRMATION
        )
