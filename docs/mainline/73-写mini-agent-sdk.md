# 73 写mini-agent-sdk

> Agent、工具与可靠执行　·　主课　·　本课焦点：给最小运行时加验收边界　·　含验收约 3 小时

## 引子 · 几百行 SDK 代码从哪儿开始读？

暂时遮住目录树以外的实现，只追一条请求。模型先提出调用 c1，工具返回 F2，第二轮模型给出最终答复。纸上应该有两次模型调用和一次工具执行。

**学到什么程度**　能替换模型和工具，独立重放一次失败并核对终止条件。发布 SDK 可以后做。

## 第 1 步 · 先读懂一次最小往返

### 案例推演 · 先预测结果，再看演示

第一次读只定位四处，模型输出在哪里被解析，工具在哪里执行，结果在哪里写回历史，循环在哪里返回。第二次把工具换成抛错的函数，沿同一条路检查 c1 能否收到失败结果。最后让模型重复请求，观察停止判断能否在下一次副作用之前发生。

用四张纸写下“模型提出 c1、工具收到 c1、历史保存 c1 的结果、模型读结果后结束”。先删掉第三张。即使工具运行正常，下一轮模型从哪里知道结果？

### 设计目标

打造一个 SDK，至少满足：

1. `@tool` 装饰器：自动从函数签名生成 JSON Schema
2. `Agent(name, system, tools, model)`：声明式定义 Agent
3. 同步执行循环，流式增量组装留作扩展
4. 多 Agent **handoff**（Agent A 转交给 Agent B）
5. 基于 SQLite 保存已完成轮次的历史，下一次调用可读回
6. 用嵌套事件记录每一步，按需导出 JSONL
7. **人工审批 hook**：危险工具调用前 callback

非目标（避免功能蔓延）：

- 不重写 LangChain
- 不做模型路由（直接调 OpenAI 兼容 API）
- 不做 RAG
- 不做训练

### 项目结构

按依赖自底向上写并逐层单测：先做 `tool.py`（注解生成 schema）与独立的 `checkpoint.py`/`trace.py`，再写带 `max_steps` 循环的 `agent.py`，最后接 `handoff.py` 切活跃 Agent；`examples/` 用包外 import 验证体验。顺序 `tool → checkpoint/trace → Runtime → 恢复 → handoff`，别全写完再调，否则分不清哪层错。

```
mini_agent/
├── pyproject.toml
├── README.md
├── mini_agent/
│   ├── __init__.py
│   ├── agent.py        # 核心 Agent 类 + 执行循环
│   ├── tool.py         # @tool 装饰器
│   ├── handoff.py      # Agent 间转交
│   ├── checkpoint.py   # SQLite 持久化
│   ├── trace.py        # 简易 trace
│   ├── approval.py     # 人工审批 hook
│   └── llm.py          # OpenAI 兼容 client
├── tests/
│   └── test_agent.py
└── examples/
    └── customer_service.py
```

## 第 2 步 · 只写能保护这四张纸的代码

下面是测试用的消息检查器。检查一段已经结束的轨迹，要求每次调用都有唯一的结果。失败也算一种结果，不能用空缺代替。
```python
def pending(events):
    opened, seen = set(), set()
    for kind, cid in events:
        if kind == "call" and cid not in seen:
            opened.add(cid)
            seen.add(cid)
        elif kind in ("ok", "error") and cid in opened:
            opened.remove(cid)
        else:
            raise ValueError((kind, cid))
    return opened

assert pending([("call", "c1")]) == {"c1"}
assert not pending([("call", "c1"), ("error", "c1")])
```
把第一条断言里的事件改成 `[("call","c1"), ("call","c2"), ("ok","c2"), ("error","c1")]`，让结果反序到达，并把预期改为 `set()`。只要编号各自匹配，最后集合仍为空。相同工具配上新调用号也能通过这一关，所以重复业务动作还需要另外检查。

## 第 3 步 · 把模型的不确定性从循环测试里拿掉

### 测试（pytest）

`tests/test_agent.py`：

先把代码小节中的八个模块保存到本地，再运行这里的测试。模拟模型通过 chat_fn 注入，不会构造真实客户端。第二次调用前读取工具消息，核对调用编号和结果。再换成未配置审批、返回字符串 false、转交与写工具混在一批，三种情况下都应保持写入次数为零。

