"""Agent Runtime 实验测试：记忆冲突/遗忘/隔离、DAG 重规划/恢复、Harness 与 Coding Agent。"""
from unittest import TestCase

from examples.agent_runtime_lab import (
    MemoryStore,
    MiniCodingAgent,
    MiniHarness,
    PlanExecutor,
    plan_layers,
    memory_impact,
    simple_diff,
)


class MemoryStoreTest(TestCase):
    def test_write_gate_and_conflict_resolution(self):
        store = MemoryStore(min_importance=0.6)
        low = store.write("org-a", "theme", "dark", importance=0.2)
        self.assertFalse(low["written"])
        self.assertIsNone(store.read("org-a", "theme"))

        first = store.write("org-a", "notify", "邮件", importance=0.9, explicit=True)
        self.assertEqual(first["status"], "created")
        # 重要性过门禁但低于现有记忆、且非显式的新值不能覆盖，返回冲突待确认
        conflict = store.write("org-a", "notify", "短信", importance=0.7)
        self.assertEqual(conflict["status"], "conflict")
        self.assertEqual(store.read("org-a", "notify")["value"], "邮件")
        # 显式确认的新值覆盖旧值，并保留历史
        override = store.write("org-a", "notify", "短信", importance=0.8, explicit=True)
        self.assertEqual(override["status"], "superseded")
        self.assertEqual(store.read("org-a", "notify")["value"], "短信")
        values = [item["value"] for item in store.history("org-a", "notify")]
        self.assertEqual(values, ["邮件", "邮件", "短信"])

    def test_tenant_isolation_and_forget(self):
        store = MemoryStore(min_importance=0.5)
        store.write("org-a", "vpn", "服务门户", importance=0.9)
        store.write("org-b", "vpn", "部门专区", importance=0.9)
        self.assertEqual(store.read("org-a", "vpn")["value"], "服务门户")
        self.assertEqual(store.read("org-b", "vpn")["value"], "部门专区")
        self.assertEqual(store.read("org-c", "vpn"), None)
        self.assertEqual(store.search("org-a", "服务门户")[0]["value"], "服务门户")
        self.assertTrue(store.forget("org-a", "vpn"))
        self.assertIsNone(store.read("org-a", "vpn"))
        self.assertEqual(store.read("org-b", "vpn")["value"], "部门专区")

    def test_ttl_expiry(self):
        now = [0.0]
        store = MemoryStore(min_importance=0.5, ttl_seconds=10, clock=lambda: now[0])
        store.write("org-a", "k", "v", importance=0.9)
        now[0] = 5.0
        self.assertIsNotNone(store.read("org-a", "k"))
        now[0] = 20.0
        self.assertIsNone(store.read("org-a", "k"))

    def test_memory_impact_reports_delta_and_interval(self):
        impact = memory_impact(18, 12, 20)
        self.assertAlmostEqual(impact["delta"], 0.3)
        self.assertEqual(len(impact["with_interval"]), 2)
        self.assertGreater(impact["with_interval"][0], impact["without_interval"][0])


