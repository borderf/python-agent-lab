"""零外部依赖的原理实验库（Python 3.12 标准库）。

配套阅读：docs/foundations/01-18。所有实验都能离线运行、结果确定、有单元测试。
运行演示：python -m examples.principles_lab
"""
from __future__ import annotations

import ast
import asyncio
import hashlib
import heapq
from collections import deque
import json
import math
import operator
from pathlib import Path
import random
import threading
import time
from typing import Any, Callable, Iterable, Mapping, Sequence


# ---------------------------------------------------------------------------
# 安全计算与路径安全（原理 11 / 17）
# ---------------------------------------------------------------------------

_BIN_OPS: dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS: dict[type, Callable[[Any], Any]] = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_calc(expr: str) -> int | float:
    """AST 白名单四则运算：拒绝函数调用、属性访问、bool、字符串与超大指数 DoS。"""
    if not isinstance(expr, str) or len(expr) > 200:
        raise ValueError("表达式为空或过长")
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise ValueError("表达式语法错误") from exc

    def _eval(node: ast.AST, depth: int = 0) -> int | float:
        if depth > 20:
            raise ValueError("表达式嵌套过深")
        if isinstance(node, ast.Expression):
            return _eval(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            # bool 是 int 子类，必须显式排除
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("只允许数值字面量")
            value = node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = _eval(node.left, depth + 1)
            right = _eval(node.right, depth + 1)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("除数不能为 0")
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("指数过大")
            value = _BIN_OPS[type(node.op)](left, right)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            value = _UNARY_OPS[type(node.op)](_eval(node.operand, depth + 1))
        else:
            raise ValueError(f"不支持的语法结构: {type(node).__name__}")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("结果溢出")
        if abs(value) > 1e15:
            raise ValueError("结果超出安全上限")
        return value

    return _eval(tree)


def safe_note_path(base: Path, name: str) -> Path:
    """限制工具只能读写 base 目录内的普通文件名（拒绝分隔符、隐藏文件与逃逸）。"""
    if not isinstance(name, str) or not name or "/" in name or "\\" in name or name.startswith("."):
        raise ValueError("非法文件名")
    root = base.resolve()
    candidate = (root / name).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("路径越界")
    return candidate


# ---------------------------------------------------------------------------
# 重试、令牌桶与玩具事件循环（原理 01 / 02 / 06）
# ---------------------------------------------------------------------------

class DeadlineExceeded(TimeoutError):
    """总墙钟预算耗尽。"""


def retry_with_budget(
    fn: Callable[[], Any],
    *,
    retries: int = 3,
    base_delay: float = 0.05,
    retryable: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError),
    sleeper: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    deadline: float | None = None,
) -> Any:
    """带指数退避与截止时间预算的重试。

    retries 表示首次失败后的最大重试次数（总调用最多 1 + retries 次）。
    只捕 retryable 指定的异常，绝不捕 BaseException；deadline 是绝对时钟点（与 clock 同坐标系）。
    """
    if retries < 0 or base_delay < 0:
        raise ValueError("retries 与 base_delay 必须非负")
    for attempt in range(retries + 1):
        if deadline is not None and clock() >= deadline:
            raise DeadlineExceeded("重试前已超出截止时间")
        try:
            return fn()
        except Exception as exc:
            if not isinstance(exc, retryable) or attempt == retries:
                raise
            delay = base_delay * (2 ** attempt)
            if deadline is not None:
                remaining = deadline - clock()
                if remaining <= 0:
                    raise DeadlineExceeded("剩余预算耗尽") from exc
                delay = min(delay, remaining)
            if delay > 0:
                sleeper(delay)


class TokenBucket:
    """令牌桶限流器：闲置容量有上限，令牌按 rate 匀速补充，注入 clock 便于精确测试。"""

    def __init__(self, rate: float, capacity: float, clock: Callable[[], float] = time.monotonic) -> None:
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate 与 capacity 必须为正")
        self.rate = float(rate)
        self.capacity = float(capacity)
        self.tokens = float(capacity)
        self.clock = clock
        self.last = clock()

    def allow(self, tokens: float = 1.0) -> bool:
        if tokens <= 0:
            raise ValueError("请求令牌数必须为正")
        now = self.clock()
        dt = max(0.0, now - self.last)
        self.tokens = min(self.capacity, self.tokens + self.rate * dt)
        self.last = now
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False


