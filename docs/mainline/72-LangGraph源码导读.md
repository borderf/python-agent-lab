# 72 LangGraph源码导读

> Agent、工具与可靠执行　·　深入　·　本课焦点：用源码解释重放　·　首轮约 1 小时，精读约 3 小时

## 引子 · 从源码怎么判断一段代码会不会执行两次？

在包含人工确认的节点画三条线，分别标记中断前、恢复后和业务提交后。把“图记录到哪儿了”与“外部系统写到哪儿了”画在两列。

**学到什么程度**　能从源码找到状态何时可见、何时保存和恢复。无需通读全部调度实现。

**阅读提示（版本与勘误）**

- 原文可能引用 `langgraph/prebuilt/__init__.py` 等旧路径；当前版本入口与模块拆分已变化，务必按本地安装版本核对源码。

## 第 1 步 · 用一次可复现实验确定阅读起点

在仓库环境运行下方代码，先找到本机实际加载的中断函数。记录版本、文件和起始行。教材里提到的目录若有差异，按本机输出追。
```python
from importlib.metadata import version
import inspect
from langgraph.types import interrupt

print(version("langgraph"))
print(inspect.getsourcefile(interrupt), inspect.getsourcelines(interrupt)[1])
```

### 案例推演 · 先预测结果，再看演示

先在安装版本里找到触发中断的函数，再从调用栈追到负责保存状态和调度下一步的地方。恢复时观察节点入口日志是否重复。若写入后还没保存进度就退出，恢复点落在写入之前，业务动作就可能再次执行。

先把上面输出的文件路径记下来，它只说明中断在哪里定义。再到仓库的 `examples/approval_lab.py` 中找 `interrupt(` 和 `Command(resume=`，把实际调用、暂停和交付决定按时间连起来。这样即使包的目录调整，也知道接下来要找哪种行为。

### 准备工作

```bash
git clone https://github.com/langchain-ai/langgraph.git
cd langgraph
git checkout v0.2.x  # 选个稳定 tag，避免主干太动
code .  # VS Code 或 Cursor，方便跳转
```

库结构（核心包 `libs/langgraph/langgraph/`）：

```
graph/
  __init__.py
  state.py      # StateGraph, CompiledStateGraph
  graph.py      # 基类
  message.py    # MessagesState 等便捷类
pregel/
  __init__.py
  loop.py       # 主循环（PregelLoop）
  read.py       # PregelRead（节点读 channel）
  write.py      # PregelWrite（节点写 channel）
  _runner.py    # 任务调度器
  io.py         # 输入输出处理
  algo.py       # superstep 算法
channels/
  base.py
  last_value.py
  topic.py
  binop.py
  context.py
checkpoint/
  base.py
  memory.py
  serde/
prebuilt/
  chat_agent_executor.py  # create_react_agent 的实现
  tool_node.py
```

阅读心法：**先 demo 再源码**。先用框架跑通最小例子，再把那个例子的执行流程"在源码里走一遍"。

<details>
<summary>按需展开 · 为什么读源码</summary>

类比：开车的人多，懂发动机原理的人少。但能修车、能改装、能造车的人，永远是更稀缺的。

具体收益：

- 出 bug 时不用瞎猜（"为什么 state 没更新？"——你看一眼 channel 实现就知道了）
- 性能优化心里有数（哪些操作 O(n)、哪些操作 O(1)）
- 设计自己 Agent SDK 时有「最佳实践参考」（第 73 课 我们就要造一个）
- 面试时谈源码，比谈使用经验高一档

</details>

<details>
<summary>按需展开 · 阅读路线推荐</summary>

按这个顺序读最好懂：

1. `graph/state.py` 的 `StateGraph` 类（30 分钟）
2. `pregel/__init__.py` 的 `Pregel` 类签名（10 分钟，先认识接口）
3. `pregel/loop.py` 的 `tick`（重点，1 小时）
4. `pregel/algo.py` 的 `prepare_next_tasks` 和 `apply_writes`（1 小时）
5. `channels/last_value.py` + `topic.py`（30 分钟）
6. `checkpoint/base.py` 和 `memory.py`（30 分钟）
7. `prebuilt/chat_agent_executor.py`（看官方 ReAct 怎么写，0.5 小时）
8. `pregel/_runner.py`（最难，留到最后）


