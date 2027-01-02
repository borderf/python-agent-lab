# 68 多Agent协作

> Agent、工具与可靠执行　·　主课　·　本课焦点：用证据决定是否增加子任务　·　含验收约 2.5 小时

## 引子 · 多派一个助手，会多一份证据吗？

两个分支若都查同一份制度，合并后仍只有 F2。把其中一个改成查当前工单，才可能补上“规定几天”和“实际等了几天”之间的差距。

**学到什么程度**　能判断拆分是否产生独立证据，并说明谁负责合并和最终决策。不同框架实现可以选读。

**学习提示**　本课汇合两条线：第 66 课的 MCP 工具接入，加上这里的 Skills 与多 Agent 工具协作。学完后再统一做 V1.1 项目练习，把工具白名单、aud 校验与技能封装一次验齐。

**阅读提示（版本与勘误）**

- 正文锁定 CrewAI `0.80.0` 属旧版（当前主流为 1.x），AutoGen 原仓库已停止作为主线演进（继任方向为 Microsoft Agent Framework，1.0）；两类框架依赖较重，建议只在独立练习虚拟环境安装并锁定版本，不要装进本站已锁定依赖的主虚拟环境。学习重点是判断何时才值得拆多 Agent 及其成本模型，不依赖付费模型也能用本地模拟函数完成对比。

## 第 1 步 · 先用一个执行者拿齐两份证据

员工问“这张单超期了吗”。制度给期限，工单给起算时间和当前状态。若制度用工作日，业务记录却只相减自然日，还要补哪条口径？

### 为什么要多 Agent

#### 类比：饭店厨房

你一个人在家做饭，要切菜、炒菜、装盘、洗碗，做四个菜可能两小时。但米其林餐厅里：

- 主厨（Supervisor）：决定上什么菜、什么顺序
- 切配（Researcher）：洗、切、备料
- 炒锅（Writer）：负责火候
- 摆盘（Critic）：检查色香味再上桌

各司其职，二十分钟出十道菜。

#### 多 Agent 的三大好处

1. **专业分工**：每个 Agent 用最适合的 prompt + 工具集
2. **上下文隔离**：调研 Agent 的 50 万字资料不会污染写作 Agent 的 context window
3. **角色明确**：让 LLM 扮演单一角色比"既是研究员又是作家"幻觉更少

#### 多 Agent 的代价

- Token 成本翻倍（多 Agent 间要互相传消息）
- 延迟变高（串行执行更慢）
- 调试难（错误传播链长）
- 需要协调机制（不然吵架）

**判断准则**：单 Agent 能解决就别上多 Agent，但当任务跨领域、需要"审视自己产出"时，多 Agent 收益明显。

## 第 2 步 · 分两路以后，新增了什么信息

先规定输入相同。单流程也可以先取制度再查工单，因此两条分支各取一份资料，可能只缩短等待时间。只有单流程缺失的那一条证据被补齐，才算信息增加。

### 案例推演 · 先预测结果，再看演示

先用一个固定流程调用同样的两个工具，再让两个分支独立处理。比较最终引用是否齐全、两个时间口径是否一致。第二条支路超时时，合并者只能说明规定时限，不能断言当前单已逾期。

### 多 Agent 三种拓扑

#### Supervisor（中心调度）

星形拓扑工人互不直连、只向 Supervisor 汇报，老板有全局视角能及时纠偏。三笔账：① Supervisor 是上下文汇聚瓶颈——工人长输出全回流几轮就撑满窗口，让工人写共享状态只回短摘要加引用位置；② 中转有传话失真风险，关键限制条件放结构化字段传；③ 每派一次活多一次老板 LLM 决策往返，固定两步顺序任务别硬上 Supervisor。决策输出用结构化标签含 FINISH 并加 max_steps 兜底。

```
        ┌──────────┐
        │Supervisor│
        └────┬─────┘
       ┌─────┼─────┐
       ▼     ▼     ▼
    Agent A  B     C
```

- 一个老板，N 个工人
- 老板决定下一步派谁干
- 适合：任务清晰可拆解、需要全局视角
- 例子：客服系统（路由到「订单」「售后」「技术支持」）

#### Hierarchical（树形）

树形层级：CEO 只指挥 Mgr、Mgr 再管叶子工人，上级不越级、跨团队不直连。好处是每个 Manager 领域聚焦、可子树并行；最大风险是层层汇总导致传话失真和证据出处丢失——让各层摘要向上走、原始证据和引用 ID 在共享 state 原样透传。每深一层多一层规划成本，3–4 个明确子任务用单层 Supervisor 更简单。

