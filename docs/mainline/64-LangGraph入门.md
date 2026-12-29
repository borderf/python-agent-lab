# 64 LangGraph入门

> Agent、工具与可靠执行　·　主课　·　本课焦点：把审批任务拆成有依赖的步骤　·　含验收约 7 小时

## 引子 · 手写循环跑通后，业务方一口气提了四个新需求

上一课你手写了一个几百行的有界 Agent 循环，跑通了查询和审批，正准备庆祝，产品同学走过来说：

1. “查制度”和“查历史相似工单”这两件事**互不依赖，能不能同时查**，然后把两边的证据合在一起再判断？
2. 有时候证据不够要**再检索一轮**（形成循环），但如果是涉及赔钱的投诉，证据够了也**必须先停下来给人工审核**——审核的人可能要**第二天上班才点同意**。点了同意以后，Agent 得从昨天停下的那一步**接着往下跑**，对话记忆不能丢，也不能从头重新查一遍浪费 token。
3. 审核中途服务器重启了，重启后能把昨天暂停的那批任务恢复出来吗？
4. 并行的两路分别找到了证据片段 `F2` 和 `F2、F3`，合并的时候**不能只保留后完成的那一路**（把另一路覆盖了），但也别把 `F2` 重复拼两遍。

你回到上一课那个 `while` 循环代码里一看：并行两路结果合并、循环回边、跨天挂起恢复、崩溃后持久化……全揉在一个 300 行的 `while` 函数里，局部变量塞了一堆，改一处动全身。**手写 `while` 循环适合逻辑简单的 ReAct，一旦状态流转变成有分支、有并行、有中断恢复的复杂流程，你需要的就不是一个循环，而是一张“图（Graph）”——以及一台会帮你保存状态、按规则合并状态、能从断点恢复的执行引擎。**

这就是 **LangGraph** 要解决的问题。这一课我们不按“先安装、再 API 列表”的顺序学，而是把你刚才遇到的这四个痛点逐个变成图引擎里的对应机制。本课所有代码都在本仓库虚拟环境锁定的 **langgraph 1.2.20** 上离线实跑验证（不需要任何 OpenAI/Claude API Key）。

**学到什么程度**　会从依赖图推断执行顺序，能定义并行结果的合并规则。调度器实现留到第 72 课。

**学习提示**　长期记忆的写入门禁、冲突与遗忘已在第 63 课最后一步学过，本课专注图状态、Reducer、规划与节点编排并交付 V0.9；跨进程暂停与审批恢复放到第 65 课深入。

**阅读提示（版本与勘误）**

- 本仓库锁定 `langgraph==1.2.20`（见 `requirements-agent.txt`）。LangChain/LangGraph 1.x 起官方更推荐 `langchain.agents.create_agent`，旧版 `langgraph.prebuilt.create_react_agent` 的导入路径与参数可能随版本变化；运行前先用 `python -c "import langgraph; print(langgraph.__version__)"` 核对本地版本，以已安装版本的 API 为准。

## 第 1 步 · 从手写循环到图，哪些职责还需要我们负责

先把上一课的循环拆成三栏。历史和剩余预算是要保存的状态，模型决策和工具执行是要做的步骤，根据结果继续或停止是步骤之间的选择。图里把它们分别叫状态、节点和边。先试着用箭头把“工具返回结果”连回“模型读历史”，再对照框架写法。

很多初学者以为“学 LangGraph 必须先精通 LangChain 全家桶”，或者以为它俩是两个竞争框架。一句话说清分工：

- **LangChain**：一组**组件库与标准接口**——比如怎么统一调用不同厂商的 ChatModel、怎么定义 `@tool` 工具描述、怎么写 Prompt 模板和输出解析器。在 1.x 时代它也提供高层 `create_agent` 一键建标准 ReAct 智能体（内部也是跑在 LangGraph 运行时上）。
- **LangGraph**：一个**有状态、支持循环、可持久化中断恢复的低层编排引擎**。它不关心你的模型是 OpenAI 还是 DeepSeek、甚至不关心你的节点是不是模型调用——**节点就是普通 Python 函数**。你把业务步骤画成节点和边，LangGraph 负责按图的拓扑调度执行、合并各节点写回的状态、在每个步骤后把状态存到 checkpointer，并在 `interrupt` 处暂停和恢复。

所以什么时候该用谁？

- 只是“一次提示词 → 模型 → 拿文本”，或者标准单循环工具调用且不需要复杂审批/恢复 → 普通 Python 函数链或 `create_agent` 就够了，别过度设计；
- 流程里有**循环回边、多路并行汇合、人工审批暂停恢复、跨天任务状态持久化、需要精确控制每一步状态怎么合并** → 用 LangGraph 直接搭 `StateGraph`。

## 第 2 步 · 最小可运行图——节点、边、状态到底是什么？

先用一个 15 行的最小例子把最抽象的三个词落地。**节点（Node）就是函数，边（Edge）就是“下一个调用谁”，状态（State）就是一个在节点之间流转的字典（用 `TypedDict` 声明字段名和类型）。**

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 1. 声明状态结构：图里流转的数据长什么样
class State(TypedDict):
    topic: str
    answer: str

# 2. 写节点函数：接收当前完整 state，返回一个「局部更新字典」（不用返回整个 state！）
def classify(state: State):
    return {"topic": state["topic"].strip().lower()}

def answer_node(state: State):
    return {"answer": f"关于 {state['topic']} 的解答"}

# 3~5. 注册节点、连边、编译（START 和 END 是 LangGraph 内置的起止虚拟节点）
builder = StateGraph(State)
builder.add_node("classify", classify)
builder.add_node("answer", answer_node)
builder.add_edge(START, "classify")       # 入口：从 START 先去 classify
builder.add_edge("classify", "answer")    # 顺序边：classify 完去 answer
builder.add_edge("answer", END)           # answer 完去 END
graph = builder.compile()

