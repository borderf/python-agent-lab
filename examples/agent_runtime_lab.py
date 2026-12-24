"""Agent Runtime 高级工程实验：长期记忆、DAG 规划/重规划/恢复、MiniHarness 与受控 Coding Agent。

纯标准库、离线、确定性。对应 docs/agent-runtime/ 三篇内容。
"""
from __future__ import annotations

from copy import deepcopy
import time

from examples.principles_lab import wilson_interval


# ---------------------------------------------------------------------------
# 1. Memory Engineering：写入门禁、冲突消解、遗忘、租户隔离
# ---------------------------------------------------------------------------

class MemoryStore:
    """按租户隔离的长期记忆存储。

    - 低重要性且非显式确认的记忆不写入（write gate）；
    - 同键不同值：新记忆显式或重要性不低于旧记忆才覆盖，否则返回冲突待确认；
    - 覆盖保留历史（superseded），支持按 TTL 遗忘；
    - 所有读写都带 tenant，跨租户不可见。
    """

    def __init__(self, min_importance=0.6, ttl_seconds=None, clock=time.time):
        self.min_importance = min_importance
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._items: dict[tuple[str, str], dict] = {}
        self._history: dict[tuple[str, str], list[dict]] = {}

    def write(self, tenant, key, value, *, importance=0.5, explicit=False, source="user", now=None):
        if not tenant or not key:
            raise ValueError("tenant 与 key 必填")
        timestamp = self.clock() if now is None else now
        existing = self._items.get((tenant, key))
        if existing and existing["value"] == value:
            existing["last_seen"] = timestamp
            existing["importance"] = max(existing["importance"], importance)
            return {"written": True, "status": "refreshed", "item": existing}
        if not explicit and importance < self.min_importance:
            return {"written": False, "status": "rejected", "reason": "low_importance"}
        had_active = bool(existing and existing["active"])
        if existing and existing["active"]:
            if not explicit and importance < existing["importance"]:
                return {"written": False, "status": "conflict", "reason": "requires_confirmation",
                        "existing": deepcopy(existing)}
            existing["active"] = False
            existing["superseded_at"] = timestamp
            self._history.setdefault((tenant, key), []).append(deepcopy(existing))
        item = {
            "tenant": tenant, "key": key, "value": value, "importance": importance,
            "explicit": explicit, "source": source, "created_at": timestamp,
            "last_seen": timestamp, "active": True,
        }
        self._items[(tenant, key)] = item
        self._history.setdefault((tenant, key), []).append(deepcopy(item))
        return {"written": True, "status": "superseded" if had_active else "created", "item": item}

    def read(self, tenant, key, now=None):
        timestamp = self.clock() if now is None else now
        item = self._items.get((tenant, key))
        if not item or not item["active"]:
            return None
        if self.ttl_seconds is not None and timestamp - item["last_seen"] > self.ttl_seconds:
            item["active"] = False
            item["expired_at"] = timestamp
            return None
        return deepcopy(item)

    def forget(self, tenant, key, now=None):
        item = self._items.get((tenant, key))
        if not item or not item["active"]:
            return False
        item["active"] = False
        item["deleted_at"] = self.clock() if now is None else now
        return True

    def search(self, tenant, query, k=3, now=None):
        tokens = {query[i:i + 2] for i in range(len(query) - 1)} if len(query) > 1 else {query}
        hits = []
        for (t, _), item in self._items.items():
            if t != tenant or not item["active"]:
                continue
            if self.ttl_seconds is not None and (self.clock() if now is None else now) - item["last_seen"] > self.ttl_seconds:
                continue
            text = f"{item['key']} {item['value']}"
            overlap = len(tokens & {text[i:i + 2] for i in range(max(0, len(text) - 1))})
            if overlap:
                hits.append((overlap, item["importance"], item))
        hits.sort(key=lambda x: (-x[0], -x[1], x[2]["key"]))
        return [deepcopy(item) for _, _, item in hits[:k]]

    def history(self, tenant, key):
        return deepcopy(self._history.get((tenant, key), []))


def memory_impact(success_with, success_without, total):
    """用同一批任务对比“有记忆/无记忆”成功率，返回差值与各自 Wilson 95% 区间。"""
    if total <= 0:
        raise ValueError("total 必须为正")
    return {
        "delta": (success_with - success_without) / total,
        "with_interval": wilson_interval(success_with, total),
        "without_interval": wilson_interval(success_without, total),
    }


# ---------------------------------------------------------------------------
# 2. Planning：DAG 分层、并行执行、失败重规划、暂停恢复
# ---------------------------------------------------------------------------