**关键 commit 推荐**


- 加入 Pregel 模型的初版 commit（搜 commit message "pregel"）
- 引入 interrupt 的 commit
- v0.2 里 Send / Command 的引入

不必每行都懂，**先看主线，跳过细枝末节**。

</details>

## 第 2 步 · 节点调用了谁，谁又决定下一步

### StateGraph 内部

#### add_node 做了什么

打开 `graph/state.py` 找 `def add_node`：

```python
def add_node(self, node, action=None, *, metadata=None, input=None, retry=None):
    if isinstance(node, str):
        name, action = node, action
    else:
        action = node
        name = getattr(action, "name", None) or action.__name__
    self.nodes[name] = StateNodeSpec(
        runnable=coerce_to_runnable(action),
        metadata=metadata or {},
        input=input or self.schema,
        retry_policy=retry,
    )
```

关键：所有 node 被包成 `Runnable`（LangChain 的统一抽象，提供 invoke / batch / stream / astream）。

#### add_edge / add_conditional_edges

`edges` 存 set 自动去重普通边；`branches[source][name] = Branch` 存条件边（同名分支再写会静默覆盖，名字别重）。Branch 含 `condition`（执行时才调的路径函数）、`ends`（返回键到节点名映射）和 `then`。只存拓扑的好处：编译期检查节点名拼错与入口缺失、`draw_mermaid()` 自动生成流程图、同一张拓扑兼容 invoke/ainvoke/stream。

```python
self.edges.add((source, target))  # 普通边
self.branches[source][name] = Branch(condition, ends, then)  # 条件边
```

存的是「图的拓扑」，没有任何执行逻辑。

#### compile 的产物

```python
def compile(self, checkpointer=None, interrupt_before=None, interrupt_after=None, ...):
    self._validate()
    return CompiledStateGraph(
        builder=self,
        nodes={k: PregelNode(...) for k, v in self.nodes.items()},
        channels=self._build_channels(),
        ...
    )
```

`CompiledStateGraph` 才是真正可跑的对象，继承自 `Pregel`。它做了：

- 把每个 node 变成 `PregelNode`（含 channels_in / channels_out / triggers / writers）
- 把 state schema 变成 channels（每个字段一个 channel）
- 把边变成 channel 订阅关系

记住：**StateGraph 是搭积木，CompiledStateGraph / Pregel 才是引擎**。

### Pregel 模型简介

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
- 容易做 streaming（一个 superstep 一个事件）

### Pregel 在 LangGraph 中的实现

#### 主循环 PregelLoop

`pregel/loop.py`，简化伪代码：

Pregel 一次 `tick()` 是一个超级步：按 channel 版本与 `versions_seen` 差异算本轮任务，无任务返回 False 让外层 while 自然退出；任务并发跑但写入先攒在 task.writes，步末统一 apply 再升版本存 checkpoint。统一写入保证结果不依赖先后完成顺序；因此同轮两个并行任务写同一默认 LastValue 字段会报 `InvalidUpdateError`（需配 reducer）。

```python
class PregelLoop:
    async def tick(self) -> bool:
        # 1. 选出本轮要跑的 task
        self.tasks = prepare_next_tasks(
            self.checkpoint, self.channels, self.nodes, self.step,
        )
        if not self.tasks:
            return False  # 没活了，退出
        # 2. 执行（可并发）
        async for fut in run_with_retry(self.tasks):
            await self.put_writes(fut.id, fut.writes)
        # 3. 应用写入到 channels（同步屏障）
        apply_writes(self.checkpoint, self.channels, self.tasks)
        # 4. 持久化 checkpoint
        if self.checkpointer:
            await self.checkpointer.aput(self.config, self.checkpoint, ...)
        self.step += 1
        return True
```

外层：

```python
while await self.tick():
    pass
```

#### PregelExecutableTask