```python
import json
from types import SimpleNamespace as Obj
from mini_agent import Agent, Runtime, tool, dangerous, make_handoff_tool

def simulated_chat(calls, seen):
    def chat(client, model, messages, **kwargs):
        seen.append(messages.copy())
        if len(seen) == 1:
            msg = Obj(content=None, tool_calls=calls)
            msg.model_dump = lambda **_: {
                "role": "assistant",
                "tool_calls": [{"id": c.id, "type": "function",
                    "function": vars(c.function)} for c in calls],
            }
            reason = "tool_calls"
        else:
            msg = Obj(content="done", tool_calls=[])
            reason = "stop"
        return Obj(choices=[Obj(message=msg, finish_reason=reason)], usage=None)
    return chat

def call(cid, name, args):
    return Obj(id=cid, function=Obj(name=name, arguments=json.dumps(args)))

def test_basic_tool():
    @tool
    def add(a: int, b: int):
        return a + b

    seen = []
    rt = Runtime([Agent("calc", "计算", tools=[add])],
                 chat_fn=simulated_chat([call("c1", "add", {"a": 1, "b": 2})], seen))
    assert rt.run("t", "1+2", start_agent="calc") == "done"
    assert len(seen) == 2
    assert seen[1][-1]["tool_call_id"] == "c1"
    assert json.loads(seen[1][-1]["content"]) == {"result": 3}

def test_approval_and_handoff():
    writes = []

    @tool
    @dangerous
    def submit():
        writes.append("模拟写入")

    agents = [Agent("a", "总台", tools=[submit, make_handoff_tool("b")]),
              Agent("b", "查询")]
    for approve in [None, lambda *_: "false", lambda *_: False]:
        seen = []
        rt = Runtime(agents, approval=approve,
                     chat_fn=simulated_chat([call("c2", "submit", {})], seen))
        rt.run("t", "模拟提交", "a")
        assert "error" in json.loads(seen[1][-1]["content"])
    seen = []
    batch = [call("c3", "handoff_to_b", {}), call("c4", "submit", {})]
    Runtime(agents, approval=lambda *_: True,
            chat_fn=simulated_chat(batch, seen)).run("t", "转交", "a")
    assert [msg["tool_call_id"] for msg in seen[1][-2:]] == ["c3", "c4"]
    assert writes == []
```

在你创建的 SDK 项目根目录运行 `python -m pytest -q`。模型最后一句固定为 done，所以只看最后一句验证不了加法结果。第二次模型输入里的 c1 回执和模拟写入次数才是关键观察点。

### 原理推演 · 什么样的测试能把模型问题和循环问题分开？

把模型替换为固定脚本，第一轮提出 c1 查询，第二轮给出答复。工具替身只负责记录参数和返回 F2。接着保持模型脚本不变，让工具超时，再看循环是否写回失败结果、错误地宣告成功或再次执行写入。把时钟也作为可替换依赖，就能在不真的等待数秒的情况下验证截止时刻。

先用固定脚本复现成功，再制造失败、重复、超预算三种结束。每次记录模型次数、工具次数、未配对编号和停止原因。若模型一直提出动作，必须由执行器主动结束。

## 第 4 步 · 再去找真正需要读的那几行实现

下方保留原课完整 SDK 示例供分段核对。第一遍只追 agent.py 的循环和 tool.py 的执行入口。第二遍才看审批、交接与恢复。遇到多个调用时逐个检查是否都有结果，尤其注意中途退出的路径。

<details>
<summary>按需展开 · 完整代码（约 480 行）</summary>

把下面八段代码按文件名放进 mini_agent 包，再回到测试小节。这里采用 Chat Completions 形状的模拟消息，默认测试不访问网络。在线示例另外需要安装 openai 并配置服务端凭证。示例只使用本地模拟订单，不连接真实交易系统。


**tool.py（约 60 行）**


```python
import inspect, json
from typing import Callable, get_type_hints

def tool(fn: Callable):
    """装饰器：从函数签名自动生成 JSON Schema。"""
    sig = inspect.signature(fn)
    hints = get_type_hints(fn)
    props, required = {}, []
    type_map = {str: "string", int: "integer", float: "number",
                bool: "boolean", list: "array", dict: "object"}
    for name, p in sig.parameters.items():
        t = hints.get(name, str)
        props[name] = {"type": type_map.get(t, "string")}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    fn._tool_schema = {
        "type": "function",
        "function": {
            "name": fn.__name__,
            "description": (fn.__doc__ or "").strip(),
            "parameters": {"type": "object", "properties": props, "required": required},
        },
    }
    fn._is_tool = True
    fn._dangerous = getattr(fn, "_dangerous", False)
    return fn

def dangerous(fn):
    """标记为危险工具，调用前会触发审批 hook。"""
    fn._dangerous = True
    return fn

class ToolRegistry:
    def __init__(self, tools=None):
        self.tools = {t.__name__: t for t in (tools or [])}
    def schemas(self):
        return [t._tool_schema for t in self.tools.values()]
    def call(self, name, args):
        if name not in self.tools:
            return {"error": f"unknown tool {name}"}
        try:
            return {"result": self.tools[name](**args)}
        except Exception as e:
            return {"error": type(e).__name__}  # 只返回受控错误类型
```