class PlanPaused(Exception):
    """任务主动暂停（如等待审批），保留已完成结果供恢复。"""


def plan_layers(tasks):
    """把 {id: {"deps": [...], ...}} 按依赖分层；有环或缺失依赖抛 ValueError。"""
    remaining = dict(tasks)
    done, layers = set(), []
    while remaining:
        ready = sorted(tid for tid, spec in remaining.items() if set(spec.get("deps", [])) <= done)
        if not ready:
            raise ValueError(f"计划存在环或缺失依赖: {sorted(remaining)}")
        layers.append(ready)
        done.update(ready)
        for tid in ready:
            remaining.pop(tid)
    return layers


class PlanExecutor:
    """执行 DAG 任务：单任务重试、失败重规划、暂停/恢复（checkpoint=results）。"""

    def __init__(self, tasks, max_retries=1, replan=None):
        self.tasks = deepcopy(tasks)
        self.max_retries = max_retries
        self.replan = replan

    def run(self, completed=None):
        results = deepcopy(completed or {})
        trace = []
        while True:
            remaining = {tid: spec for tid, spec in self.tasks.items() if tid not in results}
            if not remaining:
                return {"status": "completed", "results": results, "trace": trace}
            ready = sorted(tid for tid, spec in remaining.items() if set(spec.get("deps", [])) <= set(results))
            if not ready:
                return {"status": "failed", "reason": "cycle_or_missing_dependency",
                        "results": results, "trace": trace}
            for tid in ready:
                spec = remaining[tid]
                last_error = None
                for attempt in range(self.max_retries + 1):
                    try:
                        value = spec["run"](results)
                        if value == {"pause": True}:
                            raise PlanPaused("waiting_for_approval")
                        results[tid] = value
                        trace.append({"task": tid, "status": "ok", "attempt": attempt + 1})
                        last_error = None
                        break
                    except PlanPaused as exc:
                        trace.append({"task": tid, "status": "paused", "reason": str(exc)})
                        return {"status": "paused", "task": tid, "reason": str(exc),
                                "results": results, "trace": trace}
                    except Exception as exc:  # noqa: BLE001 - 演示重试/重规划
                        last_error = exc
                        trace.append({"task": tid, "status": "error", "attempt": attempt + 1,
                                      "error": f"{type(exc).__name__}: {exc}"})
                if last_error is None:
                    continue
                if self.replan:
                    new_tasks = self.replan(tid, last_error, results)
                    if new_tasks:
                        self.tasks.pop(tid, None)
                        for new_id, new_spec in new_tasks.items():
                            if new_id in self.tasks or new_id in results:
                                raise ValueError(f"重规划任务 id 冲突: {new_id}")
                            self.tasks[new_id] = new_spec
                        trace.append({"task": tid, "status": "replanned",
                                      "new_tasks": sorted(new_tasks)})
                        break  # 回到外层重新计算就绪任务
                return {"status": "paused", "task": tid, "error": f"{type(last_error).__name__}: {last_error}",
                        "results": results, "trace": trace}
            else:
                continue
            # 本轮发生了重规划，继续下一轮
            continue


# ---------------------------------------------------------------------------
# 3. MiniHarness：工具注册、权限策略、预算、trace 与 checkpoint
# ---------------------------------------------------------------------------

class MiniHarness:
    def __init__(self, tools, allow=None, max_tool_calls=5, budget_tokens=1000):
        self.tools = dict(tools)
        self.allow = set(allow if allow is not None else tools)
        self.max_tool_calls = max_tool_calls
        self.budget_tokens = budget_tokens
        self.used_calls = 0
        self.used_tokens = 0
        self.trace = []

    def call_tool(self, name, args, *, cost_tokens=10):
        if name not in self.tools:
            self.trace.append({"type": "tool", "name": name, "status": "unknown_tool"})
            return {"ok": False, "error": "unknown_tool"}
        if name not in self.allow:
            self.trace.append({"type": "tool", "name": name, "status": "forbidden"})
            return {"ok": False, "error": "forbidden"}
        if self.used_calls >= self.max_tool_calls:
            self.trace.append({"type": "tool", "name": name, "status": "budget_calls"})
            return {"ok": False, "error": "budget_calls"}
        if self.used_tokens + cost_tokens > self.budget_tokens:
            self.trace.append({"type": "tool", "name": name, "status": "budget_tokens"})
            return {"ok": False, "error": "budget_tokens"}
        self.used_calls += 1
        self.used_tokens += cost_tokens
        try:
            result = self.tools[name](**args)
            self.trace.append({"type": "tool", "name": name, "status": "ok", "cost_tokens": cost_tokens})
            return {"ok": True, "result": result}
        except Exception as exc:  # noqa: BLE001
            self.trace.append({"type": "tool", "name": name, "status": "error",
                               "error": f"{type(exc).__name__}: {exc}"})
            return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    def checkpoint(self):
        return {"used_calls": self.used_calls, "used_tokens": self.used_tokens,
                "trace": deepcopy(self.trace)}

    def restore(self, state):
        self.used_calls = state["used_calls"]
        self.used_tokens = state["used_tokens"]
        self.trace = deepcopy(state["trace"])


