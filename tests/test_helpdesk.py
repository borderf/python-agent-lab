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

    @patch("examples.helpdesk.httpx.post")
    def test_error_classification(self, post):
        req = httpx.Request("POST", "http://test")

        def status_resp(code):
            return httpx.Response(code, request=req, json={"error": "upstream"})

        cases = [
            (status_resp(429), "rate_limited", True),
            (status_resp(403), "forbidden", False),
            (status_resp(401), "forbidden", False),
            (status_resp(503), "upstream_error", True),
            (status_resp(500), "upstream_error", True),
        ]
        for resp, code, retryable in cases:
            with self.subTest(code=code):
                post.side_effect = None
                post.return_value = resp
                out = answer("VPN", model="stub")
                self.assertEqual((out.status, out.error_code, out.retryable), ("unavailable", code, retryable))

        for exc, code, retryable in [
            (httpx.ConnectTimeout("t"), "timeout", True),
            (httpx.ReadTimeout("t"), "timeout", True),
            (httpx.ConnectError("down"), "upstream_error", True),
        ]:
            post.side_effect = exc
            out = answer("VPN", model="stub")
            self.assertEqual((out.error_code, out.retryable), (code, retryable))

        # 模型输出类错误不可盲目重试（同样的 prompt 重试大概率同样截断/越界）
        for body in [
            {"done": False, "done_reason": "stop", "message": {"content": '{"id":"F2"}'}},
            {"done": True, "done_reason": "stop", "message": {"content": "not-json{"}},
            {"done": True, "done_reason": "stop"},  # 缺 message 字段
        ]:
            post.side_effect = None
            post.return_value = httpx.Response(200, request=req, json=body)
            out = answer("VPN", model="stub")
            self.assertEqual((out.status, out.error_code, out.retryable), ("unavailable", "invalid_output", False))

    def test_new_fields_defaults_preserve_contract(self):
        ok = answer("VPN 申请入口")
        self.assertIsNone(ok.error_code)
        self.assertFalse(ok.retryable)
        with TestClient(app) as client:
            body = client.post("/ask", json={"question": "报销标准"}).json()
            self.assertEqual(body["status"], "unknown")
            self.assertIsNone(body["error_code"])
            self.assertFalse(body["retryable"])