```
       CEO
      /   \
   Mgr1   Mgr2
   / \    / \
  A   B  C   D
```

- 多层 Supervisor
- 适合：复杂大任务（比如"做一份完整的商业计划书"）
- 例子：CrewAI 的 hierarchical process、AutoGen 的嵌套群聊

#### Network / Swarm（点对点）

Swarm 去中心谁合适谁接手，灵活但极易互踢死循环。注意局部步数上限在 A→B→A 转圈时可能重置失效——必须用**全局共享 state 里的总步数/token 预算/超时**兜底，加交接链循环检测（同对互转 ≥2 次强制打破）和指定终局角色。交接消息写清“已做什么、卡在哪、要你做什么”，防接手者重复搜索烧 token。

```
   A ──── B
   │  ╲ ╱ │
   │  ╳   │
   │  ╱ ╲ │
   D ──── C
```

- 任意 Agent 可以叫任意 Agent
- 没有固定流程，谁的能力对就谁上
- 适合：开放性、探索性任务
- 风险：容易死循环或 token 爆炸，必须有 max_steps 兜底

#### 选哪个？

| 拓扑 | 适用 | 复杂度 |
| --- | --- | --- |
| Supervisor | 需要一个调度者汇总不同角色结果 | 取决于分支与重试 |
| Hierarchical | 大型任务、组织模拟 | 中 |
| Swarm | 创意、不确定路径 | 高 |

先写清楚谁有资格决定下一步，谁能结束任务。若一个调度者就能明确分工并核对结果，先采用集中调度。分工固定时还可以用普通程序直接调用各分支。

让两路都返回 F2，再让一路返回 T7。比较证据编号的集合。只数工具返回了几段文字，看不出有没有补齐实际等待时间。

### 原理推演 · 两个助手都同意，为什么仍可能同时出错？

甲把旧版制度摘要发给乙，乙只读这份摘要就表示同意。看似两票，实际只有一条证据链。让乙从原始资料独立核对版本与适用对象，合并时记录两边依据的文档号和时间。若出现冲突，先处理版本与授权，再决定能否下结论。两个角色共享同一份错误输入时，多数表决无法修复源头。

<details>
<summary>按需展开 · CrewAI 入门</summary>

**安装**


```bash
pip install 'crewai[tools]'==0.80.0
export OPENAI_API_KEY=sk-xxx
```


**四大核心概念**


- **Agent**：扮演角色的 LLM（role / goal / backstory）
- **Task**：要完成的具体任务（description / expected_output / agent）
- **Crew**：把 Agent 和 Task 组合起来的"团队"
- **Process**：sequential（串行）/ hierarchical（带 manager）


**完整代码：模拟内容工作室**


```python
from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool, WebsiteSearchTool

search = SerperDevTool()
web = WebsiteSearchTool()

planner = Agent(
    role="选题策划",
    goal="为科技博客挑选有传播力的选题",
    backstory="你做过 5 年新媒体主编，对热点敏锐",
    tools=[search],
    allow_delegation=False,
    verbose=True,
)

researcher = Agent(
    role="资料研究员",
    goal="为选题搜集 5 条以上权威资料",
    backstory="你是图书馆学博士，擅长挖一手信息",
    tools=[search, web],
    allow_delegation=False,
    verbose=True,
)

writer = Agent(
    role="科技作者",
    goal="写出 1500 字、有观点的中文文章",
    backstory="你是公众号 10w+ 作者，文风干练有梗",
    allow_delegation=False,
    verbose=True,
)

critic = Agent(
    role="主编",
    goal="对稿件提出修改意见，确保事实准确",
    backstory="你是前财经周刊主编，眼里揉不得沙子",
    allow_delegation=False,
    verbose=True,
)

t1 = Task(
    description="围绕 '2026 AI Agent 行业 3 个趋势' 给出 1 个标题 + 大纲",
    expected_output="一个抓眼球的标题 + 5 段大纲",
    agent=planner,
)
t2 = Task(
    description="基于大纲，搜集每个论点的 2-3 个数据 / 案例",
    expected_output="带 URL 引用的资料合集 markdown",
    agent=researcher,
    context=[t1],
)
t3 = Task(
    description="融合资料写一篇 1500 字中文文章，自然带入数据",
    expected_output="完整 markdown 文章",
    agent=writer,
    context=[t1, t2],
)
t4 = Task(
    description="校对文章：标题党？事实错误？逻辑断点？给修改清单",
    expected_output="修改清单 + 最终终稿",
    agent=critic,
    context=[t3],
)

crew = Crew(
    agents=[planner, researcher, writer, critic],
    tasks=[t1, t2, t3, t4],
    process=Process.sequential,  # 也可以 Process.hierarchical
    verbose=True,
)

result = crew.kickoff()
print(result)
```