同一节点被 `Send` 扇出 5 次对应 5 个不同 `id`/`input` 的 task 实例。`writes` 缓冲本实例写入步末统一应用，`triggers` 用于更新 `versions_seen`。核心是确定性 `id`：已完成写入按 id 记入 checkpoint_writes，中途崩溃重启时凭它认出已完成的 3 个不重跑、只补剩余 2 个；`path` 区分嵌套子图命名空间。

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

#### prepare_next_tasks

`pregel/algo.py`：

- 看每个节点 `triggers`（订阅的 channel）有没有"被更新过"
- 有更新 → 该节点入选本轮 task
- 通过 `Send` 包发起的 fan-out 也在这里展开

把同一步的两个节点画在一行。若其中一个先返回，另一个是否马上读到它刚写的内容？先预测，再找数据什么时候从待提交变成可读。

### Channel：节点间通信

#### LastValue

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

#### Topic

`channels/topic.py`：append 模式，所有写入都保留。`messages` 字段就是 Topic（叫 `add_messages`）。

`update(values)` 返回 True 表示值变了，框架才 bump 版本触发订阅节点（乱返 False 会写了不更新）。`Topic` 纯 `extend` 追加。精确纠偏：messages 的 `add_messages` 底层其实是 `BinaryOperatorAggregate` 而非纯 Topic——它多做同 ID 消息更新和类型转换，而 Topic 重复值也照加两份。

```python
class Topic(BaseChannel):
    def update(self, values):
        self.values.extend(values)
        return True
```

#### BinaryOperatorAggregate

`channels/binop.py`：用任意二元算子聚合（求和 / 取最大 / 拼接）。

`Annotated[int, operator.add]` 让并行两路各返 `counter:1` 时不冲突而是折叠累加成 +2（默认 LastValue 会报错）；也能拼列表（`Annotated[list, add]`）或写 max 取最大值。自定义二元算子必须满足结合律（最好也满足交换律），否则并行结果顺序不同结果不同——减法、除法这类非结合算子别用来合并并发写入，合并字典可用 `{**a, **b}` 且注意键冲突顺序。

```python
from operator import add
counter: Annotated[int, add]   # 多个写入会被加起来
```

#### Context

`Context` 放 db 连接池等运行时依赖不进 checkpoint：连接含 socket 不可序列化、隔天恢复该注入新连接、密码不随快照落库（经 `context_schema`+Runtime 或旧版 config 注入）。安全延伸：登录 `user_id` 和租户角色也从服务端可信 Context 传入，别放用户初始输入可写的 State 里防传 `"admin"` 覆盖身份。

把"运行时依赖"（如 db connection）注入到节点，不参与 checkpoint。

### 原理推演 · 同一步里先完成的写入，会立刻被另一节点读到吗？

在采用分步更新的图中，设开始时 count 为 0，A 与 B 同一步都读到 0，分别提交加一的增量。加法合并后下一步能看到 2。若 B 必须依据 A 计算出的新值做判断，应通过依赖把 B 放到后一步。在自己安装的版本跟踪读取、写入暂存和合并三个位置，别用日志打印顺序推断可见性。

<details>
<summary>按需展开 · 流式实现</summary>

`Pregel.astream`：

```python
async def astream(self, input, config=None, *, stream_mode="values"):
    async with PregelLoop(...) as loop:
        while await loop.tick():
            for chunk in loop.output(stream_mode):
                yield chunk
```

stream_mode 几种：

- `values`：每个 superstep 后输出完整 state
- `updates`：只输出本 step 的增量
- `messages`：输出 LLM token 级流式（基于 LangChain callback）
- `debug`：极详细，包含每个 task 的输入输出

底层用 Python 的 async generator + 协程，把 LLM 流式 token 也透传出来。

</details>

## 第 3 步 · 恢复时究竟重跑了哪一段

### 中断（interrupt）实现

人工审批 / 长任务暂停 必备。

#### 静态 interrupt

`compile(interrupt_before=["payment"])`：在执行 `payment` 节点前 PregelLoop 直接 break，把状态保存。下次 `invoke(None, config)` 时从 checkpoint 恢复继续跑。