# 6. 调用：传入初始状态字典，返回跑完后的最终合并状态
result = graph.invoke({"topic": "VPN", "answer": ""})
print("最终 state：", result)
```

对照原课的“6 步构建 `StateGraph`”，就是这 6 步：**定义 State → 写节点函数 → `add_node` 注册 → `add_edge` / `add_conditional_edges` 连边 → `compile()` 编译 → `invoke` / `stream` 调用**。

注意第 2 步里那个特别重要的细节：**节点函数返回的是 `{"topic": ...}` 这样的局部字典，LangGraph 会把它合并进原 state，而不是整个替换掉原 state。** 比如 `answer` 节点只返回了 `{"answer": "..."}`，跑完后 `result["topic"]` 依然在（输出里两个键都在）。那为什么“合并”这个动作值得我们后面专门花一整层来讲 Reducer？因为默认的合并规则是“新值直接覆盖旧字段”——一旦并行两个节点同时改同一个键，麻烦就来了（后面细讲）。

## 第 3 步 · 从直线流程到分支与循环——条件边和回边

直线流程（A → B → C）解决不了引子里的需求：“证据不够就再查一轮，够了就生成回答”。这需要两种非线性连法：

1. **条件边（Conditional Edges）**：`add_conditional_edges("当前节点", 路由函数, {"路由返回值1": "下一个节点名1", ...})`。节点执行完后，LangGraph 调用你给的**路由函数**（输入当前 state，返回一个字符串 key），根据返回的 key 决定跳去哪个节点。
2. **回边（Cycle）**：一条条件边指向了**它上游已经执行过的节点**（比如 `"rewrite_query"` 节点执行完又回到 `"search"` 节点），图里就形成了一个闭环——Agent 的“循环”在 LangGraph 里就是这么表达的。

写一个带条件边与回边的完整可运行例子：模拟检索客服问题，第一次检索没命中（`hits=0`），路由函数决定回到 `rewrite` 节点改写查询词再搜；第二次检索命中（`hits>0`）后进入 `generate` 节点输出答案并到 `END`：

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class SearchState(TypedDict):
    query: str
    attempt: int
    hits: int
    answer: str

def search(state: SearchState):
    # 模拟检索：只有查询词精确是 "VPN" 才命中，"网络连接" 搜不到
    hits = 3 if state["query"] == "VPN" else 0
    return {"hits": hits}

def rewrite(state: SearchState):
    # 第一次把模糊的「网络连接」改写为精确关键词 VPN
    return {"query": "VPN", "attempt": state["attempt"] + 1}

def generate(state: SearchState):
    return {"answer": f"基于检索到的 {state['hits']} 篇制度（第 {state['attempt']} 次检索命中）给出回答"}

def route_after_search(state: SearchState):
    # 条件边的路由函数：只返回目标节点的名字字符串
    if state["hits"] == 0 and state["attempt"] < 3:   # 自己的业务终止条件！
        return "rewrite"
    return "generate"

g = (StateGraph(SearchState)
     .add_node("search", search)
     .add_node("rewrite", rewrite)
     .add_node("generate", generate)
     .add_edge(START, "search")
     .add_conditional_edges("search", route_after_search, {"rewrite": "rewrite", "generate": "generate"})
     .add_edge("rewrite", "search")                  # 回边：改写后重新检索
     .add_edge("generate", END)
     .compile())

print("第一次就能走通的 case：", g.invoke({"query": "VPN", "attempt": 0, "hits": 0, "answer": ""}))
print("需要先改写查询的 case：", g.invoke({"query": "网络连接", "attempt": 0, "hits": 0, "answer": ""}))
```

上面代码里我们在 `route_after_search` 里写了 `state["attempt"] < 3`——**这行条件必须自己写，不能指望框架救你。** 如果你只写 `return "rewrite" if state["hits"] == 0 else "generate"` 而检索一直返回 0 条，图就会在 `search → rewrite → search` 里转到天荒地老，直到撞上 LangGraph 的**全局递归步数上限 `recursion_limit`（默认 25）**，最后抛出一个 `GraphRecursionError` 硬中断（虽然它兜底了不让你死循环，但那是报错退出，不是优雅终止）。所以原则仍然是上一课那句话：**图里的循环要自己写业务退出条件，把 `recursion_limit` 当最后一道保险丝**（调用时可通过 `graph.invoke(state, {"recursion_limit": 50})` 调整）。

## 第 4 步 · 状态到底怎么合并？——Reducer 是多分支写作的“交通规则”

现在遇到引子第 4 个痛点：两路并行分支 A 和 B 同时往 `evidence` 字段写东西。在普通 Python 字典里，`d["evidence"] = new_val` 永远是**后写覆盖先写**。在图里如果两个节点几乎同时写同一个字段，谁后写谁赢，先写的证据直接消失了；如果回边循环里每次写 `evidence` 也直接覆盖，上一轮找到的证据也丢了。

**Reducer（归约/合并函数）**就是声明在 State 字段类型上的规则：**当一个节点返回 `{"字段名": 更新值}` 时，不要直接覆盖旧值，请调用这个字段对应的 `reducer(旧值, 更新值)` 来算出新值。** 写法是用 Python 标准库的 `typing.Annotated` 把函数附在类型旁边：

- **默认（不加 `Annotated`）**：reducer 就是覆盖，返回新值替换旧值。适合存单个当前状态（如 `query`、`approved`）。
- **`Annotated[list, operator.add]`**：`operator.add` 对列表就是 `旧列表 + 新列表`，所以每次节点返回 `{"evidence": [新片段]}` 都会被**追加**到已有列表后面，而不是覆盖。适合不断累积消息、工具结果、执行步骤列表。
- **`add_messages`（LangGraph 内置，`from langgraph.graph.message import add_messages`）**：专门为聊天消息列表设计的专用 reducer——它不只是简单 append，还会按消息的 `id` 更新已存在的同 ID 消息，并正确处理不同消息类型的序列化。所以只要你写 ReAct Agent 的 `messages` 字段，标准写法就是 `messages: Annotated[list, add_messages]`。

但注意：`operator.add` 这种简单追加解决得了“不丢数据”，解决不了**“重复数据”和“合并顺序不稳定”**！如果分支 A 返回 `evidence=["F2"]`、分支 B 也返回 `evidence=["F2", "F3"]`，简单 `operator.add` 拼出来是 `["F2", "F2", "F3"]`——`F2` 重复了两次；而如果两条并行分支在另一个时间点先后完成顺序调换了，纯拼接列表的顺序还会跟着变，导致输出不可复现。

这就轮到**自定义 Reducer** 登场了：**Reducer 完全可以是你自己写的一个普通 Python 函数 `def merge(left, right): ...`**，只要你把合并规则写明确（按什么键去重、保留谁、按什么规则排序），无论两路谁先跑完、谁后跑完，最终合并出来的结果都一致。下面这个例子直接实跑验证“调换左右顺序结果相同”：