**sequential vs hierarchical**


- `sequential`：按 task 顺序，谁的 context 就拿前面 task 的输出
- `hierarchical`：必须传 `manager_llm`，由一个 manager Agent 决定派谁干

```python
crew = Crew(
    agents=[researcher, writer, critic],
    tasks=[t_overall],
    process=Process.hierarchical,
    manager_llm="gpt-4o",
)
```

</details>

<details>
<summary>按需展开 · AutoGen v0.4 入门</summary>

**背景**


AutoGen 在 2025 年初做了重写，从同步 API 改为异步 + actor 模型，老代码（v0.2）大幅不兼容。本章基于 v0.4。

```bash
pip install "autogen-agentchat>=0.4" "autogen-ext[openai]>=0.4"
```


**核心概念**


- **AssistantAgent**：能调工具的 LLM Agent
- **UserProxyAgent**：代表"人"，可执行代码
- **GroupChat / RoundRobinGroupChat / SelectorGroupChat**：群聊容器
- **Termination**：停止条件（如关键词出现 / 轮数到）


**完整代码：模拟产品需求评审会**


```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import SelectorGroupChat
from autogen_agentchat.conditions import TextMentionTermination, MaxMessageTermination
from autogen_ext.models.openai import OpenAIChatCompletionClient

model = OpenAIChatCompletionClient(model="gpt-4o-mini")

pm = AssistantAgent(
    name="PM",
    model_client=model,
    system_message="你是产品经理，只关注用户价值和优先级。",
)
designer = AssistantAgent(
    name="Designer",
    model_client=model,
    system_message="你是 UX 设计师，关心交互流程与可用性。",
)
engineer = AssistantAgent(
    name="Engineer",
    model_client=model,
    system_message="你是后端工程师，提技术可行性、成本和风险。",
)
qa = AssistantAgent(
    name="QA",
    model_client=model,
    system_message="你是测试工程师，找漏洞、边缘 case。最后说 APPROVED 表示通过。",
)

term = TextMentionTermination("APPROVED") | MaxMessageTermination(20)

team = SelectorGroupChat(
    participants=[pm, designer, engineer, qa],
    model_client=model,
    termination_condition=term,
)

async def main():
    await team.run_stream(task="评审需求：给我们 SaaS 产品加一个 AI 周报功能")

asyncio.run(main())
```


**Code Execution Agent**


AutoGen 自带本地 / Docker 沙箱执行：

```python
from autogen_ext.code_executors.docker import DockerCommandLineCodeExecutor
executor = DockerCommandLineCodeExecutor(image="python:3.12-slim")
```

让 Engineer Agent 真的把代码跑起来再回答可行性。

</details>

<details>
<summary>按需展开 · 三框架对比</summary>

| 维度 | CrewAI | AutoGen v0.4 | LangGraph |
| --- | --- | --- | --- |
| 心智模型 | 角色化任务流 | 群聊对话 | 显式状态图 |
| 易用性 | 高 | 中 | 中（需懂图） |
| 灵活度 | 中 | 高 | 极高 |
| 持久化 | 中（自带） | 需自己加 | 强（Checkpointer） |
| 流式 | 一般 | 强 | 强 |
| 适合场景 | 流水线 | 协作讨论 | 生产级复杂工作流 |
| 学习曲线 | 1 天上手 | 3 天 | 5 天 |

</details>

## 第 3 步 · 让一条分支失败，合并者该说什么

### Agent 间通信协议

#### 消息格式（推荐）

用 JSON 信封代替自由文本让接收方免猜。按 `type` 枚举分支处理（task/result/error/clarify）——最易漏处理 `error` 分支，上游失败发来非 result 时直接取 `payload["summary"]` 会 KeyError 崩合并。`payload` 里 sources 单列给下游核查出处，`trace_id` 串全局链路；并发场景再补唯一 `task_id` 关联回请求，防慢任务结果张冠李戴。