# ---------------------------------------------------------------------------
# 4. Coding Agent：检索 → 计划 → 补丁 → 测试 → 修正 → 展示差异等待确认
# ---------------------------------------------------------------------------

def simple_diff(before: dict[str, str], after: dict[str, str]) -> str:
    lines = []
    for path in sorted(set(before) | set(after)):
        old, new = before.get(path, "").splitlines(), after.get(path, "").splitlines()
        if old == new:
            continue
        lines.append(f"--- {path}")
        lines.append(f"+++ {path}")
        for line in old:
            if line not in new:
                lines.append(f"-{line}")
        for line in new:
            if line not in old:
                lines.append(f"+{line}")
    return "\n".join(lines)


class MiniCodingAgent:
    """在受控路径内尝试候选补丁并运行测试；通过后返回 diff 等待人工确认。"""

    def __init__(self, repo, test_runner, allowed_paths, max_rounds=3):
        self.repo = dict(repo)
        self.test_runner = test_runner
        self.allowed_paths = set(allowed_paths)
        self.max_rounds = max_rounds

    def _validate_patch(self, patch):
        if not isinstance(patch, dict) or not patch:
            raise ValueError("补丁必须是非空 {path: content}")
        for path in patch:
            if path not in self.allowed_paths or path.startswith("/") or ".." in path.split("/"):
                raise PermissionError(f"路径不在允许范围: {path}")

    def run(self, request, candidate_patches):
        attempts = []
        for round_index, patch in enumerate(candidate_patches[: self.max_rounds]):
            self._validate_patch(patch)
            trial = dict(self.repo)
            trial.update(patch)
            ok, report = self.test_runner(trial)
            attempts.append({"round": round_index + 1, "ok": ok, "report": report,
                             "files": sorted(patch)})
            if ok:
                return {"status": "done", "round": round_index + 1, "attempts": attempts,
                        "diff": simple_diff(self.repo, trial), "awaiting_approval": True,
                        "proposed_repo": trial}
        return {"status": "failed", "round": len(attempts), "attempts": attempts,
                "diff": "", "awaiting_approval": False}


def main():
    store = MemoryStore(min_importance=0.6)
    print("记忆写入（低重要性）:", store.write("org-a", "theme", "dark", importance=0.3))
    print("记忆写入（显式）:", store.write("org-a", "notify", "邮件", importance=0.9, explicit=True)["status"])
    print("记忆冲突:", store.write("org-a", "notify", "短信", importance=0.7)["status"])
    print("记忆覆盖:", store.write("org-a", "notify", "短信", importance=0.8, explicit=True)["status"])
    print("租户隔离 org-b 读取:", store.read("org-b", "notify"))
    print("记忆历史条数:", len(store.history("org-a", "notify")))

    tasks = {
        "a": {"deps": [], "run": lambda r: 1},
        "b": {"deps": [], "run": lambda r: 2},
        "c": {"deps": ["a", "b"], "run": lambda r: r["a"] + r["b"]},
    }
    print("DAG 分层:", plan_layers(tasks))
    print("DAG 执行:", PlanExecutor(tasks).run()["results"])

    harness = MiniHarness({"search": lambda q: f"结果:{q}", "delete": lambda id: "deleted"},
                          allow={"search"}, max_tool_calls=2, budget_tokens=25)
    print("工具允许:", harness.call_tool("search", {"q": "vpn"}, cost_tokens=10))
    print("工具拒绝:", harness.call_tool("delete", {"id": 1}))
    print("预算用尽:", harness.call_tool("search", {"q": "x"}, cost_tokens=20))

    repo = {"app.py": "def add(a, b):\n    return a - b\n", "test_app.py": "assert add(2, 3) == 5"}
    agent = MiniCodingAgent(repo, lambda r: (("return a + b" in r["app.py"]), "pytest"),
                            allowed_paths={"app.py"})
    out = agent.run("修复 add 函数", [
        {"app.py": "def add(a, b):\n    return a + b\n"},
    ])
    print("Coding Agent:", out["status"], "round", out["round"], "awaiting_approval", out["awaiting_approval"])
    print(out["diff"])


if __name__ == "__main__":
    main()