#### 动态 interrupt

```python
from langgraph.types import interrupt
def node(state):
    answer = interrupt({"question": "你确认转账吗？"})
    return {"confirmed": answer}
```

源码里：`interrupt()` 抛出 `GraphInterrupt` 异常 → PregelLoop catch → 标记任务挂起 → 持久化 → 等待 `Command(resume=...)` 注入。

阅读时找：`pregel/_runner.py` 中的 `GraphInterrupt` 处理分支。

### Checkpointer 设计

#### 数据模型

`channel_values` 存各通道当前真实值，`channel_versions` 记各通道版本号，`versions_seen` 记每个节点上次消费时的版本表——调度就是对比“某节点订阅通道的当前版本 > 它见过的版本”则触发它，跑完更新它的 seen，普通边/分支/循环统一这一套规则。`pending_sends` 存未消费的分发任务防崩溃丢并行派发；配合另存的 checkpoint_writes 记录已完成任务写入，才能做到恢复不重不漏。

```python
class Checkpoint(TypedDict):
    v: int
    id: str           # 当前 checkpoint id
    ts: str           # ISO 时间
    channel_values: dict
    channel_versions: dict
    versions_seen: dict[node, dict[channel, version]]
    pending_sends: list
```

#### 父子关系

每个 checkpoint 通过 `parent_checkpoint_id` 指向上一个，形成链。同一个 thread 是一条链，分叉（fork）会产生子链——这就是 time-travel debugging 的基础。

#### 存储后端

- `MemorySaver`：内存（开发用）
- `SqliteSaver` / `AsyncSqliteSaver`：单机持久化
- `PostgresSaver`：生产
- 字段：`checkpoints` 表 + `writes` 表（增量写入，避免每次复制全量 state）

#### 序列化

`checkpoint/serde/jsonplus.py`：基于 msgpack，支持 datetime / set / Pydantic 等扩展。每个对象前缀类型 tag，解码时按 tag 还原。

如果你存了自定义类，没注册 serde → 反序列化失败 → 一定要看这块代码。

只在自己的实验节点入口、中断后和写入后记录事件。分别对比拒绝、通过和恢复的顺序。把“节点从头执行”和“业务库新增一行”画成两列，逐行核对。

## 第 4 步 · 把发现写成下次还能用的测试

### 边读边记笔记

强烈建议用 Obsidian / 你的 vault：

- 每个核心类一篇笔记（StateGraph / Pregel / PregelLoop / Channel / Checkpoint）
- 每篇含：作用 / 关键方法 / 关键字段 / 我画的时序图 / 我的疑问
- 搭一个 graph view，看看依赖关系

笔记越啰嗦越好，三个月后回头你会感谢自己。

把容易随版本改变的行号放进阅读记录。测试只断言恢复后可见的行为，例如按同一请求号查询只能得到一份业务回执。

### 实战：给 _runner.py 加中文注释 + 写博客

#### 加注释

fork 一份 langgraph，在 `pregel/_runner.py` 的每个函数 / 关键分支加中文注释。例：

三条注释抓意图：指数退避给过载服务恢复时间；只重试超时/429 等瞬时错误（401 密钥错、参数错重试白花钱）；`GraphInterrupt` 永不重试——它是 `interrupt()` 故意抛出的“暂停存档等审批”控制流信号不是故障，若被笼统 except 当失败重试会反复中断永远进不了等待审批状态（CancelledError 同理不能吞）。读源码写注释用四问：谁调用我、我改哪状态、哪些分支提前抛/返回、崩了谁保证幂等。

```python
async def arun_with_retry(task, retry_policy, ...):
    """
    带重试地跑一个 task。
    设计点：
    - 每次重试前 sleep 指数退避
    - 只对 retry_policy.retry_on 中的异常重试
    - GraphInterrupt 永远不重试（语义错误）
    """
    ...
```

PR 不一定能合并（项目主语为英文），但你的注释版可以放自己 GitHub 仓库。

#### 写博客

主题建议（任选一）：