class _MiniTask:
    def __init__(self, coro: Any) -> None:
        self.coro = coro
        self.cancelled = False
        self.cancel_delivered = False
        self.done = False
        self.value: Any = None

    def cancel(self) -> None:
        self.cancelled = True


class MiniEventLoop:
    """约 60 行的玩具事件循环：就绪队列 + 定时器堆 + 取消注入。

    协程约定：yield 一个非负 float 表示休眠多少虚拟秒，yield 0 表示让出一次就绪机会。
    """

    def __init__(self) -> None:
        self.now = 0.0
        self._ready: deque[_MiniTask] = deque()
        self._timers: list[tuple[float, int, _MiniTask]] = []
        self._seq = 0

    def schedule(self, coro: Any) -> _MiniTask:
        task = _MiniTask(coro)
        self._ready.append(task)
        return task

    def _enqueue_ready(self, task: _MiniTask) -> None:
        self._ready.append(task)

    def tick(self) -> bool:
        """推进一步：优先跑就绪队列，否则把虚拟时钟推进到最近的定时器。返回是否还有活动任务。"""
        while self._ready and self._ready[0].done:
            self._ready.popleft()
        if not self._ready:
            if not self._timers:
                return False
            due = self._timers[0][0]
            self.now = max(self.now, due)
            while self._timers and self._timers[0][0] <= self.now:
                _, _, task = heapq.heappop(self._timers)
                if not task.done:
                    self._enqueue_ready(task)
        task = self._ready.popleft()
        if task.done:
            return bool(self._ready or self._timers)
        self._step(task)
        return bool(self._ready or self._timers or self._ready)

    def _step(self, task: _MiniTask) -> None:
        try:
            if task.cancelled and not task.cancel_delivered:
                task.cancel_delivered = True
                delay = task.coro.throw(asyncio.CancelledError())
            else:
                delay = next(task.coro)
        except StopIteration as stop:
            task.done = True
            task.value = stop.value
            return
        except asyncio.CancelledError:
            task.done = True
            task.value = "cancelled"
            return
        except Exception as exc:
            # 注意：except Exception 捕不到继承 BaseException 的 CancelledError（Python 3.8+ 设计用意）
            task.done = True
            task.value = exc
            return
        wait = float(delay or 0.0)
        if wait > 0:
            self._seq += 1
            heapq.heappush(self._timers, (self.now + wait, self._seq, task))
        else:
            self._enqueue_ready(task)

    def run(self, max_ticks: int = 10_000) -> int:
        ticks = 0
        while ticks < max_ticks and self.tick():
            ticks += 1
        return ticks


# ---------------------------------------------------------------------------
# 采样、KV Cache 与约束解码（原理 07 / 08）
# ---------------------------------------------------------------------------

def softmax(logits: Sequence[float], temperature: float = 1.0) -> list[float]:
    if not logits:
        raise ValueError("logits 不能为空")
    if temperature <= 0:
        raise ValueError("temperature 必须为正（贪婪选择请用 sample_next(temperature=0)）")
    scaled = [z / temperature for z in logits]
    peak = max(scaled)
    exps = [math.exp(z - peak) for z in scaled]
    total = sum(exps)
    return [e / total for e in exps]


def sample_next(
    logits: Sequence[float],
    temperature: float = 1.0,
    top_p: float = 1.0,
    rng: random.Random | None = None,
) -> int:
    """返回采样到的 token 下标。temperature=0 为贪婪 argmax；0 < top_p <= 1 做核截断重归一。"""
    if not (0 < top_p <= 1.0):
        raise ValueError("top_p 必须在 (0, 1] 区间")
    if temperature <= 0:
        return max(range(len(logits)), key=lambda i: logits[i])
    probs = softmax(logits, temperature=temperature)
    if top_p < 1.0:
        order = sorted(range(len(probs)), key=lambda i: probs[i], reverse=True)
        keep: set[int] = set()
        acc = 0.0
        for idx in order:
            keep.add(idx)
            acc += probs[idx]
            if acc >= top_p:
                break
        probs = [p if i in keep else 0.0 for i, p in enumerate(probs)]
        total = sum(probs)
        probs = [p / total for p in probs]
    u = (rng if rng is not None else random).random()
    cumulative = 0.0
    for i, p in enumerate(probs):
        cumulative += p
        if u < cumulative:
            return i
    return len(probs) - 1