```python
from typing import TypedDict, Annotated
from operator import add
import operator

def merge_evidence(left: list[str], right: list[str]) -> list[str]:
    # 合并规则：把两批证据合在一起，去重（集合相同语义），再按字典序排序保证确定性输出
    # 生产里如果 evidence 是 dict（含 doc_id / chunk_id），用 (doc_id, chunk_id) 做去重键即可
    return sorted(set(left) | set(right))

class EvidenceState(TypedDict):
    evidence: Annotated[list[str], merge_evidence]

# 模拟 LangGraph 调用 reducer 的过程：初始 evidence 为 []，两路分别提交增量
r1 = merge_evidence([], ["F2"])
r2 = merge_evidence(r1, ["F2", "F3"])

# 调换两路提交的先后顺序（模拟并行分支完成顺序相反）：
s1 = merge_evidence([], ["F2", "F3"])
s2 = merge_evidence(s1, ["F2"])

print("顺序 A→B 合并结果：", r2)
print("顺序 B→A 合并结果：", s2)
assert r2 == s2 == ["F2", "F3"], "去重且排序后两种顺序结果完全一致"
print("结论：自定义幂等 + 交换律的 reducer 能保证并行合并不受完成顺序影响。")
```

最后那两行断言点出了设计自定义 reducer 的黄金标准：**尽量让 `merge(left, right)` 满足结合律、交换律和幂等性（`merge(a, a) = a`）**——满足这三条，并行分支不管怎么交错、甚至节点重试多提交了一次，合并结果都不会乱。如果 reducer 用的是简单 `operator.add` 拼接（字符串或列表相加不满足幂等性），就要小心节点重试时重复追加，所以列表去重场景优先用上面这种自定义集合合并函数。

### 原理推演 · 两个节点都写 evidence，最后该留下什么？

分支 A 找到 F2，分支 B 找到 F3 和同一份 F2。若把 evidence 当成普通单值状态，同时写入可能产生更新冲突。直接拼接又会得到重复引用。先按文档、版本和片段号定义同一性，合并时保留两路来源，再按明确的排序规则输出。调换两支完成顺序，得到的证据集合和展示顺序应符合相同约定。

## 第 5 步 · 并行扇出与汇合——为什么合流节点只跑一次？

回到引子第 1 个痛点：“查制度”和“查历史相似工单”同时查。在 LangGraph 里怎么画并行？

**扇出（Fan-out）**：从上游节点（比如 `START`）画两条普通边，分别指向 `search_policy` 和 `search_tickets` 两个节点。LangGraph 看到同一个源节点连出了两条边，会把这两个目标节点放进**同一个“超步（super-step）”**里并行调度（对同步节点用线程执行器并发跑，对 async 节点用 `asyncio` 并发跑）。

**汇合（Fan-in）**：把 `search_policy` 和 `search_tickets` **都各画一条边指向同一个下游节点 `merge`**。LangGraph 执行引擎在每个超步里会等**这个超步内所有并行分支都跑完、各自的状态更新经 reducer 合并完后，再推进到下一个超步**。所以当前面两条并行边都汇入 `merge` 时，在普通无循环 DAG 里 `merge` **只会在两路都到齐后执行一次**（而不是 `search_policy` 一完就跑一次、`search_tickets` 完又跑一次！）。如果 `merge` 还有第三条来自更早节点的入边，引擎按入边依赖计划决定何时触发——复杂拓扑下最稳妥的原则是让汇合节点**只依赖你期望它等待的那几条边**。

亲手用计时和调用次数验证这个行为：

```python
import time
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END

# 用自定义 list 拼接 reducer 存执行轨迹
class FanState(TypedDict):
    policy_ev: Annotated[list[str], operator.add]
    ticket_ev: Annotated[list[str], operator.add]
    log: Annotated[list[str], operator.add]

calls = []

def search_policy(state: FanState):
    time.sleep(0.06)                        # 60ms 完成
    return {"policy_ev": ["制度F2"], "log": ["policy_done"]}

def search_tickets(state: FanState):
    time.sleep(0.12)                        # 120ms 完成
    return {"ticket_ev": ["工单F9"], "log": ["tickets_done"]}

def merge(state: FanState):
    calls.append("merge_ran")               # 记录 merge 被执行了几次
    return {"log": ["merge_done"]}

t0 = time.perf_counter()
g = (StateGraph(FanState)
     .add_node("search_policy", search_policy)
     .add_node("search_tickets", search_tickets)
     .add_node("merge", merge)
     .add_edge(START, "search_policy")
     .add_edge(START, "search_tickets")
     .add_edge("search_policy", "merge")
     .add_edge("search_tickets", "merge")
     .add_edge("merge", END)
     .compile())

out = g.invoke({"policy_ev": [], "ticket_ev": [], "log": []})
dt = time.perf_counter() - t0
print(f"总耗时：{dt:.3f} 秒（两路并行，接近较慢一路的 0.12s 而非相加的 0.18s）")
print("merge 执行次数：", len(calls), "（期望恰好 1 次）")
print("最终合并的 policy_ev 与 ticket_ev：", out["policy_ev"], out["ticket_ev"], "| 执行顺序：", out["log"])
```

跑完结果：总耗时约 0.12 秒、`merge` 只执行了 1 次，而且合并后的 state 里 `policy_ev` 和 `ticket_ev` 两路数据都在——这靠的就是“超步屏障 + 字段 reducer 合并”两件事配合。最后提醒一个构图约束：普通 DAG 的汇合依赖不能自相矛盾——比如节点 A 依赖汇合点 M 的输出（`M → A`），同时你又规定 A 跑完才能到 M（`A → M`）——**同一条必经路径上互相等待就构成了死锁环**；如果确实要让 M 回到 A，必须走带条件出口的回边（循环模式）而不是把它当普通扇出汇合。此外扇出并行分支不能都写没有 reducer 的覆盖型字段，否则并行写同字段在 LangGraph 里会直接报 `InvalidUpdateError` 或出现覆盖。

### 案例推演 · 先自己预测结果，再看演示

把两条箭头都指向合并节点。它起初有两个未完成的前置任务，第一个结束减到 1，第二个结束才变成 0。理想情况下等待约 120 毫秒。若规定查制度又必须等合并完成，就没有办法按这个顺序排完。这里验证的是无环任务计划，带退出条件的 Agent 循环另作处理。

## 第 6 步 · ToolNode 与 ReAct——把上一课手写的工具循环变成标准组件

前面讲了状态、边、reducer，现在把它们用到 AI Agent 最经典的模式上：**ReAct Agent（模型 ↔ 工具 循环）**。上一课我们手写过“模型返回 tool_calls → 执行工具 → 把 ToolMessage 塞回 messages → 再调模型”的循环，在 LangGraph 里这三件事分别是：