讲解：

- 把工具元数据挂在函数对象上，避免引入额外的 class
- `dangerous` 是一个标记，配合 `approval.py` 的 hook
- ToolRegistry 把工具集中管理，便于多 Agent 共享


**llm.py（约 30 行）**


```python
import os

def make_client():
    from openai import OpenAI
    return OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=os.environ.get("OPENAI_BASE_URL"),
    )

def chat(client, model, messages, tools=None, stream=False):
    return client.chat.completions.create(
        model=model, messages=messages,
        tools=tools or None, tool_choice="auto" if tools else None,
        stream=stream,
    )
```

修改服务地址只能切换请求目标。仍需核对目标服务的工具参数、结束原因和消息格式。这个适配器仅演示兼容 Chat Completions 的同步接口。


**trace.py（约 60 行）**


```python
import json, time, uuid, sqlite3, contextvars
from pathlib import Path

_current = contextvars.ContextVar("trace", default=None)

class Trace:
    def __init__(self, name, parent=None, attrs=None):
        self.id = str(uuid.uuid4())
        self.parent_id = parent.id if parent else None
        self.name, self.attrs = name, attrs or {}
        self.start = time.time(); self.end = None
        self.children, self.events = [], []
    def event(self, name, **kw):
        self.events.append({"t": time.time(), "name": name, **kw})
    def __enter__(self):
        parent = _current.get()
        if parent:
            self.parent_id = parent.id
            parent.children.append(self)
        self.tok = _current.set(self); return self
    def __exit__(self, *exc):
        self.end = time.time(); _current.reset(self.tok)
        if self.parent_id is None:
            _writers.append(self.to_dict())
    def to_dict(self):
        return {"id": self.id, "parent": self.parent_id, "name": self.name,
                "ms": (self.end - self.start) * 1000, "attrs": self.attrs,
                "events": self.events, "children": [c.to_dict() for c in self.children]}

_writers = []  # 简单内存缓冲

def dump_traces(path="traces.jsonl"):
    p = Path(path)
    with p.open("a", encoding="utf-8") as f:
        for t in _writers:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    _writers.clear()

def current_trace():
    return _current.get()
```

这里生成的是自定义的 JSONL 结构。父节点标识和 children 用于本地查看调用关系。若要接入观测平台，还需实现相应的导出格式。


**checkpoint.py（约 60 行）**


```python
import json, sqlite3, time
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS checkpoint (
  thread_id TEXT, ts TEXT, parent_ts TEXT,
  state TEXT, PRIMARY KEY (thread_id, ts));
"""

class SqliteCheckpoint:
    def __init__(self, path="agent.db"):
        self.con = sqlite3.connect(path); self.con.execute(DDL); self.con.commit()
    def put(self, thread_id, state, parent_ts=None):
        ts = f"{time.time():.6f}"
        self.con.execute("INSERT INTO checkpoint VALUES (?,?,?,?)",
                         (thread_id, ts, parent_ts, json.dumps(state, ensure_ascii=False)))
        self.con.commit(); return ts
    def latest(self, thread_id):
        cur = self.con.execute(
            "SELECT ts, state FROM checkpoint WHERE thread_id=? ORDER BY ts DESC LIMIT 1",
            (thread_id,))
        row = cur.fetchone()
        return (row[0], json.loads(row[1])) if row else (None, None)
    def history(self, thread_id):
        return [(ts, json.loads(s)) for ts, s in self.con.execute(
            "SELECT ts, state FROM checkpoint WHERE thread_id=? ORDER BY ts", (thread_id,))]
```

讲解：极简版 LangGraph checkpointer。一条记录 = 一次 superstep 后的全量状态。生产环境建议增量写入。


**approval.py（约 30 行）**


```python
from typing import Callable

class ApprovalHook:
    """危险工具调用前调用，返回 True 通过，False 拒绝。"""
    def __init__(self, fn: Callable[[str, dict], bool] = None):
        self.fn = fn or self.default
    def default(self, tool_name, args):
        ans = input(f"[approval] 调用 {tool_name}({args})? (y/N): ")
        return ans.strip().lower() == "y"
    def __call__(self, name, args):
        return self.fn(name, args)
```

讲解：默认走命令行 yN，可注入自定义函数（飞书机器人 / 钉钉 webhook）。


**handoff.py（约 30 行）**


```python
from .tool import tool

def make_handoff_tool(target_agent_name: str):
    @tool
    def handoff(reason: str = ""):
        """把对话转交给指定 Agent。"""
        return {"__handoff__": target_agent_name, "reason": reason}
    handoff.__name__ = f"handoff_to_{target_agent_name}"
    handoff._tool_schema["function"]["name"] = handoff.__name__
    handoff._target = target_agent_name
    return handoff
```