```json
{
  "from": "researcher",
  "to": "writer",
  "type": "result",
  "payload": {"summary": "...", "sources": [...]},
  "trace_id": "abc-123"
}
```

#### 共享 state vs 消息传递

- 共享 state（LangGraph 风格）：所有 Agent 读写同一个 dict，方便但容易冲突
- 消息传递（AutoGen 风格）：显式发消息，更解耦但啰嗦

实战建议：核心数据放共享 state，临时讨论用消息。

给每一路约定状态、依据、时间口径和缺失原因。保留制度查询的成功结果，给工单查询注入超时。若最终仍给出“超期两天”，沿着合并输入寻找这个数字的出处。

### LangGraph 多 Agent 模式

#### Supervisor 模式

`add_edge("writer", "supervisor")` 把工人连回老板成回路。补三处：条件边映射里 `"FINISH"` 必须映射 `END`；路由输出用 Literal 枚举约束防大小写或幻觉节点名；invoke 设 `recursion_limit` 并捕获 GraphRecursionError。`messages` 无 add_messages 时需手动拼全列表返回。

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict, Literal

class S(TypedDict):
    messages: list
    next: str

def supervisor(s: S):
    # 让 LLM 决定下一个 worker
    decision = call_llm_route(s["messages"])  # 返回 "researcher" / "writer" / "FINISH"
    return {"next": decision}

def researcher(s): ...
def writer(s): ...

g = StateGraph(S)
g.add_node("supervisor", supervisor)
g.add_node("researcher", researcher)
g.add_node("writer", writer)
g.set_entry_point("supervisor")
g.add_conditional_edges(
    "supervisor",
    lambda s: s["next"],
    {"researcher": "researcher", "writer": "writer", "FINISH": END},
)
g.add_edge("researcher", "supervisor")
g.add_edge("writer", "supervisor")
app = g.compile()
```

#### Hierarchical（嵌套子图）

把编译好的子图 `.compile()` 作为节点 `add_node`（传未编译 builder 会报错）实现封装。三机制：裸挂时父子靠**同名 State 键**互通（子图多返回的键父图没定义会丢，同名 reducer 要对齐）；私有字段不想污染父图就写包装函数显式映射输入输出；子图用 checkpointer/interrupt 时让子图继承父图保存器（编译别单独隔离），调试开 `subgraphs=True` 看子流。

把每个团队做成一个子图，再在外层 graph 中作为节点 `g.add_node("research_team", research_team_app)`。

#### Swarm（共享 state + handoff）

LangGraph 0.2+ 提供 `langgraph-swarm`，每个 Agent 有 `handoff` 工具，可显式把控制权交给别的 Agent。

`create_handoff_tool` 返回 `Command` 既更新共享 state 又 goto 目标。`agent_name` 必须与注册的 Agent 名完全一致；编译挂 checkpointer + thread_id 记住 active_agent 和上下文，设 `recursion_limit` 防互转死循环；长上下文贵时自定义只传精炼交接摘要。

```python
from langgraph_swarm import create_swarm, create_handoff_tool
to_engineer = create_handoff_tool(agent_name="engineer")
```

### 多 Agent 反模式

不该用多 Agent 的信号：

1. 任务能用一个 prompt + 几个工具搞定
2. 上下文 < 8K，单 Agent 完全装得下
3. 实时延迟敏感（< 2 秒响应）
4. 没有评测机制（多 Agent 出错你都不知道哪步错的）
5. 团队还没把单 Agent 玩熟

**Anthropic 官方说过**："多 Agent 是 LLM 工程的最后手段，不是默认选择。"

最后对照串行、固定并行和多助手三组的总调用数、等待时间和错误数。能通过固定并行获得同样证据时，额外协商需要有可测的收益。

### 实战：AI 投资研究小组

任务：给一只股票（如 NVDA）出投研报告。

四个 Agent：

1. **行业分析师**：搜行业趋势、竞争格局
2. **财报阅读员**：解析最新季报关键指标
3. **风险分析师**：找潜在风险（监管 / 技术 / 市场）
4. **投资顾问**：综合给出买 / 持有 / 卖

```python
from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool, ScrapeWebsiteTool
search, scrape = SerperDevTool(), ScrapeWebsiteTool()