1. **模型节点**：调用 LLM，把返回的 `AIMessage` 放进 `{"messages": [ai_message]}` 返回——因为 `messages` 字段挂了 `add_messages` reducer，这条新消息会被追加到消息列表末尾。
2. **ToolNode**（`from langgraph.prebuilt import ToolNode`）：一个现成的节点对象，接收你的工具列表（用 `@tool` 装饰的函数，或 `StructuredTool`）。它会自动看 state 里最后一条消息是不是带有 `tool_calls` 的 `AIMessage`；如果是，就解析每个 `tool_call` 的名字和参数，调用对应函数（自动捕获工具抛出的普通异常并包装成错误 `ToolMessage` 回传，防止单次工具失败把整张图崩掉），然后把所有 `ToolMessage` 作为 `{"messages": [...]}` 返回——同样被 `add_messages` 追加进历史，且每条 `ToolMessage` 都自带正确的 `tool_call_id`。
3. **`tools_condition`（`from langgraph.prebuilt import tools_condition`）**：一个现成的路由函数，检查最后一条 `AIMessage` 有没有 `tool_calls`——有则返回 `"tools"`（去 `ToolNode` 执行工具，执行完再无条件画一条边回模型节点，形成循环），没有则返回 `END`（模型输出了纯文本最终答案，结束）。

把这三件套连起来就是标准的 ReAct 图：`START → model → (有工具调用? tools : END)`，`tools → model`。模型回 `model` 时又能看到刚才工具返回的所有 `ToolMessage`，于是知道该不该再调下一个工具或给出答案。

我们用离线假模型 + 真实 `ToolNode` 跑通这张图（不花一分钱 API 费，但执行的是真 `ToolNode` 节点逻辑和 reducer）：

```python
from typing import TypedDict, Annotated
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

@tool
def lookup_policy(topic: str) -> str:
    '''查询制度标准，参数 topic 为制度主题。'''
    return f"{topic} 的制度上限是每月 800 元（出处 F2）"

@tool
def add_numbers(a: int, b: int) -> int:
    '''计算两个整数之和。'''
    return a + b

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]

tools = [lookup_policy, add_numbers]

def fake_model_node(state: AgentState):
    # 用一个脚本化模型模拟两轮决策，替代真实 ChatModel（接真实模型时把这里换成 llm.bind_tools(tools)(state["messages"])）
    last = state["messages"][-1]
    if not any(isinstance(m, type(last)) and getattr(m, "type", "") == "tool" for m in state["messages"]):
        # 第一轮：模型发起一次工具调用（tool_call 里的 id 后续由 ToolNode 配对回 ToolMessage）
        ai = AIMessage(
            content="我先查一下制度标准。",
            tool_calls=[{"name": "lookup_policy", "args": {"topic": "VPN"}, "id": "tc_1", "type": "tool_call"}],
        )
        return {"messages": [ai]}
    # 第二轮：历史里已有 ToolMessage，模型汇总给出最终文本
    tool_text = [m.content for m in state["messages"] if m.type == "tool"][-1]
    return {"messages": [AIMessage(content=f"查到制度如下，所以答案是：{tool_text}")]}

graph = (StateGraph(AgentState)
         .add_node("model", fake_model_node)
         .add_node("tools", ToolNode(tools))
         .add_edge(START, "model")
         .add_conditional_edges("model", tools_condition, {"tools": "tools", END: END})
         .add_edge("tools", "model")            # 工具执行完回模型节点
         .compile())

result = graph.invoke({"messages": [HumanMessage(content="VPN 报销上限多少？")]})
for m in result["messages"]:
    print(f"[{m.type}] id配对={getattr(m, 'tool_call_id', '-')} 内容={m.content}")
```

这段代码的精髓在于你一行“循环”都没写——**循环藏在 `tools → model` 这条回边和 `tools_condition` 条件路由里**，而消息追加与 `tool_call_id` 配对全交给了 `add_messages` 和 `ToolNode`。接真实模型时只需把 `fake_model_node` 换成真正的 `llm_with_tools.invoke(state["messages"])`（其中 `llm_with_tools = chat_model.bind_tools(tools)`）。

另外补充一句工程选型：如果你的需求恰好就是标准 ReAct（模型 ↔ 工具循环，最多加个简单系统提示和检查点），LangChain 1.x 官方直接提供了 **`from langchain.agents import create_agent`**（替换旧版 `create_react_agent` 导入路径，本仓库勘误层也特别提示了版本锁定为 `langgraph==1.2.20`），它内部就是帮你把上面这个标准图编译好。而当你的流程超出标准 ReAct（比如先检索→评估→条件改写→再检索，或者人工审批后才进工具节点），再显式手写 `StateGraph` 搭你自己的节点和边，控制权更精确。

## 第 7 步 · 真正的大招——持久化 Checkpointer 与 `interrupt` 中断恢复

现在解决引子里最难、也是手写 `while` 循环几乎写不出来的需求：

> 客服流程跑到“创建工单”前必须停下来等人审批。审核员第二天上午才上班点“同意”。中间隔了 16 个小时，服务器晚上还重启过一次。第二天点“同意”时，流程要从“创建工单”这一步**原地接着跑**，前面查好的制度证据、已经发给模型的消息历史全都在，**而且前面执行过的节点不会被重新执行一遍**（总不能恢复时又把查制度查一遍、甚至把已经执行了一半的副作用做两次）。

LangGraph 把这件事做成了两个配合使用的核心机制：**Checkpointer（状态检查点存储器）** 和 **`interrupt()`（中断原语）**。

### Checkpointer：给每个 `thread_id` 存一条时间线

普通 Python 变量存在内存里，进程一关就没了；`MemorySaver` 存在内存里但**跨多次 `invoke` 调用之间保留**；生产里换持久化到数据库的实现（`SqliteSaver` 写本地 SQLite 文件、`PostgresSaver` 写 PostgreSQL，注意首次使用要调用一次对应的 `.setup()` 建表）——图每执行完一个超步（或在节点中断点），引擎就会把当前完整 state（以及任务队列位置等内部执行现场）以**检查点（checkpoint）**的形式保存下来。

要让引擎知道“这次调用对应哪条任务线程的状态”，你在调用时必须传一个配置字典，里面带一个 **`thread_id`**：

`config = {"configurable": {"thread_id": "工单-12345"} }`

以后只要用**同一个 `thread_id`** 再次 `invoke`，LangGraph 就会自动从 checkpointer 里捞出这个 `thread_id` 上次保存的现场接着跑；不同 `thread_id`（比如两个不同客服的不同工单）彼此完全隔离。

### `interrupt(payload)`：把流程停在这一行，像 `input()` 但跨天跨重启

