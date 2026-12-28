# 62 Agent全景与5模式

> Agent、工具与可靠执行　·　主课　·　本课焦点：给问题选择最小执行方式　·　含验收约 3.5 小时

## 引子 · 一个能查制度的服务台，需要自己规划步骤吗？

问入口只需检索和引用。要提交申请时，审批顺序已经确定。只有“为什么等了三天”这种问题，下一步才可能取决于刚刚查到的状态。

**学到什么程度**　能根据任务的不确定性选择流程，并用同一组输入证明增加自主决策的价值。模式名称不用背全。

## 第 1 步 · 拿掉规划器，先做一条能回答的问题

把“VPN 在哪申请”拆成取资料、核对适用范围、展示原文。即使不用模型选择顺序，也能写出每一步的输入和输出。再把“帮我申请”加进来，标出要等人确认的位置。

### 谁决定下一步做什么

普通问答接口接收问题，返回一条答案。要调查一张迟迟未批的申请，系统可能先读工单，再根据结果决定查审批链、查询补件要求，或请用户核对编号。这里把允许模型根据观察结果选择下一步动作的应用称为 Agent。

一次循环有三个参与者。模型提出动作，执行程序根据身份与权限检查并调用工具，业务系统提供可核对的结果。应用把结果写回当前任务状态，下一轮才知道前一步发生了什么。若模型说“已经完成”却拿不出回执，程序仍应按未确认处理。

### Agent vs Workflow，分支多就需要模型吗

“审批中就查当前节点，已办结就取回执”虽然有两个分支，规则仍能提前写下来。甚至可以在等待外部状态时循环三次。这样的工作流可以有条件、重试和并行，也可以在固定位置调用模型总结文本。

再换成“比较两份互相矛盾的处理记录，并找出需要补充的材料”。如果下一步要查哪份文档取决于刚读到的内容，预先枚举所有路径就会比较困难。此时可以让模型在指定的只读工具内选择下一步。权限校验、写入批准和超时预算依然由程序执行。

先让固定流程和动态选择处理同一组有标注的工单。若动态选择没有提高完成率，却增加调用和延迟，就保留固定流程。把这个判断记录下来，后面学习规划器和多 Agent 时再用同一组题比较。

### 原理精讲 · 把 Agent 看作闭环控制系统，而不是许愿机

经典 Agent 循环的本质是一个离散控制系统（和恒温器调节温度同构，只是观测和动作更复杂）：

```text
目标 G（用户任务与约束）
   ↓
状态 S_t（历史消息、工作记忆、已执行动作与结果、剩余预算）
   ↓
策略 Policy（LLM 根据 S_t 选择：结束 finish / 调工具 a_t / 向人提问）
   ↓
执行器（执行动作 a_t，带权限校验与幂等保护）
   ↓
观测 O_{t+1}（工具真实返回结果或错误信息）
   ↓
写入新状态 S_{t+1}，进入下一轮
```

用一个清晰的状态机看，比“while True 跑模型”更容易证明系统不会失控：

| 状态 | 含义 | 允许迁出的目标状态 | 硬守卫条件 |
| --- | --- | --- | --- |
| `running` | 准备请求模型决策下一步 | `calling_tools`、`awaiting_human`、`finished`、`handoff`、`failed` | 剩余步数 > 0、剩余墙钟预算 > 0、累计 token 成本未超上限 |
| `calling_tools` | 执行模型请求的一批工具调用 | `running`（全部回写结果）、`awaiting_human`（写操作待确认） | 工具在白名单、参数校验通过、每个 tool_call 都有响应 |
| `awaiting_human` | 挂起，等待外部审批/补充输入（不烧模型 token） | `running`（收到恢复输入）/ `cancelled` | 恢复输入与挂起点 `thread_id`/审批单绑定且未过期 |
| `finished` | 模型给出最终答复且通过格式/引用检查 | 终态（不可再迁移） | 若要求引用则引用非空且属于本次检索候选 |
| `handoff` | 超出能力/风险边界，转交人工坐席 | 终态（记录交接原因与上下文摘要） | 必须附带已收集证据与已执行动作清单，让人工不用从头问 |
| `failed` / `cancelled` | 预算耗尽、不可恢复错误或主动取消 | 终态 | 记录明确 `termination_reason`，前端不得把 `failed` 展示成“查无资料” |

