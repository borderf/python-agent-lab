# 65 LangGraph 持久化与审批恢复

> Agent、工具与可靠执行　·　主课　·　本课焦点：从崩溃窗口推导幂等需求　·　含验收约 4.5 小时

## 引子 · 员工已经收到工单号，流程却显示还没完成。

设工单刚写入数据库，程序就在保存下一份检查点前退出。恢复时图只看见旧进度，业务库却已经有了一条成功记录。

**学到什么程度**　必须能解释恢复后哪些代码会重跑、哪些批准仍有效、哪些副作用需要去重。框架存储细节可后学。

## 第 1 步 · 谁记得工作流走到了哪里

用两张纸分别扮演图的存储和业务库。第一张写“下一步建单”，第二张写“R7 已创建”。模拟断电后只把第一张给恢复程序看。它将选择哪个节点？

**恢复不是从某一行接着跑**　恢复时包含 `interrupt()` 的节点会从头开始。先确认决定，再写业务回执，且同一请求能重复提交。后文的本地实验会关闭 SQLite 连接再重建图，模拟恢复。参见 [LangGraph 恢复语义](https://docs.langchain.com/oss/python/langgraph/interrupts)。

### Checkpointer：持久化与时间旅行

Checkpointer 在图执行过程中保存状态快照。内存版仅适合当前进程，SQLite 等持久化实现才能在关闭连接或进程退出后重新读取。外部业务写入仍需单独保证幂等。

#### InMemory（开发用）

同 `thread_id` 再 `invoke` 会从上次检查点状态接着合并（前提 `messages` 配了 `add_messages`），换 `thread_id` 则完全独立。`MemorySaver` 存进程内存字典，两个硬边界：Python 进程重启全部清零；多实例（4 个 uvicorn worker）时下一轮落到别的实例读不到上一轮状态直接失忆，且无 TTL 内存会涨。只适合本地调试，生产跨实例用 Postgres。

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

#### SQLite（本地持久化）

`agent.db` 落盘所以重启后同 `thread_id` 可恢复。`check_same_thread=False` 必带，否则线程池写库报 ProgrammingError。两边界：async 路由 `ainvoke` 要换 `AsyncSqliteSaver` 防阻塞；SQLite 文件写锁不支持多机并发写（易 locked），多副本换 Postgres。

```python
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

saver = SqliteSaver(sqlite3.connect("agent.db", check_same_thread=False))
sqlite_app = graph.compile(checkpointer=saver)
# 用完 sqlite_app 后关闭 saver.conn，释放数据库连接。
```

#### Postgres（生产）

`PostgresSaver` 存共享库供多实例读同一 `thread_id`，`setup()` 首次建表（幂等）。注意版本差异：`from_conn_string` 有的版本返回实例、新版是上下文管理器（或传 `ConnectionPool` 连接池防高并发抢单根连接）。密码走环境变量；checkpoints 表增长快需定期清理旧记录。

```python
import os
from langgraph.checkpoint.postgres import PostgresSaver

# 选做，需要额外安装 Postgres 保存器并配置隔离测试库。
with PostgresSaver.from_conn_string(os.environ["DB_URI"]) as saver:
    saver.setup()
    pg_app = graph.compile(checkpointer=saver)
    # 在连接有效期间调用 pg_app。
```

#### 时间旅行

`get_state_history` 返回从新到旧的历史快照（`[0]` 最新），挑一条的 `config` 传给 `invoke(None, config=...)` 表示不带新输入、从该历史点分叉重跑后面节点（不物理删旧记录）。核心边界：只能回滚图内状态，外部世界不倒带——重跑第 7 步退款节点会**再退一次钱**，已提交 SQL 和已发邮件也收不回，模型重采样结果也可能不同。调试回放须在测试环境 mock 副作用工具响应，或业务接口做幂等。

```python
# 用上面的内存图，在还有 echo 待执行的位置重放
history = list(app.get_state_history(config))
target = next(snap for snap in history if "echo" in snap.next)
print(target.next, target.config["configurable"]["checkpoint_id"])
app.invoke(None, config=target.config)
```

恢复检查点能重建已保存的图状态。它无法把数据库、时钟或外部模型一起倒回去。调试时固定输入并回放保存的工具响应，写操作改用隔离的测试环境，同时记录哪些步骤再次执行。

### 原理精讲 · 崩溃瞬间到底丢了什么、剩下了什么

把执行过程中的东西分成两类：
- **易失状态（进程内存）**：Python 调用栈帧、局部变量 `current_step = 3`、未刷盘的 list、HTTP 连接句柄。进程退出全部蒸发。
- **持久状态（外部存储）**：已提交的数据库行、已刷盘的磁盘日志、已发送成功的邮件。它们不会因为你的进程死了而消失。

跨进程恢复的本质是：**用持久存储里的状态重建内存状态**。至于怎么重建，有两种主流范式：**状态检查点（Checkpoint / State Snapshot）**与**事件溯源重放（Event Sourcing / Event Log Replay）**。

### 原理精讲 · Checkpoint 与 Event Sourcing：存“结果照片”还是存“录像带”

- **Checkpoint（快照）**：每完成一个关键步骤，把当前状态 `state` 序列化存进数据库（如 LangGraph `SqliteSaver`/`PostgresSaver` 保存 channel values 与版本）。恢复时直接读最近一次快照塞进状态继续跑。优点是恢复时**不需要把历史步骤重跑一遍**；难点在粒度——**快照是在哪一刻写的？**（步骤中间崩了，快照只记到最后一个完整边界，当前这一步可能重做。）
- **事件溯源（Event Log）**：只把“发生了什么已确定的事件”按顺序追加写入只增日志（append-only log）：`RunStarted`、`Step1Completed(output=...)`、`ApprovalDecided(approved=True)`、`Step2SideEffectCommitted(receipt_id=...)`。当前状态永远是把事件从头到尾 fold（归并）出来的结果。恢复时重放事件日志重建状态，**凡是有完成事件记录的步骤直接拿记录的结果用，不再重新调用外部函数**。

现代持久化 Agent 框架（LangGraph、Temporal、DBOS 等）通常在底层把两种思想结合：持久化日志/任务队列 + 定期快照加速恢复，外加每次执行的确定性约束。

<details>
<summary>按需展开 · 子图（Subgraph）：把图当节点</summary>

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

</details>

<details>
<summary>按需展开 · 并行节点（fan-out / fan-in）</summary>

假设已有 split、三种翻译节点与 merge。先让 split 触发三个可以并行调度的分支。若合并依赖三个结果都已产生，在同一条边上列出全部前置节点。

```python
g.add_edge("split", "translate_en")
g.add_edge("split", "translate_jp")
g.add_edge("split", "translate_es")
g.add_edge(["translate_en", "translate_jp", "translate_es"], "merge")
```

如果分别连三条到 merge 的边，同一个步骤结束的分支可能看起来恰好一起汇合。但某一路多了一个校验节点时，较短路径可能提前触发合并。让每个分支都能走到指定的前置节点，才能使用这个等待条件。

</details>

<details>
<summary>按需展开 · Send API：动态 fan-out</summary>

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

</details>

## 第 2 步 · 先让同一次批准经历重启

在仓库根目录执行 `python -m examples.approval_lab`。程序会自动跑两轮，先拒绝再批准，无需键盘输入。两轮分别使用独立的临时库，第二轮里的重复投递才是在同一库里验证去重。观察“等待确认”出现以后，程序会关闭并重开检查点连接，随后才交付决定。临时目录在演示结束时清理。

### Human-in-the-Loop：interrupt

把中断前后的事件写入本地列表。这里仅记录模拟审批，不产生交易。先猜执行完成后列表里有几个“进入”。

恢复时会重新进入含 `interrupt` 的节点。第一次执行停在审批处，第二次在同一位置取得 `Command(resume=True)` 传来的布尔值。复用同一持久化存储与 `thread_id`，把外部写操作放到批准后，并在业务端按操作编号去重，防止写成功但回执丢失引起重复提交。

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

### 原理精讲 · 节点从头重放（Replay）原理：为什么 `interrupt()` 前的代码会再执行一遍

这是 LangGraph 初学者最容易栽跟头的地方（本站 09-graph 专门强调了它）。当你写：

```python
def approve_node(state):
    print("节点开始")                         # (A) interrupt 之前的副作用！
    decision = interrupt({"prompt": "批准吗"}) # (B) 抛出挂起信号，流程退出，状态存入 checkpoint
    write_email(decision)                     # (C) interrupt 之后
    return {"status": "done"}
```

第一次执行：
1. `(A)` 打印“节点开始”（如果这里写的是发邮件/扣款，副作用已经发生了！）；
2. `(B)` `interrupt` 抛出一个内部控制流信号，LangGraph 捕获后保存当前图状态与中断点信息，本次执行到此挂起。

用户 2 小时后提交 `Command(resume=True)`，框架重新调度这个节点时——**不是从上次暂停的那一行继续像函数生成器一样往下走（Python 普通函数没有跨进程调用栈序列化能力！），而是从头重新调用 `approve_node(state)`**：

1. `(A)` **重新执行**！`print` 又打一遍；如果 `(A)` 是 `send_email()`，邮件就发了第二封！
2. 执行到 `(B)` `interrupt` 时，框架发现本次调用带了 `resume` 值，于是**不抛出挂起，而是把 `decision = resume值` 直接作为 interrupt 的返回值**；
3. 代码继续往下走到 `(C)` 执行一次。

由此得出两条不容违反的工程铁律：
- **铁律 1：`interrupt` 之前的代码在每次恢复时都会重跑，因此 interrupt 之前只能放纯计算/幂等只读操作，绝不能放不可重复的外部副作用。**
- **铁律 2：`interrupt` 之后的写副作用必须在执行成功后再落业务幂等保护**。即便把写操作放在 `interrupt` 后，考虑另一种崩溃：`(C)` 数据库提交成功了，但进程在把“节点完成”写进 checkpoint 之前宕机——下次恢复时节点又会从头跑一遍，`(C)` 会再执行一次！

这就是为什么光有 `interrupt` 不够，**副作用本身必须自带业务幂等键**（如 `(C)` 写回执表用主键 `request_id`，第二次插入冲突时读回原回执而不是插第二条；`approval_lab.py` 的 `business.db` 正是这样做的）。

### 原理精讲 · “Exactly Once” 是错觉，幂等才是现实

在分布式系统论文和工程里反复被证明的真理：**端到端严格“恰好一次投递并执行外部副作用”在没有事务边界包住外部系统时做不到**。

假设代码执行：`(1)` 调支付网关扣款成功，`(2)` 往本地数据库写“已扣款”标记。在 `(1)` 和 `(2)` 之间的任何微秒宕机，本地数据库里都没有“已扣款”标记，恢复逻辑只能认为“上次没扣成”并重试扣款——于是扣了两次。反过来如果先写本地“已扣款”标记再调支付网关，中间宕机会导致**根本没扣款但记录显示已扣**。

破解办法只有两类：
1. **让外部系统本身支持幂等键**：调支付网关时传 `Idempotency-Key: charge-order-123`，支付网关内部把幂等键和扣款结果原子存储。这样不管本地重试多少次，网关只扣一次，并把第一次的结果返回给你。随后本地写入“已处理”标记也带同样唯一键。
2. **用数据库事务把本地能合并的状态合并成一次提交**：例如“插入工单表”和“更新任务状态为 done”放在同一个数据库事务里提交，利用 DB 原子性消灭两条 SQL 之间的崩溃窗口。

### 原理精讲 · 双写不一致与事务 Outbox 模式

**再把故障点向后移一行**

发送进程读到待发事件 E7，消息系统已经接收，进程还没把 E7 标成已发就退出。重启后它看到的仍是“待发”，所以可能再次投递 E7。若为了避免重复，先标记已发再发送，中途退出就会漏发。

事务发件箱把业务变更和“必须发送”的记录放在同一次提交里。送达之后，消费者仍要以稳定事件号识别重放。检查恢复是否正确时要同时看工单行数、事件记录和消费结果。

业务系统经常需要同时做两件不同介质的事：
- `(A)` 在 Postgres 里把工单状态改为 `approved`；
- `(B)` 往 Kafka/Redis Stream/消息队列发一条 `TicketApproved` 消息通知别的系统建单/发通知。

灾难在两个方向都可能发生：
- 先写 DB 后发 MQ：DB 提交成功后 MQ 挂了或进程崩了 → **数据库已改、下游永远没收到消息**。
- 先发 MQ 后写 DB：MQ 发成功后 DB 事务回滚了 → **下游收到消息处理了一笔数据库里根本不存在的工单**。

**Transactional Outbox（事务发件箱）**是行业标准解法：
1. 在业务库里加一张 `outbox` 表：`id (uuid 主键), event_type, payload_json, created_at, published_at`。
2. 在**同一个数据库事务**里同时执行：`UPDATE tickets SET status='approved' ...` 和 `INSERT INTO outbox (...) VALUES (...)`。DB 事务原子性保证这两件事**要么都发生，要么都不发生**，不可能出现单腿走路。
3. 独立的 Relay（转发器）进程不断扫描 `WHERE published_at IS NULL` 的 outbox 行，把它们发布到 MQ，收到 MQ 确认后更新 `published_at`（或写 `outbox_published` 去重表）。如果 Relay 在“已发 MQ、还没标 published_at”之间崩溃，重启后会把这条消息再发一次——**下游消费者用 `event.id` 做去重表/幂等键**挡住重复。

注意 Outbox 提供的是**至少一次可靠投递 + 消费端幂等**，不是魔法，它用“MQ 多发一次”换取了“永不丢消息”。Relay 发布失败要有退避重试与积压监控（outbox 积压数突然暴涨说明下游 MQ 或 Relay 挂了）。

### 原理精讲 · 确定性重放检查清单（Replay Determinism）

如果你用事件溯源方式在恢复时重放历史代码路径，模型决策这类非确定性操作必须被当成“外部事件”处理：
- 第一次调用 LLM 得到结果后，把 LLM 的原始响应（含 tool_calls）**作为事件写进日志**；恢复重放时直接读日志里记录的响应，**不要重新调一次 LLM**——否则两次调用的输出不同，后面的分支路径就会分叉到完全不同的代码路径，撞上已记录的旧工具事件导致状态错乱（这就是 Temporal/DBOS 强调的“历史重放必须与首次执行确定性一致”）。
- 同理，代码里的 `datetime.now()`、随机数 `uuid4()`/`random.random()` 若在决定分支逻辑的节点中，必须生成后存入状态/事件记录，重放时从状态读取固定值，不要重新取当前时间或随机数。
- 恢复时用的代码版本最好与挂起时兼容（如步骤名称/顺序 schema 版本化），否则旧 checkpoint 用新代码重放也可能走错分支。这就是为什么 LangGraph checkpoint 记录 graph 版本信息，生产上升级图拓扑时要做迁移或新旧版本并行路由。

### 原理推演 · 暂停时批准的是哪一版申请？

等待审批时保存草稿号 D7、版本 2 和目标账号。等待期间用户把目标改了，草稿变成版本 3。即使恢复时收到严格的布尔真值，也只表示此前那次确认通过。执行前重新读取当前草稿，比较批准绑定的内容与权限。发现变化就重新请求批准。检查点用于恢复执行位置，不能代替这次业务核对。

把 `True`、`False` 和字符串 `"false"` 写成三张输入卡。普通真值判断会把非空字符串当真。对照仓库里的 `choice is True`，推断哪一张能真正进入写入节点。

<details>
<summary>按需展开 · LangGraph Studio：可视化调试</summary>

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

</details>

## 第 3 步 · 已经批准的动作，为什么仍要防重复

### 案例推演 · 先预测结果，再看演示

按时间重演。第一次提交用请求号 R7，业务库把 R7、批准范围、参数摘要和回执一起保存。恢复后再次到达写入节点，先核对同一身份和批准内容。R7 对应同一申请就取回原回执，参数变了则报冲突。并发重放还要靠数据库唯一约束和事务兜底。

下面只隔离写入环节，用模拟工单库验证崩溃后的第二次投递。跳过审批直接调用 issue 只适合这个局部实验。
```python
from pathlib import Path
from tempfile import TemporaryDirectory
from examples.approval_lab import issue

with TemporaryDirectory() as folder:
    ledger = Path(folder) / "business.db"
    req = {"request_id": "R7", "category": "vpn", "approved": True}
    assert issue(ledger, req) == 1
    assert issue(ledger, req) == 1
    try:
        issue(ledger, {**req, "category": "email"})
    except ValueError as exc:
        print(exc)
    else:
        raise AssertionError("不同申请复用了原回执")
```
第二次仍只有一行，第三次必须报告冲突。这里的实现仅保存请求号和类别。真实项目还要限定租户、用户并核对批准时的参数。把刚才纸上的完整设计与实际保存的两列区分开。

## 第 4 步 · 用户看到了进度，业务一定完成了吗

### Streaming：4 种模式

`values` 推完整状态、`updates` 推节点增量做进度、`messages` 推 token 打字机流。解包区别：单模式字符串拿到数据本身，列表模式拿到 `(kind, chunk)` 二元组按 kind 分流渲染。正文结论：流里出过某段文字只代表事件发出过，节点仍可能异常或暂停——“退款成功”以最终落库状态为准。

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

分别在审批前、业务写入后、图保存新进度后暂停。每次只凭已落库的事实回答“能不能再次写入”和“现在能展示哪个单号”。流里的文字只能说明某个事件曾被发出。

### 本课实战：客服 Agent

以下是客服练习的局部代码，需另建客服图 graph 并自行实现分类与路由。不要沿用前文只做回声测试的 graph。所有订单和退款均为模拟数据，真正的工具必须另外执行身份、订单归属、金额、审批范围和重复写入检查。

#### 需求

- 用户来消息 → Agent 识别意图 → 走不同分支
- 分支：FAQ / 工具调用 / 人工接管
- 接 RAG 知识库（第 67 课 学的，先 mock）
- 工具：查订单 / 退款 / 升级 VIP
- 退款 > 500 元需要**人工审批**
- 对话历史**持久化**到 SQLite，下次接着聊

#### 状态设计

`add_messages` 聚合器把节点返回的新消息追加合并（同 id 更新）而非覆盖，漏写它每步返回都会冲掉历史失忆；`intent` 等普通字段默认 LastValue 直接覆盖。细节：`pending_refund` 未初始传值用 `.get()` 防 KeyError；鉴权 `user_id` 放 Context 防节点覆盖；State 须可序列化。

```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]
    intent: str          # faq/tool/human
    user_id: str
    pending_refund: dict # {"order_id": ..., "amount": ...}
```

#### 图结构

按 intent 分流到 RAG、ReAct 子图或人工。`@tool` 用 docstring 和类型注解生成描述与 schema，省略的 docstring 要补上。`amount > 500` 用代码判断审批很好；但 `amount` 参数由模型理解传入，执行退款前必须用 `order_id` 查库核对可退余额与订单状态，不信模型算的数。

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

#### 编译

有 Checkpointer 才能持久化 `interrupt` 供审批恢复；`cs.db` 存了用户聊天与退款隐私，必须把 `cs.db` 和 `*.db-journal` 加进 `.gitignore` 防误传 GitHub。Web 服务关闭时关掉 sqlite 连接，多进程写撞锁换 Postgres；`compile` 也会提前校验条件边目标节点名拼写。

```python
saver = SqliteSaver(sqlite3.connect("cs.db", check_same_thread=False))
app = graph.compile(checkpointer=saver)
```

#### 调用

流结束也可能表示正在等待审批。检查返回的 `__interrupt__` 或快照任务里的中断记录。用原 `thread_id` 和 `Command(resume=True)` 批准，再用另一笔请求传 `False` 验证拒绝分支没有建单。不要把字符串 `"false"` 当作布尔值。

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

#### 用 Studio 调试

`langgraph dev` 启动后，浏览器里点开图，能看到：
- classify 节点为啥判成 "tool"
- refund 节点 interrupt 时的 state
- 时间旅行回到 classify 改 prompt 重跑

<details>
<summary>按需展开 · LangGraph Cloud / Server（部署，简介）</summary>

写完的 Graph 可以一键部署：

- **LangGraph Server**：自托管的 FastAPI，含线程/checkpoint/调度
- **LangGraph Cloud**：LangChain 官方托管版

部署后自动暴露 REST：

```
POST /threads/{tid}/runs       # 跑一次
POST /threads/{tid}/runs/stream # 流式跑
GET  /threads/{tid}/state       # 看状态
```

**这一段了解即可**——本课不需要部署。

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 工程实践 · LangGraph 审批、恢复与幂等

#### 先观察两份数据库

```powershell
python -m pip install -r requirements-agent.txt
python -m examples.approval_lab
```

打开 `examples/approval_lab.py`，从 `demo` 向上读。实验使用 LangGraph 1.2.20 和 SQLite 检查点包 3.1.3。第一次进入 review 返回待确认的 R1、vpn。关闭连接、重建图，并用同一个 `thread_id` 恢复。代码在同一进程内重建图，模拟重启时重新加载持久状态。换成仅驻内存的 saver 就不能靠重新构造实例找回旧检查点。

| 存储 | 保存什么 | 不能证明什么 |
| --- | --- | --- |
| graph.db | 流程进度、中断位置和状态 | 不能证明外部工单只创建一次 |
| business.db | R1 对应的工单类别与唯一回执 | 不能证明本次请求人有审批权限 |

第一轮拒绝，不应出现业务表写入。第二轮通过，程序额外重放一次写操作，回执总数仍是 1。两轮各自使用临时目录。实验结束文件自动清理。

#### 为什么恢复时可能再次执行

`interrupt` 暂停流程。以 `Command(resume=...)` 重入时，节点从头执行，运行到相应中断位置才拿到恢复值。把写工单放在 interrupt 前，首次就可能越过确认，还可能在恢复时重复。把写入单独放在通过分支，并让写入本身可重放。参考 [LangGraph 中断规则](https://docs.langchain.com/oss/python/langgraph/interrupts) 和 [持久化机制](https://docs.langchain.com/oss/python/langgraph/persistence)。

设想业务表已经提交，进程恰好在图记录完成前退出。恢复后又进入 open_ticket。`INSERT ... ON CONFLICT DO NOTHING` 避免重复，接着核对已有类别，防止同号不同请求被静默当作成功。若调用第三方系统，应把相同的幂等键传过去，或者先查询外部结果。仅在本地写一条“已调用”标记仍有崩溃窗口。

#### 把审批做成业务操作

本例只模拟 True 和 False。字符串 `"false"` 在 Python 条件判断里为真，示例用 `choice is True` 避免误批。真实服务必须核对审批人身份、组织、工单参数、草稿版本和有效期，拒绝过期或被修改的草稿。thread_id 是定位流程的键，不能作为访问凭证。

**过关**　读 `tests/test_engineering.py` 的 `test_restart_and_replay`，找到不同类别冲突断言。下一步将申请和恢复拆成两个命令，固定数据库路径，退出一次进程再恢复。写出“中断前、业务提交后、确认被拒绝”三个时点各自允许的回执数。

### 原理配套实验 · 动手实验

`examples/principles_lab.py` 中的 `DurableWorkflow` 用纯 Python 文件/SQLite 无关的内存日志（可序列化）模拟了两件事：
1. 一个三步审批工作流在第 2 步之后人为模拟“进程崩溃”（抛自定义 `SimulatedCrash` 中断执行）；
2. 新建一个完全独立的 runner 实例从同一个 journal 恢复执行，验证：
   - 已完成步骤的副作用函数**没有被重新调用**（副作用调用计数器不变）；
   - 在“外部副作用已提交、但完成事件尚未写入日志”的窗口崩溃时，**底层业务幂等表（按步骤业务键去重）保证外部结果仍只生效一次**。

运行命令：`python -m examples.principles_lab`，对应测试在 `tests/test_principles_lab.py`。

<details>
<summary>速查 · 参考（用到再查）</summary>

- LangGraph 文档 · *Subgraphs / Send / Persistence / Human-in-the-loop*
- LangGraph 文档 · *Streaming*
- LangGraph Studio 官方教程
- LangGraph 开源仓库 · `examples/customer_support`

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 入门会画图，进阶才能上线。本课覆盖**子图、并行、Send、Checkpointer、人工审批、Streaming、Studio**，并落地一个完整的客服 Agent。

</details>

## 项目练习 · V1.0 LangGraph 审批、恢复、幂等

在业务库已经写入、图还没保存成功回执时模拟中断。恢复后，节点可能再次调用工具。让业务端在同一事务中按租户和申请号约束唯一性，核对申请内容并返回已有回执。若内容变了就报告冲突。比较工具调用次数和实际工单数，两者可以不同。

- **目标**：Agent 写操作需要人工审批；等待/崩溃后可恢复；同一业务申请只产生一张有效工单。
- **不变量**：中断节点恢复时可能从头执行；外部副作用有幂等键；重放使用日志中的 LLM 响应/随机数/时间。
- **实现**：LangGraph checkpoint（SQLite/Postgres）或自写 `DurableWorkflow`（参考 `principles_lab.py`）；审批节点写 `WAITING_APPROVAL` 状态并释放 worker；审批回调带 `approval_id + payload_hash + approver`；写工具幂等表（业务键唯一）。
- **验收**：审批前崩溃恢复后不重复写；拒绝审批不执行写；审批后重复回调只生效一次；trace 能看到中断与恢复。
- **故障分析**：checkpoint 落盘前崩溃——靠外部业务幂等表兜底；恢复后权限已变更——重新校验；审批链接被重放——一次性 token + 绑定 payload hash。
- **练习**：模拟“外部扣款成功但日志未写”窗口，验证重跑不二次扣款（参考 `DurableWorkflow` 测试）。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · checkpointer 和时间旅行**

中断恢复时是重新执行整个图，还是从检查点继续？

**自测 2 · interrupt 与人工审批**

审批拒绝后，图应该怎么走？审批通过呢？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. checkpointer 和时间旅行**

- 直觉：每个 superstep 后把 State 快照存到 checkpointer，用 thread_id 标识一条会话；可以回到任一检查点重跑。
- 卡点：不配 checkpointer 就无法中断恢复；thread_id 混用会串会话。

**2. interrupt 与人工审批**

- 直觉：节点里调用 interrupt 会暂停并抛出中断信息，把控制权交给外部；外部用 Command(resume=...) 把人工决定注入并从断点继续。
- 卡点：把 interrupt 当成普通异常处理；恢复前状态必须可序列化。

</details>

**原理闭卷自测 · 持久化执行、重放决定论与事务 Outbox**

1. 在 LangGraph 节点里写 `x = interrupt(...)`，进程重启 resume 后，这行前面的 Python 语句会不会再执行？为什么不是“从断点行继续”？
2. 即使把写库代码放在 `interrupt` 后面，为什么仍然需要 `request_id` 主键/唯一约束？
3. 什么时候把 `llm = call_model(...)` 重新执行会导致持久化工作流状态损坏？正确做法是什么？
4. 什么是“双写不一致”？事务 Outbox 消除了哪一种窗口，又引入或保留了哪一种需要下游配合的机制？
5. 解释“At-Least-Once 投递 + 幂等消费 = 业务效果恰好一次”这句话，为什么说第一半单独不等于 Exactly-Once？

<details>
<summary>展开核对 · 持久化执行、重放决定论与事务 Outbox 自测参考答案</summary>

1. 会再执行。普通 Python 函数执行中断后没有跨进程可恢复的调用栈快照，LangGraph 是通过重新调用节点函数、让 `interrupt` 在已有 resume 值时直接返回该值的方式来恢复控制流的，所以之前语句全部重跑。
2. 因为写库成功后到 checkpoint/日志落盘之间仍可能崩溃，恢复后该段代码还会再执行一次。业务唯一约束/幂等键让第二次执行读到已有回执或冲突跳过，保证最终只落一条业务记录。
3. LLM 输出是非确定性的（即使 temp=0 也不严格保证跨 batch/硬件逐字一致）。重放时重新调模型可能得到不同的 tool_call 或分支选择，与日志里已记录的历史工具结果分叉，导致重放崩溃或执行额外副作用。正确做法是把首次模型响应作为事件记录，重放直接从日志取回。
4. 业务写 DB 和发 MQ 两个独立存储之间无法共用一个 ACID 事务，任一步后崩溃都会只完成一半。Outbox 用同一本地事务同时写业务表和 outbox 表消除了“业务成功但消息丢失/业务回滚但消息已发”窗口；但 Relay 发 MQ 后标已发布之间仍可能重发，所以保留了至少一次投递，需要消费端按事件 ID 幂等。
5. 网络/进程崩溃决定消息一定会重投（至少一次到），单靠传输层做不到只投一次；但消费者把去重记录和业务写入放同一事务，重复消息不重复生效副作用，最终业务状态等价于只处理一次。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- `interrupt()` 会暂停图并把控制权交回调用方；恢复时**从该节点开头重新执行**，所以 `interrupt()` 之前的代码必须可重入且不能包含不可撤销副作用（扣款、发邮件、写外部库）；正确做法是把副作用放在 interrupt 之后或通过幂等键/业务表去重。
- 恢复需要 `thread_id`（会话/流程标识）与 checkpointer；同一个 thread 的 checkpoint 历史支持时间旅行/回放，但重放依赖确定性：LLM 输出、随机数、当前时间必须作为状态/事件记录，不能重放时重算。
- “恰好一次”仍是外部幂等键保证的：在外部副作用已提交但 checkpoint 尚未落盘的崩溃窗口，恢复重跑节点会再次尝试写操作，唯一约束/幂等键 + 先查状态后决定是唯一可靠方案。
- 人工审批绑定内容：审批中断时展示给用户的内容与最终提交的内容必须一致（`draft_id + payload_hash + principal`），恢复后重新校验，防止审批期间草稿被篡改。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] 子图嵌套跑通
- [ ] Send API 派动态 worker 数
- [ ] Checkpointer + 时间旅行实操过一次
- [ ] interrupt + Command(resume=...) 走通
- [ ] 4 种 stream_mode 都见过输出
- [ ] LangGraph Studio 在本地起来过
- [ ] 客服 Agent 可以连续对话、能持久化、能审批

</details>

## 本课验收

模拟拒绝、通过和字符串 false。仅布尔真值允许写入。重放相同请求仍只有一条记录，同号改为其他类别必须失败。保留数据库断言。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

分别输入 `False`、`"false"` 和 `True`，前两者写入数为零。用严格布尔检查并核对批准所绑定的申请。真值通过后重放一次，查库仍只有一张单，换类别不能复用 R7。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_engineering.EngineeringTest.test_restart_and_replay -v
```

---

原作者 Karovia · [W04-LangGraph进阶](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W04-LangGraph%E8%BF%9B%E9%98%B6.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./64-LangGraph入门.md)　·　[主线目录](./index.md)　·　[下一课 · 66 MCP 协议、实现与迁移 →](./66-MCP协议、实现与迁移.md)
