# W04 · LangGraph 进阶

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W04-LangGraph%E8%BF%9B%E9%98%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[09　LangGraph 审批、恢复与幂等](../../ai/09-graph.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 核心 · 建议 60 分钟 · 先修：[13　持久化执行、重放决定论与事务 Outbox](../../foundations/13-durable-execution-replay-outbox.md) · [11　工具调用协议、权限与幂等副作用](../../foundations/11-tool-calling-auth-idempotency.md) · [原课 08 W03](W03-LangGraph%E5%85%A5%E9%97%A8.md)

**核心原理（先懂再写）**
- `interrupt()` 会暂停图并把控制权交回调用方；恢复时**从该节点开头重新执行**，所以 `interrupt()` 之前的代码必须可重入且不能包含不可撤销副作用（扣款、发邮件、写外部库）；正确做法是把副作用放在 interrupt 之后或通过幂等键/业务表去重。
- 恢复需要 `thread_id`（会话/流程标识）与 checkpointer；同一个 thread 的 checkpoint 历史支持时间旅行/回放，但重放依赖确定性：LLM 输出、随机数、当前时间必须作为状态/事件记录，不能重放时重算。
- “恰好一次”仍是外部幂等键保证的：在外部副作用已提交但 checkpoint 尚未落盘的崩溃窗口，恢复重跑节点会再次尝试写操作，唯一约束/幂等键 + 先查状态后决定是唯一可靠方案。
- 人工审批绑定内容：审批中断时展示给用户的内容与最终提交的内容必须一致（`draft_id + payload_hash + principal`），恢复后重新校验，防止审批期间草稿被篡改。

**最小动手验收**
- 运行 `python -m examples.approval_lab` 与 `tests/test_engineering.py::test_restart_and_replay`，验证 `choice=True` 恢复后回执表只有一条 `('R1','vpn')`，重复投递抛错。
- 用 `examples/principles_lab.py` 的 `DurableWorkflow` 写测试复现“副作用已提交但事件未落盘”的崩溃窗口，断言扣款只发生一次。

**主线下一步**：[原课 08 W05](W05-MCP%E5%8D%8F%E8%AE%AE%E8%AF%A6%E8%A7%A3.md) · [13　持久化执行、重放决定论与事务 Outbox](../../foundations/13-durable-execution-replay-outbox.md) —— 进入 MCP 协议详解（注意版本与安装固定）
:::

> 入门会画图，进阶才能上线。本周覆盖**子图、并行、Send、Checkpointer、人工审批、Streaming、Studio**，并落地一个完整的客服 Agent。

---

## 一、子图（Subgraph）：把图当节点

复杂 Agent 经常嵌套：主图里某一步本身就是另一张图。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

def search_node(state):
    return {"answer": "F2" if "VPN" in state["question"] else ""}

def summarize_node(state):
    return {"answer": state["answer"] or "缺少依据"}

def polish_node(state):
    return {"final": "检索结果：" + state["answer"]}

# 共享 question 和 answer，final 只在主图里出现
class ResearchState(TypedDict):
    question: str
    answer: str

rg = StateGraph(ResearchState)
rg.add_node("search", search_node)
rg.add_node("summarize", summarize_node)
rg.add_edge(START, "search")
rg.add_edge("search", "summarize")
rg.add_edge("summarize", END)
research_subgraph = rg.compile()

# 主图直接把子图当节点用
class MainState(TypedDict):
    question: str
    answer: str
    final: str

mg = StateGraph(MainState)
mg.add_node("research", research_subgraph)   # 子图作节点
mg.add_node("polish", polish_node)
mg.add_edge(START, "research")
mg.add_edge("research", "polish")
mg.add_edge("polish", END)
main_app = mg.compile()
assert main_app.invoke({"question": "申请 VPN"})["final"] == "检索结果：F2"
```

主图和子图可以通过共享字段传递状态。若主图使用 query 和 summary，而子图使用 question 和 answer，就用一个普通节点做输入与输出转换，再把这个节点注册到主图中。

```python
def adapt(state):
    result = research_subgraph.invoke({"question": state["query"]})
    return {"summary": result["answer"]}

assert adapt({"query": "VPN"}) == {"summary": "F2"}
```

---

## 二、并行节点（fan-out / fan-in）

假设已有 split、三种翻译节点与 merge。先让 split 触发三个可以并行调度的分支。若合并依赖三个结果都已产生，在同一条边上列出全部前置节点。

```python
g.add_edge("split", "translate_en")
g.add_edge("split", "translate_jp")
g.add_edge("split", "translate_es")
g.add_edge(["translate_en", "translate_jp", "translate_es"], "merge")
```

如果分别连三条到 merge 的边，同一个步骤结束的分支可能看起来恰好一起汇合。但某一路多了一个校验节点时，较短路径可能提前触发合并。让每个分支都能走到指定的前置节点，才能使用这个等待条件。

---

## 三、Send API：动态 fan-out

如果运行时才知道有几份资料需要核对，把派发逻辑写成条件边的路由函数。普通节点返回状态更新，路由函数返回 Send 列表。下面的例子可以单独执行。

```python
from operator import add
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

class Batch(TypedDict):
    documents: list[str]
    hits: Annotated[list[str], add]
    result: list[str]

def dispatch(state):
    return [Send("worker", {"doc": d}) for d in state["documents"]] or "merge"

def worker(state):
    return {"hits": [state["doc"]]}

def merge(state):
    return {"result": sorted(set(state["hits"]))}

g = StateGraph(Batch)
g.add_node("worker", worker)
g.add_node("merge", merge)
g.add_conditional_edges(START, dispatch, ["worker", "merge"])
g.add_edge("worker", "merge")
g.add_edge("merge", END)
batch = g.compile()
assert batch.invoke({"documents": ["F2", "F1", "F2"], "hits": []})["result"] == ["F1", "F2"]
assert batch.invoke({"documents": [], "hits": []})["result"] == []
```

每个 worker 只接收它自己的 doc，返回一份增量。用 add 合并 hits，再在 merge 里去重并排序。空列表没有 worker 可以触发后续边，因此路由函数直接选择 merge。

---

## 四、Checkpointer：持久化与时间旅行

Checkpointer 在图执行过程中保存状态快照。内存版仅适合当前进程，SQLite 等持久化实现才能在关闭连接或进程退出后重新读取。外部业务写入仍需单独保证幂等。

### InMemory（开发用）

```python
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, MessagesState, START, END

graph = StateGraph(MessagesState)
graph.add_node("echo", lambda state: {
    "messages": [{"role": "assistant", "content": state["messages"][-1].content}]
})
graph.add_edge(START, "echo")
graph.add_edge("echo", END)
app = graph.compile(checkpointer=MemorySaver())

config = {"configurable": {"thread_id": "user-42"}}
for question in ("去哪申请", "需要谁批准"):
    result = app.invoke({"messages": [{"role": "user", "content": question}]}, config=config)
assert len(result["messages"]) == 4
# 已结束的图收到新输入，会沿用已有状态开启下一轮。恢复待审批节点则要发送 Command。
```

### SQLite（本地持久化）

```python
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

saver = SqliteSaver(sqlite3.connect("agent.db", check_same_thread=False))
sqlite_app = graph.compile(checkpointer=saver)
# 用完 sqlite_app 后关闭 saver.conn，释放数据库连接。
```

### Postgres（生产）

```python
import os
from langgraph.checkpoint.postgres import PostgresSaver

# 选做，需要额外安装 Postgres 保存器并配置隔离测试库。
with PostgresSaver.from_conn_string(os.environ["DB_URI"]) as saver:
    saver.setup()
    pg_app = graph.compile(checkpointer=saver)
    # 在连接有效期间调用 pg_app。
```

### 时间旅行

```python
# 用上面的内存图，在还有 echo 待执行的位置重放
history = list(app.get_state_history(config))
target = next(snap for snap in history if "echo" in snap.next)
print(target.next, target.config["configurable"]["checkpoint_id"])
app.invoke(None, config=target.config)
```

恢复检查点能重建已保存的图状态。它无法把数据库、时钟或外部模型一起倒回去。调试时固定输入并回放保存的工具响应，写操作改用隔离的测试环境，同时记录哪些步骤再次执行。

---

## 五、Human-in-the-Loop：interrupt

把中断前后的事件写入本地列表。这里仅记录模拟审批，不产生交易。先猜执行完成后列表里有几个“进入”。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

class Review(TypedDict):
    amount: int
    result: str

entered = []
def refund_node(state):
    entered.append("进入")
    decision = interrupt({"action": "模拟审批", "amount": state["amount"]})
    return {"result": "通过" if decision is True else "拒绝"}

g = StateGraph(Review)
g.add_node("refund", refund_node)
g.add_edge(START, "refund")
g.add_edge("refund", END)
review = g.compile(checkpointer=InMemorySaver())

for i, decision in enumerate([True, False, "false"]):
    cfg = {"configurable": {"thread_id": f"review-{i}"}}
    paused = review.invoke({"amount": 100}, config=cfg)
    assert paused["__interrupt__"]
    resumed = review.invoke(Command(resume=decision), config=cfg)
    assert resumed["result"] == ("通过" if i == 0 else "拒绝")

assert len(entered) == 6
```

一份申请先进入一次，恢复时再从节点开头进入一次。三个申请合计六次，不能在中断前直接执行写入。真实系统还要验证批准人、对象、版本和操作范围，恢复时继续使用同一个线程与保存器。

---

## 六、Streaming：4 种模式

```python
for chunk in app.stream(input, config=cfg, stream_mode="values"):
    print(chunk)
```

| stream_mode | 输出 | 用途 |
|---|---|---|
| `values` | 每步后**完整 state** | 看整体演变 |
| `updates` | 每步**只输出新增字段** | 节省带宽 |
| `messages` | LLM **token 级**流式 + 工具调用 | 给前端打字效果 |
| `debug` | 详细执行事件（节点开始/结束/错误） | 调试 |

**多模式同时**：

```python
for kind, chunk in app.stream(input, config=cfg,
                                stream_mode=["updates", "messages"]):
    print(kind, chunk)
```

---

## 七、LangGraph Studio：可视化调试

**Studio 是 LangGraph 团队做的桌面 / Web 应用**，把你的图渲染成可点击的流程图：

- 看每一步的 state 变化
- 改 state 后重跑
- 时间旅行（点任意 checkpoint）
- 直接编辑节点 prompt 试错

启动方式（写一个 `langgraph.json` 后）：

```bash
pip install langgraph-cli
langgraph dev   # 本地起 Studio
```

`langgraph.json` 例子：

```json
{
  "dependencies": ["."],
  "graphs": { "agent": "./my_agent.py:app" },
  "env": ".env"
}
```

---

## 八、LangGraph Cloud / Server（部署，简介）

写完的 Graph 可以一键部署：

- **LangGraph Server**：自托管的 FastAPI，含线程/checkpoint/调度
- **LangGraph Cloud**：LangChain 官方托管版

部署后自动暴露 REST：

```
POST /threads/{tid}/runs       # 跑一次
POST /threads/{tid}/runs/stream # 流式跑
GET  /threads/{tid}/state       # 看状态
```

**这一段了解即可**——本周不需要部署。

---

## 九、本周实战：客服 Agent

以下是客服练习的局部代码，需另建客服图 graph 并自行实现分类与路由。不要沿用前文只做回声测试的 graph。所有订单和退款均为模拟数据，真正的工具必须另外执行身份、订单归属、金额、审批范围和重复写入检查。

### 需求

- 用户来消息 → Agent 识别意图 → 走不同分支
- 分支：FAQ / 工具调用 / 人工接管
- 接 RAG 知识库（W06 学的，先 mock）
- 工具：查订单 / 退款 / 升级 VIP
- 退款 > 500 元需要**人工审批**
- 对话历史**持久化**到 SQLite，下次接着聊

### 状态设计

```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]
    intent: str          # faq/tool/human
    user_id: str
    pending_refund: dict # {"order_id": ..., "amount": ...}
```

### 图结构

```
START → classify → conditional:
                   ├─ "faq"   → rag_answer → END
                   ├─ "tool"  → tool_loop  → END
                   └─ "human" → handoff_human → END
```

`tool_loop` 是子图（ReAct 模式），里面挂三个工具：

```python
from langchain_core.tools import tool

@tool
def get_order(order_id: str) -> str:
    """查询模拟订单。"""
    return f"订单 {order_id}: 已发货"

@tool
def refund(order_id: str, amount: float) -> str:
    """模拟退款请求。"""
    from math import isfinite
    if not isfinite(amount) or amount <= 0:
        return "无效金额"
    if amount > 500:
        decision = interrupt({"action": "refund_high",
                                "order_id": order_id,
                                "amount": amount})
        if decision is not True:
            return "用户拒绝退款"
    return f"已退款 {amount} 元"

@tool
def upgrade_vip(user_id: str) -> str:
    """模拟等级变更。"""
    return f"{user_id} 已升级 VIP"
```

### 编译

```python
saver = SqliteSaver(sqlite3.connect("cs.db", check_same_thread=False))
app = graph.compile(checkpointer=saver)
```

### 调用

```python
config = {"configurable": {"thread_id": "user-42"}}

# 第一轮
for c in app.stream(
    {"messages": [{"role": "user", "content": "我想退款 800 元"}],
     "user_id": "u42"},
    config=config, stream_mode="updates"
):
    print(c)

# 触发 interrupt 后
app.invoke(Command(resume=True), config=config)  # 仅在用户已批准对应模拟申请后
```

### 用 Studio 调试

`langgraph dev` 启动后，浏览器里点开图，能看到：
- classify 节点为啥判成 "tool"
- refund 节点 interrupt 时的 state
- 时间旅行回到 classify 改 prompt 重跑

---

## 十、checklist

- [ ] 子图嵌套跑通
- [ ] Send API 派动态 worker 数
- [ ] Checkpointer + 时间旅行实操过一次
- [ ] interrupt + Command(resume=...) 走通
- [ ] 4 种 stream_mode 都见过输出
- [ ] LangGraph Studio 在本地起来过
- [ ] 客服 Agent 可以连续对话、能持久化、能审批

---

## 十一、参考

- LangGraph 文档 · *Subgraphs / Send / Persistence / Human-in-the-loop*
- LangGraph 文档 · *Streaming*
- LangGraph Studio 官方教程
- LangGraph 开源仓库 · `examples/customer_support`

下一周：**MCP 协议**——比 LangGraph 更底层、跨厂商的工具/资源标准。