本站 08-loop 里的 `done / budget / repeated / invalid / handoff` 正是在给这台状态机补终止分支。注意它原文用预先给定的 `plan` 列表演示状态转移，适合学**状态判定逻辑**；真正接入模型时，把 `plan` 换成“每轮由 LLM 返回的 tool_calls 或 final answer”，状态机守卫逻辑完全一样。

### 原理精讲 · ReAct、Plan-and-Execute 与工作流编排的取舍

- **ReAct（Reasoning + Acting）**：模型交替观察环境、决定下一步动作，反应灵活，适合环境反馈不可预知的探索（调试代码、开放搜索）；缺点是每步都要看长上下文，成本高、容易局部贪心走偏。
- **Plan-and-Execute**：先让模型生成完整计划（步骤 DAG），再按计划执行节点（执行阶段可用强模型/执行器， replan 只在失败时触发）。优点是全局结构清晰、可并行无依赖节点、能预估总成本；缺点是初始计划可能基于错误假设，需要**重规划（Replan）触发器**（关键前置假设被工具结果证伪时才 replan，不要每步都重新规划让目标漂移）。
- **确定性 Workflow**：步骤和分支由代码固定（如“先分类 → 根据类别走固定规则分支 → 只有需要自由文本总结的一步调 LLM”）。Anthropic《Building Effective Agents》最核心的工程建议就是：**能写成确定性工作流的，不要先上自主 Agent**；自主循环只用在“路径无法预先枚举且价值足够高”的任务上。

## 第 2 步 · 当下一步取决于上一步的观察

### 案例推演 · 先预测结果，再看演示

从“等了三天”开始画分支。先查本人可见的工单，若已办结就返回回执，若仍在审批就查当前节点，若查不到就停止并请用户核对编号。分支少且稳定时直接编码就够了。只有后续调查路径难以预先列全，才考虑让模型在受限工具里选下一步。

把工单状态卡片扣在桌上，翻开以后才能选择下一步。写两条简单规则，待审批就查审批人，已关闭就返回关闭时间。给“等待补件”一张新卡片，看看是补一条明确规则就够了，还是必须先读员工的描述。若所有状态都能明确列完，固定分支依然适用。再加入一封描述含糊的邮件，试着指出哪一次判断才需要理解语言。

### Anthropic 5 大模式（Building Effective Agents）

> 出自 Anthropic 官方博客《Building Effective Agents》，是工业界事实标准。

#### 基础原子：Augmented LLM

LLM ＋ **检索 ＋ 工具 ＋ 记忆**。这是后面所有模式的"原子"。

这段只调了一次 `messages.create` 传 `tools`——它只是声明“有这些工具可用”，模型若决定用会返回 `stop_reason="tool_use"`，后续执行搜索、回填结果仍是你的 Python 循环干的（即增强型 LLM 原子）。分界：工作流（链/路由/并行/评估循环）由你代码写死步骤与分支，自主 Agent 才把下一步路线交给模型。原则：一次增强调用能解决别上循环；检查 `stop_reason` 也留意 `max_tokens` 截断。

```python
from anthropic import Anthropic

client = Anthropic()

response = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    tools=[{
        "name": "search_docs",
        "description": "在知识库里搜索",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"]
        }
    }],
    messages=[{"role": "user", "content": "公司退款政策是什么？"}]
)
print(response)
```

#### Prompt Chaining（顺序链）

把任务拆成有先后的几个 LLM 调用。

拆成“先大纲→再正文→再润色”三次串行调用，好处是每步任务短聚焦可单步调、中间能插 Python 门控（如大纲不足 3 节带批评重跑，省得拿烂大纲花 2048 token 写全篇）、出错好定位；代价是串行延迟叠加和上游错放大到下游。代码细节：`.content[0].text` 在开启 thinking 块时不一定是文本，改筛 `b.type == "text"` 拼接；步间传结构化大纲比传散文更稳。

