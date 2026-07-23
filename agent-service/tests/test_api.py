import unittest

try:
    from fastapi.testclient import TestClient
except ImportError as exc:
    raise unittest.SkipTest("FastAPI dev dependencies are not installed") from exc

import campusflow.api as api_module
from campusflow.service import CampusFlowService


class CampusFlowApiTest(unittest.TestCase):
    def setUp(self) -> None:
        self.original_service = api_module.service
        api_module.service = CampusFlowService()
        self.client = TestClient(api_module.app)

    def tearDown(self) -> None:
        self.client.close()
        api_module.service = self.original_service

    def test_health_and_complete_workflow(self) -> None:
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        response = self.client.post(
            "/api/v1/captures",
            json={"content": "提交材料\n2026年7月31日 18:00", "source": "test"},
        )
        self.assertEqual(response.status_code, 201)
        action_id = response.json()["id"]
        confirmed = self.client.post(f"/api/v1/actions/{action_id}/confirm")
        self.assertEqual(confirmed.json()["status"], "confirmed")
        completed = self.client.post(f"/api/v1/actions/{action_id}/complete")
        self.assertEqual(completed.json()["status"], "completed")

    def test_clarification_gate(self) -> None:
        response = self.client.post(
            "/api/v1/captures", json={"content": "请下周提交报名表"}
        )
        action_id = response.json()["id"]
        blocked = self.client.post(f"/api/v1/actions/{action_id}/confirm")
        self.assertEqual(blocked.status_code, 409)
        clarified = self.client.post(
            f"/api/v1/actions/{action_id}/clarify",
            json={"due_at": "2026-07-31T18:00:00", "materials": ["报名表"]},
        )
        self.assertEqual(clarified.status_code, 200)
        self.assertEqual(clarified.json()["status"], "pending_confirmation")

    def test_missing_action_is_404(self) -> None:
        response = self.client.get("/api/v1/actions/not-found")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
