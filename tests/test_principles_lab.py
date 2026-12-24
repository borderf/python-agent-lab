"""原理实验库 tests：覆盖机制、边界与对抗输入（全离线、纯标准库）。"""
import asyncio
import math
from pathlib import Path
import random
import tempfile
import threading
import time
from unittest import TestCase

from examples.principles_lab import (
    ConflictError,
    DeadlineExceeded,
    DurableWorkflow,
    IdempotentStore,
    JsonRpcDispatcher,
    MiniEventLoop,
    OptimisticRecord,
    SimulatedCrash,
    TokenBucket,
    ToolBusinessError,
    beam_search_graph,
    bm25_scores,
    cosine_similarity,
    cost_per_success,
    estimate_concurrency,
    evaluate_agent_risk,
    exact_top_k,
    filter_candidates,
    kv_cache_bytes,
    lora_parameter_count,
    mask_non_assistant_labels,
    percentile_nearest_rank,
    retry_with_budget,
    rrf,
    run_bounded_loop,
    safe_calc,
    safe_note_path,
    sample_next,
    softmax,
    structured_output_mask_demo,
    tail_amplification,
    tool_pairing_valid,
    validate_token_audience,
    wilson_interval,
)


class SecurityPrimitiveTest(TestCase):
    def test_safe_calc_valid(self):
        self.assertEqual(safe_calc("(12 + 8) * 3"), 60)
        self.assertAlmostEqual(safe_calc("7 / 2 + 0.5"), 4.0)
        self.assertEqual(safe_calc("-3 * -4 % 5"), 2)
        self.assertEqual(safe_calc("2 ** 8"), 256)

    def test_safe_calc_adversarial_rejected(self):
        payloads = [
            "().__class__", "(1).__class__.__base__.__subclasses__()",
            "__import__('os').system('whoami')", "open('README.md').read()",
            "[x for x in range(10)]", "True + 1", "'a' * 1000", "2 ** 999999",
            "9 ** 9 ** 9", "1 / 0", "x = 1", "a.b", "len('abc')", "1" * 500,
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    safe_calc(payload)

    def test_safe_note_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertEqual(safe_note_path(base, "vpn.md"), (base / "vpn.md").resolve())
            for bad in ["../secret", "..\\secret", "sub/x.md", ".env", "", "C:\\x"]:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    safe_note_path(base, bad)


class RetryAndLoopTest(TestCase):
    def test_retry_exponential_backoff_and_success(self):
        now = [0.0]
        sleeps = []
        calls = [0]

        def flaky():
            calls[0] += 1
            if calls[0] < 4:
                raise ConnectionError("reset")
            return "ok"

        def sleeper(d):
            sleeps.append(d)
            now[0] += d

        self.assertEqual(retry_with_budget(flaky, retries=3, base_delay=0.1, sleeper=sleeper, clock=lambda: now[0]), "ok")
        self.assertEqual(sleeps, [0.1, 0.2, 0.4])
        self.assertEqual(calls[0], 4)

    def test_retry_does_not_retry_non_retryable_or_base_exception(self):
        calls = [0]

        def bad_input():
            calls[0] += 1
            raise ValueError("参数错")

        with self.assertRaises(ValueError):
            retry_with_budget(bad_input, retries=5, sleeper=lambda _: None)
        self.assertEqual(calls[0], 1)

        with self.assertRaises(KeyboardInterrupt):
            retry_with_budget(lambda: (_ for _ in ()).throw(KeyboardInterrupt()), sleeper=lambda _: None)

    def test_retry_deadline_budget_cuts_backoff(self):
        now = [0.0]

        def sleeper(d):
            now[0] += d

        def always_timeout():
            raise TimeoutError("still down")

        with self.assertRaises(DeadlineExceeded):
            retry_with_budget(always_timeout, retries=10, base_delay=10, deadline=5.0,
                              sleeper=sleeper, clock=lambda: now[0])
        self.assertLessEqual(now[0], 5.0)

    def test_token_bucket_capacity_and_refill(self):
        now = [100.0]
        bucket = TokenBucket(rate=5, capacity=10, clock=lambda: now[0])
        self.assertEqual(sum(bucket.allow() for _ in range(12)), 10)
        self.assertFalse(bucket.allow())
        now[0] += 1.0  # +5 个令牌
        self.assertEqual(sum(bucket.allow() for _ in range(6)), 5)
        now[0] += 1000.0  # 闲置再久也不能超过容量 10
        self.assertEqual(sum(bucket.allow() for _ in range(15)), 10)

    def test_mini_event_loop_schedules_and_cancels(self):
        events = []

        def worker(tag, steps):
            for i in range(steps):
                events.append(f"{tag}{i}")
                yield 0.05

        def cancels_other(loop_ref):
            events.append("cancel")
            task.cancel()
            yield 0

        loop = MiniEventLoop()
        loop.schedule(worker("a", 2))
        task = loop.schedule(worker("b", 20))
        loop.schedule(cancels_other(None))
        loop.run()
        self.assertTrue(task.done)
        self.assertEqual(task.value, "cancelled")
        self.assertIn("b0", events)
        self.assertNotIn("b3", events)  # 被取消后不再继续推进

    def test_cancelled_error_not_swallowed_by_except_exception(self):
        cleaned = []

        def stubborn():
            try:
                yield 1
            except Exception:
                cleaned.append("wrongly swallowed")  # 不应发生
                yield 0.01
            finally:
                cleaned.append("finally cleaned")
                raise

        loop = MiniEventLoop()
        task = loop.schedule(stubborn())
        loop.tick()  # 第一次推进到 yield 1
        task.cancel()
        loop.run()
        self.assertTrue(task.done)
        self.assertNotIn("wrongly swallowed", cleaned)
        self.assertEqual(cleaned, ["finally cleaned"])


class ModelAndKvTest(TestCase):
    def test_softmax_numeric_stability_and_temperature(self):
        p = softmax([10000, 10000, 10000])
        self.assertTrue(all(math.isfinite(x) for x in p))
        self.assertAlmostEqual(sum(p), 1.0)
        sharp = softmax([2, 1, 0], temperature=0.5)
        flat = softmax([2, 1, 0], temperature=2.0)
        self.assertGreater(sharp[0], flat[0])
        expected = softmax([2, 1, 0])
        self.assertAlmostEqual(expected[0], 0.6652409, places=6)

    def test_sample_next_greedy_topp_and_seed(self):
        self.assertEqual(sample_next([1, 9, 2], temperature=0), 1)
        with self.assertRaises(ValueError):
            sample_next([1, 2], top_p=0)
        # top_p=0.5 只留最高概率 token
        counts = {i: 0 for i in range(3)}
        rng = random.Random(7)
        for _ in range(100):
            idx = sample_next([4.0, 1.0, 0.5], temperature=1.0, top_p=0.5, rng=rng)
            counts[idx] += 1
        self.assertEqual(counts[0], 100)

    def test_structured_output_mask_zeroes_disallowed(self):
        out = structured_output_mask_demo([2.0, 50.0, 1.0], allowed_indices={0, 2})
        self.assertEqual(out["after"][1], 0.0)
        self.assertAlmostEqual(sum(out["after"]), 1.0)
        self.assertGreater(out["after"][0], out["after"][2])

    def test_kv_cache_hand_computed(self):
        one = kv_cache_bytes(32, 8, 128, 4096)
        self.assertEqual(one, 512 * 1024 ** 2)  # 512 MiB
        self.assertEqual(16 * one, 8 * 1024 ** 3)  # 8 GiB


class RetrievalTest(TestCase):
    def test_cosine_and_rrf(self):
        self.assertAlmostEqual(cosine_similarity([1, 0], [2, 0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0.0)
        fused = rrf([["a", "b", "c"], ["b", "d", "a"]], k=60)
        self.assertEqual(fused[0][0], "b")
        self.assertAlmostEqual(dict(fused)["a"], 1 / 61 + 1 / 63)

    def test_bm25_length_norm_and_tf_saturation(self):
        # 同一语料、同一词频 f=1，短文档的 |D|/avgdl 更小，得分更高
        s_short, s_long = bm25_scores(["vpn"], [["vpn"], ["vpn"] + ["pad"] * 99])
        self.assertGreater(s_short, s_long)
        # 等长文档（长度均为 12）下 f 增大边际收益递减（词频饱和）
        docs = [
            ["t"] * 1 + ["pad"] * 11,
            ["t"] * 2 + ["pad"] * 10,
            ["t"] * 5 + ["pad"] * 7,
            ["t"] * 10 + ["pad"] * 2,
        ]
        s = bm25_scores(["t"], docs)
        self.assertGreater(s[1], s[0])
        self.assertLess((s[3] - s[2]) / 5, s[1] - s[0])  # 单位词频边际收益递减

    def test_bm25_matches_hand_calc_100_docs(self):
        # N=100, df=5（恰好 5 篇含 t）-> 非负平滑 IDF = ln(1 + 95.5/5.5) ≈ 2.91037
        docs = [["t"] * f + ["p"] * (10 - f) for f in (1, 2, 5, 10, 1)] + [["p"] * 10] * 95
        # avgdl = 10，前 4 篇 |D| = 10 = avgdl，与原理页手算表 f=1/2/5/10 完全一致
        idf = math.log(1 + 95.5 / 5.5)
        scores = bm25_scores(["t"], docs, k1=1.5, b=0.75)
        expected = [idf * (f * 2.5 / (f + 1.5)) for f in (1, 2, 5, 10)]
        for got, exp in zip(scores[:4], expected):
            self.assertAlmostEqual(got, exp, places=8)
        self.assertAlmostEqual(idf, 2.91037, places=4)


class ConcurrencyAndGraphTest(TestCase):
    def test_optimistic_record_cas(self):
        rec = OptimisticRecord("v1")
        self.assertEqual(rec.update(1, "v2"), 2)
        with self.assertRaises(ConflictError):
            rec.update(1, "stale writer")
        self.assertEqual(rec.value, "v2")

    def test_idempotent_store_50_threads_once(self):
        store = IdempotentStore()
        counter = [0]
        counter_lock = threading.Lock()
        barrier = threading.Barrier(50)

        def effect():
            with counter_lock:
                counter[0] += 1
            time.sleep(0.002)
            return {"receipt": "R-1"}

        results, errors = [], []

        def worker():
            barrier.wait()
            try:
                results.append(store.execute("req-1", {"amount": 100}, effect))
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5)
        self.assertEqual(errors, [])
        self.assertEqual(counter[0], 1)
        self.assertEqual(len(results), 50)
        self.assertTrue(all(r == {"receipt": "R-1"} for r in results))

        # 同键不同参抛 ConflictError，不执行副作用
        with self.assertRaises(ConflictError):
            store.execute("req-1", {"amount": 999}, effect)
        self.assertEqual(counter[0], 1)

    def test_idempotent_store_releases_inflight_on_failure(self):
        store = IdempotentStore()
        with self.assertRaises(RuntimeError):
            store.execute("k", {}, lambda: (_ for _ in ()).throw(RuntimeError("down")))
        # 前一次异常未缓存结果，后续重试可成功执行
        self.assertEqual(store.execute("k", {}, lambda: "ok"), "ok")

    def test_beam_search_ef_recall_and_filter(self):
        # 链式桥接图：0-1-2-3 距离缓慢变近，10-11-12 是更近的目标簇但需跨过桥边 3->10
        graph = {
            0: [1, 2], 1: [0, 3], 2: [0, 3], 3: [1, 2, 10],
            10: [3, 11], 11: [10, 12], 12: [11, 13], 13: [12],
            20: [21], 21: [20], 22: [20],
        }
        target_dist = {0: 10, 1: 9.5, 2: 9.4, 3: 9.2, 10: 1.0, 11: 0.5, 12: 0.1, 13: 0.05, 20: 50, 21: 51, 22: 52}
        dist = lambda n: target_dist.get(n, 40.0 + n) if n < 30 else 40.0
        # 节点数少时 ef_search 大探索更充分；Recall 单调不降且不超过 1
        exact = set(exact_top_k(dist, graph.keys(), 3))
        r_small = set(beam_search_graph(graph, dist, 0, k=3, ef_search=1))
        r_large = set(beam_search_graph(graph, dist, 0, k=3, ef_search=10))
        recall_small = len(r_small & exact) / 3
        recall_large = len(r_large & exact) / 3
        self.assertLessEqual(recall_small, recall_large)
        self.assertEqual(recall_large, 1.0)
        self.assertTrue(all(0 <= r <= 1 for r in (recall_small, recall_large)))

        rows = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
        self.assertEqual(filter_candidates(rows, {"a", "c"}), [{"id": "a"}, {"id": "c"}])
        self.assertEqual(filter_candidates(rows, set()), [])


class AgentLoopTest(TestCase):
    def test_loop_completes_and_pairs_tool_calls(self):
        script = [
            {"type": "tool_calls", "calls": [{"id": "c1", "name": "lookup", "arguments": {"q": "vpn"}}]},
            {"type": "final", "answer": "去服务门户"},
        ]

        def model_step(state):
            return script.pop(0)

        out = run_bounded_loop(model_step, {"lookup": lambda args, st: "门户指南"})
        self.assertEqual(out["status"], "finished")
        self.assertEqual(out["answer"], "去服务门户")
        self.assertTrue(tool_pairing_valid(out["messages"]))

    def test_loop_stall_handoff_no_orphan_tool_calls(self):
        def stuck(state):
            return {"type": "tool_calls", "calls": [{"id": f"c{state_step()}", "name": "search", "arguments": {"q": "same"}}]}

        counter = [0]

        def state_step():
            counter[0] += 1
            return counter[0]

        calls_made = [0]

        def search(args, st):
            calls_made[0] += 1
            return []

        out = run_bounded_loop(stuck, {"search": search}, max_steps=20, max_repeats=2)
        self.assertEqual(out["status"], "handoff")
        self.assertEqual(out["reason"], "stalled")
        self.assertEqual(calls_made[0], 2)  # 第 3 次重复未真正执行工具副作用
        self.assertTrue(tool_pairing_valid(out["messages"]))

    def test_loop_tool_errors_written_back_and_handoff(self):
        def policy(state):
            n = sum(1 for m in state["messages"] if m.get("role") == "assistant")
            return {"type": "tool_calls", "calls": [{"id": f"e{n}", "name": "bad", "arguments": {}}]}

        out = run_bounded_loop(policy, {"bad": lambda a, s: (_ for _ in ()).throw(ValueError("bad arg"))},
                               max_steps=10, max_consecutive_errors=2)
        self.assertEqual(out["status"], "handoff")
        self.assertEqual(out["reason"], "tool_errors")
        self.assertTrue(tool_pairing_valid(out["messages"]))
        tool_msgs = [m for m in out["messages"] if m["role"] == "tool"]
        executed = [m for m in tool_msgs if '"skipped"' not in m["content"]]
        skipped = [m for m in tool_msgs if '"skipped"' in m["content"]]
        self.assertEqual(len(executed), 2)
        self.assertTrue(all('"ok": false' in m["content"] for m in executed))
        self.assertTrue(skipped)  # 熔断批次未执行的工具补发了 skipped 响应

    def test_loop_budget_steps_and_time(self):
        out = run_bounded_loop(lambda st: {"type": "tool_calls", "calls": [{"id": "x", "name": "t", "arguments": {}}]},
                               {"t": lambda a, s: 1}, max_steps=3, max_repeats=10)
        self.assertEqual((out["status"], out["reason"]), ("failed", "budget_steps"))
        self.assertTrue(tool_pairing_valid(out["messages"]))

        now = [0.0]

        def step(st):
            now[0] += 2.0
            return {"type": "tool_calls", "calls": [{"id": "y", "name": "t", "arguments": {}}]}

        out2 = run_bounded_loop(step, {"t": lambda a, s: 1}, max_steps=10, max_seconds=5.0, max_repeats=10, clock=lambda: now[0])
        self.assertEqual((out2["status"], out2["reason"]), ("failed", "budget_time"))
        self.assertTrue(tool_pairing_valid(out2["messages"]))

    def test_loop_time_budget_stops_mid_batch_without_orphan_calls(self):
        now = [0.0]
        executed = []

        def slow_tool(args, state):
            executed.append(args["id"])
            now[0] += 4.0  # 第一个工具就把墙钟推过 5s 预算
            return "done"

        def step(state):
            now[0] += 1.0  # 模型步耗时 1s
            return {"type": "tool_calls", "calls": [
                {"id": "a", "name": "slow", "arguments": {"id": "a"}},
                {"id": "b", "name": "slow", "arguments": {"id": "b"}},
            ]}

        out = run_bounded_loop(step, {"slow": slow_tool}, max_steps=10, max_seconds=5.0,
                               max_repeats=10, clock=lambda: now[0])
        self.assertEqual((out["status"], out["reason"]), ("failed", "budget_time"))
        self.assertEqual(executed, ["a"])  # 超出预算后同批第二个工具不得再执行
        self.assertTrue(tool_pairing_valid(out["messages"]))
        tool_msgs = [m for m in out["messages"] if m["role"] == "tool"]
        self.assertEqual([m["tool_call_id"] for m in tool_msgs], ["a", "b"])
        self.assertIn('"ok": true', tool_msgs[0]["content"])
        self.assertIn('"skipped": true', tool_msgs[1]["content"])


class DurableExecutionTest(TestCase):
    def test_resume_after_completed_step_does_not_rerun_side_effects(self):
        counts = {"a": 0, "b": 0, "c": 0}
        journal, ledger = [], {}

        def make_steps():
            def step(name):
                def fn(ctx):
                    def do_write():
                        counts[name] += 1
                        return f"receipt-{name}"
                    return ctx.effect(f"{ctx._step_name}-biz", do_write)
                return fn
            return [(n, step(n)) for n in ("a", "b", "c")]

        wf1 = DurableWorkflow(make_steps(), journal=journal, ledger=ledger, crash_after_step="b")
        with self.assertRaises(SimulatedCrash):
            wf1.run()
        self.assertEqual(counts, {"a": 1, "b": 1, "c": 0})

        # 全新实例（新“进程”）共享同一持久化 journal 和 ledger 恢复
        wf2 = DurableWorkflow(make_steps(), journal=journal, ledger=ledger)
        result = wf2.run()
        self.assertEqual(result["status"], "completed")
        self.assertEqual(counts, {"a": 1, "b": 1, "c": 1})  # a、b 未重跑

    def test_crash_window_between_effect_and_log_recovered_by_idempotency_key(self):
        side_effects = [0]
        journal, ledger = [], {}

        def payment_step(ctx):
            # 重跑这一步时，外部业务幂等表按 request_id 去重，只真正扣款一次
            return ctx.effect("order-42-payment", lambda: self._charge())

        def charge():
            side_effects[0] += 1
            return {"paid": 100}

        self._charge = charge
        steps = [("pay", payment_step), ("notify", lambda ctx: "notified")]

        wf1 = DurableWorkflow(steps, journal=journal, ledger=ledger, crash_before_log_step="pay")
        with self.assertRaises(SimulatedCrash):
            wf1.run()
        self.assertEqual(side_effects[0], 1)
        self.assertEqual(wf1._completed(), {})  # 完成事件尚未写日志

        wf2 = DurableWorkflow(steps, journal=journal, ledger=ledger)
        wf2.run()
        self.assertEqual(side_effects[0], 1)  # 外部扣款副作用没有执行第二次！
        self.assertIn("notify", wf2._completed())

    def test_deterministic_time_replay(self):
        ticks = iter(["2026-12-24T10:00:00", "2099-01-01T00:00:00"])
        journal, ledger = [], {}
        steps = [("stamp", lambda ctx: ctx.log_value("now", lambda: next(ticks)))]
        wf = DurableWorkflow(steps, journal=journal, ledger=ledger)
        wf.run()
        # 新实例重放历史，即使 producer 返回不同时间也不再消费新时间
        replayed = wf.run()
        self.assertEqual(replayed["outputs"]["stamp"], "2026-12-24T10:00:00")
        self.assertEqual(next(ticks, "already-consumed"), "2099-01-01T00:00:00")


class McpAndJsonRpcTest(TestCase):
    def test_out_of_order_response_matching_by_id(self):
        d = JsonRpcDispatcher()
        r1 = d.make_request("tools/call", {"name": "slow"}, request_id=101)
        r2 = d.make_request("tools/call", {"name": "fast"}, request_id=102)
        method, fast_res = d.match_response({"jsonrpc": "2.0", "id": r2["id"], "result": {"which": "fast"}})
        self.assertEqual((method, fast_res), ("tools/call", {"which": "fast"}))
        kind, payload = d.match_response({"jsonrpc": "2.0", "id": r1["id"], "result": {"which": "slow"}})
        self.assertEqual(payload, {"which": "slow"})
        with self.assertRaises(KeyError):
            d.match_response({"jsonrpc": "2.0", "id": 101, "result": {}})

    def test_notification_and_error_vs_is_error(self):
        notified = []

        def log_note(params):
            notified.append(params)
            return "ignored"

        def business_fail(params):
            raise ToolBusinessError("工单不存在")

        d = JsonRpcDispatcher({"ping": lambda p: "pong", "log": log_note, "biz": business_fail})
        self.assertIsNone(d.handle({"jsonrpc": "2.0", "method": "log", "params": {"x": 1}}))
        self.assertEqual(notified, [{"x": 1}])
        missing = d.handle({"jsonrpc": "2.0", "id": 9, "method": "missing"})
        self.assertEqual(missing["error"]["code"], -32601)
        biz = d.handle({"jsonrpc": "2.0", "id": 10, "method": "biz"})
        self.assertNotIn("error", biz)
        self.assertTrue(biz["result"]["isError"])
        bad_params = d.handle({"jsonrpc": "2.0", "id": 11, "method": "ping", "params": [1, 2]})
        # params 非 dict 被传成 {} 后 handler 正常执行；显式 ValueError 测试 -32602
        d2 = JsonRpcDispatcher({"strict": lambda p: (_ for _ in ()).throw(ValueError("缺 city"))})
        self.assertEqual(d2.handle({"jsonrpc": "2.0", "id": 12, "method": "strict"})["error"]["code"], -32602)
        self.assertEqual(bad_params["result"], "pong")

    def test_token_audience(self):
        self.assertTrue(validate_token_audience({"aud": "https://mcp.example.com/mcp"}, "https://mcp.example.com/mcp"))
        self.assertTrue(validate_token_audience({"aud": ["a", "https://mcp.example.com/mcp"]}, "https://mcp.example.com/mcp"))
        self.assertFalse(validate_token_audience({"aud": "https://other.example.com"}, "https://mcp.example.com/mcp"))
        self.assertFalse(validate_token_audience({}, "https://mcp.example.com/mcp"))


class StatsCapacityAndLoraTest(TestCase):
    def test_wilson_5_of_5_and_width(self):
        lo5, hi5 = wilson_interval(5, 5)
        self.assertLess(lo5, 0.6)
        self.assertAlmostEqual(lo5, 0.5655, places=3)
        lo100, hi100 = wilson_interval(100, 100)
        self.assertGreater(lo100, 0.95)
        self.assertLess(hi100 - lo100, hi5 - lo5)
        with self.assertRaises(ValueError):
            wilson_interval(1, 0)

    def test_p95_average_counterexample(self):
        a = [10] * 95 + [500] * 5
        b = [100] * 100
        pa, pb = percentile_nearest_rank(a, 95), percentile_nearest_rank(b, 95)
        merged = percentile_nearest_rank(a + b, 95)
        self.assertEqual((pa, pb, merged), (10, 100, 100))
        self.assertEqual((pa + pb) / 2, 55)
        self.assertNotEqual((pa + pb) / 2, merged)

    def test_tail_little_cost(self):
        self.assertAlmostEqual(tail_amplification(100, 0.01), 1 - 0.99 ** 100, places=10)
        self.assertAlmostEqual(tail_amplification(100, 0.01), 0.633967658, places=6)
        self.assertAlmostEqual(estimate_concurrency(15, 2.0), 30.0)
        self.assertAlmostEqual(cost_per_success(100.0, 50, 10), 10.0)
        self.assertTrue(math.isinf(cost_per_success(100.0, 50, 0)))
        with self.assertRaises(ValueError):
            cost_per_success(10, 5, 6)

    def test_evaluate_agent_risk(self):
        # 三要素俱全无硬门禁：拒绝
        bad = evaluate_agent_risk(private_data=True, untrusted_input=True, external_comms=True)
        self.assertFalse(bad["allowed"])
        self.assertEqual(bad["risk_level"], "critical")
        # 有人工审批硬门禁或白名单隔离：放行
        self.assertTrue(evaluate_agent_risk(private_data=True, untrusted_input=True, external_comms=True, human_approval=True)["allowed"])
        self.assertTrue(evaluate_agent_risk(private_data=True, untrusted_input=True, external_comms=True, egress_restricted=True)["allowed"])
        # Rule of Two：砍掉外发能力后放行
        self.assertTrue(evaluate_agent_risk(private_data=True, untrusted_input=True, external_comms=False)["allowed"])

    def test_lora_hand_calc_and_sft_mask(self):
        res = lora_parameter_count(4096, 4096, 16)
        self.assertEqual(res["lora_params"], 131072)
        self.assertEqual(res["full_params"], 16777216)
        self.assertAlmostEqual(res["ratio"], 1 / 128)
        ffn = lora_parameter_count(4096, 11008, 8)
        self.assertEqual(ffn["lora_params"], 120832)
        self.assertEqual(mask_non_assistant_labels([101, 102, 201, 202], [False, False, True, True]), [-100, -100, 201, 202])