```python
def write_blog(topic: str) -> str:
    # Step 1: 大纲
    outline = client.messages.create(
        model="claude-sonnet-4-5", max_tokens=512,
        messages=[{"role": "user", "content": f"为「{topic}」写大纲"}]
    ).content[0].text

    # Step 2: 正文
    draft = client.messages.create(
        model="claude-sonnet-4-5", max_tokens=2048,
        messages=[{"role": "user", "content": f"按大纲写正文：\n{outline}"}]
    ).content[0].text

    # Step 3: 校对
    final = client.messages.create(
        model="claude-sonnet-4-5", max_tokens=2048,
        messages=[{"role": "user", "content": f"校对并润色：\n{draft}"}]
    ).content[0].text

    return final
```

**适合**：内容生成、翻译流水线、ETL 提示。
**注意**：每一步可以加"门控检查"（例如大纲不合格就打回）。

#### Routing（路由分诊）

先分类，再路由到不同的专门 prompt 或模型。

小模型 `max_tokens=20` 分类再 Python if 分流省成本，但 `if "退款" in cls` 子串匹配很脆：模型若回 `"退款/技术"` 会误判进退款。稳妥用强制枚举 tool_choice 或精确等值白名单（`cls.strip()` 匹配固定标签），并加第 4 类 `other` 兜底（如问公司地址硬塞三类必错配）。还要测多意图消息（“退款没到顺便问开发票”），单标签路由会漏掉一半意图——路由分错是下游天花板。

```python
def route(user_msg: str):
    cls = client.messages.create(
        model="claude-haiku-4-5",  # 用便宜的小模型分类
        max_tokens=20,
        messages=[{
            "role": "user",
            "content": f"分类：{user_msg}\n选项：[退款/技术/咨询]\n只输出标签。"
        }]
    ).content[0].text.strip()

    if "退款" in cls:
        return refund_agent(user_msg)
    elif "技术" in cls:
        return tech_agent(user_msg)
    else:
        return faq_agent(user_msg)
```

**适合**：客服分诊、多模型成本优化（简单问题走小模型）。

#### Parallelization（并行）

两种玩法：
- **Sectioning**：任务切片，并行处理（翻译大文档 → 切段 → 并行）
- **Voting**：同一问题多次问，投票/取最优

三路并发总耗时接近最慢一路；`dict(results)` 按角度名查结论。代码是切侧面的 Sectioning，Voting 同题问 N 次成本乘 N。防护：gather 默认一错全抛，容忍部分失败加 `return_exceptions=True`；并发大用 `Semaphore` 限流防 429；切片翻译带统一术语表防割裂。

```python
import asyncio
from anthropic import AsyncAnthropic
aclient = AsyncAnthropic()

async def review_one(code: str, aspect: str):
    r = await aclient.messages.create(
        model="claude-sonnet-4-5", max_tokens=512,
        messages=[{"role": "user", "content": f"从{aspect}角度审查代码：\n{code}"}]
    )
    return aspect, r.content[0].text

async def parallel_review(code):
    aspects = ["安全性", "性能", "可读性"]
    results = await asyncio.gather(*[review_one(code, a) for a in aspects])
    return dict(results)
```

**适合**：大文档分片、多视角评审、自洽性投票。

#### Orchestrator-Workers（编排者-工人）

一个**大脑** LLM 拆任务 → 派给 N 个 worker LLM 并行执行 → 大脑汇总。

```python
def orchestrator(goal: str):
    # 大脑拆解
    plan = client.messages.create(
        model="claude-sonnet-4-5", max_tokens=512,
        messages=[{"role": "user", "content": f"把任务「{goal}」拆成 3-5 个独立子任务，输出 JSON 数组"}]
    ).content[0].text
    subtasks = json.loads(plan)

    # 工人并行执行
    results = [worker(t) for t in subtasks]

    # 大脑汇总
    final = client.messages.create(
        model="claude-sonnet-4-5", max_tokens=2048,
        messages=[{"role": "user", "content": f"根据子结果汇总最终答案：\n{results}"}]
    ).content[0].text
    return final
```

**适合**：研究报告、多文件代码改动、复杂调度。**Claude Code、Cursor 内部都用这个模式**。

#### Evaluator-Optimizer（生成-评判循环）

生成 → 让另一个 LLM 评分 → 不达标就改 → 循环。