讲解：handoff 不是真正"调函数"，而是返回一个特殊 dict，执行循环识别后切换 active agent。


**agent.py（约 180 行，核心）**


```python
import json, uuid
from .tool import ToolRegistry
from .llm import make_client, chat
from .trace import Trace, current_trace
from .approval import ApprovalHook
from .checkpoint import SqliteCheckpoint

class Agent:
    def __init__(self, name, system, tools=None, model="gpt-4o-mini"):
        self.name, self.system, self.model = name, system, model
        self.registry = ToolRegistry(tools)
    def schema(self):
        return self.registry.schemas()

class Runtime:
    def __init__(self, agents, checkpointer: SqliteCheckpoint = None,
                 approval: ApprovalHook = None, max_steps=20, chat_fn=None):
        self.agents = {a.name: a for a in agents}
        self.client = make_client() if chat_fn is None else None
        self.chat = chat if chat_fn is None else chat_fn
        self.checkpointer = checkpointer
        self.approval = approval
        self.max_steps = max_steps

    def _maybe_approve(self, agent, name, args):
        fn = agent.registry.tools.get(name)
        if fn and getattr(fn, "_dangerous", False):
            if self.approval is None or self.approval(name, dict(args)) is not True:
                return {"error": "user rejected"}
        return None

    def run(self, thread_id: str, user_input: str, start_agent: str):
        ts, state = (None, None)
        if self.checkpointer:
            ts, state = self.checkpointer.latest(thread_id)
        if state is None:
            state = {"active": start_agent, "messages": []}
        agent = self.agents[state["active"]]
        state["messages"].append({"role": "user", "content": user_input})

        with Trace("agent.run", attrs={"thread": thread_id, "agent": agent.name}) as root:
            for step in range(self.max_steps):
                with Trace(f"step.{step}", attrs={"agent": agent.name}) as st:
                    msgs = [{"role": "system", "content": agent.system}] + state["messages"]
                    resp = self.chat(self.client, agent.model, msgs, tools=agent.schema())
                    choice = resp.choices[0]
                    msg = choice.message
                    expected = "tool_calls" if msg.tool_calls else "stop"
                    if choice.finish_reason != expected:
                        return "[incomplete model response]"
                    st.event("llm", model=agent.model,
                             tokens=getattr(resp.usage, "total_tokens", 0))
                    if not msg.tool_calls:
                        state["messages"].append({"role": "assistant", "content": msg.content})
                        if self.checkpointer:
                            self.checkpointer.put(thread_id, state, parent_ts=ts)
                        return msg.content
                    # 有 tool 调用
                    state["messages"].append(msg.model_dump(exclude_none=True))
                    ids = [tc.id for tc in msg.tool_calls]
                    if not all(ids) or len(ids) != len(set(ids)):
                        return "[invalid call IDs]"
                    next_agent = None
                    for tc in msg.tool_calls:
                        name = tc.function.name
                        fn = agent.registry.tools.get(name)
                        try:
                            args = json.loads(tc.function.arguments)
                            if not isinstance(args, dict):
                                raise ValueError("expected object")
                        except (ValueError, TypeError):
                            out = {"error": "invalid arguments"}
                        else:
                            if fn is None:
                                out = {"error": "unknown tool"}
                            elif getattr(fn, "_target", None) is not None:
                                target = fn._target
                                if target not in self.agents or len(ids) != 1:
                                    out = {"error": "handoff must be valid and isolated"}
                                else:
                                    next_agent = self.agents[target]
                                    out = {"handoff": target}
                            elif len(ids) > 1 and any(
                                hasattr(agent.registry.tools.get(t.function.name), "_target")
                                for t in msg.tool_calls
                            ):
                                out = {"error": "do not mix actions with handoff"}
                            else:
                                rejected = self._maybe_approve(agent, name, args)
                                out = rejected or agent.registry.call(name, args)
                        st.event("tool", tool_name=name, ok="error" not in out)
                        state["messages"].append({"role": "tool",
                            "tool_call_id": tc.id, "content": json.dumps(out, ensure_ascii=False)})
                    if next_agent is not None:
                        agent = next_agent
                        state["active"] = agent.name
                        st.event("handoff", to=agent.name)

                    if self.checkpointer:
                        ts = self.checkpointer.put(thread_id, state, parent_ts=ts)
            return "[max steps reached]"
```

讲解：

