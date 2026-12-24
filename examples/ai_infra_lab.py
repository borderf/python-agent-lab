"""AI 基础设施实验：模型网关（路由、故障切换、熔断、限流、预算、缓存）与成本核算。

纯标准库、离线、确定性；对应 docs/java-ai/02-hybrid-production.md 的网关与流量治理小节。
"""
from __future__ import annotations

from examples.principles_lab import TokenBucket, cost_per_success, estimate_concurrency


class Provider:
    def __init__(self, name, *, cost_in=0.0005, cost_out=0.0015, latency_ms=100, failures=0):
        self.name = name
        self.cost_in = cost_in
        self.cost_out = cost_out
        self.latency_ms = latency_ms
        self.failures_remaining = failures
        self.fail_count = 0
        self.open_until = 0.0
        self.calls = 0

    def estimate_cost(self, tokens_in, tokens_out):
        return tokens_in * self.cost_in / 1000 + tokens_out * self.cost_out / 1000


class ModelGateway:
    """多供应商模型网关：按顺序尝试、失败切换、熔断冷却、租户限流与预算、幂等缓存。"""

    def __init__(self, providers, *, rpm=60, burst=10, budget=1.0,
                 failure_threshold=2, cooldown=10.0, clock=None):
        self.providers = list(providers)
        self.rpm = rpm
        self.burst = burst
        self.default_budget = budget
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown
        self.clock = clock or (lambda: 0.0)
        self._current_time = 0.0
        self.buckets = {}
        self.budgets = {}
        self.cache = {}
        self.stats = {
            "requests": 0, "successes": 0, "cache_hits": 0, "rate_limited": 0,
            "budget_denied": 0, "fallbacks": 0, "failures": 0, "total_cost": 0.0,
            "provider_calls": {},
        }

    def _bucket(self, tenant):
        if tenant not in self.buckets:
            self.buckets[tenant] = TokenBucket(
                rate=self.rpm / 60.0, capacity=self.burst, clock=lambda: self._current_time
            )
        return self.buckets[tenant]

    def _remaining(self, tenant):
        return self.budgets.get(tenant, self.default_budget)

    def _call_provider(self, provider, prompt, tokens_in, tokens_out, now):
        provider.calls += 1
        self.stats["provider_calls"][provider.name] = self.stats["provider_calls"].get(provider.name, 0) + 1
        if provider.failures_remaining > 0:
            provider.failures_remaining -= 1
            provider.fail_count += 1
            if provider.fail_count >= self.failure_threshold:
                provider.open_until = now + self.cooldown
            self.stats["failures"] += 1
            return None
        provider.fail_count = 0
        return {
            "provider": provider.name,
            "text": f"[{provider.name}] {prompt[:40]}",
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost": provider.estimate_cost(tokens_in, tokens_out),
            "latency_ms": provider.latency_ms,
        }

    def complete(self, tenant, prompt, *, tokens_in=100, tokens_out=50, now=None, idempotency_key=None):
        now = self.clock() if now is None else now
        self._current_time = now
        self.stats["requests"] += 1
        cache_key = (tenant, idempotency_key) if idempotency_key else (tenant, prompt)
        if cache_key in self.cache:
            self.stats["cache_hits"] += 1
            hit = dict(self.cache[cache_key])
            hit.update({"cached": True, "cost": 0.0})
            return hit

        if not self._bucket(tenant).allow():
            self.stats["rate_limited"] += 1
            return {"ok": False, "error": "rate_limited", "retryable": True}

        min_cost = min(p.estimate_cost(tokens_in, tokens_out) for p in self.providers)
        if min_cost > self._remaining(tenant):
            self.stats["budget_denied"] += 1
            return {"ok": False, "error": "budget_exceeded", "retryable": False}

        attempts = 0
        last_error = None
        for provider in self.providers:
            if now < provider.open_until:
                last_error = f"circuit_open:{provider.name}"
                continue
            attempts += 1
            result = self._call_provider(provider, prompt, tokens_in, tokens_out, now)
            if result is None:
                last_error = f"provider_failed:{provider.name}"
                continue
            self.budgets[tenant] = self._remaining(tenant) - result["cost"]
            self.stats["successes"] += 1
            self.stats["total_cost"] += result["cost"]
            if attempts > 1:
                self.stats["fallbacks"] += 1
            result = {"ok": True, **result, "attempts": attempts, "cached": False}
            self.cache[cache_key] = dict(result)
            return result

        self.stats["failures"] += 1
        return {"ok": False, "error": "all_providers_failed", "retryable": True,
                "attempts": attempts, "last_error": last_error}

    def unit_cost(self):
        return cost_per_success(self.stats["total_cost"], self.stats["requests"], self.stats["successes"])


def main():
    providers = [
        Provider("primary", cost_in=0.0005, cost_out=0.0015, failures=2),
        Provider("backup", cost_in=0.001, cost_out=0.002, latency_ms=300),
    ]
    gateway = ModelGateway(providers, rpm=120, burst=10, budget=1.0, failure_threshold=2, cooldown=10.0)
    for i in range(3):
        out = gateway.complete("org-a", "VPN 申请入口", now=float(i), idempotency_key=f"req-{i}")
        print(i, out.get("ok"), out.get("provider"), "attempts", out.get("attempts"),
              "cost", round(out.get("cost", 0), 6), "cached", out.get("cached"))
    print("相同幂等键重放:", gateway.complete("org-a", "VPN 申请入口", now=3.0, idempotency_key="req-2")["cached"])
    print("统计:", gateway.stats)
    print("单次成功成本:", round(gateway.unit_cost(), 6))
    print("Little's Law: 20 req/s × 2.5s ->", estimate_concurrency(20, 2.5), "并发")


if __name__ == "__main__":
    main()