生成-评审循环上限 3 轮，适合代码测试等可迭代改善任务，评委标准飘忽只会空转烧钱。三个成败细节：① 下一轮 prompt 必须带上评委的具体 `feedback`（只塞旧稿模型不知哪里不好只能瞎改）；② 别用 `"PASS" in review` 子串判过（“还不能算 PASS”会假过），用结构化布尔字段；③ 记录历史评分最高稿返回最佳版而非默认最后一版，并固定评委 rubric 与低温度（3 轮最多 6 次调用先算成本）。

```python
def write_with_review(prompt: str, max_rounds=3):
    draft = ""
    for i in range(max_rounds):
        # 生成/改进
        draft = client.messages.create(
            model="claude-sonnet-4-5", max_tokens=1024,
            messages=[{"role": "user",
                       "content": f"任务：{prompt}\n上一版：{draft}\n请生成或改进"}]
        ).content[0].text

        # 评判
        verdict = client.messages.create(
            model="claude-sonnet-4-5", max_tokens=256,
            messages=[{"role": "user",
                       "content": f"评分（PASS/FAIL + 理由）：\n{draft}"}]
        ).content[0].text

        if "PASS" in verdict:
            return draft
    return draft
```

**适合**：代码生成、文学润色、有"对错"标准的任务。

#### 终极模式：真·Agent（自主循环）

不固定流程，让 LLM 自己看 tool_use 决定下一步：

自主 Agent 由模型决定下一步（调哪个工具或收工），代码只机械执行。三处安全栏必补：显式分支处理 `stop_reason`——若是 `max_tokens` 截断可能筛出空 `tool_results`，append 空 content 会报 400 或死循环；`while True` 改成有限 `max_steps` 步数上限防烧 token；`run_tool` 执行前校验参数并给写操作加审批/超时防注入滥用。长任务还需上下文摘要防历史膨胀。

```python
def agent_loop(user_msg, tools):
    messages = [{"role": "user", "content": user_msg}]
    while True:
        r = client.messages.create(
            model="claude-sonnet-4-5", max_tokens=2048,
            tools=tools, messages=messages
        )
        messages.append({"role": "assistant", "content": r.content})
        if r.stop_reason == "end_turn":
            return r
        # 执行工具
        tool_results = [run_tool(b) for b in r.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": tool_results})
```

**这就是 第 63 课 要展开手写的核心。**

## 第 3 步 · 多做判断能解决多少新问题

### Agent 设计黄金原则

1. **简单优先**：能一个 prompt 解决，别上 chain；能 chain，别上 agent。
2. **明确边界**：工具的输入/权限/副作用要清晰（写文件 vs 删文件分开）。
3. **流式可观察**：每步都要能看见 LLM 在想什么、调了什么工具。
4. **失败可恢复**：tool 错误不应让循环崩溃，要 catch + 反馈给 LLM。
5. **成本可控**：设 token / 步数 / 时间 / 美元上限，超了停。
6. **人在环上**：危险操作（删数据、付钱、发邮件）必须问人。
7. **可重放**：保存所有 messages，便于复现 bug。

### 原理推演 · 多一次模型判断，最少需要换回什么？

假设一百个任务里，固定流程能解决 85 个。加一个动态路由后，原来失败的 15 个里有 8 个被修好，原来成功的又有 5 个走错分支。新版本净增 3 个成功任务。如果路由在每个任务上都执行，就多花了 100 次模型调用。试着只把能识别出的疑难请求交给路由，再重测新增成功、误分和调用成本。

把新解决、原本成功却改错、两版都失败的任务各挑一条复演。只有同时统计得到和失去的结果，才能判断是否值得多付一次调用开销。

### 本课实战：5 模式各做一个 Demo

注意 Demo 4 Orchestrator-Workers 和固定切片的区别：子任务由编排 LLM 按当前输入现场拆（换家公司子题就变），写死 5 个固定子题就做成了普通并行。练法给每个 Demo 喂一条刁难输入（混合意图测路由、单 worker 抛错测 gather、苛刻 rubric 测原地打转），README 写三行：适用任务、故意失败现象、一轮真实调用次数与耗时 token。

