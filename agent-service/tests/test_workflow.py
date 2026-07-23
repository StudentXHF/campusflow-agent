import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from campusflow.llm import HybridExtractor
from campusflow.models import ActionStatus, Capture
from campusflow.repository import SQLiteActionRepository
from campusflow.service import CampusFlowService


class CampusFlowWorkflowTest(unittest.TestCase):
    def test_relative_date_is_resolved_from_capture_time(self) -> None:
        action = CampusFlowService().ingest(
            "课程作业\n明天 18:30 前提交",
            captured_at=datetime(2026, 7, 23, 9, 0),
        )
        self.assertEqual(action.due_at, datetime(2026, 7, 24, 18, 30))
        self.assertEqual(action.status, ActionStatus.PENDING_CONFIRMATION)

    def test_numeric_date_and_location_are_extracted(self) -> None:
        action = CampusFlowService().ingest(
            "实验汇报\n截止：2026-07-25 15:00\n地点：科研楼 A201"
        )
        self.assertEqual(action.due_at, datetime(2026, 7, 25, 15, 0))
        self.assertEqual(action.location, "科研楼 A201")

    def test_same_line_fields_do_not_bleed_into_location(self) -> None:
        action = CampusFlowService().ingest(
            "课程汇报 截止：2026-07-25 15:00 地点：主楼101 材料：PPT、讲稿"
        )
        self.assertEqual(action.title, "课程汇报")
        self.assertEqual(action.location, "主楼101")
        self.assertEqual(action.materials, ["PPT", "讲稿"])
    def test_invalid_date_requires_clarification(self) -> None:
        action = CampusFlowService().ingest("报名截止：2026年2月30日 18:00")
        self.assertIsNone(action.due_at)
        self.assertEqual(action.status, ActionStatus.NEEDS_CLARIFICATION)

    def test_clarify_confirm_and_complete(self) -> None:
        service = CampusFlowService()
        action = service.ingest("请下周提交报名表")
        clarified = service.clarify(
            action.id,
            due_at=datetime(2026, 7, 31, 18, 0),
            materials=["报名表"],
        )
        self.assertEqual(clarified.status, ActionStatus.PENDING_CONFIRMATION)
        self.assertEqual(clarified.revision, 2)
        confirmed = service.confirm(action.id)
        self.assertEqual(confirmed.status, ActionStatus.CONFIRMED)
        completed = service.complete(action.id)
        self.assertEqual(completed.status, ActionStatus.COMPLETED)
        self.assertEqual([event.event for event in completed.history][-3:], [
            "clarified", "confirmed", "completed"
        ])

    def test_unconfirmed_action_cannot_complete(self) -> None:
        service = CampusFlowService()
        action = service.ingest("提交材料\n2026年7月31日 18:00")
        with self.assertRaises(ValueError):
            service.complete(action.id)

    def test_dismiss_removes_action_from_conflict_detection(self) -> None:
        service = CampusFlowService()
        first = service.ingest("事项一\n2026年7月31日 18:00")
        service.dismiss(first.id)
        second = service.ingest("事项二\n2026年7月31日 18:10")
        self.assertFalse(any("事项一" in warning for warning in second.warnings))

    def test_overview_and_status_filter(self) -> None:
        service = CampusFlowService()
        pending = service.ingest("事项一\n2026年7月31日 18:00")
        service.confirm(pending.id)
        service.ingest("请尽快交材料")
        overview = service.overview()
        self.assertEqual(overview["total"], 2)
        self.assertEqual(overview["confirmed"], 1)
        self.assertEqual(len(service.list_actions(ActionStatus.CONFIRMED)), 1)

    def test_sqlite_repository_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "campusflow.db"
            service = CampusFlowService(repository=SQLiteActionRepository(path))
            created = service.ingest("答辩\n2026年8月1日 09:00\n地点：主楼101")
            reloaded = CampusFlowService(repository=SQLiteActionRepository(path))
            action = reloaded.get_action(created.id)
            self.assertEqual(action.title, "答辩")
            self.assertEqual(action.location, "主楼101")
            self.assertEqual(action.history[0].event, "captured")

    def test_hybrid_extractor_without_configuration_uses_baseline(self) -> None:
        extractor = HybridExtractor(base_url="", api_key="", model="")
        action = extractor.extract(Capture(
            "初赛提交\n2026年7月26日 24:00",
            captured_at=datetime(2026, 7, 23),
        ))
        self.assertTrue(action.evidence)
        self.assertFalse(any("大模型暂不可用" in warning for warning in action.warnings))

    def test_llm_evidence_must_exist_in_source(self) -> None:
        evidence = HybridExtractor._validated_evidence(
            "截止：7月26日 24:00",
            "notice",
            [
                {"field_name": "due_at", "quote": "7月26日 24:00"},
                {"field_name": "location", "quote": "不存在的地点"},
            ],
        )
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0].field_name, "due_at")


if __name__ == "__main__":
    unittest.main()
