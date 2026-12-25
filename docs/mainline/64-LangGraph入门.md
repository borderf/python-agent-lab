# 64 LangGraph入门

> Agent、工具与可靠执行　·　主课　·　本课焦点：把审批任务拆成有依赖的步骤　·　含验收约 3 小时

**查制度用 80 毫秒，查工单用 120 毫秒，什么时候能开始写答复？** 两项只依赖已验证的身份。并行启动时，80 毫秒那一刻只有一份材料，必须等另一份也回来。

**学到什么程度**　会从依赖图推断执行顺序，能定义并行结果的合并规则。调度器实现留到第 72 课。

**阅读提示**

- 本仓库锁定 `langgraph==1.2.20`（见 `requirements-agent.txt`）。LangChain/LangGraph 1.x 起官方更推荐 `langchain.agents.create_agent`，旧版 `langgraph.prebuilt.create_react_agent` 的导入路径与参数可能随版本变化；运行前先用 `python -c "import langgraph; print(langgraph.__version__)"` 核对本地版本，以已安装版本的 API 为准。

> 上一周你手写了 mini-agent，知道**循环**长什么样。这一周用 LangGraph 把"循环"变成"图"。

## 一、LangChain 与 LangGraph 分别解决什么问题

沿用第 63 课的工具循环。第一步把消息交给模型，第二步读取它提出的动作，第三步把经过校验的结果送回。这里有两件可以分开演进的事。换模型时，希望尽量少改消息和工具的接入代码。换流程时，希望一眼看出接下来执行哪个步骤、需要保存哪些数据。

LangChain 提供模型、工具等接入抽象，也提供更高层的 Agent 接口。LangGraph 让你显式描述状态、节点和边，适合需要自行控制分支、暂停和恢复的流程。两者可以配合使用。若只是一次查询接一次摘要，先把两个函数串起来，等出现具体的调度需求再增加抽象。

## 二、把循环画成一张可以暂停的图

在纸上画四个节点，分别是读取申请、核对证据、等待批准、提交工单。证据不足就退回补充信息，收到拒绝就结束。把节点之间要带走的申请编号、证据版本和批准状态写在箭头旁，这些就是需要明确保存的状态。

现在设审批要等到明天。普通函数调用的局部变量会随进程结束而消失。若配置持久化检查点，流程可以按任务标识找回保存的状态，接收批准后继续。是否能跨进程恢复取决于保存介质，内存里的记录无法跨重启保留。

图能帮助你描述恢复位置，业务数据库仍要防止重复建单。第 65 课会让同一份申请重放两次，验证这两层各自承担了什么责任。

## 三、安装

```bash
pip install langgraph langchain-anthropic langchain-core
export ANTHROPIC_API_KEY=...
```

## 四、Hello Graph（最小例子）

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    text: str

def upper(state: State) -> State:
    return {"text": state["text"].upper()}

graph = StateGraph(State)
graph.add_node("upper", upper)
graph.add_edge(START, "upper")
graph.add_edge("upper", END)

app = graph.compile()
print(app.invoke({"text": "hello"}))   # {'text': 'HELLO'}
```

恭喜，**你写了第一个 LangGraph**。

## 五、核心三概念

把两条箭头都指向合并节点。它起初有两个未完成的前置任务，第一个结束减到 1，第二个结束才变成 0。理想情况下等待约 120 毫秒。若规定查制度又必须等合并完成，就没有办法按这个顺序排完。这里验证的是无环任务计划，带退出条件的 Agent 循环另作处理。

### 1. State（状态）

**整张图共享的字典**，每个节点读它、写它。

```python
class State(TypedDict):
    messages: list
    user_name: str
    step_count: int
```

### 2. Node（节点）

**普通 Python 函数**：吃 state，吐 state 的 *部分更新*。

```python
def my_node(state: State) -> dict:
    return {"step_count": state["step_count"] + 1}
```

返回的字典会**合并**进 state。

### 3. Edge（边）

- `add_edge(A, B)`：A 完成后必走 B
- `add_conditional_edges(A, fn)`：fn 看 state 决定下一步
- `START` / `END`：内置起止节点

## 六、6 步构建 StateGraph

```python
# 1. 定义 State
class State(TypedDict): ...

# 2. 创建 graph
graph = StateGraph(State)

# 3. 加节点
graph.add_node("plan", plan_fn)
graph.add_node("act", act_fn)

# 4. 加边
graph.add_edge(START, "plan")
graph.add_conditional_edges("plan", should_act,
                             {"yes": "act", "no": END})
graph.add_edge("act", "plan")  # 循环