以前学过 Python 的 `input("请审批")` 能暂停程序等人输入，但那个暂停一旦进程退出就死了，而且不能序列化。LangGraph 1.x 的 `interrupt(value)`（从 `langgraph.types` 导入）是**为图执行专门设计的中断点**：

- 在节点函数里执行到 `ans = interrupt({"prompt": "确认创建工单？", "order": ...})` 时，LangGraph 不会傻等在原地——它会**立刻保存当前状态检查点，中断整个图调用并返回**，把中断信息放在返回结果的 `__interrupt__` 字段里。你的 Web 服务可以把任务状态设为“等待审批”存库，HTTP 请求正常返回，不占线程不耗内存；进程就算重启了也无所谓，因为状态已经存进 checkpointer 了。
- 第二天审核员点了按钮，后端收到决定（比如 `"同意"` 或 `{"decision": "approve", "note": "预算内"}`），你调用 **`graph.invoke(Command(resume=...), config=config)`**（`Command` 从 `langgraph.types` 导入）。
- 这时引擎从该 `thread_id` 的检查点恢复，**重新进入被中断的那个节点函数从头执行，但执行到同一个 `interrupt(...)` 那一行时，它不再抛新中断，而是直接返回你在 `Command(resume=...)` 里传进来的那个值给变量 `ans`**！于是 `ans` 拿到了 `"同意"`，函数从 `interrupt` 这行继续往下走完，后续节点接着执行。

**这里有一个极其重要的实现细节（90% 的人第一次用都会在这踩坑）**：因为恢复时 LangGraph 会**重新运行该中断节点函数的开头部分**，所以节点里写在 `interrupt()` **之前**的代码（如果有副作用，比如发邮件、写库、调外部接口）在恢复时**会再执行一次**！所以工程铁律是：

> **把副作用代码写在 `interrupt()` 之后（确认拿到 resume 值后再执行），写在 `interrupt()` 之前的只能是纯读取/无副作用的准备逻辑。** 如果必须在 `interrupt` 前写不可重复的操作，把它拆成独立的上游节点，依靠检查点“已完成节点不重跑”来避免重复副作用。

下面这段代码在本机真实运行了这个“跨调用中断 → 修改审批意见恢复 → 只执行一次建单副作用”的完整流程（演示用 `MemorySaver`，同一进程多次 invoke；换成 `SqliteSaver` 即可跨进程重启）：

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

class TicketState(TypedDict):
    question: str
    evidence: str
    approved: str
    ticket_id: str

executed_side_effects = []          # 模拟外部世界被改动的次数（用于验证副作用没有重复执行）

def retrieve(state: TicketState):
    # 纯查询节点：只跑一次
    return {"evidence": "制度 F2：VPN 报销上限 800 元/月"}

def approval_gate(state: TicketState):
    # 纯准备值（无副作用）放在 interrupt 之前没问题；恢复时节点从这里重跑一遍也只是算出同一个字符串
    summary = f"基于 {state['evidence']} 准备建单"
    decision = interrupt({"message": "是否批准创建工单？", "plan": summary})
    # interrupt 返回的值 = 下次 Command(resume=...) 传进来的值！
    if decision != "approve":
        return {"approved": f"rejected:{decision}"}
    # 副作用放在 interrupt 之后：只有拿到批准恢复时才执行，且只执行这一次
    executed_side_effects.append("已调用建单接口")
    return {"approved": "approved", "ticket_id": "T-20261225-001"}

def finish(state: TicketState):
    if state["ticket_id"]:
        return {}
    return {"ticket_id": ""}

g = (StateGraph(TicketState)
     .add_node("retrieve", retrieve)
     .add_node("approval_gate", approval_gate)
     .add_edge(START, "retrieve")
     .add_edge("retrieve", "approval_gate")
     .add_edge("approval_gate", END)
     .compile(checkpointer=MemorySaver()))

cfg = {"configurable": {"thread_id": "ticket-001"}}     # 1. 每个任务一个固定 thread_id

# 第一次调用：跑到 interrupt 自动暂停返回，不执行建单副作用
r1 = g.invoke({"question": "VPN 异常", "evidence": "", "approved": "", "ticket_id": ""}, cfg)
print("第一次返回是否含中断信息：", "__interrupt__" in r1)
print("  中断里给审批人看的内容：", r1["__interrupt__"][0].value)
print("  当前已执行的外部副作用列表（应为空）：", executed_side_effects)
print("  已通过 get_state 查看暂停现场 evidence：", g.get_state(cfg).values["evidence"])

# 第二天审核员点了「同意」：用同一个 thread_id + Command(resume=...) 恢复
r2 = g.invoke(Command(resume="approve"), cfg)
print("第二次恢复后 ticket_id：", r2["ticket_id"], "| approved：", r2["approved"])
print("最终外部副作用列表（恰好 1 次建单，没有重复）：", executed_side_effects)