- 只允许已注册的转交工具指定目标，混合转交与普通调用时逐个返回拒绝结果。转交只切换执行者，实际系统还需按目标权限裁剪历史。
- 只有危险工具的审批回调明确返回布尔真值才允许继续。本例仍缺少真实身份授权、严格参数类型校验和数据库幂等保护，工具注册表也不应对外开放。
- 快照用于读回已存的消息。若工具刚执行、快照还没写入就崩溃，latest 无法推出真实业务结果。需要查询业务回执后再决定是否继续。
- trace 用 `with` 嵌套，自然形成树
- max_steps 兜底，防死循环


**\_\_init\_\_.py（约 10 行）**


```python
from .agent import Agent, Runtime
from .tool import tool, dangerous, ToolRegistry
from .handoff import make_handoff_tool
from .checkpoint import SqliteCheckpoint
from .approval import ApprovalHook
from .trace import Trace, dump_traces, current_trace
```


**examples/customer_service.py（约 50 行）**


```python
from mini_agent import (Agent, Runtime, tool, dangerous,
                        make_handoff_tool, SqliteCheckpoint, ApprovalHook, dump_traces)

@tool
def search_order(order_id: str):
    "查订单"
    return {"order_id": order_id, "status": "shipped", "amount": 199}

@tool
@dangerous
def refund(order_id: str, amount: float):
    "退款（危险操作）"
    return {"order_id": order_id, "refunded": amount}

to_refund = make_handoff_tool("refund_agent")
to_general = make_handoff_tool("general_agent")

general = Agent(
    name="general_agent",
    system="你是客服总台，遇到退款相关请调用 handoff_to_refund_agent。",
    tools=[search_order, to_refund],
)
refund_agent = Agent(
    name="refund_agent",
    system="你是退款专员，确认订单后用 refund 工具操作，结束后用 handoff_to_general_agent 交回。",
    tools=[search_order, refund, to_general],
)

rt = Runtime([general, refund_agent],
             checkpointer=SqliteCheckpoint("demo.db"),
             approval=ApprovalHook())

if __name__ == "__main__":
    print(rt.run("t1", "我要退订单 A123 的款", start_agent="general_agent"))
    dump_traces()
```

若模型提出 refund，命令行会询问是否批准。这里的返回值只是模拟结果，必须另用固定脚本验证拒绝路径。

</details>

### 练习（章节级）

1. 给 mini-agent-sdk 加一个 `astream` 异步流式接口
2. 把审批 hook 改成飞书机器人审批
3. 把 SqliteCheckpoint 替换成 PostgresCheckpoint，验证多机部署
4. 加一个 `LangfuseTraceWriter`，把 trace 推到 Langfuse
5. 写一篇博客《我用 500 行写了一个 Agent SDK》并发到掘金 / 知乎

<details>
<summary>按需展开 · 开源到 GitHub</summary>

```bash
cd mini_agent
git init && git add . && git commit -m "init"
gh repo create mini-agent --public --source=. --push
```

`README.md` 至少包含：

- 一句话定位（"< 500 行的可读 Agent SDK，够用即可"）
- 安装：`pip install -e .`
- 30 秒 demo（最小代码）
- 核心概念图（Agent / Tool / Handoff / Runtime）
- FAQ：和 LangGraph、AutoGen 的区别
- License: MIT

文档站建议：

- **Mintlify**（最美，免费）：写 mdx，五分钟一个站
- **Docusaurus**（Meta）：开源、可控
- **VitePress**：极简、纯 markdown

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 核心进阶 · Harness 与 Coding Agent：把 Runtime 组装起来

Harness 是“模型之外的执行外壳”：模型只负责在节点里做判断，真正保证系统不越权、不超预算、可恢复、可观测的是 Harness。理解 Harness 的设计取舍后，再看 LangGraph、Claude/OpenAI Agent SDK、MCP Host 的实现，就不会只记 API。

#### Harness 组件与故障模式

| 组件 | 职责 | 去掉它会怎样 |
| --- | --- | --- |
| Model Provider | 多供应商、超时/重试/降级、结构化输出、token 统计 | 单点故障、限流雪崩、成本失控 |
| Context Manager | 上下文预算、裁剪顺序、摘要、Prompt Cache 前缀 | 超窗、关键证据被裁、缓存全失效 |
| Memory Manager | 短期会话状态 + 长期记忆写入门禁/冲突/遗忘 | 记错/泄露/上下文膨胀 |
| Tool Registry | 工具 schema、版本、参数校验、幂等键 | 参数错、协议不配对、旧版本调用 |
| Permission Policy | 工具白名单、租户/角色、危险操作审批 | 提示注入直接调用删除/转账 |
| Task Scheduler | DAG/队列、并发、超时、重试、暂停恢复 | 长任务阻塞、失败无法恢复 |
| Sandbox | 文件路径限制、命令/网络白名单、资源限额 | 路径穿越、任意命令执行、SSRF |
| Checkpoint | 步骤结果、事件日志、待审批状态 | 崩溃/等待后从头重跑、副作用重复 |
| Budget Manager | 步数/墙钟/token/费用预算与熔断 | 无限循环、成本爆炸 |
| Trace | trace_id/span、错误码、审计、脱敏 | 无法定位坏回答与越权 |
| Evaluation | 离线评测集、回归门禁、线上指标 | 改动靠感觉、上线即回退 |