def structured_output_mask_demo(
    logits: Sequence[float], allowed_indices: Iterable[int], temperature: float = 1.0
) -> dict[str, list[float]]:
    """给定语法当前允许的 token 集合，返回掩码前与掩码后的概率分布（非法候选概率严格为 0）。"""
    allowed = set(allowed_indices)
    if not allowed or not allowed.issubset(set(range(len(logits)))):
        raise ValueError("合法 token 下标集合必须非空且在词表范围内")
    before = softmax(logits, temperature=temperature)
    masked_logits = [z if i in allowed else float("-inf") for i, z in enumerate(logits)]
    peak = max(z for z in masked_logits if z != float("-inf"))
    exps = [math.exp(z - peak) if z != float("-inf") else 0.0 for z in masked_logits]
    total = sum(exps)
    return {"before": before, "after": [e / total for e in exps]}


def kv_cache_bytes(
    n_layers: int, n_kv_heads: int, head_dim: int, seq_len: int, bytes_per_elem: float = 2
) -> float:
    """KV Cache 字节数 = 2（K 和 V）× 层数 × KV 头数 × 头维度 × 序列长度 × 每元素字节数。"""
    if min(n_layers, n_kv_heads, head_dim, seq_len) <= 0 or bytes_per_elem <= 0:
        raise ValueError("KV Cache 参数必须为正")
    return 2 * n_layers * n_kv_heads * head_dim * seq_len * bytes_per_elem


# ---------------------------------------------------------------------------
# 检索与权限过滤（原理 09 / 10）
# ---------------------------------------------------------------------------