每个 demo < 100 行，全部跑通：

| Demo | 模式 | 目标 |
|---|---|---|
| 1 | Prompt Chaining | "主题 → 大纲 → 文章 → 校对" 写博客 |
| 2 | Routing | 客服分诊（退款/技术/咨询） |
| 3 | Parallelization | 并行翻译 5 段文字 |
| 4 | Orchestrator-Workers | 写一份"X 公司调研报告"（拆 5 个子题并行查） |
| 5 | Evaluator-Optimizer | 生成代码 → 评判 → 改 → 直到 PASS |

把代码放到 `demos/` 目录下，每个一个文件夹，附 README。

## 第 4 步 · 如果把工作交给两个助手

### 多 Agent 协作

不是只有"单 Agent + N 工具"，还有"**多个 Agent 互相协作**"。

| 拓扑 | 谁说话 | 例子 |
|---|---|---|
| Hierarchical | 主管 → 多个下级 | Claude Code 的子 Agent |
| Network | 任意 Agent → 任意 | AutoGen 群聊 |
| Sequential | A → B → C | LangGraph 多 Agent 链 |
| Handoff | A 把控制权交给 B | OpenAI Agents SDK 的 handoff |

> 警告：**多 Agent 复杂度爆炸**。先单 Agent，证明撑不住再加。

### 原理精讲 · 多智能体：什么时候真有收益，什么时候是“角色扮演剧场”

多 Agent 的常见卖点是“像一个公司团队：经理派活、研究员查资料、作家写稿、评审挑错”。但从系统工程看，拆多 Agent 付出的成本是具体的：

- **上下文复制成本**：每个子 Agent 都要带一份背景说明和任务指令，token 消耗成倍增长（调研显示多智能体系统 token 消耗常是单 Agent 的数倍到十几倍）。并行调用时延也不一定减半：若一个子任务耗时 3 秒、另一个 10 秒，整体墙钟由最慢的 10 秒决定（木桶效应），只有子任务耗时接近且互不依赖时并行收益最大。
- **通信瓶颈与信息损耗**：子 Agent A 辛苦读了 20 篇文档，只把 500 字总结传给主 Agent B——如果这 500 字漏了 B 需要的关键细节，B 无法补全除非重新调用 A 或自己重查。**交接的信息带宽是瓶颈。**
- **错误级联与共同盲区**：同一个底座模型扮演的 `writer` 和 `critic` 有着相似的训练分布偏见。让 writer 生成后立刻原封不动给自己当 critic 看，critic 很可能给高分——**角色名不同不等于判断独立**（这就像自己给自己的考卷打分）。真正提高独立性的做法是换评估视角（不同模型/不同提示目标/给它**独立的检索证据去核对引用**，而不是只看 writer 写的话）。
- **并行写冲突**：两个子 Agent 同时改同一份文件或同一张业务表，需要事务隔离和锁，复杂度陡增。

#### 多 Agent 真正值得用的三种情况

1. **上下文隔离（Clean Context）**：子任务需要读大量垃圾信息（如遍历 50 个网页或 10 个大文件），让子 Agent 在自己的独立上下文里读完，只把精炼结论和可验证证据引用交回主 Agent，**主 Agent 上下文保持干净**。这是编码 Agent 派 explore 子代理的核心价值，不是为了“拟人公司”。
2. **需要真正独立的工具/权限域**：例如一个只读搜索 Agent 和另一个受限执行 Agent 权限不同，物理隔离能力集合比靠一个 Prompt 约束模型“别越权”安全得多。
3. **可并行且结果可机械合并/验证的子任务**：如同时查询 5 个相互独立的系统接口，或生成代码后由一个跑真实单元测试的验证器判定通过与否（**有客观外部验证信号**时，生成—测试循环远强于 LLM 自评）。

决策口诀：**先用最强单 Agent + 好工具跑基线并记录评测分与单次成本；只有证明多拆一个角色能在统计显著水平上提升目标指标、且提升幅度超过成本增长时，才保留拆分。**

给两位助手各写一行允许查看的内容和必须交出的证据。如果两行完全一样，先试一次调用。接下来手写循环时，每增加一个分支都写明何时停止。

### 真实生产案例