1. 《一图读懂 LangGraph 的 Pregel 模型》
2. 《我把 LangGraph checkpoint 表结构搞懂了》
3. 《LangGraph interrupt 是怎么实现的》
4. 《为什么 LangGraph 把 channel 抽象出来——和 Pregel 的关系》

每篇配 3-5 张时序图 / 流程图。这种博客在中文 AI 社群极少，很容易出圈。

### 练习

1. 画 Pregel 一次 superstep 的时序图（含 prepare_next_tasks → run → apply_writes → checkpoint）
2. 给一个最小 demo（2 个节点，1 条边）打断点，单步看 PregelLoop 是怎么跑的
3. 自己实现一个最简版 LastValue Channel（10 行），跑通一个 toy 状态机
4. 用 SqliteSaver 跑同一个 graph，停下来，重启进程恢复 → 观察 thread / checkpoint 表的变化
5. 把你的注释版 fork push 到 GitHub，README 写阅读顺序

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 一句话开场（用到再查）</summary>

会用框架的人多，懂框架的人少。这一课我们一起把 LangGraph 拆开看，搞懂它的"图执行引擎"是怎么写的——既能让你写 bug 时一眼看出根因，也是面试 Agent 工程师的硬通货。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · Pregel 超步**

两个并行节点同时更新同一个没有 reducer 的字段，会发生什么？

**自测 2 · channel 是状态容器**

两个并行分支同时往一个列表字段写结果，如果该字段没有配置 reducer 会发生什么？配上 `add_messages` 后又会怎样合并？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. Pregel 超步**

- 直觉：每个 superstep 并行执行被激活的节点，读取上一步 channel 的值，写入更新；全部完成后进入下一步，类似 BSP 同步屏障。
- 卡点：以为节点之间随意并发读写；同一步内的节点看到的是上一步的状态。

**2. channel 是状态容器**

- 直觉：每个 State 字段对应一个 channel，类型决定合并方式：LastValue 覆盖、Topic 累积、BinaryOperator 用 reducer。
- 卡点：把 reducer 当成函数调用；它决定的是"多份写入怎么合并"。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 读 LangGraph 源码前先锁定版本：`pip show langgraph` 看版本，再 checkout 到对应 tag/commit。当前 `main` 的 `libs/langgraph/langgraph/pregel/__init__.py` 只有 4 行 re-export（`from langgraph.pregel.main import NodeBuilder, Pregel`），直接在旧路径找实现会扑空。
- 核心抽象：Pregel 超步（super-step）执行模型——每个超步激活一批节点并行执行，更新通道（channels）状态，再决定下一超步激活哪些节点；checkpoint 在超步边界持久化，`interrupt` 通过抛出特殊中断信号暂停。
- 源码阅读方法：从 `StateGraph.compile()` → `Pregel.stream/invoke` → 通道与 checkpoint saver 接口，沿一条最小图执行链读；不要从目录第一行开始通读。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] 能口述 Pregel 模型的三步循环
- [ ] 看过 `pregel/loop.py` 的 tick 方法源码
- [ ] 理解 LastValue / Topic / BinaryOp 三种 channel 区别
- [ ] 看过 checkpointer 的表结构 + 序列化
- [ ] 在自己的 LangGraph 里读懂过一次 trace
- [ ] 完成 _runner.py 中文注释
- [ ] 写完一篇源码博客并发出去

</details>

## 本课验收

在安装版本中定位中断、保存、恢复三个调用点，记录版本和函数名。画出业务提交后、检查点保存前退出时哪些代码会再执行。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

记录包版本、实际调用栈里的保存与恢复函数名，别照抄别的版本的行号。正确的重放证据可以是节点进入两次，同一请求号的业务记录仍只有一条。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -c "import importlib.metadata as m, inspect; from langgraph.graph import StateGraph; print(m.version('langgraph'), inspect.getfile(StateGraph)); print(inspect.signature(StateGraph.compile))"
```

---

原作者 Karovia · [W11-LangGraph源码导读](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W11-LangGraph%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./71-可观测性、容量与故障定位.md)　·　[主线目录](./index.md)　·　[下一课 · 73 写mini-agent-sdk →](./73-写mini-agent-sdk.md)
