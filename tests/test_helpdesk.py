import json
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
import httpx
from examples.helpdesk import app, answer
from examples.retrieval_lab import CASES


class HelpdeskTest(TestCase):
    def test_cases(self):
        for q, gold in CASES:
            with self.subTest(q=q):
                result = answer(q)
                self.assertEqual(result.status, "quote" if gold else "unknown")
                self.assertEqual(result.source, gold)
        self.assertEqual(answer("VPN 报销标准", guard=False).source, "F2")

    def test_api(self):
        with patch.dict("os.environ", {"HELPDESK_MODEL": ""}), TestClient(app) as client:
            for body in [{"question": " "}, {"question": "VPN", "tenant": "org-b"}]:
                self.assertEqual(client.post("/ask", json=body).status_code, 422)
            data = client.post("/ask", json={"question": "VPN 申请入口"}).json()
            self.assertEqual(data["source"], "F2")
            self.assertIn("服务门户", data["text"])

    @patch("examples.helpdesk.httpx.post")
    def test_model(self, post):
        for data, reason, status in [({"id": "F2"}, "stop", "quote"),
                                     ({"id": "F1"}, "stop", "unavailable"),
                                     ({"id": "F2"}, "length", "unavailable"),
                                     ({"id": "F2", "extra": 1}, "stop", "unavailable"),
                                     ({"id": "none"}, "stop", "unknown")]:
            post.return_value = httpx.Response(200, request=httpx.Request("POST", "http://test"),
                json={"done": True, "done_reason": reason, "message": {"content": json.dumps(data)}})
            self.assertEqual(answer("VPN", model="stub").status, status)
        post.side_effect = httpx.ReadTimeout("test")
        self.assertEqual(answer("VPN", model="stub").status, "unavailable")