真实产品多是“工作流骨架 + 局部 Agent + 模型路由”组合：Cursor 补全用小快模型、复杂编辑用强模型路由分工；Claude Code 派子 Agent（Task）核心价值是**上下文隔离**——子 Agent 吞掉翻几十个文件的噪音只回几百字结论，主上下文不被塞爆；Copilot Workspace 用固定 Workflow 换可预测可审查。表是阶段快照别死背；自己上多 Agent 前先说清收益（并行/隔离/权限），说不清就用单 Agent。

| 产品 | 用什么 |
|---|---|
| **Cursor** | 自研 Orchestrator-Workers + Tool Use，外加多模型路由 |
| **Claude Code** | 单 Agent 主循环 + 子 Agent (Task tool) + 大量 tool |
| **Devin** | 长程规划 + 浏览器/编辑器 tool + 自我反思 |
| **Replit Agent** | 代码生成 + 沙箱执行 + Evaluator |
| **Perplexity** | RAG + Routing + 简单 Agent |
| **GitHub Copilot Workspace** | Workflow 主导（规划 → 实施 → PR）|
| **Zapier Central** | Routing + Tool Use（接 N 个 SaaS） |

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · Agent 的兴起时间线（用到再查）</summary>

| 时间 | 节点 | 意义 |
|---|---|---|
| 2022.11 | ChatGPT 发布 | LLM 进入大众视野 |
| 2023.06 | OpenAI Function Calling | LLM 第一次能调工具 |
| 2023.10 | AutoGPT / BabyAGI 火爆 | 第一波"自主 Agent"，但很玩具 |
| 2024.04 | Claude Tool Use 正式版 | 工具调用成为基础能力 |
| 2024.10 | Anthropic 发布 Computer Use | Agent 能直接操作电脑 |
| 2024.11 | **MCP 协议发布** | 工具集成的统一标准 |
| 2025.03 | Claude Code、Cursor Agent、Devin | 编码 Agent 进入生产 |
| 2025.06 | OpenAI Agents SDK / Claude Agent SDK | 官方 Agent 抽象 |
| 2026.01 | 长任务自主 Agent（数小时连续工作）| 当前前沿 |

</details>

<details>
<summary>速查 · 参考（用到再查）</summary>

- Anthropic, *Building Effective Agents* (2024.12)
- Anthropic Cookbook · Agents 章
- LangChain, *Multi-Agent Systems* 文档
- Claude Code 内部架构博客（Anthropic 2025）

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · Agent 和 Workflow 的分界**

一个步骤固定为"抽取、翻译、校对"的任务，应该用 workflow 还是 agent？

**自测 2 · 五种模式不是五种 Agent**

“先判断问题类型，再分流去查知识库或调计算器，最后检查答案格式”依次组合了哪几种编排模式？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. Agent 和 Workflow 的分界**

- 直觉：Workflow 的步骤由代码预先编排；Agent 由模型根据当前状态动态决定下一步、调用哪个工具、何时停止。
- 卡点：为了"智能"什么都上 Agent，结果成本高、不可控；能用固定流程解决就别用 Agent。

**2. 五种模式不是五种 Agent**

- 直觉：prompt chaining、routing、parallelization、orchestrator-workers、evaluator-optimizer 是组合 LLM 调用的编排模式，可按需叠加。
- 卡点：把它们当成互斥框架；实际是设计积木。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 五种常见模式：Prompt Chaining（固定步骤串联）、Routing（分类路由到不同处理）、Parallelization（并行子任务/投票）、Orchestrator-Workers（动态拆解分派）、Evaluator-Optimizer（生成-评审循环）；它们本质是**确定性工作流**，只有需要模型动态决定下一步与工具选择时才升级为自主 Agent。
- 工作流优先原则：能用确定性代码/图编排完成的流程（步骤固定、可预测）优先用工作流，成本低、可测试、易恢复；Agent 自主循环带来灵活性的同时引入不可预测性、延迟与成本放大，必须配终止条件与评测。
- ReAct（推理-行动循环）与 Plan-and-Execute（先规划再执行）各有适用：简单工具任务 ReAct 足够；长任务/多步骤可先规划但计划也要允许根据工具结果修订，且计划本身要落库以便恢复。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] 能用一句话讲清 Agent vs Workflow 区别
- [ ] 5 大模式各能说出适用场景
- [ ] 5 个 demo 都跑通
- [ ] 读完 Anthropic《Building Effective Agents》原文
- [ ] 看过至少 2 个生产 Agent（Claude Code / Cursor）的工作流截图