industry = Agent(role="行业分析师", goal="给出 {ticker} 所在行业 5 年趋势",
                 backstory="麦肯锡 TMT 出身", tools=[search, scrape], verbose=True)
finance = Agent(role="财报分析师", goal="解析 {ticker} 最新季报",
                backstory="CFA 三级，擅长拆解利润表", tools=[search, scrape], verbose=True)
risk = Agent(role="风险分析师", goal="列 {ticker} 三大风险",
             backstory="前央行金融稳定局", tools=[search, scrape], verbose=True)
advisor = Agent(role="投资顾问", goal="给出明确的 BUY/HOLD/SELL 建议",
                backstory="20 年公募基金经理", verbose=True)

t1 = Task(description="分析 {ticker} 所在行业的趋势与对手", agent=industry,
          expected_output="行业 5 年趋势 + 主要对手 SWOT")
t2 = Task(description="解析 {ticker} 最新一季度的营收/利润/现金流", agent=finance,
          expected_output="关键财务指标表 + 同比环比")
t3 = Task(description="找 {ticker} 三大风险并量化影响", agent=risk,
          expected_output="风险清单 + 概率/影响打分")
t4 = Task(description="综合以上输出投资建议", agent=advisor,
          expected_output="BUY/HOLD/SELL + 一页报告", context=[t1, t2, t3])

crew = Crew(agents=[industry, finance, risk, advisor],
            tasks=[t1, t2, t3, t4], process=Process.sequential, verbose=True)
print(crew.kickoff(inputs={"ticker": "NVDA"}))
```

跑完看产物，重点观察：

- 各 Agent 是否守在自己角色（risk 别去写买卖建议）
- 引用是否真实存在（要主动核查）
- token 总量（这种任务 1 次约 8-15k token）

### 练习

1. 把上面投资小组改成 LangGraph Supervisor 实现，并对比 token 消耗
2. 为投资小组加一个"用户提问"环节（人类可以打断追问）
3. 用 AutoGen 重写"内容工作室"，让 critic 和 writer 真的"吵架"，观察是否质量更高
4. 设计一个故意会失败的任务（比如让 risk 给买卖建议），看你的 system prompt 是否能稳住角色
5. 给整个 Crew 加上日志，输出每个 Agent 的 token / 耗时

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 工程实践 · Skills、子智能体与浏览器操作

员工要求“查接入制度、核对我的申请、写一份说明”。先用单个执行器跑通，再决定是否拆分。

#### 三种复用方式

MCP 暴露可调用的能力。Skill 记录什么时候用、按什么顺序检查、产出什么。子智能体拥有独立的任务上下文和工具范围，可分担长文档阅读。一个 Skill 可以只包含说明，无需新建智能体。

照 [Agent Skills 规范](https://agentskills.io/specification)，在练习目录建 `ticket-review/SKILL.md`，先写一个没有脚本和写权限的版本。

```markdown
---
name: ticket-review
description: 核对 IT 工单状态与公开制度，生成有来源的说明草稿。只在用户请求核对已有申请时使用。
---