# 5. 编译
app = graph.compile()

# 6. 调用
app.invoke({...})
# 或流式
for chunk in app.stream({...}):
    print(chunk)
```

### 两个节点都写 evidence，最后该留下什么？

分支 A 找到 F2，分支 B 找到 F3 和同一份 F2。若把 evidence 当成普通单值状态，同时写入可能产生更新冲突。直接拼接又会得到重复引用。先按文档、版本和片段号定义同一性，合并时保留两路来源，再按明确的排序规则输出。调换两支完成顺序，得到的证据集合和展示顺序应符合相同约定。

## 七、实例 1：多节点顺序

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    topic: str
    outline: str
    article: str

def make_outline(s):
    return {"outline": f"## {s['topic']}\n1. 引言\n2. 主体\n3. 结论"}

def write_article(s):
    return {"article": f"基于大纲写文章：\n{s['outline']}\n（正文略）"}

g = StateGraph(State)
g.add_node("outline", make_outline)
g.add_node("write", write_article)
g.add_edge(START, "outline")
g.add_edge("outline", "write")
g.add_edge("write", END)
app = g.compile()

print(app.invoke({"topic": "LangGraph 入门"}))
```

## 八、实例 2：条件分支

```python
class State(TypedDict):
    msg: str
    label: str

def classify(s):
    if "退款" in s["msg"]: return {"label": "refund"}
    if "技术" in s["msg"]: return {"label": "tech"}
    return {"label": "faq"}

def refund(s): return {"msg": "已转给退款专员"}
def tech(s): return {"msg": "已转给技术专员"}
def faq(s): return {"msg": "FAQ: 请查官网"}

def route(s): return s["label"]   # 返回字符串决定走哪条

g = StateGraph(State)
g.add_node("classify", classify)
g.add_node("refund", refund); g.add_node("tech", tech); g.add_node("faq", faq)

g.add_edge(START, "classify")
g.add_conditional_edges("classify", route,
                         {"refund": "refund", "tech": "tech", "faq": "faq"})
for n in ["refund", "tech", "faq"]:
    g.add_edge(n, END)
app = g.compile()
print(app.invoke({"msg": "我要退款", "label": ""}))
```

## 九、实例 3：循环（条件边回到自己）

```python
class State(TypedDict):
    n: int
    log: list

def step(s):
    return {"n": s["n"] + 1, "log": s["log"] + [s["n"]]}

def cont(s):
    return "loop" if s["n"] < 5 else "done"

g = StateGraph(State)
g.add_node("step", step)
g.add_edge(START, "step")
g.add_conditional_edges("step", cont, {"loop": "step", "done": END})
app = g.compile()
print(app.invoke({"n": 0, "log": []}))
# {'n': 5, 'log': [0,1,2,3,4]}
```

## 十、Reducer：状态合并策略

默认 state 字段是**覆盖**。但有些字段（如 `messages`）你希望 **追加**。

```python
from typing import Annotated
from operator import add
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]   # 追加而不是覆盖
    counter: Annotated[int, add]              # 累加
    log: Annotated[list, add]                 # 列表拼接
```

`Annotated[T, reducer]` 告诉 LangGraph："这个字段更新时用 reducer 合并"。

`add_messages` 还会**自动按 id 去重**，是消息列表标配。

## 十一、ReAct Agent 模板

LangGraph 提供开箱即用的 ReAct Agent：

```python
from langgraph.prebuilt import create_react_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool

@tool
def get_weather(city: str) -> str:
    """查天气"""
    return f"{city} 24度晴"

@tool
def calc(expr: str) -> str:
    """计算"""
    return str(eval(expr))

llm = ChatAnthropic(model="claude-sonnet-4-5")
agent = create_react_agent(llm, tools=[get_weather, calc])

result = agent.invoke({"messages": [{"role": "user",
                                       "content": "北京天气如何？1+2 等于几？"}]})
for m in result["messages"]:
    print(m.type, ":", m.content)
```

**3 行配工具，Agent 就有了**。这是日常最常用的捷径。

## 十二、ToolNode：把工具列表变节点

如果你想**自己画图**而不是用 prebuilt：

```python
from langgraph.prebuilt import ToolNode
from langgraph.graph import StateGraph, MessagesState, START, END

tools = [get_weather, calc]
tool_node = ToolNode(tools)

llm_with_tools = ChatAnthropic(model="claude-sonnet-4-5").bind_tools(tools)

def call_llm(state):
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

def should_continue(state):
    last = state["messages"][-1]
    return "tools" if last.tool_calls else END

g = StateGraph(MessagesState)
g.add_node("llm", call_llm)
g.add_node("tools", tool_node)
g.add_edge(START, "llm")
g.add_conditional_edges("llm", should_continue, {"tools": "tools", END: END})
g.add_edge("tools", "llm")
agent = g.compile()
```