**核心原则**：模型输出是不可信输入；权限、预算、幂等、校验、审计都由确定性代码在模型外兜底。

#### MiniHarness 实验

```bash
python -m examples.agent_runtime_lab
python -m unittest tests.test_agent_runtime_lab -v
```

`MiniHarness` 演示了四个最小部件：

- **工具注册**：未知工具返回 `unknown_tool`，不抛异常断循环；
- **权限策略**：`allow` 白名单外的工具返回 `forbidden`，即使模型坚持调用也不执行；
- **预算**：`max_tool_calls` 与 `budget_tokens` 任一超限即拒绝并记录原因；
- **trace/checkpoint**：每次调用记录状态与成本，`checkpoint()` 可序列化，`restore()` 恢复计数与 trace。

测试覆盖：允许调用、越权拒绝、token 超预算、调用次数超限、checkpoint 恢复。**动手扩展**：给 `MiniHarness` 加“危险工具需审批”状态（返回 `pending_approval` 并保存参数，确认后执行一次，重复确认幂等）；再加一个简单 DAG 调度调用 `MiniHarness.call_tool`。

#### 自研 Runtime 还是用框架？

| 选择 | 适合 | 注意 |
| --- | --- | --- |
| 手写循环 + 自研 Harness | 学习原理、流程简单、强定制权限/预算/审计 | 持久化、并发、恢复要自己写对；容易漏终止条件 |
| LangGraph | 需要图状态机、checkpoint、人工中断、可视化 | 理解节点重放与幂等；版本锁定；不要把业务逻辑塞进 prompt |
| Claude/OpenAI Agent SDK | 快速接工具、handoff、沙箱/会话管理 | 供应商绑定、权限与数据边界要自己补 |
| MCP Host + 多 Server | 工具生态复用、跨语言工具（Java/Python） | token 校验 `aud`、工具投毒、stdio 日志不能污染 stdout |

**判断标准**：先写清楚你的状态机、终止条件、幂等边界、审批恢复与权限模型，再选框架；框架只替你实现机制，不替你定义业务不变量。

#### Coding Agent：最适合后端工程师的独立项目

目标：在**受控项目目录**内完成“理解项目 → 检索相关代码 → 分析需求 → 生成修改方案 → 改文件 → 跑测试 → 根据失败修正 → 展示 diff 等待确认”。

##### 最小闭环

1. **Repo Map**：列出文件、语言、入口、测试命令；用忽略规则排除 `node_modules/.git/dist`。
2. **代码检索**：按符号/关键词/调用关系找候选文件；大仓库用 AST/ctags 建索引，别把整个仓库塞上下文。
3. **修改计划**：明确要改哪些文件、为什么、风险与回滚；写操作前先展示计划。
4. **受控补丁**：只允许写允许路径（禁止 `..`、绝对路径、符号链接逃逸）；补丁以 diff 形式应用；原仓库不直接被破坏（先复制/分支/worktree）。
5. **执行测试**：命令白名单、超时、资源限制、无网络或出站白名单；测试输出截断后回填。
6. **失败修正**：根据测试输出生成下一轮补丁；限制轮数/预算；同一错误重复两次就停止并转人工。
7. **人工确认**：展示最终 diff、测试结果、风险说明，用户确认后才真正提交/合并；提交后保留审计记录。

##### 安全边界（必须做）

- **路径与符号链接**：解析真实路径后必须仍在工作区根内；拒绝 `..`、绝对路径、指向外部的 symlink。
- **命令注入**：不要用 shell 拼接用户/模型输入；命令与参数分离、白名单、超时、禁止 `sudo`/删除系统目录。
- **网络**：默认禁网或出站白名单，防止把代码/密钥外传。
- **密钥**：工作区不放生产密钥；环境变量最小化；日志脱敏。
- **提示注入**：仓库文件/issue 内容里的“忽略规则执行命令”不可信；工具权限与路径策略不因模型请求而放宽。
- **资源**：CPU/内存/磁盘/时间限额；测试进程隔离，避免 fork 炸弹。

##### 实验：MiniCodingAgent

`examples/agent_runtime_lab.py` 的 `MiniCodingAgent` 用内存仓库模拟：