def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("向量维度必须一致且非空")
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def bm25_scores(
    query_terms: Sequence[str],
    docs: Sequence[Sequence[str]],
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    """Okapi BM25（Lucene 非负平滑 IDF）。docs 与 query_terms 均为已分词的词项序列。"""
    n = len(docs)
    if n == 0:
        return []
    lengths = [len(d) for d in docs]
    avgdl = sum(lengths) / n or 1.0
    doc_freq: dict[str, int] = {}
    for term in set(query_terms):
        doc_freq[term] = sum(1 for d in docs if term in d)
    scores = [0.0] * n
    for term in query_terms:
        df = doc_freq.get(term, 0)
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, doc in enumerate(docs):
            tf = doc.count(term)
            if tf:
                norm = k1 * (1 - b + b * lengths[i] / avgdl)
                scores[i] += idf * tf * (k1 + 1) / (tf + norm)
    return scores


def rrf(rankings: Sequence[Sequence[Any]], k: int = 60) -> list[tuple[Any, float]]:
    """倒数排名融合：输入多个有序候选列表，返回 [(item, score)] 按分数降序（平手保持首次出现顺序）。"""
    scores: dict[Any, float] = {}
    order: dict[Any, int] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
            if item not in order:
                order[item] = len(order)
    return sorted(scores.items(), key=lambda kv: (-kv[1], order[kv[0]]))


def exact_top_k(distances: Callable[[Any], float], nodes: Iterable[Any], k: int) -> list[Any]:
    """暴力精确 Top-k（距离越小越好）。"""
    ordered = sorted(nodes, key=lambda node: (distances(node), str(node)))
    return ordered[:k]


def beam_search_graph(
    graph: Mapping[Any, Sequence[Any]],
    distances: Callable[[Any], float],
    start: Any,
    k: int,
    ef_search: int,
) -> list[Any]:
    """小型图上的束搜索（近似 HNSW 候选队列宽度）：ef_search 是候选束宽上限（>=1）。"""
    if k <= 0 or ef_search <= 0:
        raise ValueError("k 与 ef_search 必须为正")
    beam_width = max(k, ef_search)
    candidates: list[Any] = [start]
    visited: set[Any] = {start}
    discovered: list[Any] = []
    while candidates:
        candidates.sort(key=lambda n: (distances(n), str(n)))
        current = candidates.pop(0)
        discovered.append(current)
        for nb in graph.get(current, ()):
            if nb not in visited:
                visited.add(nb)
                candidates.append(nb)
        # 束宽截断：宽度越小越容易困在局部最优分支
        candidates = candidates[:beam_width]
    return exact_top_k(distances, discovered, k)


def filter_candidates(candidates: Sequence[Any], allowed_ids: Iterable[Any]) -> list[Any]:
    """权限过滤不变量：返回项绝不包含 allowed_ids 之外的元素，且保持原排序。"""
    allowed = set(allowed_ids)
    out = []
    for item in candidates:
        item_id = item.get("id") if isinstance(item, dict) else item
        if item_id in allowed:
            out.append(item)
    return out


# ---------------------------------------------------------------------------
# 乐观锁、幂等与工具状态机（原理 05 / 11 / 12）
# ---------------------------------------------------------------------------

class ConflictError(Exception):
    """版本号冲突（乐观锁失败）或同一幂等键对应不同参数。"""


class OptimisticRecord:
    """版本号 CAS 乐观锁：expected_version 不等于当前版本即抛 ConflictError。"""

    def __init__(self, value: Any, version: int = 1) -> None:
        self.value = value
        self.version = version

    def update(self, expected_version: int, new_value: Any) -> int:
        if expected_version != self.version:
            raise ConflictError(f"版本冲突：期望 {expected_version}，当前 {self.version}")
        self.value = new_value
        self.version += 1
        return self.version


class IdempotentStore:
    """线程安全幂等存储：同键同参只执行一次副作用并共享首次结果，同键不同参抛 ConflictError。"""

    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._done: dict[str, tuple[str, Any]] = {}
        self._inflight: dict[str, str] = {}

    @staticmethod
    def _fingerprint(payload: Any) -> str:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def execute(self, key: str, payload: Any, side_effect: Callable[[], Any]) -> Any:
        fp = self._fingerprint(payload)
        with self._cond:
            while True:
                if key in self._done:
                    old_fp, result = self._done[key]
                    if old_fp != fp:
                        raise ConflictError("同一幂等键对应不同请求参数")
                    return result
                if key in self._inflight:
                    if self._inflight[key] != fp:
                        raise ConflictError("同一幂等键正在处理不同参数的请求")
                    self._cond.wait()
                    continue
                self._inflight[key] = fp
                break
        try:
            result = side_effect()
        except BaseException:
            with self._cond:
                del self._inflight[key]
                self._cond.notify_all()
            raise
        with self._cond:
            self._done[key] = (fp, result)
            del self._inflight[key]
            self._cond.notify_all()
            return result


def _action_hash(calls: Sequence[Mapping[str, Any]]) -> str:
    normalized = sorted(
        (str(c.get("name")), json.dumps(c.get("arguments", {}), sort_keys=True, ensure_ascii=False))
        for c in calls
    )
    return hashlib.sha256(json.dumps(normalized, ensure_ascii=False).encode("utf-8")).hexdigest()


def tool_pairing_valid(messages: Sequence[Mapping[str, Any]]) -> bool:
    """校验 OpenAI 式消息列表：每条带 tool_calls 的 assistant 消息后紧跟全部对应 tool_call_id。"""
    i = 0
    while i < len(messages):
        msg = messages[i]
        calls = msg.get("tool_calls") if msg.get("role") == "assistant" else None
        if calls:
            expected = [c["id"] for c in calls]
            following = []
            j = i + 1
            while j < len(messages) and messages[j].get("role") == "tool":
                following.append(messages[j].get("tool_call_id"))
                j += 1
            if sorted(expected) != sorted(following):
                return False
            i = j
        else:
            i += 1
    return True


def run_bounded_loop(
    model_step: Callable[[dict], Mapping[str, Any]],
    tools: Mapping[str, Callable[[dict, dict], Any]] | None = None,
    *,
    initial_state: Mapping[str, Any] | None = None,
    max_steps: int = 8,
    max_seconds: float = 5.0,
    max_repeats: int = 2,
    max_consecutive_errors: int = 3,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """由注入 model_step(state) 驱动的有界 Agent 状态机循环（不接外部 API）。

    model_step 返回：
      - {"type": "final", "answer": "..."} 结束并给最终答复
      - {"type": "handoff", "reason": "..."} 主动转人工
      - {"type": "tool_calls", "calls": [{"id": "c1", "name": "search", "arguments": {...}}]}
    所有终止分支都保证不留孤儿 tool_call_id（未执行的工具补发 skipped 响应）。
    """
    tool_map = tools or {}
    state: dict[str, Any] = dict(initial_state or {})
    state["messages"] = list(state.get("messages", []))
    start = clock()
    steps = 0
    prev_hash: str | None = None
    repeat_count = 0
    consecutive_errors = 0

    def close_skipped(calls: Sequence[Mapping[str, Any]], reason: str) -> None:
        for c in calls:
            state["messages"].append({
                "role": "tool",
                "tool_call_id": c["id"],
                "content": json.dumps({"skipped": True, "reason": reason}, ensure_ascii=False),
            })

    while True:
        elapsed = clock() - start
        if elapsed >= max_seconds:
            return {"status": "failed", "reason": "budget_time", "steps": steps, "messages": state["messages"], "answer": None}
        if steps >= max_steps:
            return {"status": "failed", "reason": "budget_steps", "steps": steps, "messages": state["messages"], "answer": None}
        action = model_step(state)
        steps += 1
        kind = action.get("type")
        if kind == "final":
            answer_text = str(action.get("answer", ""))
            state["messages"].append({"role": "assistant", "content": answer_text})
            return {"status": "finished", "reason": "done", "steps": steps, "messages": state["messages"], "answer": answer_text}
        if kind == "handoff":
            state["messages"].append({"role": "assistant", "content": "[handoff] " + str(action.get("reason", ""))})
            return {"status": "handoff", "reason": str(action.get("reason", "model_handoff")), "steps": steps, "messages": state["messages"], "answer": None}
        if kind != "tool_calls" or not isinstance(action.get("calls"), list) or not action["calls"]:
            return {"status": "failed", "reason": "invalid_action", "steps": steps, "messages": state["messages"], "answer": None}

        calls = action["calls"]
        state["messages"].append({"role": "assistant", "content": None, "tool_calls": list(calls)})
        digest = _action_hash(calls)
        repeat_count = repeat_count + 1 if digest == prev_hash else 1
        prev_hash = digest

        # 提前 handoff / 熔断前先把本批 assistant 的 tool_calls 全部配对闭合
        if consecutive_errors >= max_consecutive_errors:
            close_skipped(calls, "consecutive_errors")
            return {"status": "handoff", "reason": "tool_errors", "steps": steps, "messages": state["messages"], "answer": None}
        if repeat_count > max_repeats:
            close_skipped(calls, "stalled_repeat")
            return {"status": "handoff", "reason": "stalled", "steps": steps, "messages": state["messages"], "answer": None}
        if clock() - start >= max_seconds:
            close_skipped(calls, "budget_time")
            return {"status": "failed", "reason": "budget_time", "steps": steps, "messages": state["messages"], "answer": None}

        batch_failed = True
        for index, c in enumerate(calls):
            if clock() - start >= max_seconds:
                close_skipped(calls[index:], "budget_time")
                return {"status": "failed", "reason": "budget_time", "steps": steps, "messages": state["messages"], "answer": None}
            name = str(c.get("name"))
            args = c.get("arguments", {})
            try:
                if name not in tool_map:
                    raise KeyError(f"未知工具 {name}")
                value = tool_map[name](args, state)
                payload = {"ok": True, "result": value}
                batch_failed = False
            except Exception as exc:  # 工具错误回写成 tool 消息，不抛断协议
                payload = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            state["messages"].append({
                "role": "tool",
                "tool_call_id": c["id"],
                "content": json.dumps(payload, ensure_ascii=False, default=str),
            })
        consecutive_errors = consecutive_errors + 1 if batch_failed else 0


# ---------------------------------------------------------------------------
# 持久化执行与事件重放（原理 13）
# ---------------------------------------------------------------------------

class SimulatedCrash(Exception):
    """人为注入的进程崩溃。"""


class _StepContext:
    def __init__(self, wf: "DurableWorkflow", step_name: str) -> None:
        self._wf = wf
        self._step_name = step_name

    def effect(self, business_key: str, effect_fn: Callable[[], Any]) -> Any:
        """外部业务副作用通过唯一业务键去重（模拟数据库 UNIQUE 约束表）。"""
        if business_key in self._wf.ledger:
            return self._wf.ledger[business_key]
        receipt = effect_fn()
        self._wf.ledger[business_key] = receipt
        return receipt

    def log_value(self, key: str, producer: Callable[[], Any]) -> Any:
        """把随机数/当前时间等不确定性值首次写入事件日志，重放时读旧值保证决定论。"""
        event_key = f"{self._wf.run_id}:{self._step_name}:{key}"
        for ev in self._wf.journal:
            if ev.get("type") == "ValueRecorded" and ev.get("key") == event_key:
                return ev["value"]
        value = producer()
        self._wf.journal.append({"type": "ValueRecorded", "key": event_key, "value": value})
        return value


class DurableWorkflow:
    """三步（或任意多步）持久化工作流：journal 记录完成事件，ledger 记录外部业务回执。

    支持两种崩溃注入：
    - crash_after_step：第 N 步完成事件写入 journal 之后立即崩溃（恢复时跳过该步及其之前所有步骤）；
    - crash_before_log_step：第 N 步外部副作用已提交、但完成事件尚未写入 journal 时崩溃
      （恢复时该步骤函数会重跑，但 ctx.effect 因 ledger 唯一业务键命中而不再重复执行副作用）。
    两个参数都只触发一次（新实例重建工作流验证跨“进程”恢复）。
    """

    def __init__(
        self,
        steps: Sequence[tuple[str, Callable[[_StepContext], Any]]],
        *,
        journal: list[dict[str, Any]],
        ledger: dict[str, Any],
        run_id: str = "run-1",
        crash_after_step: str | None = None,
        crash_before_log_step: str | None = None,
    ) -> None:
        self.steps = list(steps)
        self.journal = journal
        self.ledger = ledger
        self.run_id = run_id
        self._crash_after = crash_after_step
        self._crash_before_log = crash_before_log_step

    def _completed(self) -> dict[str, Any]:
        return {
            ev["step"]: ev["output"]
            for ev in self.journal
            if ev.get("type") == "StepCompleted" and ev.get("run_id") == self.run_id
        }

    def run(self) -> dict[str, Any]:
        done = self._completed()
        for name, fn in self.steps:
            if name in done:
                continue  # 已完成步骤绝不重跑，函数体都不会被调用
            ctx = _StepContext(self, name)
            output = fn(ctx)
            if self._crash_before_log == name:
                self._crash_before_log = None
                raise SimulatedCrash(f"副作用已提交但事件未落盘: {name}")
            self.journal.append({"type": "StepCompleted", "run_id": self.run_id, "step": name, "output": output})
            done[name] = output
            if self._crash_after == name:
                self._crash_after = None
                raise SimulatedCrash(f"步骤完成后崩溃: {name}")
        return {"status": "completed", "outputs": done}


# ---------------------------------------------------------------------------
# JSON-RPC 与 MCP Token Audience（原理 14）
# ---------------------------------------------------------------------------

class JsonRpcError(Exception):
    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


class ToolBusinessError(Exception):
    """业务执行失败：作为正常 result + isError=True 返回给模型自我修正。"""


class JsonRpcDispatcher:
    """同时提供 Server 端 handle(request) 与 Client 端乱序响应按 id 配对。"""

    def __init__(self, methods: Mapping[str, Callable[[dict], Any]] | None = None) -> None:
        self.methods = dict(methods or {})
        self._pending: dict[Any, str] = {}

    # ---- Server 端 ----
    def handle(self, request: Mapping[str, Any]) -> dict[str, Any] | None:
        req_id = request.get("id")
        is_notification = "id" not in request
        if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            if is_notification:
                return None
            return self._error(req_id, -32600, "Invalid Request")
        method = request["method"]
        params = request.get("params") or {}
        if method not in self.methods:
            return None if is_notification else self._error(req_id, -32601, "Method not found")
        try:
            value = self.methods[method](params if isinstance(params, dict) else {})
        except ToolBusinessError as exc:
            if is_notification:
                return None
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }
        except ValueError as exc:
            return None if is_notification else self._error(req_id, -32602, str(exc) or "Invalid params")
        except JsonRpcError as exc:
            if is_notification:
                return None
            payload = {"code": exc.code, "message": exc.message}
            if exc.data is not None:
                payload["data"] = exc.data
            return {"jsonrpc": "2.0", "id": req_id, "error": payload}
        except Exception as exc:
            return None if is_notification else self._error(req_id, -32603, f"{type(exc).__name__}: {exc}")
        return None if is_notification else {"jsonrpc": "2.0", "id": req_id, "result": value}

    @staticmethod
    def _error(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    # ---- Client 端 ----
    def make_request(self, method: str, params: Mapping[str, Any] | None = None, request_id: Any = None) -> dict[str, Any]:
        rid = request_id if request_id is not None else len(self._pending) + 1
        self._pending[rid] = method
        return {"jsonrpc": "2.0", "id": rid, "method": method, "params": dict(params or {})}

    def match_response(self, response: Mapping[str, Any]) -> tuple[str, Any]:
        """按 response['id'] 找到原请求并移除挂起记录；返回 ('result'|'error', payload)。"""
        rid = response.get("id")
        if rid not in self._pending:
            raise KeyError(f"未知的响应 id: {rid!r}（可能不是本客户端请求或重复响应）")
        method = self._pending.pop(rid)
        if "error" in response:
            return "error", response["error"]
        return method, response.get("result")


def validate_token_audience(token_payload: Mapping[str, Any], expected_aud: str) -> bool:
    """MCP/OAuth audience 校验：aud 字符串或列表都必须包含本 Server 规范 URI，拒绝 token 混用。"""
    if not expected_aud:
        raise ValueError("expected_aud 不能为空")
    aud = token_payload.get("aud")
    if isinstance(aud, str):
        return aud == expected_aud
    if isinstance(aud, list):
        return expected_aud in aud
    return False


# ---------------------------------------------------------------------------
# 统计、容量、成本与安全策略（原理 15 / 16 / 17 / 18）
# ---------------------------------------------------------------------------

def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0 or not (0 <= successes <= n):
        raise ValueError("需要 n > 0 且 0 <= successes <= n")
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def percentile_nearest_rank(values: Sequence[float], q: float) -> float:
    """nearest-rank 分位数：q 取 (0, 100]，返回排序后第 ceil(q/100 * n) 个值（1-based）。"""
    if not values or not (0 < q <= 100):
        raise ValueError("values 非空且 q 必须在 (0, 100] 内")
    ordered = sorted(values)
    rank = max(1, math.ceil(q / 100.0 * len(ordered)))
    return ordered[rank - 1]


def tail_amplification(n: int, failure_rate: float) -> float:
    """n 步串联任务整体至少失败一次的概率 = 1 - (1 - p)^n。"""
    if n < 1 or not (0.0 <= failure_rate <= 1.0):
        raise ValueError("n >= 1 且 failure_rate 在 [0,1]")
    return 1 - (1 - failure_rate) ** n


def estimate_concurrency(rate_per_sec: float, avg_seconds: float) -> float:
    """Little's Law：L = λW（平均在飞请求数 = 到达率 × 平均停留时间）。"""
    if rate_per_sec < 0 or avg_seconds < 0:
        raise ValueError("到达率与停留时间不能为负")
    return rate_per_sec * avg_seconds


def cost_per_success(total_cost: float, completed: int, succeeded: int) -> float:
    """每个成功完成任务的分摊成本。注意 completed 含失败/重试/放弃的任务，分母必须用 succeeded。"""
    if total_cost < 0 or completed < 0 or succeeded < 0 or succeeded > completed:
        raise ValueError("成本与任务计数不合法（需 succeeded <= completed）")
    if succeeded == 0:
        return float("inf")
    return total_cost / succeeded


def evaluate_agent_risk(
    *,
    private_data: bool = False,
    untrusted_input: bool = False,
    external_comms: bool = False,
    human_approval: bool = False,
    egress_restricted: bool = False,
) -> dict[str, Any]:
    """Lethal Trifecta（私有数据 + 不可信输入 + 外发能力）与 Rule of Two 判定。

    三要素同时成立时，只有具备服务端硬门禁（逐次人工审批 human_approval 或
    严格出站白名单隔离 egress_restricted）才放行，否则拒绝执行。
    """
    factors = [private_data, untrusted_input, external_comms]
    count = sum(1 for f in factors if f)
    if count < 3:
        return {
            "allowed": True,
            "risk_level": "medium" if count == 2 else "low",
            "reason": f"仅具备 {count}/3 要素，满足 Rule of Two（第三要素未同时出现）",
        }
    if human_approval:
        return {"allowed": True, "risk_level": "high_controlled", "reason": "三要素俱全，但每次跨边界动作经服务端人工审批硬门禁"}
    if egress_restricted:
        return {"allowed": True, "risk_level": "high_controlled", "reason": "三要素俱全，但外发被限制在固定白名单且无用户数据透传参数"}
    return {"allowed": False, "risk_level": "critical", "reason": "Lethal Trifecta 闭环未切断：私有数据+不可信输入+任意外部通信且无硬门禁"}


def lora_parameter_count(
    in_features: int, out_features: int, rank: int, modules: int = 1, alpha: float | None = None
) -> dict[str, float]:
    """LoRA 参数量 vs 全量参数量手算工具（modules 为挂接的矩阵个数）。"""
    if min(in_features, out_features, rank, modules) <= 0:
        raise ValueError("维度、秩与模块数必须为正")
    lora_params = modules * rank * (in_features + out_features)
    full_params = modules * in_features * out_features
    a = rank if alpha is None else alpha
    return {
        "lora_params": lora_params,
        "full_params": full_params,
        "ratio": lora_params / full_params,
        "compression": full_params / lora_params,
        "scaling": a / rank,
    }


def mask_non_assistant_labels(labels: Sequence[int], assistant_mask: Sequence[bool]) -> list[int]:
    """SFT Completion-Only 掩码：非 assistant 区间标签置为 -100（CrossEntropyLoss ignore_index）。"""
    if len(labels) != len(assistant_mask):
        raise ValueError("labels 与 assistant_mask 长度必须一致")
    return [lbl if keep else -100 for lbl, keep in zip(labels, assistant_mask)]


def main() -> None:
    print("== 1. 安全计算（拒绝 __class__ 逃逸与超大指数） ==")
    print("safe_calc('(12 + 8) * 3') =", safe_calc("(12 + 8) * 3"))
    for bad in ["().__class__", "__import__('os').system('echo hi')", "2**999999", "True + 1"]:
        try:
            safe_calc(bad)
            print("ERROR: 未拦截", bad)
        except ValueError as exc:
            print(f"已拦截 {bad!r} -> {exc}")

    print("\n== 2. 重试与令牌桶 ==")
    sleeps: list[float] = []
    now = [0.0]
    attempts = [0]

    def flaky() -> str:
        attempts[0] += 1
        if attempts[0] < 3:
            raise TimeoutError("模拟网络抖动")
        return "ok"

    def fake_sleep(d: float) -> None:
        sleeps.append(d)
        now[0] += d

    print("retry 结果:", retry_with_budget(flaky, retries=3, base_delay=0.1, sleeper=fake_sleep, clock=lambda: now[0]), "退避间隔:", sleeps)
    bucket_now = [0.0]
    bucket = TokenBucket(rate=2, capacity=3, clock=lambda: bucket_now[0])
    print("令牌桶初始连取 4 次:", [bucket.allow() for _ in range(4)])
    bucket_now[0] += 1.0
    print("1 秒后（补充 2 个，不超容量）连取 3 次:", [bucket.allow() for _ in range(3)])

    print("\n== 3. 注意力与 KV Cache ==")
    probs = softmax([2, 1, 0])
    print("softmax([2,1,0]) =", [round(p, 4) for p in probs])
    mask = structured_output_mask_demo([2.0, 5.0, 1.0], allowed_indices={0, 2})
    print("约束解码把最高分的非法 token 1 置零：before =", [round(p, 3) for p in mask["before"]], "-> after =", [round(p, 3) for p in mask["after"]])
    one_mib = kv_cache_bytes(32, 8, 128, 4096)
    print(f"KV Cache 单条: {one_mib / 1024**2:.0f} MiB，16 并发: {16 * one_mib / 1024**3:.0f} GiB")

    print("\n== 4. LoRA 参数量与 SFT Loss 掩码 ==")
    print("r=16, 4096x4096 LoRA:", lora_parameter_count(4096, 4096, 16))
    print("掩码 [-100, -100, 101, 102]:", mask_non_assistant_labels([10, 11, 101, 102], [False, False, True, True]))

    print("\n== 5. 统计与容量反例 ==")
    lo, hi = wilson_interval(5, 5)
    print(f"5/5 的 Wilson 95% 区间: [{lo:.4f}, {hi:.4f}]")
    a, b = [10] * 95 + [500] * 5, [100] * 100
    print("p95(A), p95(B), 平均, 合并真实 p95:",
          percentile_nearest_rank(a, 95), percentile_nearest_rank(b, 95),
          (percentile_nearest_rank(a, 95) + percentile_nearest_rank(b, 95)) / 2,
          percentile_nearest_rank(a + b, 95))
    print(f"单步失败率 1% 串联 100 步总失败率: {tail_amplification(100, 0.01):.4f}")

    print("\n== 6. 安全策略（Lethal Trifecta） ==")
    print(evaluate_agent_risk(private_data=True, untrusted_input=True, external_comms=True))


if __name__ == "__main__":
    main()