沿着图走两次。第一轮模型要求查资料，条件边把状态交给工具节点，结果再回到模型。第二轮模型没有提出新调用，流程进入结束节点。现在把工具改成持续失败，检查哪条边负责退出。

## 十三、本课实战：用 LangGraph 重写 第 62 课 的 5 模式

写 5 个 .py 文件，每个一张图：

| 模式 | 图结构提示 |
|---|---|
| Prompt Chaining | `START → outline → write → polish → END` |
| Routing | `START → classify → 条件边 → faq/tech/refund → END` |
| Parallelization | START 后三条边并行到三个翻译节点，再汇合到 merge |
| Orchestrator-Workers | orchestrator 用 `Send` API 派 N 个 worker，再 reducer 汇合（第 65 课 详细讲）|
| Evaluator-Optimizer | `gen → eval`，eval 条件边：PASS→END，FAIL→gen |

跑通后对比 第 62 课 纯 SDK 版本的代码量和清晰度。

<details>
<summary>原课自测清单（选做）</summary>

- [ ] Hello Graph 能跑
- [ ] 能讲清 State / Node / Edge
- [ ] 条件边、循环都写过
- [ ] 知道 reducer 怎么用，`add_messages` 用过
- [ ] `create_react_agent` 跑通
- [ ] 自己画的 ToolNode + LLM 图跑通
- [ ] 5 模式 LangGraph 版全部跑通

</details>

## 十五、参考

- LangGraph 官方文档 (langchain-ai.github.io/langgraph)
- LangGraph 教程 · *Build a chatbot*
- LangGraph 源码 · `prebuilt/chat_agent_executor.py`
- 本路线 第 62 课 / 第 63 课

## 要点复盘

- LangGraph 用**图**建模 Agent：State（共享状态，通常含 messages 与自定义字段）、Node（读写状态的函数）、Edge（固定边与条件边 `add_conditional_edges`）、Checkpointer（每步持久化状态用于恢复/人工审批）。
- 节点函数接收 state 返回状态更新（部分字段），不要原地修改共享可变状态；循环通过条件边回到某节点实现，必须有终止条件防止无限循环。
- 图的价值在于显式状态与可恢复执行：把“在哪一步、等什么、已完成什么”变成可检查的状态，而不是藏在一个 while 循环的局部变量里。

## 核心进阶 · Planning 与任务执行：从线性循环到可恢复的 DAG

简单 Agent 是“想一步、调一个工具、再想一步”的线性循环；企业任务往往是多步、有依赖、可并行、可能失败、可能等待人工审批、可能跑几小时。Planning 要解决的不是“让模型写一份漂亮计划”，而是把计划变成**可执行、可重试、可恢复、可验证**的任务图。

### 四种常见 Planning 模式

| 模式 | 做法 | 适用 | 风险 |
| --- | --- | --- | --- |
| ReAct | Thought → Action → Observation 循环，边想边做 | 探索型、步骤不确定 | 容易绕圈、上下文膨胀、缺少全局计划 |
| Planner–Executor | 先由强模型生成步骤计划，再由执行器逐步执行；执行中可回填结果 | 多步任务、需要进度展示 | 计划质量依赖模型；计划与执行脱节 |
| 动态任务分解 | 执行中根据中间结果继续拆子任务 | 开放型研究/排障 | 任务树爆炸、预算失控 |
| DAG 编排 | 显式任务节点与依赖边，按拓扑层执行，可并行/重试/重规划 | 企业流程、可审计、可恢复 | 需要定义依赖、处理失败与环、动态变更复杂 |

**推荐主线**：用 ReAct 做单步决策，用 Planner–Executor 产出结构化计划，把计划落成 DAG；执行器负责调度、重试、预算、检查点与人工审批，模型只在节点内做判断。

### 把计划落成 DAG

每个任务节点至少包含：

```json
{
  "id": "fetch_policy",
  "deps": [],
  "tool": "search_kb",
  "args": {"query": "VPN 申请审批"},
  "retry": 1,
  "timeout_ms": 3000,
  "requires_approval": false
}
```

