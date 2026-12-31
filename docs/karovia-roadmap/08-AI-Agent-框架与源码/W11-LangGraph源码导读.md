# W11 LangGraph 源码导读

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W11-LangGraph%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[09　LangGraph 审批、恢复与幂等](../../ai/09-graph.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：选读（主线完成后再读） · 建议 50 分钟 · 先修：[12　Agent 循环、状态机、终止性与多智能体成本](../../foundations/12-agent-loop-state-machine.md) · [13　持久化执行、重放决定论与事务 Outbox](../../foundations/13-durable-execution-replay-outbox.md) · [原课 08 W04](W04-LangGraph%E8%BF%9B%E9%98%B6.md)

**核心原理（先懂再写）**
- 读 LangGraph 源码前先锁定版本：`pip show langgraph` 看版本，再 checkout 到对应 tag/commit。当前 `main` 的 `libs/langgraph/langgraph/pregel/__init__.py` 只有 4 行 re-export（`from langgraph.pregel.main import NodeBuilder, Pregel`），直接在旧路径找实现会扑空。
- 核心抽象：Pregel 超步（super-step）执行模型——每个超步激活一批节点并行执行，更新通道（channels）状态，再决定下一超步激活哪些节点；checkpoint 在超步边界持久化，`interrupt` 通过抛出特殊中断信号暂停。
- 源码阅读方法：从 `StateGraph.compile()` → `Pregel.stream/invoke` → 通道与 checkpoint saver 接口，沿一条最小图执行链读；不要从目录第一行开始通读。

**勘误与版本边界**
- 原文可能引用 `langgraph/prebuilt/__init__.py` 等旧路径；当前版本入口与模块拆分已变化，务必按本地安装版本核对源码。

**最小动手验收**
- 打印本机 `langgraph.__version__` 与 `langgraph.__file__`，定位 `StateGraph.compile` 与 `Pregel.stream` 的真实文件位置并画出调用链。

**主线下一步**：[原课 08 W12](W12-%E5%86%99mini-agent-sdk.md) · [13　持久化执行、重放决定论与事务 Outbox](../../foundations/13-durable-execution-replay-outbox.md) —— 选做 mini agent SDK，最后进入毕业项目
:::

## 0. 一句话开场

会用框架的人多，懂框架的人少。这周我们一起把 LangGraph 拆开看，搞懂它的"图执行引擎"是怎么写的——既能让你写 bug 时一眼看出根因，也是面试 Agent 工程师的硬通货。

## 1. 为什么读源码

类比：开车的人多，懂发动机原理的人少。但能修车、能改装、能造车的人，永远是更稀缺的。

具体收益：

- 出 bug 时不用瞎猜（"为什么 state 没更新？"——你看一眼 channel 实现就知道了）
- 性能优化心里有数（哪些操作 O(n)、哪些操作 O(1)）
- 设计自己 Agent SDK 时有「最佳实践参考」（W12 我们就要造一个）
- 面试时谈源码，比谈使用经验高一档

## 2. 准备工作

在本项目环境里安装的是 `langgraph==1.2.20`。先定位实际导入的实现，避免把旧版文件树当成当前源码。以下代码只读文件，不调用模型。

```python
import inspect
from importlib.metadata import version
from langgraph.graph import StateGraph
from langgraph.pregel import Pregel
from langgraph.types import interrupt
from langgraph.checkpoint.memory import InMemorySaver

print(version("langgraph"))
for fn in (StateGraph.compile, Pregel.stream, interrupt, InMemorySaver.put):
    print(fn.__qualname__, inspect.getfile(fn), inspect.getsourcelines(fn)[1])
```

先跑 `python -m examples.approval_lab`，再对照输出中的函数。记录哪里保存了状态、谁把决定送回节点，以及什么条件下业务才真的提交。公共入口可以在练习里使用，后面以下划线开头的内部模块只用作这个版本的阅读路标。

---

## 3. StateGraph 内部

### 3.1 add_node 做了什么

先不运行图，验证节点注册与业务执行发生在不同时间。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    count: int

entered = []
def increment(state: State):
    entered.append(state["count"])
    return {"count": state["count"] + 1}

builder = StateGraph(State)
builder.add_node("increment", increment)
assert entered == []
```

在 `graph/state.py` 跟进 `add_node`，找出输入函数如何被转换为可调度对象、如何保存在构图器里。注册后 entered 仍为空，业务函数尚未运行。

### 3.2 add_edge / add_conditional_edges

接着上一段代码，先把执行顺序写进图里。若需要根据输入决定路径，再读 `add_conditional_edges` 如何保存分支条件。

```python
builder.add_edge(START, "increment")
builder.add_edge("increment", END)
assert entered == []
```

### 3.3 compile 的产物

```python
app = builder.compile()
assert entered == []
assert app.invoke({"count": 4})["count"] == 5
assert entered == [4]
print(type(app).__name__)
```

第一次变化发生在 invoke。沿着 compile 阅读时只找三件事，检查入口和边、将状态字段关联到通道、把节点与触发它们的条件交给运行时。它返回可执行图，编译过程本身不会替你跑一次查询。

---

## 4. Pregel 模型简介

Pregel 是 Google 2010 年提出的图计算模型（论文："Pregel: A System for Large-Scale Graph Processing"），核心思想叫 **BSP（Bulk Synchronous Parallel）**：

```
loop:
    1. 收消息（每个顶点收上一轮发来的消息）
    2. 顶点计算（基于自身状态 + 消息）
    3. 发消息（给邻居）
    4. 同步屏障（所有顶点都做完，才进入下一轮）
直到没有顶点活跃
```

每一轮叫 **superstep**。LangGraph 把每个 node 当作一个顶点，channel 当作消息通道。

为什么这么设计？

- 同步屏障让并行执行可预测（不会出现"A 还没跑完，B 就读到一半数据"）
- 容易做 checkpoint（每个 superstep 之间状态一致）
- 流式事件和调度步骤粒度不同。例如同一步中两个节点分别返回更新，updates 模式就可能产生两条事件

## 5. Pregel 在 LangGraph 中的实现

### 5.1 主循环 PregelLoop

在本课版本中，从 `pregel/main.py` 的 stream 入口追到 `pregel/_loop.py` 和 `pregel/_runner.py`。下面把循环、调度器和通道三个对象的动作合在一起描述，方便画时序图。

```text
读取检查点或初始输入
重复执行直到没有待调度的任务
    根据当前通道状态与待派发动作选出任务
    启动本轮任务，记录各自的写入
    在步骤边界合并更新，安排后续步骤
    若配置检查点，跟踪状态快照与待合并的任务写入
```

检查点可采用不同持久化时机。图中某个任务结束、更新对下一步可见、写入已可靠保存，是三个需要分别验证的时点。

### 5.2 PregelExecutableTask

```python
@dataclass
class PregelExecutableTask:
    name: str
    input: Any
    proc: Runnable
    writes: list  # 节点产生的 channel 写入
    triggers: Sequence[str]
    retry_policy: RetryPolicy | None
    id: str
    path: tuple
```

每个 task = 「这一轮要跑的某个节点的某次实例」。同一节点可能被 fan-out 多次（map-reduce 场景）。

### 5.3 prepare_next_tasks

`pregel/_algo.py`：

- 看每个节点 `triggers`（订阅的 channel）有没有"被更新过"
- 有更新 → 该节点入选本轮 task
- 通过 `Send` 包发起的 fan-out 也在这里展开

## 6. Channel：节点间通信

### 6.1 LastValue

`channels/last_value.py`：每次 update 覆盖前值。这是最常见的字段类型。

```python
class LastValue(BaseChannel):
    def update(self, values):
        if not values: return False
        if len(values) > 1:
            raise InvalidUpdateError("LastValue 只能收一个写入")
        self.value = values[-1]
        return True
    def get(self): return self.value
```

如果两个并行 node 都写同一个 LastValue 字段 → 报错。这就是为什么「并行写 messages 必须用 reducer」。

### 6.2 Topic

在本课版本中，Topic 默认只保留当前步骤传入的值。给它设置 `accumulate=True`，才能跨步骤累积。下面的实验同时比较两种行为。

```python
from langgraph.channels import Topic
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage

for accumulate in (False, True):
    channel = Topic(str, accumulate=accumulate)
    channel.update(["旧"])
    channel.update(["新"])
    print(channel.get())  # 分别得到 ['新']、['旧', '新']

old = HumanMessage(id="q1", content="原问题")
new = HumanMessage(id="q1", content="更正后的问题")
merged = add_messages([old], [new])
assert len(merged) == 1 and merged[0].content == "更正后的问题"
```

MessagesState 使用 add_messages 归并消息。相同 ID 的更新会替换已有条目，新的 ID 才会追加。若把所有更新简单拼接，修订过的旧问题就会再次进入模型上下文。

### 6.3 BinaryOperatorAggregate

`channels/binop.py`：用任意二元算子聚合（求和 / 取最大 / 拼接）。

```python
from operator import add
from typing import Annotated
counter: Annotated[int, add]   # 多个写入会被加起来
```

### 6.4 Context

把"运行时依赖"（如 db connection）注入到节点，不参与 checkpoint。

## 7. 中断（interrupt）实现

人工审批 / 长任务暂停 必备。

### 7.1 静态 interrupt

`compile(interrupt_before=["payment"])`：在执行 `payment` 节点前 PregelLoop 直接 break，把状态保存。下次 `invoke(None, config)` 时从 checkpoint 恢复继续跑。

### 7.2 动态 interrupt

```python
from langgraph.types import interrupt
def node(state):
    answer = interrupt({"question": "你确认转账吗？"})
    return {"confirmed": answer}
```

源码里：`interrupt()` 抛出 `GraphInterrupt` 异常 → PregelLoop catch → 标记任务挂起 → 持久化 → 等待 `Command(resume=...)` 注入。

阅读时找：`pregel/_runner.py` 中的 `GraphInterrupt` 处理分支。

## 8. Checkpointer 设计

### 8.1 数据模型

```python
from langgraph.checkpoint.base import Checkpoint, CheckpointTuple
print(sorted(Checkpoint.__annotations__))
print(CheckpointTuple._fields)
```

先在 Checkpoint 中找内容、版本和已消费版本，再在保存器返回的 CheckpointTuple 里找 parent_config 与 pending_writes。不要把旧版的 pending_sends 字段硬套到当前类型上。

### 8.2 父子关系

保存器可以通过父配置记录前一份快照。在有检查点的图上遍历 `app.get_state_history(config)`，对照快照的 config 和 parent_config，观察从同一个历史位置重新运行时产生的分支。外部业务数据不会随图状态一起回退。

### 8.3 存储后端

- `MemorySaver`：内存（开发用）
- `SqliteSaver` / `AsyncSqliteSaver`：单机持久化
- `PostgresSaver`：生产
- 查看具体保存器的建表和写入实现，快照、任务写入以及序列化数据的存储布局因后端而异。

### 8.4 序列化

`checkpoint/serde/jsonplus.py`：基于 msgpack，支持 datetime / set / Pydantic 等扩展。每个对象前缀类型 tag，解码时按 tag 还原。

如果你存了自定义类，没注册 serde → 反序列化失败 → 一定要看这块代码。

## 9. 流式实现

沿用第 3 节的单节点图，用相同输入运行两次，先逐条打印两种模式的结果。每次都会重新执行节点，因此这里限定为本地计数练习。

```python
for mode in ("updates", "values"):
    print(mode, list(app.stream({"count": 4}, stream_mode=mode)))
```

stream_mode 几种：

- `values`：每个 superstep 后输出完整 state
- `updates`：只输出本 step 的增量
- `messages`：输出 LLM token 级流式（基于 LangChain callback）
- `debug`：极详细，包含每个 task 的输入输出

底层用 Python 的 async generator + 协程，把 LLM 流式 token 也透传出来。

## 10. 阅读路线推荐

从第 3 节图的 `invoke` 开始，记下它如何进入流式执行入口。接着找 `pregel/_algo.py` 中的 prepare_next_tasks 和 apply_writes。一个读取本轮之前的状态，一个让更新对后续步骤可见。最后在检查点保存器中追踪 put 与 put_writes 各保存什么。

若搜索不到某个内部文件，回到第 2 节用 inspect 定位。比起记目录结构，能把本地版本的调用路径与一次实验对应起来更有价值。

---

## 11. 边读边记笔记

强烈建议用 Obsidian / 你的 vault：

- 每个核心类一篇笔记（StateGraph / Pregel / PregelLoop / Channel / Checkpoint）
- 每篇含：作用 / 关键方法 / 关键字段 / 我画的时序图 / 我的疑问
- 搭一个 graph view，看看依赖关系

笔记越啰嗦越好，三个月后回头你会感谢自己。

## 12. 实战：给 _runner.py 加中文注释 + 写博客

### 12.1 加注释

先在 `pregel/_runner.py` 查找调用点，再定位处理重试的函数。用下列代码确认定义所在模块和参数，避免把调用方与实现方混为一谈。

```python
import inspect
from langgraph.pregel._retry import arun_with_retry

print(inspect.getfile(arun_with_retry))
print(inspect.signature(arun_with_retry))
```

在阅读笔记中回答两件事。普通异常在哪一步决定是否重试？表示暂停的中断又在哪里交还给图的调度器？在本地练习上打断点即可。

### 12.2 写博客

主题建议（任选一）：

1. 《一图读懂 LangGraph 的 Pregel 模型》
2. 《我把 LangGraph checkpoint 表结构搞懂了》
3. 《LangGraph interrupt 是怎么实现的》
4. 《为什么 LangGraph 把 channel 抽象出来——和 Pregel 的关系》

每篇配 3-5 张时序图 / 流程图。这种博客在中文 AI 社群极少，很容易出圈。

## 13. 练习

1. 画 Pregel 一次 superstep 的时序图（含 prepare_next_tasks → run → apply_writes → checkpoint）
2. 给一个最小 demo（2 个节点，1 条边）打断点，单步看 PregelLoop 是怎么跑的
3. 自己实现一个最简版 LastValue Channel（10 行），跑通一个 toy 状态机
4. 用 SqliteSaver 跑同一个 graph，停下来，重启进程恢复 → 观察 thread / checkpoint 表的变化
5. 在本地 README 记录版本、源码路径与复现实验的命令

## 14. checklist

- [ ] 能口述 Pregel 模型的三步循环
- [ ] 看过 `pregel/loop.py` 的 tick 方法源码
- [ ] 理解 LastValue / Topic / BinaryOp 三种 channel 区别
- [ ] 看过 checkpointer 的表结构 + 序列化
- [ ] 在自己的 LangGraph 里读懂过一次 trace
- [ ] 完成 _runner.py 中文注释
- [ ] 写完一篇源码博客并发出去

下一周（W12）是收尾——我们把这八周所学融合，**亲手写一个 mini-agent-sdk**。