# 对照：另一条任务 thread_id 被审批拒绝，不会建单，各任务互不干扰
cfg_other = {"configurable": {"thread_id": "ticket-002"}}
g.invoke({"question": "其他问题", "evidence": "", "approved": "", "ticket_id": ""}, cfg_other)
r3 = g.invoke(Command(resume="reject"), cfg_other)
print("另一条任务被拒绝后 approved =", r3["approved"], "ticket_id =", repr(r3["ticket_id"]), "| 全局副作用仍只有 1 次：", executed_side_effects)
```

跑一次这段代码，你对 LangGraph 的理解就超过了大多数只跑过 Hello World 的人：你亲眼看到了 `thread_id` 隔离、状态暂停保存、`Command(resume=...)` 把值送回 `interrupt` 返回值、以及“副作用放 `interrupt` 之后所以恢复时不重跑”的完整闭环。

最后补充两点生产注意事项：一是**`MemorySaver` 只适合学习和单元测试**，进程退出状态就没了；跨重启恢复要换 `SqliteSaver`（单实例本地磁盘够用）或 `PostgresSaver`（多实例共享同一个数据库，多台 Web 服务器上任何一台都能接到审批回调恢复同一条线程——注意多实例部署时建表 `.setup()` 初始化一次，以及高并发下对同一 `thread_id` 的恢复请求要做串行化/幂等控制，别让两个并发点击同时恢复同一条线程）。二是如果一张图跑很久，想回看历史每一步状态快照，可以用 `graph.get_state_history(cfg)` 列出时间线上的所有 checkpoint，做“时间旅行（time travel）”调试（从某个历史 checkpoint 修改状态重新分叉运行）。

## 主线小结 · 把五种常见 Agent 模式映射成图，并知道何时别用图

上一课或前面几课提到过常见的工作流模式，在 LangGraph 里它们都有非常工整的一一对应（理解这张映射表，你就不用在背 5 套不同框架模板之间晕头转向）：

| 模式 | 在 LangGraph 里怎么画 | 什么时候用 |
|---|---|---|
| 提示链（Prompt Chaining） | 固定线性边：`A → B → C`（每步可以是模型调用或代码加工） | 步骤固定明确的写作/翻译流水线 |
| 路由（Routing） | 一个分类节点 + 条件边 `add_conditional_edges` 分发到不同专家子图/分支 | 客服意图分流（查账/退款/技术故障走不同流程） |
| 并行化（Parallelization） | 扇出多条边 → 各分支写带 reducer 的字段 → 共同汇入 `merge` 节点 | 引子里的多路并发检索、投票评审 |
| 编排者-工作者（Orchestrator-Workers） | 编排者节点生成任务清单 → 用 `Send`（条件边返回 `Send(node, state)` 列表做动态扇出）动态派给多个工作节点 → reducer 收拢结果 | 事先不知道要分几个子任务的调研报告（查 3 家还是 10 家公司动态决定并行数） |
| 评估者-优化器（Evaluator-Optimizer） | 生成节点 → 评估节点 → 条件边：达标去 END，不达标回生成节点（回边 + 次数上限） | 代码生成跑测试不过自动修、文案按反馈打磨 |

什么时候**继续用手写 Python 循环**，什么时候上 LangGraph？给你一条简单的判断线：

- 任务是一条清晰的线性/简单工具循环，不需要跨天暂停、不需要复杂并行状态合并、团队想用最少的依赖把逻辑看明白 → **手写有界循环更透明、更好调**（第 63 课练的就是这个内功，有了它你看任何框架都不玄）。
- 流程里有审批中断恢复、多分支并行汇合与状态归并、多 Agent 交接、持久化回放与审计需求，或者图结构要经常改给多人协作维护 → **上 LangGraph**，把状态机交给成熟引擎，自己专注写节点函数和 reducer。

**三条必须带走的话：**

1. **节点就是返回局部更新字典的普通函数，边负责路由**：条件边做分支，`add_conditional_edges` 指向回上游形成循环（回边必须自己写退出条件，`recursion_limit` 只是最后保险丝）。
2. **多分支写同一字段必须配好 Reducer**：默认覆盖、列表累加用 `operator.add`、消息用 `add_messages`；多路证据去重与确定性排序写自定义 reducer（满足交换/幂等最稳）；并行扇出在超步后汇合，汇合节点在无环普通依赖下只跑一次。
3. **跨天恢复靠 Checkpointer + `thread_id` + `interrupt` / `Command(resume=...)`**：中断点暂停保存现场，resume 值作为 `interrupt()` 的返回值回到原节点；副作用代码放在 `interrupt()` **之后**执行以免恢复时重复跑，`thread_id` 级并发恢复也要做幂等串行控制。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 核心进阶 · Planning 与任务执行：从线性循环到可恢复的 DAG

简单 Agent 是“想一步、调一个工具、再想一步”的线性循环；企业任务往往是多步、有依赖、可并行、可能失败、可能等待人工审批、可能跑几小时。Planning 要解决的不是“让模型写一份漂亮计划”，而是把计划变成**可执行、可重试、可恢复、可验证**的任务图。

#### 四种常见 Planning 模式

| 模式 | 做法 | 适用 | 风险 |
| --- | --- | --- | --- |
| ReAct | Thought → Action → Observation 循环，边想边做 | 探索型、步骤不确定 | 容易绕圈、上下文膨胀、缺少全局计划 |
| Planner–Executor | 先由强模型生成步骤计划，再由执行器逐步执行；执行中可回填结果 | 多步任务、需要进度展示 | 计划质量依赖模型；计划与执行脱节 |
| 动态任务分解 | 执行中根据中间结果继续拆子任务 | 开放型研究/排障 | 任务树爆炸、预算失控 |
| DAG 编排 | 显式任务节点与依赖边，按拓扑层执行，可并行/重试/重规划 | 企业流程、可审计、可恢复 | 需要定义依赖、处理失败与环、动态变更复杂 |

**推荐主线**：用 ReAct 做单步决策，用 Planner–Executor 产出结构化计划，把计划落成 DAG；执行器负责调度、重试、预算、检查点与人工审批，模型只在节点内做判断。

#### 把计划落成 DAG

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

#### 失败处理：重试、重规划、降级与暂停

- **可重试错误**：超时、429、5xx、临时网络错误 → 指数退避 + 抖动，受重试预算限制。
- **不可重试错误**：参数错、权限拒绝、输出 Schema 不合法 → 不重试，回写错误让上层修正或终止。
- **重规划（Replan）**：某节点失败后，用错误信息与当前结果生成替代任务（如换检索源、缩小查询、转人工）。重规划应**保持任务 id 或显式更新下游依赖**，否则 DAG 断裂；限制重规划次数，防止无限循环。
- **降级**：主模型不可用切备用模型/缓存结果/返回 `unavailable` 而非编造。
- **暂停与恢复**：等待人工审批或外部回调时，把状态写 checkpoint 并退出，不占着 worker 阻塞；审批到达后带 `completed` 恢复执行。恢复时要重新校验权限与审批是否仍有效。
- **自我检查/结果验证**：节点输出用 Schema/规则校验；关键结论要求引用证据；最终答案前做一次 verifier（规则或第二个模型）检查是否满足约束；验证失败回到修复/重规划，而不是直接交付。

#### 并行、依赖与成本的权衡

- 独立检索/工具调用并行能显著降延迟，但会放大瞬时 QPS 与 token 消耗；要配合并发上限、限流与预算。
- 有依赖的任务必须串行；不要把“需要前一步结果”的调用硬并行，否则只能拿到空参数。
- 并行结果合并要确定性排序（按任务 id 或计划顺序），避免输出随机漂移影响缓存与评测。
- 长任务用队列/worker 异步执行，前端轮询或 SSE 推送进度；请求线程不阻塞等待。

#### 实验：PlanExecutor

```bash
python -m examples.agent_runtime_lab
python -m unittest tests.test_agent_runtime_lab -v
```

`examples/agent_runtime_lab.py` 提供：

- `plan_layers(tasks)`：按依赖分层；有环或缺失依赖抛 `ValueError`。
- `PlanExecutor(tasks, max_retries, replan)`：按层执行；单节点失败按 `max_retries` 重试；仍失败可调用 `replan(tid, error, results)` 替换任务；节点返回 `{"pause": True}` 时暂停并保留 `results`，恢复时 `run(completed=first["results"])` 跳过已完成节点。
- 测试覆盖：分层 `[["a","b"],["c"]]`、环检测、重试成功、失败后重规划保持 id、暂停后恢复、结果只算一次。

**动手改一改**：给 `PlanExecutor` 加“全局最大重规划次数”，超过就返回失败；再加“并行执行同层任务”的线程池实现，并写测试验证结果确定性与异常传播。

#### 闭卷自测

1. ReAct、Planner–Executor、DAG 编排分别解决什么问题？为什么企业任务常需要三者结合？
2. 任务失败后，什么错误可以重试、什么不能？重规划时为什么要注意任务 id 与下游依赖？
3. 暂停等待审批时应该怎么保存状态？恢复时除了跳过已完成节点还要校验什么？
4. 并行执行同层任务会带来哪些新风险？如何控制？
5. 如何验证 Agent 的最终结果？为什么“模型说完成了”不算验证？

##### 自测参考

1. ReAct 适合单步探索与动态决策；Planner–Executor 适合需要全局步骤与进度展示的多步任务；DAG 提供依赖、并行、重试、恢复与审计。企业任务用 Planner 产出 DAG，节点内用 ReAct/工具，执行器负责调度与检查点。
2. 超时/429/5xx/临时网络错误可重试（受预算限制）；参数错、权限拒绝、Schema 非法不可重试。重规划替换节点时要保持 id 或更新下游 deps，否则下游永远等不到依赖；还要限制重规划次数防循环。
3. 把已完成结果、当前节点、待审批信息、预算/trace 写入 checkpoint 并释放 worker；恢复时跳过已完成节点，重新校验审批是否有效、权限是否变化、外部副作用是否已发生（幂等键）。
4. 瞬时 QPS/token 放大、共享状态竞态、结果顺序不确定、单节点异常影响同层。用并发上限、限流、不可变结果与确定性排序、异常隔离与超时控制。
5. 用 Schema/规则/引用证据/数据库最终状态验证，而不是相信模型自述；关键写操作要查业务表是否真的写对、是否重复写、是否越权。

### 补充讲义与独立加练（每张卡只补一个正文没展开的点）

主线步骤已经用新的例子把核心概念讲过一遍，这里不再整课重复。下面每张卡上方都写了“这张卡比正文多讲了什么”，需要哪个主题再展开哪张，不必按顺序通读。

**补充讲义 · LangChain 与 LangGraph 分别解决什么问题**

从“换模型时少改接入代码”和“换流程时看清步骤走向”两个维度区分 LangChain 与 LangGraph 的职责，避免初学者因为包名相似把它们混为一谈。

<details>
<summary>展开原课对照小节 · LangChain 与 LangGraph 分别解决什么问题</summary>

沿用第 63 课的工具循环。第一步把消息交给模型，第二步读取它提出的动作，第三步把经过校验的结果送回。这里有两件可以分开演进的事。换模型时，希望尽量少改消息和工具的接入代码。换流程时，希望一眼看出接下来执行哪个步骤、需要保存哪些数据。

LangChain 提供模型、工具等接入抽象，也提供更高层的 Agent 接口。LangGraph 让你显式描述状态、节点和边，适合需要自行控制分支、暂停和恢复的流程。两者可以配合使用。若只是一次查询接一次摘要，先把两个函数串起来，等出现具体的调度需求再增加抽象。

</details>

**补充讲义 · 把循环画成一张可以暂停的图**

在纸上画“读取申请 → 核对证据 → 等待批准 → 提交工单”四节点图的小练习，并解释内存检查点为什么能跨进程恢复、为什么数据库仍要防重复建单。

<details>
<summary>展开原课对照小节 · 把循环画成一张可以暂停的图</summary>

在纸上画四个节点，分别是读取申请、核对证据、等待批准、提交工单。证据不足就退回补充信息，收到拒绝就结束。把节点之间要带走的申请编号、证据版本和批准状态写在箭头旁，这些就是需要明确保存的状态。

现在设审批要等到明天。普通函数调用的局部变量会随进程结束而消失。若配置持久化检查点，流程可以按任务标识找回保存的状态，接收批准后继续。是否能跨进程恢复取决于保存介质，内存里的记录无法跨重启保留。

图能帮助你描述恢复位置，业务数据库仍要防止重复建单。第 65 课会让同一份申请重放两次，验证这两层各自承担了什么责任。

</details>

**补充讲义 · 安装**

LangGraph 本课所需的 pip 依赖安装命令。

<details>
<summary>展开原课对照小节 · 安装</summary>

```bash
pip install langgraph langchain-anthropic langchain-core
export ANTHROPIC_API_KEY=...
```

</details>

**补充讲义 · Hello Graph（最小例子）**

最小可运行的 `StateGraph` 完整脚本（定义 `TypedDict` 状态、写节点函数、加边、编译、`invoke`），复制到本地即可跑出 `{'text': 'HELLO'}`。

<details>
<summary>展开原课对照小节 · Hello Graph（最小例子）</summary>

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

</details>

**补充讲义 · 核心三概念**

把 `State`（共享字典）、`Node`（只返回部分更新的普通函数）、`Edge`（固定边、条件边、`START`/`END`）拆开各给了一段短代码，适合查这三个概念的精确定义。

<details>
<summary>展开原课对照小节 · 核心三概念</summary>

**State（状态）**


**整张图共享的字典**，每个节点读它、写它。

```python
class State(TypedDict):
    messages: list
    user_name: str
    step_count: int