- **依赖**：`deps` 必须是已存在的任务 id；执行前检查环与缺失依赖（拓扑排序）。
- **分层并行**：同一层内无依赖的任务可并行；并行度受线程/连接池/模型限流约束，不能无限开。
- **幂等**：节点重试可能重复执行；写操作必须带幂等键，只读任务也要防重复计费。
- **预算**：整图步数、墙钟、token/费用预算；单节点超时与重试上限；超预算熔断并保留已完成结果。
- **检查点**：每完成一个节点把结果写入 checkpoint；暂停/崩溃后从已完成集合恢复，不重跑已完成副作用。

### 失败处理：重试、重规划、降级与暂停

- **可重试错误**：超时、429、5xx、临时网络错误 → 指数退避 + 抖动，受重试预算限制。
- **不可重试错误**：参数错、权限拒绝、输出 Schema 不合法 → 不重试，回写错误让上层修正或终止。
- **重规划（Replan）**：某节点失败后，用错误信息与当前结果生成替代任务（如换检索源、缩小查询、转人工）。重规划应**保持任务 id 或显式更新下游依赖**，否则 DAG 断裂；限制重规划次数，防止无限循环。
- **降级**：主模型不可用切备用模型/缓存结果/返回 `unavailable` 而非编造。
- **暂停与恢复**：等待人工审批或外部回调时，把状态写 checkpoint 并退出，不占着 worker 阻塞；审批到达后带 `completed` 恢复执行。恢复时要重新校验权限与审批是否仍有效。
- **自我检查/结果验证**：节点输出用 Schema/规则校验；关键结论要求引用证据；最终答案前做一次 verifier（规则或第二个模型）检查是否满足约束；验证失败回到修复/重规划，而不是直接交付。

### 并行、依赖与成本的权衡

- 独立检索/工具调用并行能显著降延迟，但会放大瞬时 QPS 与 token 消耗；要配合并发上限、限流与预算。
- 有依赖的任务必须串行；不要把“需要前一步结果”的调用硬并行，否则只能拿到空参数。
- 并行结果合并要确定性排序（按任务 id 或计划顺序），避免输出随机漂移影响缓存与评测。
- 长任务用队列/worker 异步执行，前端轮询或 SSE 推送进度；请求线程不阻塞等待。

### 实验：PlanExecutor

```bash
python -m examples.agent_runtime_lab
python -m unittest tests.test_agent_runtime_lab -v
```

`examples/agent_runtime_lab.py` 提供：

- `plan_layers(tasks)`：按依赖分层；有环或缺失依赖抛 `ValueError`。
- `PlanExecutor(tasks, max_retries, replan)`：按层执行；单节点失败按 `max_retries` 重试；仍失败可调用 `replan(tid, error, results)` 替换任务；节点返回 `{"pause": True}` 时暂停并保留 `results`，恢复时 `run(completed=first["results"])` 跳过已完成节点。
- 测试覆盖：分层 `[["a","b"],["c"]]`、环检测、重试成功、失败后重规划保持 id、暂停后恢复、结果只算一次。

**动手改一改**：给 `PlanExecutor` 加“全局最大重规划次数”，超过就返回失败；再加“并行执行同层任务”的线程池实现，并写测试验证结果确定性与异常传播。

### 闭卷自测

1. ReAct、Planner–Executor、DAG 编排分别解决什么问题？为什么企业任务常需要三者结合？
2. 任务失败后，什么错误可以重试、什么不能？重规划时为什么要注意任务 id 与下游依赖？
3. 暂停等待审批时应该怎么保存状态？恢复时除了跳过已完成节点还要校验什么？
4. 并行执行同层任务会带来哪些新风险？如何控制？
5. 如何验证 Agent 的最终结果？为什么“模型说完成了”不算验证？

#### 自测参考

1. ReAct 适合单步探索与动态决策；Planner–Executor 适合需要全局步骤与进度展示的多步任务；DAG 提供依赖、并行、重试、恢复与审计。企业任务用 Planner 产出 DAG，节点内用 ReAct/工具，执行器负责调度与检查点。
2. 超时/429/5xx/临时网络错误可重试（受预算限制）；参数错、权限拒绝、Schema 非法不可重试。重规划替换节点时要保持 id 或更新下游 deps，否则下游永远等不到依赖；还要限制重规划次数防循环。
3. 把已完成结果、当前节点、待审批信息、预算/trace 写入 checkpoint 并释放 worker；恢复时跳过已完成节点，重新校验审批是否有效、权限是否变化、外部副作用是否已发生（幂等键）。
4. 瞬时 QPS/token 放大、共享状态竞态、结果顺序不确定、单节点异常影响同层。用并发上限、限流、不可变结果与确定性排序、异常隔离与超时控制。
5. 用 Schema/规则/引用证据/数据库最终状态验证，而不是相信模型自述；关键写操作要查业务表是否真的写对、是否重复写、是否越权。

