import unittest
from datetime import datetime

from campusflow.models import ActionStatus
from campusflow.service import CampusFlowService


class CampusFlowServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.service = CampusFlowService()

    def test_extracts_deadline_materials_and_evidence(self) -> None:
        action = self.service.ingest(
            "竞赛初赛提交\n截止：2026年7月26日 24:00\n材料：创意描述、设计稿、作品介绍文档",
            source="competition-notice",
            captured_at=datetime(2026, 7, 22, 10, 0),
        )

        self.assertEqual(action.due_at, datetime(2026, 7, 27, 0, 0))
        self.assertEqual(action.materials, ["创意描述", "设计稿", "作品介绍文档"])
        self.assertEqual(action.status, ActionStatus.PENDING_CONFIRMATION)
        self.assertTrue(any(item.field_name == "due_at" for item in action.evidence))

    def test_ambiguous_time_requires_clarification(self) -> None:
        action = self.service.ingest("请大家下周五前交报名表", captured_at=datetime(2026, 7, 22))

        self.assertEqual(action.status, ActionStatus.NEEDS_CLARIFICATION)
        self.assertTrue(action.clarification_questions)
        with self.assertRaises(ValueError):
            self.service.confirm(action.id)

    def test_detects_nearby_deadline_conflict(self) -> None:
        self.service.ingest("实验报告\n截止：2026年7月26日 23:45")
        candidate = self.service.ingest("竞赛材料\n截止：2026年7月26日 24:00")

        self.assertTrue(candidate.warnings)


if __name__ == "__main__":
    unittest.main()
