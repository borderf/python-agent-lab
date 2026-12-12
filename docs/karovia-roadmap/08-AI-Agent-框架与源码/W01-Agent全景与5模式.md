# W01 · Agent 全景与 5 大模式

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 查询一份制度，需要让模型自己做决定吗？

前面的工具调用由程序检查并执行。让模型每轮读上次的结果，再决定是继续查、提问还是结束，就得到这里所说的 Agent。先判断任务有没有必须在运行中才知道的下一步。

问“2026 年 7 月 1 日的预付款上限”，团队和日期都确定，直接按条件查表就能得到 20%。当用户改问“这份采购申请哪里有问题”，程序还得看申请里有哪些材料，才能决定下一步查什么。

| 当前情况 | 合适的安排 |
| --- | --- |
| 项目里已有供应商编号 | 先取项目，再查供应商 |
| 需要预算和资格两份独立材料 | 并行查询后合并 |
| 材料种类随项目变化 | 让模型在允许的工具里选下一步 |

固定的步骤叫工作流。允许模型观察结果后再选择下一步，就有了 Agent 循环。两者可以组合。让模型选择先查哪份资料，最后仍用普通代码比较金额和日期。

**试一试**　金额是否超预算，要不要安排两个模型讨论？

<details class="course-answer">
<summary>核对思路</summary>

有可靠金额、预算和币种时直接比较。若某个金额缺失，就记录缺资料。讨论无法补出尚未取得的事实。

</details>

**独立练习**　分别给“查某日上限”和“发现缺资料时追问”画出最少步骤。标出哪一步能写死，哪一步依赖上次观察，再决定要不要用模型。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[Agent 怎样知道自己做到哪一步](#原理深挖-1--agent-怎样知道自己做到哪一步) · [哪一步需要模型来选](#原理深挖-2--哪一步需要模型来选) · [五种常见做法怎样区分](#原理深挖-3--五种常见做法怎样区分) · [多个 Agent 需要交换什么](#原理深挖-4--多个-agent-需要交换什么) · [谁来决定操作能否继续](#原理深挖-5--谁来决定操作能否继续)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W01-Agent%E5%85%A8%E6%99%AF%E4%B8%8E5%E6%A8%A1%E5%BC%8F.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 这一周不写多少代码，但**这是整本路线最关键的一周**。看不懂 Agent 的本质，后面框架学得越多越乱。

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
<a id="原理深挖-1--agent--无状态模型--有状态循环"></a>

### 原理深挖 1 · Agent 怎样知道自己做到哪一步

第一次查到了项目，第二次就可以拿项目里的供应商编号继续查。应用负责保留前一次的结果并提供给下一轮模型。把任务进度、已做的操作和仍缺的资料保存下来，才有办法中断后继续。

用脚本化"模型"驱动循环，对比正常回填观察与忘记回填两种轨迹。这是机制模拟，不是真实模型行为。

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

最常见的误解是以为模型"真的"执行了工具——它只输出一段意图数据，执行与否由你的代码决定。另一个隐患是示例里的 `while True` 没有预算：模型不保证收敛，终止条件必须由应用书写，见本文件原理深挖 5。也不要把"无状态"理解成模型能力缺陷，它恰恰让每次请求可重放、可测试。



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
<a id="原理深挖-2--workflow-与-agent-的分界控制流决定权在谁手里"></a>

### 原理深挖 2 · 哪一步需要模型来选

资料齐全时按固定顺序检查预算、日期和比例，普通流程就能完成。若收到的资料不同，下一步可能需要查供应商，也可能需要请用户补充，才考虑让模型在允许的选项中选择。

同一任务用两种方式实现，对比调用次数由什么决定。这是机制模拟，不是真实模型行为。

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

两个常见误判：一是"Agent 更高级所以处处用 Agent"，忽略了多数生产任务的步骤其实已知。二是把"自我纠正"等同于自主——决策树里"可能失败需要自我纠正"很多时候用 Evaluator-Optimizer 的固定循环就能覆盖（见原理深挖 3），不必交出控制流。真实系统常是混合体：外层 Workflow 保骨架，内层 Agent 处理开放子任务。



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
<a id="原理深挖-3--五大模式是五种控制流模板从固定图到自主循环"></a>

### 原理深挖 3 · 五种常见做法怎样区分

上一步结果给下一步用，适合串行。不同问题交给不同处理器，适合路由。互不依赖的查询可以并行。事先不知道要拆成几项，可以先做计划再分派。结果有明确评分标准时，可以评完再改，并规定最多改几次。

模拟生成-评判循环的三条路径：正常通过、轮数耗尽、子串陷阱。这是机制模拟，不是真实模型行为。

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

预算耗尽时返回的 draft 是未达标产物，调用方必须知情——把它当成功结果静默返回是常见事故源。另一个误解是以为评判必然客观：生成者与评判者是同一个模型时存在自我偏好偏差，评判器要尽量用可执行检查（测试、lint）替代纯文本打分。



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
<a id="原理深挖-4--多-agent-的本质上下文隔离与消息传递"></a>

### 原理深挖 4 · 多个 Agent 需要交换什么

一个查合同，一个查供应商，各自只读完成任务需要的资料。交给汇总者时写清项目号、版本、结论和证据编号。若只转交“合格”两个字，汇总者就无法判断两者查的是不是同一份材料。

模拟主管派活给 worker，验证隔离与信息损耗。这是机制模拟，不是真实模型行为。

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

多 Agent 不等于更聪明，多数任务单 Agent 加好工具就够。"群聊"看似讨论，实际是各个独立模型基于各自可见历史在生成，不存在共享理解。另一个误解是把并行当协作：切片并行（Parallelization）各片无依赖，而多 Agent 协作的难点恰恰在有依赖的交接与汇总。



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
<a id="原理深挖-5--护栏是代码不是提示词预算失败恢复与人在环上"></a>

### 原理深挖 5 · 谁来决定操作能否继续

即使提示里写了“最多查询三次”，程序仍要在每次发出请求前检查剩余次数。涉及写入的步骤还要检查实际批准记录。把检查放在工具入口，模型重复提出请求时也会走同一条规则。

模拟带预算、错误回填与批准闸门的护栏循环，跑两条路径。这是机制模拟，不是真实模型行为。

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

预算耗尽的正确行为是报告未完成，而不是让模型"强行总结"一个看似完整的结论。批准必须来自模型通道之外的真实交互，在提示里写"要问用户"不构成闸门。`max_steps` 只是兜底，重复失败检测同样重要。护栏也不能过度——把只读查询也层层审批，会退回到寸步难行的 Workflow。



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

</details>