```


**Node（节点）**


**普通 Python 函数**：吃 state，吐 state 的 *部分更新*。

```python
def my_node(state: State) -> dict:
    return {"step_count": state["step_count"] + 1}
```

返回的字典会**合并**进 state。


**Edge（边）**


- `add_edge(A, B)`：A 完成后必走 B
- `add_conditional_edges(A, fn)`：fn 看 state 决定下一步
- `START` / `END`：内置起止节点

</details>

**补充讲义 · 6 步构建 StateGraph**

把“定义 State → 建 graph → add_node → add_edge → compile → invoke/stream”浓缩成一段 6 步注释模板，写新图时照着填空即可。

<details>
<summary>展开原课对照小节 · 6 步构建 StateGraph</summary>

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

</details>

**补充加练 · 实例 1：多节点顺序**

实例 1：顺序执行的多节点图（生成文章大纲 → 写正文 → 润色），演示一个节点的输出字段怎样成为下一个节点的输入。

<details>
<summary>展开原课对照小节 · 实例 1：多节点顺序</summary>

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

</details>

**补充加练 · 实例 2：条件分支**

实例 2：带客服分类的条件分支图（`classify` 判断退款/技术/FAQ，`route` 返回字符串决定走哪条边），练条件边路由的最小完整例子。

<details>
<summary>展开原课对照小节 · 实例 2：条件分支</summary>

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

</details>

**补充加练 · 实例 3：循环（条件边回到自己）**

实例 3：条件边回到自身形成循环的计数器小图（跑满 5 次后走到 `END`），帮助理解图循环与终止条件设计。

<details>
<summary>展开原课对照小节 · 实例 3：循环（条件边回到自己）</summary>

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

</details>

**补充讲义 · Reducer：状态合并策略**

`Reducer` 合并策略的最小示例：默认字段直接覆盖，用 `Annotated[list, add_messages]` 让消息列表追加并按 id 去重、用 `Annotated[int, add]` 做累加。

<details>
<summary>展开原课对照小节 · Reducer：状态合并策略</summary>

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

</details>

**补充讲义 · ToolNode：把工具列表变节点**

不用预制模板、手动把 `ToolNode` 和 `call_llm` 节点连成 ReAct 循环图的完整代码，并带你追踪“工具持续失败时流程从哪里退出”。

<details>
<summary>展开原课对照小节 · ToolNode：把工具列表变节点</summary>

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

</details>

**补充加练 · 本课实战：用 LangGraph 重写 第 62 课 的 5 模式**

把上一课（Agent 5 模式）用 LangGraph 重写的图结构对照表：Prompt Chaining、Routing、Parallelization、Orchestrator-Workers（`Send` API）与 Evaluator-Optimizer 各自对应什么边结构。

<details>
<summary>展开原课对照小节 · 本课实战：用 LangGraph 重写 第 62 课 的 5 模式</summary>

写 5 个 .py 文件，每个一张图：

| 模式 | 图结构提示 |
|---|---|
| Prompt Chaining | `START → outline → write → polish → END` |
| Routing | `START → classify → 条件边 → faq/tech/refund → END` |
| Parallelization | START 后三条边并行到三个翻译节点，再汇合到 merge |
| Orchestrator-Workers | orchestrator 用 `Send` API 派 N 个 worker，再 reducer 汇合（第 65 课 详细讲）|
| Evaluator-Optimizer | `gen → eval`，eval 条件边：PASS→END，FAIL→gen |

跑通后对比 第 62 课 纯 SDK 版本的代码量和清晰度。

</details>

<details>
<summary>速查 · ReAct Agent 模板（用到再查）</summary>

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

</details>

<details>
<summary>速查 · 参考（用到再查）</summary>

- LangGraph 官方文档 (langchain-ai.github.io/langgraph)
- LangGraph 教程 · *Build a chatbot*
- LangGraph 源码 · `prebuilt/chat_agent_executor.py`
- 本路线 第 62 课 / 第 63 课

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 上一周你手写了 mini-agent，知道**循环**长什么样。这一周用 LangGraph 把"循环"变成"图"。

</details>

## 项目练习 · V0.9 Agent、Memory 与任务规划

- **目标**：有界 Agent 循环、长期记忆、DAG 任务规划与重试。
- **不变量**：循环有步数/墙钟/token/重复/连续错误五类终止；记忆写入门禁/冲突/租户隔离；DAG 无环、可重试、可暂停。
- **实现**：参考 `examples/principles_lab.py` 的 `run_bounded_loop`、`examples/agent_runtime_lab.py` 的 `MemoryStore`、`PlanExecutor`；模型输出动作哈希检测重复；上下文压缩保留系统指令与关键证据。
- **验收**：循环不会无限跑；工具错误回写后 handoff；记忆冲突不覆盖；DAG 失败重规划/暂停恢复测试通过。
- **故障分析**：重复同一工具调用导致死循环；记忆写入被文档注入污染；重规划不更新依赖导致任务永远等不到。
- **练习**：给 `MemoryStore` 加“按重要性/时间衰减检索”，用 `memory_impact` 做 A/B。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · State 和 reducer**

为什么 `messages: list` 和 `messages: Annotated[list, add_messages]` 行为不同？

**自测 2 · 图是怎么跑起来的**

一个图节点返回新的 `messages`，另一个并行分支也返回 `messages`，最终状态由谁决定？条件边返回的又是什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. State 和 reducer**

- 直觉：节点读写共享 State；字段默认被新值覆盖，加了 reducer（如 add_messages）才会追加或合并。
- 卡点：messages 不加 reducer，多节点更新后消息被覆盖丢失；add_messages 还会按 id 去重。

**2. 图是怎么跑起来的**

- 直觉：节点是函数，边决定下一步，条件边根据 State 返回下一节点名；循环就是条件边指回前面节点。
- 卡点：把 LangGraph 当成新模型；它只是状态机式的编排框架，模型调用发生在节点内部。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- LangGraph 用**图**建模 Agent：State（共享状态，通常含 messages 与自定义字段）、Node（读写状态的函数）、Edge（固定边与条件边 `add_conditional_edges`）、Checkpointer（每步持久化状态用于恢复/人工审批）。
- 节点函数接收 state 返回状态更新（部分字段），不要原地修改共享可变状态；循环通过条件边回到某节点实现，必须有终止条件防止无限循环。
- 图的价值在于显式状态与可恢复执行：把“在哪一步、等什么、已完成什么”变成可检查的状态，而不是藏在一个 while 循环的局部变量里。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] Hello Graph 能跑
- [ ] 能讲清 State / Node / Edge
- [ ] 条件边、循环都写过
- [ ] 知道 reducer 怎么用，`add_messages` 用过
- [ ] `create_react_agent` 跑通
- [ ] 自己画的 ToolNode + LLM 图跑通
- [ ] 5 模式 LangGraph 版全部跑通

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

要点：对无环任务图，拓扑排序的判环先于 `asyncio.gather` 发生——如果执行到一半才发现环，前面的节点可能已经产生了副作用。LangGraph 的 `compile()` 会校验节点与边的结构是否合法，但它允许图中存在环（Agent 循环正是靠环），并不替你做拓扑判环。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_agent_runtime_lab.PlanningTest -v
```

---

原作者 Karovia · [W03-LangGraph入门](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W03-LangGraph%E5%85%A5%E9%97%A8.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./63-手写有界Agent循环.md)　·　[主线目录](./index.md)　·　[下一课 · 65 LangGraph 持久化与审批恢复 →](./65-LangGraph持久化与审批恢复.md)