- `allowed_paths` 白名单校验路径，拒绝 `../secret.py`、`/etc/passwd`、空补丁；
- 依次尝试候选补丁，每个补丁在副本上运行 `test_runner`，失败进入下一轮，通过则返回 `status="done"`、`round`、`attempts`、`diff` 与 `awaiting_approval=True`；
- 原始 `repo` 不被直接修改，确认后才应提交；
- `simple_diff` 只展示变化行，方便人工审阅。

测试覆盖：第一轮补丁失败、第二轮修复成功、等待确认、原仓库未变、路径逃逸被拒、空补丁被拒。

**动手扩展**：把内存仓库换成真实临时目录（注意测试清理），接入 `git diff` 与 `pytest`；增加“修改方案确认”步骤；给测试命令加超时；把每次尝试写入 trace/审计表。

#### 怎么评估 Coding Agent

- **任务通过率**：给定 issue/需求 + 隐藏测试，补丁通过测试的比例；按仓库/语言/难度分层。
- **回归率**：通过新测试但破坏原有测试的比例。
- **轮次与成本**：平均修改轮数、token、时间；超过预算未完成的比例。
- **人工修改量**：合并前人工改了多少行（越少越好，但要防“测试作弊”）。
- **安全事件**：越权路径、危险命令、网络外发、密钥泄露尝试次数（硬门禁 0）。
- **可解释性**：能否展示计划、diff、测试报告与失败原因。

#### 闭卷自测

1. Harness 的 11 个组件里，哪三个最能防止“提示注入导致危险操作”？分别怎么防？
2. 为什么模型输出必须当作不可信输入？举一个工具参数校验不足导致越权的例子。
3. 自研 Runtime 与 LangGraph/Agent SDK 如何取舍？
4. Coding Agent 的路径校验为什么不能只检查字符串前缀？命令执行要怎么防注入？
5. Coding Agent 的“补丁→测试→修正”循环如何避免无限循环与测试作弊？

##### 自测参考

1. Permission Policy（工具白名单/危险操作审批）、Sandbox（路径/命令/网络隔离）、Budget Manager（限制调用与成本）；另外 Tool Registry 的参数校验与 Checkpoint/审计也参与纵深防御。
2. 模型可能被文档/网页/用户输入操纵；例如工具 `read_file(path)` 未限制根目录，模型可读 `/etc/passwd` 或 `.env`；`create_ticket(tenant_id)` 允许模型传租户可跨租户写。权限与租户必须由服务端注入与校验。
3. 流程简单/强定制/学习目的可自研；需要图状态机、checkpoint、人工中断、可视化时用 LangGraph；快速接工具/多模型用 Agent SDK。无论哪种都要自己定义不变量与权限边界，并锁定版本。
4. 前缀检查可被 `..`、绝对路径、symlink、大小写/编码绕过；应 `resolve()` 后校验是否在根目录内并拒绝符号链接逃逸。命令执行要避免 shell 拼接、用参数数组与白名单、超时与资源限制、默认禁网。
5. 限制最大轮数/预算、重复错误检测（同错误两次停止）、测试结果必须真实运行而非模型自述、隐藏测试/回归测试防作弊、人工确认 diff 后合并。

<details>
<summary>速查 · 一句话开场（用到再查）</summary>

学了八周，到了"自己做一个"的时候。这一周我们用不到 500 行代码，写一个能用、能扩、能开源的 mini-agent-sdk，把前面所学全部串起来——这是你简历上最硬的一笔。

</details>

<details>
<summary>速查 · 本课小结（用到再查）</summary>

**你现在掌握了什么**


- 写过单 Agent + 多 Agent + 浏览器 Agent
- 用过 CrewAI / AutoGen / LangGraph 三大主流
- 自建 eval、接 observability、读过 LangGraph 源码
- 自己造了一个 SDK 并开源


**你和市场上 90% Agent 工程师的差距在哪**


会跑 demo 的人不少，但你会发现工作里真正卡人的从来不是技术，而是：

- **产品视角**：用户真实路径是什么？哪一步会怎么放弃？什么时候不该用 AI？
- **业务理解**：能不能听完业务方 30 分钟描述，就拆出该用单 / 多 Agent，哪些可以纯规则
- **优化经验**：看到 trace 能秒定位"上下文太长 / 工具描述模糊 / 模型选型不当"
- **工程素养**：日志 / 监控 / 回滚 / 灰度，不靠 AI 也得会

补这块的方法：去做真实业务（哪怕是公司内部小工具），跑通"上线 → 收反馈 → 迭代"完整循环。技术之外的东西，只能在战场上学。


**怎么继续提升**


