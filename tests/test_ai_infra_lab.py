"""模型网关与基础设施实验测试。"""
from unittest import TestCase

from examples.ai_infra_lab import ModelGateway, Provider


class GatewayTest(TestCase):
    def test_failover_and_circuit_breaker(self):
        primary = Provider("primary", failures=2)
        backup = Provider("backup", cost_in=0.001, cost_out=0.002)
        gw = ModelGateway([primary, backup], failure_threshold=2, cooldown=10.0, budget=10.0)
        first = gw.complete("org-a", "q1", now=0.0)
        self.assertTrue(first["ok"])
        self.assertEqual(first["provider"], "backup")
        self.assertEqual(first["attempts"], 2)
        self.assertEqual(gw.stats["fallbacks"], 1)
        # 第二次再失败后 primary 熔断（连续 2 次失败）
        second = gw.complete("org-a", "q2", now=1.0)
        self.assertEqual(second["provider"], "backup")
        self.assertEqual(second["attempts"], 2)
        # 冷却期内直接跳过 primary
        third = gw.complete("org-a", "q3", now=2.0)
        self.assertEqual(third["provider"], "backup")
        self.assertEqual(third["attempts"], 1)
        self.assertEqual(gw.stats["provider_calls"]["primary"], 2)
        # 冷却结束后允许再次尝试（primary 故障已恢复）
        fourth = gw.complete("org-a", "q4", now=20.0)
        self.assertEqual(fourth["provider"], "primary")

    def test_rate_limit_per_tenant(self):
        gw = ModelGateway([Provider("p")], rpm=60, burst=1, budget=10.0)
        self.assertTrue(gw.complete("org-a", "q", now=0.0)["ok"])
        limited = gw.complete("org-a", "q2", now=0.0)
        self.assertEqual(limited["error"], "rate_limited")
        self.assertTrue(limited["retryable"])
        # 其他租户有独立桶
        self.assertTrue(gw.complete("org-b", "q", now=0.0)["ok"])
        # 60 秒后令牌恢复
        self.assertTrue(gw.complete("org-a", "q3", now=60.0)["ok"])

    def test_budget_exceeded_and_cost_accounting(self):
        gw = ModelGateway([Provider("p", cost_in=0.01, cost_out=0.02)], budget=0.0001)
        denied = gw.complete("org-a", "q", tokens_in=100, tokens_out=50, now=0.0)
        self.assertEqual(denied["error"], "budget_exceeded")
        self.assertFalse(denied["retryable"])

        gw2 = ModelGateway([Provider("p", cost_in=0.01, cost_out=0.02)], budget=10.0)
        out = gw2.complete("org-a", "q", tokens_in=100, tokens_out=50, now=0.0)
        expected = 100 * 0.01 / 1000 + 50 * 0.02 / 1000
        self.assertAlmostEqual(out["cost"], expected)
        self.assertAlmostEqual(gw2.unit_cost(), expected)

    def test_cache_and_idempotency_isolated_by_tenant(self):
        gw = ModelGateway([Provider("p")], budget=10.0)
        a1 = gw.complete("org-a", "same prompt", now=0.0)
        a2 = gw.complete("org-a", "same prompt", now=1.0)
        self.assertFalse(a1["cached"])
        self.assertTrue(a2["cached"])
        self.assertEqual(a2["cost"], 0.0)
        b1 = gw.complete("org-b", "same prompt", now=2.0)
        self.assertFalse(b1["cached"])
        # 幂等键命中同租户缓存
        gw.complete("org-a", "other", now=3.0, idempotency_key="req-1")
        replay = gw.complete("org-a", "other changed", now=4.0, idempotency_key="req-1")
        self.assertTrue(replay["cached"])

    def test_all_providers_failed(self):
        gw = ModelGateway([Provider("p1", failures=5), Provider("p2", failures=5)], failure_threshold=10, budget=10.0)
        out = gw.complete("org-a", "q", now=0.0)
        self.assertFalse(out["ok"])
        self.assertEqual(out["error"], "all_providers_failed")
        self.assertTrue(out["retryable"])
        self.assertEqual(out["attempts"], 2)