class PlanningTest(TestCase):
    def test_layers_and_cycle_detection(self):
        tasks = {
            "a": {"deps": [], "run": lambda r: 1},
            "b": {"deps": [], "run": lambda r: 2},
            "c": {"deps": ["a", "b"], "run": lambda r: r["a"] + r["b"]},
        }
        self.assertEqual(plan_layers(tasks), [["a", "b"], ["c"]])
        self.assertEqual(PlanExecutor(tasks).run()["results"]["c"], 3)
        with self.assertRaises(ValueError):
            plan_layers({"a": {"deps": ["b"]}, "b": {"deps": ["a"]}})

    def test_retry_replan_and_resume(self):
        attempts = {"n": 0}

        def flaky(results):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise RuntimeError("临时失败")
            return "ok"

        tasks = {"a": {"deps": [], "run": flaky}, "b": {"deps": ["a"], "run": lambda r: r["a"] + "!"}}
        out = PlanExecutor(tasks, max_retries=1).run()
        self.assertEqual(out["status"], "completed")
        self.assertEqual(out["results"]["b"], "ok!")

        # 失败后重规划：把坏任务替换为 fallback 任务
        def always_fail(results):
            raise RuntimeError("down")

        tasks2 = {"a": {"deps": [], "run": always_fail}, "b": {"deps": ["a"], "run": lambda r: r["a"]}}

        def replan(tid, error, results):
            # 重规划保持任务 id 不变，依赖它的下游任务无需改依赖
            return {tid: {"deps": [], "run": lambda r: "fallback"}}

        out2 = PlanExecutor(tasks2, max_retries=0, replan=replan).run()
        self.assertEqual(out2["status"], "completed")
        self.assertEqual(out2["results"]["a"], "fallback")
        self.assertEqual(out2["results"]["b"], "fallback")

        # 暂停后恢复：第一次等待审批，修复后带着 completed 继续
        paused = {"done": False}

        def gated(results):
            if not paused["done"]:
                return {"pause": True}
            return "approved"

        tasks3 = {"approve": {"deps": [], "run": gated}, "notify": {"deps": ["approve"], "run": lambda r: r["approve"]}}
        first = PlanExecutor(tasks3).run()
        self.assertEqual(first["status"], "paused")
        paused["done"] = True
        resumed = PlanExecutor(tasks3).run(completed=first["results"])
        self.assertEqual(resumed["status"], "completed")
        self.assertEqual(resumed["results"]["notify"], "approved")


class HarnessAndCodingAgentTest(TestCase):
    def test_harness_policy_budget_and_checkpoint(self):
        harness = MiniHarness({"search": lambda q: f"结果:{q}", "delete": lambda id: "deleted"},
                              allow={"search"}, max_tool_calls=2, budget_tokens=25)
        self.assertTrue(harness.call_tool("search", {"q": "vpn"}, cost_tokens=10)["ok"])
        self.assertEqual(harness.call_tool("delete", {"id": 1})["error"], "forbidden")
        self.assertEqual(harness.call_tool("search", {"q": "x"}, cost_tokens=20)["error"], "budget_tokens")
        self.assertTrue(harness.call_tool("search", {"q": "y"}, cost_tokens=10)["ok"])
        self.assertEqual(harness.call_tool("search", {"q": "z"}, cost_tokens=1)["error"], "budget_calls")
        state = harness.checkpoint()
        self.assertEqual(state["used_calls"], 2)
        self.assertEqual(len(state["trace"]), 5)

    def test_coding_agent_fixes_and_waits_for_approval(self):
        repo = {"app.py": "def add(a, b):\n    return a * b\n", "test_app.py": "assert add(2, 3) == 5"}
        # 第一轮补丁仍错（减号），第二轮正确（加号）；测试驱动修正
        patches = [
            {"app.py": "def add(a, b):\n    return a - b\n"},
            {"app.py": "def add(a, b):\n    return a + b\n"},
        ]
        agent = MiniCodingAgent(repo, lambda r: ("return a + b" in r["app.py"], "assert add(2,3)==5"),
                                allowed_paths={"app.py"})
        out = agent.run("修复 add", patches)
        self.assertEqual(out["status"], "done")
        self.assertEqual(out["round"], 2)
        self.assertEqual(len(out["attempts"]), 2)
        self.assertTrue(out["awaiting_approval"])
        self.assertIn("-    return a * b", out["diff"])
        self.assertIn("+    return a + b", out["diff"])
        # 原始仓库未被直接修改
        self.assertIn("a * b", repo["app.py"])

    def test_coding_agent_rejects_escape_paths(self):
        repo = {"app.py": "x"}
        agent = MiniCodingAgent(repo, lambda r: (True, ""), allowed_paths={"app.py"})
        with self.assertRaises(PermissionError):
            agent.run("fix", [{"../secret.py": "hacked"}])
        with self.assertRaises(PermissionError):
            agent.run("fix", [{"/etc/passwd": "hacked"}])
        with self.assertRaises(ValueError):
            agent.run("fix", [{}])

    def test_diff_only_shows_changed_lines(self):
        diff = simple_diff({"a.py": "1\n2"}, {"a.py": "1\n3"})
        self.assertIn("-2", diff)
        self.assertIn("+3", diff)
        self.assertEqual(simple_diff({"a.py": "1"}, {"a.py": "1"}), "")