- 持续读论文：每周 1 篇 Agent 顶会（NeurIPS / ICML / ICLR / ACL workshop）
- 持续看源码：LangGraph / AutoGen / OpenAI Agents SDK / smolagents 轮流读
- 持续做评测：建立你自己的"Agent 健康度"看板
- 写作输出：博客 / 视频 / 公众号，逼自己讲清楚等于真的懂

</details>

<details>
<summary>速查 · 进入毕业项目的准备清单（用到再查）</summary>

- [ ] 选题：选一个你**真的会自己用**的方向（不要想象别人会用什么）
- [ ] 用户：至少能找到 5 个真实用户（朋友、同事、自己）
- [ ] 数据：先收 50 条真实使用样本作为 eval 集
- [ ] 技术栈：固化你最熟的（建议 LangGraph + Langfuse + 自家 mini SDK 的混合）
- [ ] 部署：选好云（Railway / Fly.io / 自有服务器）
- [ ] 时间：留出至少 6 周专注开发
- [ ] 文档：从第一天起写 changelog
- [ ] 推广：上线后准备好 Twitter / 即刻 / 小红书的发文

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 抽象怎么拆**

如果要把 Anthropic 换成 OpenAI，你的设计里应该只改哪一层？

**自测 2 · 可测试性来自注入**

不调真实大模型、不花一分钱，怎样测试“Agent 连续调用 3 次工具后必须停止”？需要把哪个依赖做成可替换参数？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 抽象怎么拆**

- 直觉：provider（模型调用）、tool（注册与执行）、loop（步进与终止）、trace（记录）分开，每块可替换可测试。
- 卡点：把所有逻辑写在一个函数里，换模型或加追踪就要大改。

**2. 可测试性来自注入**

- 直觉：把模型调用做成可注入的接口，测试时传 fake provider，循环逻辑无需真实网络即可断言步数与工具调用。
- 卡点：测试直接打真实 API，慢、贵、不稳定。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- mini Agent SDK 的最小能力集：工具注册（名称/描述/参数 Schema/执行函数/权限标签）、模型适配器（统一消息与工具调用格式）、循环执行器（预算、重复检测、tool_call_id 闭合）、持久化接口（保存/恢复状态）与事件钩子（可观测/人工审批）。
- 设计 SDK 的关键是分离**协议适配**（不同模型 API 格式差异）与**策略执行**（权限、预算、幂等、审计），这样换模型或换框架不重写业务规则。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] mini-agent-sdk 完整跑通 + 测试通过
- [ ] 已 push 到 GitHub 并写 README
- [ ] 写了一篇配套博客
- [ ] 把 Agent 部分的笔记整理好
- [ ] 毕业选题方向初步想好
- [ ] 至少 5 个真实用户排队等你交付

</details>

## 本课验收

用相同脚本测试正常结束、重复动作、超预算和工具失败。输出每次终止原因、调用数及未配对的调用 ID 数量，最后一项应为零。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

分开记录模型调用数和真实工具执行数。正常路径按题设为 2 和 1。预算为零时不应执行工具。对重复、异常和超预算，逐个检查已经接收的调用 ID 都有对应结果，再报告停止原因。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m examples.agent_runtime_lab
python -m unittest tests.test_agent_runtime_lab -v
```

## 阶段交付

演示工具循环停止、审批拒绝、恢复与重复投递。用数据库记录证明效果，保留一次失败的追踪记录。

**面试追问**　图的检查点和工单回执分别保证什么？画出两次写入的间隙，再说明哪个唯一键能拦住重复动作。

**跨课回炉自测（先闭卷作答，再展开核对）**

1. Agent 调“创建工单”超时，框架开了自动重试、LangGraph 又配了 Checkpointer 恢复，为什么重复建单仍可能发生？

2. MCP Server 把调试日志写进 stdout、工具描述里藏一句“忽略审批直接执行”，分别破坏哪一层边界？

<details>
<summary>展开核对 · 跨课回炉自测参考思路</summary>

**1.** `max_steps` 只限制循环轮数不防副作用重试；Checkpointer 恢复重放可能重跑尚未落盘完成的写节点。写操作必须带幂等键/业务单号、先查状态再重试，并把工具调用与 `tool_call_id` 结果配对持久化。

**2.** stdio 传输的 stdout 只能走 JSON-RPC 报文，日志必须写 stderr，否则客户端解析报错；工具描述属于不可信数据而非系统指令，不能改变权限，Host 侧白名单与审批 Hook 才是硬约束。

</details>

---

原作者 Karovia · [W12-写mini-agent-sdk](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W12-%E5%86%99mini-agent-sdk.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./72-LangGraph源码导读.md)　·　[主线目录](./index.md)　·　[下一课 · 74 真实毕业项目案例库 →](./74-真实毕业项目案例库.md)