</details>

## 本课验收

分别处理“VPN 在哪申请”“帮我提交”“三天没批，查查卡在哪”。逐个写出允许的动作和停止条件，说明哪一个需要动态选择工具。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

先把三个意图的动作与停止条件定下来（这也是“能用固定 workflow 就别上复杂多智能体”的实战判断）：

| 用户输入 | 模式 | 允许动作（工具白名单） | 停止条件 |
| --- | --- | --- | --- |
| “VPN 在哪申请” | 单步检索问答（固定流程） | `retrieve_notice` | 拿到制度片段引用（或确认无资料拒答）即停，0 次写工具 |
| “帮我提交” | 带审批的状态机 workflow | `draft_ticket` → 人工确认门 → `create_ticket` | 拿到工单回执或用户拒绝即停；未批准绝不调 `create_ticket` |
| “三天没批，查查卡在哪” | 有界只读循环（需动态选工具） | `get_ticket`、`get_approval_history` | 定位到当前审批节点并回复即停；达到步数预算（如 6 步）兜底停 |

下面代码验证三条策略路径都不会出现“未审批写入”或“超步数不停”：

```python
POLICY = {
    "query": {"mode": "fixed_rag", "tools": {"retrieve_notice"}, "max_steps": 2},
    "submit": {"mode": "approval_workflow", "tools": {"draft_ticket", "create_ticket"}, "max_steps": 4},
    "trace": {"mode": "bounded_read_loop", "tools": {"get_ticket", "get_approval_history"}, "max_steps": 6},
}

def run(intent: str, approved: bool, scripted_calls: list[str]) -> dict:
    p = POLICY[intent]
    steps, called, stop_reason = 0, [], ""
    for action in scripted_calls:
        steps += 1
        if action not in p["tools"]:
            stop_reason = f"拒绝越权工具 {action}"
            break
        if action == "create_ticket" and not approved:
            stop_reason = "审批未通过，拒绝写入"
            break
        called.append(action)
        if intent == "query" and action == "retrieve_notice":
            stop_reason = "已取得引用证据"
            break
        if action == "create_ticket":
            stop_reason = "已取得工单回执"
            break
        if steps >= p["max_steps"]:
            stop_reason = "达到步数预算"
            break
    else:
        stop_reason = "脚本耗尽，兜底停止"
    return {"steps": steps, "called": called, "stop": stop_reason}

r1 = run("query", True, ["retrieve_notice", "create_ticket"])
assert r1["called"] == ["retrieve_notice"] and r1["steps"] == 1

# 未批准时模型试图直接建单也被拦截
r2 = run("submit", False, ["draft_ticket", "create_ticket"])
assert "拒绝写入" in r2["stop"] and "create_ticket" not in r2["called"]

# 已批准正常建单；查询类模型想乱调 100 次也被步数预算拦住
r3 = run("submit", True, ["draft_ticket", "create_ticket"])
assert r3["stop"] == "已取得工单回执"
r4 = run("trace", True, ["get_ticket"] * 20)
assert r4["steps"] == 6 and r4["stop"] == "达到步数预算"
print("三种意图的工具白名单、审批门禁与步数兜底验证通过")
```

“哪个需要动态选择工具”：第三条“查查卡在哪”在工单状态不同（卡在主管、卡在IT、工单不存在）时需要模型根据上一步观察决定下一步调哪个查询工具，适合有界循环；前两条路径固定，用显式代码流程更稳更便宜。

</details>

---

原作者 Karovia · [W01-Agent全景与5模式](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W01-Agent%E5%85%A8%E6%99%AF%E4%B8%8E5%E6%A8%A1%E5%BC%8F.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./61-工具调用、授权与幂等.md)　·　[主线目录](./index.md)　·　[下一课 · 63 手写有界 Agent 循环 →](./63-手写有界Agent循环.md)