## 项目练习 · V0.9 Agent、Memory 与任务规划

- **目标**：有界 Agent 循环、长期记忆、DAG 任务规划与重试。
- **不变量**：循环有步数/墙钟/token/重复/连续错误五类终止；记忆写入门禁/冲突/租户隔离；DAG 无环、可重试、可暂停。
- **实现**：参考 `examples/principles_lab.py` 的 `run_bounded_loop`、`examples/agent_runtime_lab.py` 的 `MemoryStore`、`PlanExecutor`；模型输出动作哈希检测重复；上下文压缩保留系统指令与关键证据。
- **验收**：循环不会无限跑；工具错误回写后 handoff；记忆冲突不覆盖；DAG 失败重规划/暂停恢复测试通过。
- **故障分析**：重复同一工具调用导致死循环；记忆写入被文档注入污染；重规划不更新依赖导致任务永远等不到。
- **练习**：给 `MemoryStore` 加“按重要性/时间衰减检索”，用 `memory_impact` 做 A/B。

<details>
<summary>难点复盘 · 试着解释案例中发生了什么</summary>

**难点 1 · State 和 reducer**

- 直觉：节点读写共享 State；字段默认被新值覆盖，加了 reducer（如 add_messages）才会追加或合并。
- 卡点：messages 不加 reducer，多节点更新后消息被覆盖丢失；add_messages 还会按 id 去重。
- 自测：为什么 `messages: list` 和 `messages: Annotated[list, add_messages]` 行为不同？

**难点 2 · 图是怎么跑起来的**

- 直觉：节点是函数，边决定下一步，条件边根据 State 返回下一节点名；循环就是条件边指回前面节点。
- 卡点：把 LangGraph 当成新模型；它只是状态机式的编排框架，模型调用发生在节点内部。

</details>

## 本课验收

查制度与查工单可以独立进行，合并结果要等两者完成。手画 DAG，再故意加一条回边，验证执行前就能发现环。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

“查制度”和“查工单”没有数据依赖可以并行，汇合节点 `merge` 必须等两者都完成。用 Kahn 拓扑排序在**执行任何业务代码之前**做判环，加回边会在准备阶段直接抛错。

```python
import asyncio

def topo_sort(nodes: set[str], edges: list[tuple[str, str]]) -> list[str]:
    indeg = {n: 0 for n in nodes}
    nxt = {n: [] for n in nodes}
    for a, b in edges:
        indeg[b] += 1
        nxt[a].append(b)
    queue = [n for n in nodes if indeg[n] == 0]
    order = []
    while queue:
        n = queue.pop(0)
        order.append(n)
        for m in nxt[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                queue.append(m)
    if len(order) != len(nodes):
        raise ValueError("DAG 存在环，拒绝进入执行阶段")
    return order

NODES = {"START", "policy", "ticket", "merge", "END"}
EDGES = [("START", "policy"), ("START", "ticket"), ("policy", "merge"), ("ticket", "merge"), ("merge", "END")]
order = topo_sort(NODES, EDGES)
assert order.index("policy") < order.index("merge") and order.index("ticket") < order.index("merge")

# 加一条回边 merge -> policy：任何节点都没运行就先抛异常
try:
    topo_sort(NODES, EDGES + [("merge", "policy")])
    raise AssertionError("应当检出环")
except ValueError as exc:
    print("执行前成功拦截回边:", exc)

events = []
async def fetch(name, delay, result):
    await asyncio.sleep(delay)
    events.append(f"{name}_done")
    return result

async def main():
    policy, ticket = await asyncio.gather(fetch("policy", 0.05, "制度 F2"), fetch("ticket", 0.01, "工单 3 天未批"))
    events.append("merge_start")
    return f"{policy} + {ticket}"

merged = asyncio.run(main())
assert merged == "制度 F2 + 工单 3 天未批"
assert events.index("merge_start") > max(events.index("policy_done"), events.index("ticket_done"))
print("执行事件顺序:", events)
```

要点：拓扑排序的判环先于 `asyncio.gather` 发生——如果执行到一半才发现环，前面的节点可能已经产生了副作用。LangGraph 的 `compile()` 阶段就承担这类结构检查。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_agent_runtime_lab.PlanningTest -v
```

---

原作者 Karovia · [W03-LangGraph入门](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W03-LangGraph%E5%85%A5%E9%97%A8.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./63-手写有界Agent循环.md)　·　[主线目录](./index.md)　·　[下一课 · 65 LangGraph 持久化与审批恢复 →](./65-LangGraph持久化与审批恢复.md)
