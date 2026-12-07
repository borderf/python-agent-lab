# W01 · Agent 全景与 5 大模式

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W01-Agent%E5%85%A8%E6%99%AF%E4%B8%8E5%E6%A8%A1%E5%BC%8F.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 这一周不写多少代码，但**这是整本路线最关键的一周**。看不懂 Agent 的本质，后面框架学得越多越乱。

---

## 原理主线（先读这里）

本章 5 个原理深挖按 3 个阶段递进：先给 Agent 下定义，再用"控制流决定权"划清 Workflow 与 Agent，最后看模板、协作与护栏。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 定义 | Agent 到底是什么，和 Workflow 差在哪？ | [Agent ＝ 无状态模型 ＋ 有状态循环](#原理深挖-1--agent--无状态模型--有状态循环) → [Workflow 与 Agent 的分界：控制流决定权在谁手里](#原理深挖-2--workflow-与-agent-的分界控制流决定权在谁手里) |
| 2 模板与协作 | 五大模式与多 Agent 各是什么控制流？ | [五大模式是五种控制流模板：从固定图到自主循环](#原理深挖-3--五大模式是五种控制流模板从固定图到自主循环) → [多 Agent 的本质：上下文隔离与消息传递](#原理深挖-4--多-agent-的本质上下文隔离与消息传递) |
| 3 护栏 | 出问题时靠什么兜底？ | [护栏是代码，不是提示词：预算、失败恢复与人在环上](#原理深挖-5--护栏是代码不是提示词预算失败恢复与人在环上) |

深挖 1–2 给出同一把尺子：控制流在代码里还是模型手里。深挖 3 把五种模式按这把尺子排成从固定图到自主循环的谱系；深挖 4 是多份循环的协作；深挖 5 说明无论哪种谱系，预算、恢复与审批都必须由代码写死。

---

## 一、一句话搞懂 Agent

**Agent ＝ 一个会自己思考、会调工具、能循环到任务完成的 LLM。**

把它拆开：
- **会思考**：每一步都让 LLM 决定"下一步干什么"
- **会调工具**：可以执行代码、读文件、搜网页、调 API
- **会循环**：一次调不完就再调一次，直到自己说"完成了"

类比：
- **Workflow** 是**自动化流水线**——零件按固定顺序走，机器是哑巴。
- **Agent** 是**派出去的实习生**——你只说目标，他自己想办法，遇到问题自己解决。

---

<!-- course-supplement: 一、一句话搞懂 Agent -->
### 原理深挖 1 · Agent ＝ 无状态模型 ＋ 有状态循环

**问题**：定义说 Agent 是"会思考、会调工具、能循环到任务完成的 LLM"。可你调过的 LLM API 明明是一问一答：发一段 messages，收一段回复，就结束了。"循环"和"记忆"从哪里来？模型自己记得上一轮说过什么吗？

**机制推导**：先确立一个事实：**模型 API 是无状态的纯函数**——输入是完整的 messages 列表，输出是下一段响应，服务端不会在两次请求之间替你保留任何会话状态。所谓"模型记得上一步"，其实是应用把之前的历史随请求重新发了过去。因此 Agent 的三个部件全部长在应用侧：循环是你的 `while`，状态是你维护的 `messages` 列表，行动是你注册的工具执行器。模型每一轮只做一件事：读历史，提出下一步——一段文本，或一段结构化的工具意图。

由此可以推导循环的三步状态转换：把模型输出作为 assistant 消息追加进历史 → 代码执行工具意图拿到观察 → 把观察作为 user 消息追加回去。任何一步缺失，链条就断：忘记回填观察，模型下一轮看到的历史里没有执行结果，只能重复提出同一个请求或凭空编造答案；不追加历史，每一轮都是冷启动。"实习生自己想办法"于是还原成一个精确机制：**模型提议下一步，代码执行并回填，两者交替推进，直到 end_turn 或预算耗尽**。

**对照实验**：用脚本化"模型"驱动循环，对比正常回填观察与忘记回填两种轨迹。这是机制模拟，不是真实模型行为。

```python
def model(messages):
    # 脚本化"模型"：历史里已有观察就给最终答案，否则继续请求工具
    if not any(m["role"] == "user" and m["content"] == "obs:42" for m in messages):
        return {"stop_reason": "tool_use", "name": "query", "input": {}}
    return {"stop_reason": "end_turn", "text": "答案是 42"}

def run(feedback=True):
    messages = [{"role": "user", "content": "查一个数"}]
    for step in range(5):
        r = model(messages)
        messages.append({"role": "assistant", "content": r})
        if r["stop_reason"] == "end_turn":
            return "完成", step + 1, len(messages)
        if feedback:
            messages.append({"role": "user", "content": "obs:42"})
    return "预算耗尽", 5, len(messages)

ok, bad = run(feedback=True), run(feedback=False)
assert ok[0] == "完成" and ok[1] == 2
assert bad[0] == "预算耗尽"
print(ok, bad)
```

```text
('完成', 2, 4) ('预算耗尽', 5, 6)
```

正常回填时循环 2 轮收敛，历史长到 4 条消息；忘记回填观察时，"模型"永远看不到结果，空转 5 轮直到预算耗尽——差别完全在应用有没有写那一句追加。

**边界与常见误解**：最常见的误解是以为模型"真的"执行了工具——它只输出一段意图数据，执行与否由你的代码决定。另一个隐患是示例里的 `while True` 没有预算：模型不保证收敛，终止条件必须由应用书写，见本文件原理深挖 5。也不要把"无状态"理解成模型能力缺陷，它恰恰让每次请求可重放、可测试。

**对应基础知识**：对应第一节"会思考、会调工具、会循环"的三点拆解与实习生类比；循环的状态机视角与终止路径回指 AI 基础篇 W03《Function Calling 与 Tool Use》原理深挖 2；预算与失败护栏见本文件原理深挖 5，完整手写循环在下周 W02《手写 Agent 不用框架》展开。


<!-- /course-supplement -->

## 二、Agent vs Workflow：核心区别

|  | Workflow | Agent |
|---|---|---|
| 流程控制 | **写在代码里** | **LLM 自主决定** |
| 步骤数 | **固定** | **不定** |
| 可预测性 | 高 | 低 |
| 灵活性 | 低 | 高 |
| 成本 | 低 | 高（多次 LLM 调用） |
| 调试难度 | 容易 | 难 |
| 适用场景 | 已知流程的任务 | 开放式任务 |

### 决策树：到底选哪个？

```
任务是什么？
├── 步骤完全已知，每次一样 → Workflow（甚至不用 LLM）
├── 步骤已知但内容靠 LLM 生成（写文章 → 翻译 → 校对）→ Workflow（Prompt Chaining）
├── 步骤分几条已知路径，靠 LLM 分流 → Workflow（Routing）
├── 多个独立子任务并行 → Workflow（Parallelization）
├── 有"评审-改进"环节 → Workflow（Evaluator-Optimizer）
├── 任务复杂、步骤数和顺序未知 → Agent
└── 任务可能失败需要自我纠正 → Agent
```

> Anthropic 的核心建议：**"先用 Workflow，扛不住再上 Agent"**。Agent 慢、贵、不稳定，Workflow 是更工程化的选择。

---

<!-- course-supplement: 二、Agent vs Workflow：核心区别 -->
### 原理深挖 2 · Workflow 与 Agent 的分界：控制流决定权在谁手里

**问题**：表格说 Agent 的流程控制是"LLM 自主决定"。那在代码里放一次 LLM 调用就算 Agent 吗？Routing 用模型分类、Chaining 每步都让模型写内容，为什么它们仍被归为 Workflow？

**机制推导**：分界不在"用没用 LLM"，而在**下一步的决定权在谁手里**。Workflow 的步骤图写在代码里：几个节点、什么顺序、什么条件分支，编写时就全部已知；LLM 只负责在节点内填充内容，或在有限选项里挑一个标签。Agent 的下一步则来自模型输出，代码退居两件事：执行意图、维持循环。Routing 看似"模型决定"，但分支集合是代码枚举好的，模型只是从中选一项——决定权仍在图里，不在模型手里。

由此可以直接推出表格里成本与可预测性两栏。Workflow 的调用次数等于节点数，运行前就能静态数出来，延迟与费用可以精确预算；Agent 的调用次数取决于运行时轨迹，同一个任务今天 3 轮、明天可能 8 轮，只能用预算上限约束。灵活性与可预测性是同一枚硬币的两面：**交出控制流，换来处理未知步骤的能力，也交出了静态可知性**。这就是"先用 Workflow，扛不住再上 Agent"的根据——不是保守偏好，而是工程权衡。

**对照实验**：同一任务用两种方式实现，对比调用次数由什么决定。这是机制模拟，不是真实模型行为。

```python
steps = ["大纲", "正文", "校对"]            # 步骤图写在代码里
def workflow(task):
    return [f"{s}({task})" for s in steps]  # 调用数 = 节点数，静态可知

def agent_loop(script):
    trace = []
    for resp in script:                     # 下一步来自"模型输出"
        trace.append(resp)
        if resp == "end_turn":
            break
    return trace

assert len(workflow("博客")) == 3
normal = ["search", "read_file", "end_turn"]
detour = ["search", "read_file", "search", "grep", "end_turn"]
print("Workflow:", workflow("博客"))
print("Agent 正常:", len(agent_loop(normal)), "轮；绕路:", len(agent_loop(detour)), "轮")
```

```text
Workflow: ['大纲(博客)', '正文(博客)', '校对(博客)']
Agent 正常: 3 轮；绕路: 5 轮
```

Workflow 的 3 次调用由 `steps` 列表决定，与输入无关；Agent 的调用次数由脚本轨迹决定——正常 3 轮，绕路 5 轮。多出的两轮就是灵活性的价格，也是调试难度的来源。

**边界与常见误解**：两个常见误判：一是"Agent 更高级所以处处用 Agent"，忽略了多数生产任务的步骤其实已知；二是把"自我纠正"等同于自主——决策树里"可能失败需要自我纠正"很多时候用 Evaluator-Optimizer 的固定循环就能覆盖（见原理深挖 3），不必交出控制流。真实系统常是混合体：外层 Workflow 保骨架，内层 Agent 处理开放子任务。

**对应基础知识**：对应第二节的对比表格、决策树与 Anthropic 的核心建议；五种模式的控制流光谱见本文件原理深挖 3；循环终止与预算的应用侧书写回指 AI 基础篇 W03《Function Calling 与 Tool Use》原理深挖 2。


<!-- /course-supplement -->

## 三、Agent 的兴起时间线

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

---

## 四、Anthropic 5 大模式（Building Effective Agents）

> 出自 Anthropic 官方博客《Building Effective Agents》，是工业界事实标准。

### 0. 基础原子：Augmented LLM

LLM ＋ **检索 ＋ 工具 ＋ 记忆**。这是后面所有模式的"原子"。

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

### 1. Prompt Chaining（顺序链）

把任务拆成有先后的几个 LLM 调用。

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

### 2. Routing（路由分诊）

先分类，再路由到不同的专门 prompt 或模型。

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

### 3. Parallelization（并行）

两种玩法：
- **Sectioning**：任务切片，并行处理（翻译大文档 → 切段 → 并行）
- **Voting**：同一问题多次问，投票/取最优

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

### 4. Orchestrator-Workers（编排者-工人）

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

### 5. Evaluator-Optimizer（生成-评判循环）

生成 → 让另一个 LLM 评分 → 不达标就改 → 循环。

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

### 终极模式：真·Agent（自主循环）

不固定流程，让 LLM 自己看 tool_use 决定下一步：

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

**这就是 W02 要展开手写的核心。**

---

<!-- course-supplement: 四、Anthropic 5 大模式（Building Effective Agents） -->
### 原理深挖 3 · 五大模式是五种控制流模板：从固定图到自主循环

**问题**：第四节列出五种模式再加一个"终极模式"，看起来像六件不相干的东西。它们到底在分类什么？Evaluator-Optimizer 也会循环、也会自我纠正，为什么算 Workflow 而不是 Agent？

**机制推导**：用一条标尺就能统一：**下一步由谁决定，循环条件写在哪里**。Prompt Chaining 的顺序固定在代码里；Routing 的分支集合固定，模型只挑标签；Parallelization 的切片固定，模型各管一片；Orchestrator-Workers 更进一步——子任务清单由模型动态生成，但"拆解 → 执行 → 汇总"三段骨架仍固定；Evaluator-Optimizer 的循环条件是"PASS 或轮数上限"，两者都写在代码里。真 Agent 在光谱最右端：把"下一步干什么"整体交给模型，代码只保留执行与预算。五种模式因此不是五个发明，而是**控制权逐步放手的五档控制流模板**。

光谱越靠右，越需要门控。Chaining 的门控检查在节点之间拦截不合格中间产物；Evaluator 的 `max_rounds` 就是循环的预算。还要注意示例代码的一个细节：`if "PASS" in verdict` 是子串匹配——评判者若输出"FAIL：未达到 PASS 标准"，会被误判为通过。判定应读结构化字段或做精确匹配，这与"协议字段即控制流"是同一原则：**控制流判定不能靠在生成文本里搜关键词**。

**对照实验**：模拟生成-评判循环的三条路径：正常通过、轮数耗尽、子串陷阱。这是机制模拟，不是真实模型行为。

```python
def evaluate_loop(verdicts, max_rounds=3):
    calls, draft = 0, "v0"
    for i in range(max_rounds):
        draft = f"v{i+1}"                   # 生成调用
        calls += 1
        verdict = verdicts[min(i, len(verdicts) - 1)]
        calls += 1                          # 评判调用
        if verdict == "PASS":               # 精确判定，不做子串搜索
            return draft, "通过", calls
    return draft, "轮数耗尽未通过", calls

print(evaluate_loop(["FAIL", "FAIL", "PASS"]))
print(evaluate_loop(["FAIL"]))
trap = "FAIL：未达到 PASS 标准"
assert "PASS" in trap and trap != "PASS"
print("子串误判:", "PASS" in trap, "精确匹配:", trap == "PASS")
```

```text
('v3', '通过', 6)
('v3', '轮数耗尽未通过', 6)
子串误判: True 精确匹配: False
```

正常脚本第 3 轮通过，共耗 6 次调用（每轮生成＋评判各一次）；全 FAIL 脚本耗尽 3 轮后明确返回"未通过"；陷阱行证明子串匹配会把含 PASS 字样的 FAIL 判定误认为 True。

**边界与常见误解**：预算耗尽时返回的 draft 是未达标产物，调用方必须知情——把它当成功结果静默返回是常见事故源。另一个误解是以为评判必然客观：生成者与评判者是同一个模型时存在自我偏好偏差，评判器要尽量用可执行检查（测试、lint）替代纯文本打分。

**对应基础知识**：对应第四节 0–5 小节与"终极模式"的代码；分界标尺见本文件原理深挖 2；结构化判定优于文本搜索回指 AI 基础篇 W03《Function Calling 与 Tool Use》原理深挖 3，评判偏差与评测设计见 AI 基础篇 W05《评测与 LLM-as-Judge》。


<!-- /course-supplement -->

## 五、多 Agent 协作

不是只有"单 Agent + N 工具"，还有"**多个 Agent 互相协作**"。

| 拓扑 | 谁说话 | 例子 |
|---|---|---|
| Hierarchical | 主管 → 多个下级 | Claude Code 的子 Agent |
| Network | 任意 Agent → 任意 | AutoGen 群聊 |
| Sequential | A → B → C | LangGraph 多 Agent 链 |
| Handoff | A 把控制权交给 B | OpenAI Agents SDK 的 handoff |

> 警告：**多 Agent 复杂度爆炸**。先单 Agent，证明撑不住再加。

---

<!-- course-supplement: 五、多 Agent 协作 -->
### 原理深挖 4 · 多 Agent 的本质：上下文隔离与消息传递

**问题**：拓扑表列了主管、群聊、交接等四种协作形式。多个 Agent 是共享一个大脑、一份记忆吗？警告说"复杂度爆炸"，爆炸的具体是什么？

**机制推导**：回忆原理深挖 1 的结论：每个 Agent 都是"一份独立的 messages 列表 ＋ 一个循环"。多 Agent 并没有把这些列表合并，它们之间传递的是**序列化的消息**——任务描述、结果摘要、交接指令。所以协作的本质是上下文隔离加消息传递，不是共享思考。隔离带来两面：好处是聚焦与并行，worker 不必背负主管的全部历史，省 token 也少干扰；代价是**信息损耗**——约束没写进任务消息，worker 就无从得知，错误会沿拓扑静默传播，比单 Agent 的错误更隐蔽。

复杂度爆炸可以数出来。Hierarchical 拓扑 n 个 Agent 只有 n−1 条消息边；Network 拓扑任意互发，有向边多达 n(n−1) 条，每条边都是一个潜在的信息损耗点和调试断点。Handoff 看似只是"交控制权"，实际要求把继续任务所需的上下文完整移交——交接消息缺项，接手的 Agent 只能靠猜。这解释了那条警告：先证明单 Agent 撑不住再加 Agent，因为每加一个 Agent，增加的不只是算力，还有一整套通信契约要维护。

**对照实验**：模拟主管派活给 worker，验证隔离与信息损耗。这是机制模拟，不是真实模型行为。

```python
def make_agent(name):
    return {"name": name,
            "messages": [{"role": "system", "content": f"你是{name}"}]}

def send(dst, text):
    dst["messages"].append({"role": "user", "content": text})

supervisor = make_agent("主管")
supervisor["messages"].append({"role": "user", "content": "调研报告，预算上限 100 元"})
worker = make_agent("worker")

send(worker, "调研 X 产品定价")                     # 约束没写进任务消息
assert all("100" not in m["content"] for m in worker["messages"])
print("worker 可见消息:", [m["content"] for m in worker["messages"]])

send(worker, "调研 X 产品定价，预算上限 100 元")     # 补上约束才可见
assert any("100" in m["content"] for m in worker["messages"])
n = 4
print("Hierarchical 消息边:", n - 1, "Network 有向边:", n * (n - 1))
```

```text
worker 可见消息: ['你是worker', '调研 X 产品定价']
Hierarchical 消息边: 3 Network 有向边: 12
```

worker 的消息列表里只有自己的系统提示和任务消息，主管历史里的"预算上限 100 元"对它完全不可见——第一次派活丢了约束，第二次写进消息才传达到。末行对比两种拓扑的消息边增长。

**边界与常见误解**：多 Agent 不等于更聪明，多数任务单 Agent 加好工具就够；"群聊"看似讨论，实际是各个独立模型基于各自可见历史在生成，不存在共享理解。另一个误解是把并行当协作：切片并行（Parallelization）各片无依赖，而多 Agent 协作的难点恰恰在有依赖的交接与汇总。

**对应基础知识**：对应第五节拓扑表与"先单 Agent"的警告；每个 Agent 的循环结构见本文件原理深挖 1；子任务独立性与结果汇总回指 AI 基础篇 W03《Function Calling 与 Tool Use》原理深挖 7，多 Agent 的分工与合并工程在本章 W07《多 Agent 协作》展开。


<!-- /course-supplement -->

## 六、真实生产案例

| 产品 | 用什么 |
|---|---|
| **Cursor** | 自研 Orchestrator-Workers + Tool Use，外加多模型路由 |
| **Claude Code** | 单 Agent 主循环 + 子 Agent (Task tool) + 大量 tool |
| **Devin** | 长程规划 + 浏览器/编辑器 tool + 自我反思 |
| **Replit Agent** | 代码生成 + 沙箱执行 + Evaluator |
| **Perplexity** | RAG + Routing + 简单 Agent |
| **GitHub Copilot Workspace** | Workflow 主导（规划 → 实施 → PR）|
| **Zapier Central** | Routing + Tool Use（接 N 个 SaaS） |

---

## 七、Agent 设计黄金原则

1. **简单优先**：能一个 prompt 解决，别上 chain；能 chain，别上 agent。
2. **明确边界**：工具的输入/权限/副作用要清晰（写文件 vs 删文件分开）。
3. **流式可观察**：每步都要能看见 LLM 在想什么、调了什么工具。
4. **失败可恢复**：tool 错误不应让循环崩溃，要 catch + 反馈给 LLM。
5. **成本可控**：设 token / 步数 / 时间 / 美元上限，超了停。
6. **人在环上**：危险操作（删数据、付钱、发邮件）必须问人。
7. **可重放**：保存所有 messages，便于复现 bug。

---

<!-- course-supplement: 七、Agent 设计黄金原则 -->
### 原理深挖 5 · 护栏是代码，不是提示词：预算、失败恢复与人在环上

**问题**：七条黄金原则里的"成本可控、失败可恢复、人在环上"，为什么不能直接在系统提示里写"别花太多钱、出错要重试、危险操作先问人"？模型读了这些指令，照做不就行了吗？

**机制推导**：因为**提示词影响倾向，代码决定事实**。模型没有 token 计数器，没有异常处理机制，也无法核实"用户已同意"是否真的发生过。逐条看：预算，是应用累加每轮消耗，超过阈值就退出循环并明确报告"未完成"——这个判定只能写在循环体里；失败恢复，是把工具异常 catch 住，转成带错误标记的观察回填历史，让模型基于真实失败信息换路径，而不是让一次异常杀死整个任务；人在环上，是执行入口检查危险操作清单与会话里的批准标志，模型参数里的"用户已同意"只是一个字符串，不构成授权证据。

三者共享同一个结构：**把判定点从生成文本挪到执行入口**。这不是不信任模型，而是通道区分——生成内容可被诱导、可幻觉，而会话状态、计数器、if 判定在模型上下文之外，模型既不能创造也不能修改。原则 7 的"可重放"是同一结构的地基：保存全部 messages，预算超支、误拦截、失败路径才能事后复现定位，护栏本身也才可测试。

**对照实验**：模拟带预算、错误回填与批准闸门的护栏循环，跑两条路径。这是机制模拟，不是真实模型行为。

```python
def guarded_loop(script, budget, session):
    spent, log = 0, []
    for resp in script:
        if spent + resp["cost"] > budget:
            return "预算耗尽，任务未完成", log
        spent += resp["cost"]
        if resp["op"] == "delete_file" and not session.get("approved"):
            log.append("拦截：危险操作未获批准")
            continue
        try:
            if resp["op"] == "flaky_tool":
                raise TimeoutError("工具超时")
            log.append(f"执行 {resp['op']}")
        except TimeoutError as e:
            log.append(f"错误回填为观察: {e}")
    return "完成", log

script = [{"op": "flaky_tool", "cost": 30},
          {"op": "read_file", "cost": 30},
          {"op": "delete_file", "cost": 30, "claim": "用户已同意"},
          {"op": "write_report", "cost": 30}]
print(guarded_loop(script, budget=100, session={"approved": False}))
print(guarded_loop(script, budget=200, session={"approved": True}))
```

```text
('预算耗尽，任务未完成', ['错误回填为观察: 工具超时', '执行 read_file', '拦截：危险操作未获批准'])
('完成', ['错误回填为观察: 工具超时', '执行 read_file', '执行 delete_file', '执行 write_report'])
```

第一条路径：工具超时被捕获回填为观察，循环继续；危险操作虽携带"用户已同意"的 claim 仍被拦截；第四步触发预算耗尽，明确返回未完成。第二条路径预算充足且会话批准，四步全部执行——claim 字段不参与任何判定。

**边界与常见误解**：预算耗尽的正确行为是报告未完成，而不是让模型"强行总结"一个看似完整的结论；批准必须来自模型通道之外的真实交互，在提示里写"要问用户"不构成闸门。`max_steps` 只是兜底，重复失败检测同样重要；护栏也不能过度——把只读查询也层层审批，会退回到寸步难行的 Workflow。

**对应基础知识**：对应第七节原则 4、5、6、7；循环与状态的基础见本文件原理深挖 1；授权来自会话回指 AI 基础篇 W03《Function Calling 与 Tool Use》原理深挖 1，错误作为观察见其原理深挖 4，预算与终止见其原理深挖 2。


<!-- /course-supplement -->

## 八、本周实战：5 模式各做一个 Demo

每个 demo < 100 行，全部跑通：

| Demo | 模式 | 目标 |
|---|---|---|
| 1 | Prompt Chaining | "主题 → 大纲 → 文章 → 校对" 写博客 |
| 2 | Routing | 客服分诊（退款/技术/咨询） |
| 3 | Parallelization | 并行翻译 5 段文字 |
| 4 | Orchestrator-Workers | 写一份"X 公司调研报告"（拆 5 个子题并行查） |
| 5 | Evaluator-Optimizer | 生成代码 → 评判 → 改 → 直到 PASS |

把代码放到 `demos/` 目录下，每个一个文件夹，附 README。

---

## 九、checklist

- [ ] 能用一句话讲清 Agent vs Workflow 区别
- [ ] 5 大模式各能说出适用场景
- [ ] 5 个 demo 都跑通
- [ ] 读完 Anthropic《Building Effective Agents》原文
- [ ] 看过至少 2 个生产 Agent（Claude Code / Cursor）的工作流截图

---

## 十、参考

- Anthropic, *Building Effective Agents* (2024.12)
- Anthropic Cookbook · Agents 章
- LangChain, *Multi-Agent Systems* 文档
- Claude Code 内部架构博客（Anthropic 2025）

下一周：**抛开所有框架，纯手写一个 300 行的 mini Agent**。