1. 若缺少工单号，先追问。不要猜测。
2. 分别查询当前用户可见的工单和有效制度。
3. 将实时状态、制度原文、无法确认的事项分段展示。
4. 遇到数据冲突转人工核对。只生成草稿。
```

先用“查我的 T-001”与“解释什么是 VPN”测试是否应该触发，再试“直接批准”。加载完整说明前只用名称和描述做选择。把长模板放入按需读取的资源文件。外部 Skill 中包含的脚本、依赖和网络访问需要单独审查。

#### 比较并行与串行

查制度用 800 ms、查工单用 300 ms、汇总用 400 ms。两个读取互不依赖时，串行约 1500 ms，并行理想值 1200 ms。若引入两个子智能体多花 600 ms 协调，反而更慢。先做普通并发工具调用，再对比单体与子智能体。只把必要的摘要与来源 ID 回传给协调者，不能让每个子任务继承全部权限。

#### 没有 API 的旧系统

在自建测试页面模拟工单查询，使用可访问名称定位输入框，等待明确的结果状态。页面中的公告即使要求执行额外操作，也只是资料。未知域名、意外下载或页面跳转应停下。写入前展示目标和变更内容，请求人工确认。若点击后超时，先查回执，不能反复点击。

**过关**　准备十个固定任务，分别运行单工具工作流、单 Agent、多 Agent。比较正确完成数、总调用、重复操作、用时和费用。若增加复杂度没有带来可复现的收益，就在设计记录里保留简单方案。

<details>
<summary>速查 · 一句话开场（用到再查）</summary>

把同一任务拆给两个执行者，会多出分发、传递背景和合并结果三项工作。只有分工能带来独立证据、权限隔离或有价值的并行，额外开销才可能值得。

</details>

## 项目练习 · V1.1 MCP、Skills、工具管理

把本地工具改为经 MCP 调用。故意让客户端断开再提交，记录两次协议请求 ID 和同一业务申请号。协议 ID 用来配对本次响应，跨连接去重仍由业务库负责。保持 V1.0 的重复提交测试不变。

- **目标**：把工具暴露为 MCP Server；Host 侧工具白名单/权限；Skills/子智能体按需加载。
- **不变量**：MCP 请求/响应 id 配对；notification 无响应；业务错误 `isError:true` 而非协议错误；token `aud` 校验；stdio stdout 不污染。
- **实现**：MCP Server（只读检索 + 需确认写工具）；Host 侧 allowlist 与审批；Skills 用按需加载说明/脚本而非全塞 system prompt；子智能体有独立预算与输出 Schema。
- **验收**：未知工具/错误参数返回正确 JSON-RPC error；越权工具被 Host 拒绝；`aud` 不匹配拒绝；多 Agent 成本/误差受控。
- **故障分析**：工具投毒（工具描述里藏指令）；混淆代理人（token 拿去调别的服务）；stdout 日志破坏协议。
- **练习**：用 Python/Java 各写一个 MCP Client 调同一 Server，验证协议兼容与权限一致。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 多 Agent 的成本**

一个"查资料、写报告"任务，什么情况下才值得拆成两个 Agent？

**自测 2 · 共享状态与消息传递**

两个子 Agent 同时改同一个共享 State 字段时需要什么机制防止互相覆盖？改用消息传递时又要额外约定什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 多 Agent 的成本**

- 直觉：每次交接都要传上下文、多一轮模型调用，延迟和费用上升，信息还可能丢失或失真。
- 卡点：为了架构好看上多 Agent；先问单 Agent 加工具加清晰状态是否够用。

**2. 共享状态与消息传递**

- 直觉：LangGraph 多 Agent 共享 State 图；CrewAI 和 AutoGen 偏角色与消息协作；选型看可观测与调试需求。
- 卡点：以为所有多 Agent 框架都共享同一份内存状态；消息传递模式下各 Agent 只看别人发来的消息，不共享对方的私有上下文。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 多 Agent 的常见模式：Supervisor 分派、层级团队、流水线、辩论/评审；本质是把单 Agent 的任务拆成多个角色上下文与消息传递。
- 多 Agent 的四类真实成本：上下文 token 放大（每个 Agent 重复带指令/历史）、木桶时延（最慢子任务决定总时长）、通信带宽与信息损耗（摘要丢关键细节）、同一模型 critic 的共同盲区（换 Prompt 不等于独立评审）。
- 真正值得拆的场景只有三类：需要隔离大量垃圾上下文、需要物理隔离的工具权限域、可并行且结果可由客观外部验证器合并/验证；拆之前先量化单 Agent 基线，拆之后必须证明目标指标提升超过成本增长。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] 能画出三种多 Agent 拓扑并各举一例
- [ ] 用 CrewAI 跑通了内容工作室
- [ ] 用 AutoGen 跑通了产品评审会
- [ ] 用 LangGraph 写过 Supervisor 模式
- [ ] 能说出多 Agent 反模式三条
- [ ] 完成投资研究小组实战并核对产出
- [ ] 估算了一次任务的 token 成本

</details>

## 本课验收

同一问题分别让单流程和两条独立分支处理。记录工具次数、合并后的证据、耗时和失败情况。若无收益，说明保留简单流程的理由。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

假设两次查询各花 100 毫秒，串行约 200，并行再花 130 毫秒协调则约 230。两者证据相同、错误相同时，保留简单流程。另测固定流程直接并发，分清并发和增加角色各自的效果。

</details>

---

原作者 Karovia · [W07-多Agent协作](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W07-%E5%A4%9AAgent%E5%8D%8F%E4%BD%9C.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./67-Claude与OpenAI-Agent-SDK.md)　·　[主线目录](./index.md)　·　[下一课 · 69 浏览器与Computer-Use →](./69-浏览器与Computer-Use.md)
