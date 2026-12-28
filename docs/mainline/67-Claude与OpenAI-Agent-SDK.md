# 67 Claude与OpenAI-Agent-SDK

> Agent、工具与可靠执行　·　深入　·　本课焦点：把供应商差异隔在适配层　·　首轮约 1 小时，精读约 2.5 小时

## 引子 · 换一家 SDK，为什么工具执行完了，模型还在等？

先做一个模拟调用，模型要求查 F2，调用号 c7。业务函数确实返回了原文，但适配层回传时丢了 c7，下一轮就无法对应这次请求。

**学到什么程度**　能把两套 SDK 适配到同一业务契约，定位流式中断与工具失败。首轮不需要同时掌握所有供应商。

**阅读提示（版本与勘误）**

- Claude Agent SDK / OpenAI Agents SDK 处于快速迭代期，类名、导入路径与参数可能变化；以当前官方文档与锁定版本为准，不要直接照抄旧示例。

## 第 1 步 · 先不用 SDK，给每个动作一张回单

**本课不要求注册付费账号**：课末只要求对照适配层的字段映射（工具声明、调用 ID、停止原因、错误语义），用本地模拟响应即可做完。`claude-agent-sdk` 与 `openai-agents` 不在本仓库依赖里；若要跑原课里的真实 SDK 代码，请放到独立练习虚拟环境并固定版本，不要在主仓库 `.venv` 里执行原课的 `pip install`。

在纸上放两个查资料的请求 c7 和 c8。让 c8 先完成。若只按到达次序把结果交回去，c7 会拿到谁的资料？

**案例推演（先自己预测结果，再看演示）**

先画统一的内部记录 `{id:'c7', name:'find_notice', args:{…}}`。一种响应直接携带参数对象，另一种可能给出 JSON 文本。各自在边界解析并校验，再调用同一个业务函数。返回时按各自协议把结果关联到 c7，最后才检查是否还要继续。

### 为什么有官方 SDK？

LangGraph 是社区事实标准，但：
- 学习成本高（图、reducer、checkpointer……）
- 不少人只想"几行代码起一个 Agent"
- 官方更懂自家模型的最佳实践（streaming / cache / 工具格式）

所以两家都给出了**轻量、原厂、最佳实践**的 SDK。

## 第 2 步 · 两种返回形状能否转换成同一份记录

下面两份是刻意简化的测试数据。只比较对象参数和字符串参数的差别，实际接入时先从响应中提取相应字段。
```python
import json

def normalize(row):
    args = row["args"]
    if isinstance(args, str):
        args = json.loads(args)
    if not isinstance(args, dict):
        raise ValueError("需要参数对象")
    return row["id"], row["name"], args

call = {"id": "c7", "name": "find_notice", "args": {"question": "VPN"}}
assert normalize(call) == normalize({**call, "args": json.dumps(call["args"])})
assert normalize(call) != normalize({**call, "id": "c8"})

def pair(expected, replies):
    waiting = set(expected)
    for cid in replies:
        if cid not in waiting:
            raise ValueError(f"重复或未知的回单 {cid}")
        waiting.remove(cid)
    return sorted(waiting)

print(pair(["c7", "c8"], ["c8", "c7"]))
print(pair(["c7", "c8"], ["c8"]))
```

**原理推演 · 哪些字段可以统一，哪些必须保存原值？**

一个 SDK 可能把工具参数拆成数次增量，另一个直接交付完整对象。适配层先按调用号组装，确认结束信号后再解析、校验。若连接提前断开，即使当前片段碰巧能解析，也不要抢先执行。业务层只处理已完成的参数，续接会话所需的原始标识和协议字段仍按提供方要求保留。

### 两家对比表

| 维度 | Claude Agent SDK | OpenAI Agents SDK |
|---|---|---|
| 核心抽象 | `query` + tools + hooks | `Agent` + `Runner` + `handoff` |
| 心智模型 | "增强版 Claude Code" | "多 Agent + 守门 + tracing" |
| 内置工具 | read/write/bash/search 一堆 | 无（自己加） |
| Handoff | tool 形式调子 Agent | **一等公民**，状态完整迁移 |
| Guardrail | hook（pre_tool_use） | input/output guardrail |
| Tracing | 自己加 / Studio | **平台原生 Traces** |
| MCP | 原生 | 原生 |
| Streaming | 原生 | 原生 |
| Interrupt | 原生 | 通过 cancel |
| 模型 | 仅 Claude | 任意 OpenAI 兼容（含 vLLM、xAI 等） |
| 中断恢复 | session 复用 | sessions 模块 |
| 学习曲线 | 低（5 行起步） | 低（5 行起步） |

## 第 3 步 · 带着同一张回单看两个实现

先只找四处，动作从哪出现、哪个字段带调用号、在哪里写回结果、什么信号让循环停止。其余功能等这四处对齐后再读。下面的厂商片段用于读调用路径，本轮使用上面的模拟数据。

### Anthropic Claude Agent SDK

#### 设计哲学

> "**把 Claude Code 的内核开放出来。**"——Anthropic, 2025

Claude Agent SDK 的循环 = Claude Code 的循环：
- 主循环 + tool_use
- 子 Agent（Task tool）
- MCP 接入
- streaming + interrupt + hook

#### 安装

```bash
pip install claude-agent-sdk
# 或 TypeScript
npm i @anthropic-ai/claude-agent-sdk
```

#### 最小例子（Python）

```python
import anyio
from claude_agent_sdk import query

async def main():
    async for msg in query(prompt="北京今天天气？1+2 等于几？"):
        print(msg)

anyio.run(main)
```

`query` 默认带一组**内置 tools**（read_file / write_file / bash / web_search 等，可关），跑起来就是个 mini Claude Code。

#### 自定义 Tool

```python
from claude_agent_sdk import query, tool, ClaudeAgentOptions

@tool("calc", "执行表达式", {"expr": str})
async def calc(args):
    return {"content": [{"type": "text", "text": str(eval(args["expr"]))}]}

options = ClaudeAgentOptions(
    system_prompt="你是一个严谨助理",
    tools=[calc],
    allowed_tools=["calc"],   # 关掉默认工具
    model="claude-sonnet-4-5"
)

async def main():
    async for msg in query(prompt="(1+2)*3 等于几？", options=options):
        print(msg)
```

#### Handoff（子 Agent）

让一个 Agent 把任务交给另一个：

```python
researcher = Agent(name="researcher", system_prompt="你只查资料",
                    tools=[web_search])
writer = Agent(name="writer", system_prompt="你只写文章",
                tools=[handoff(researcher)])  # writer 可调 researcher
```

主 Agent 调研究员就像调一个工具。

#### Hook（生命周期钩子）

危险操作前拦下：

```python
def before_tool(name, args):
    if name == "bash" and "rm -rf" in args.get("command", ""):
        return {"deny": True, "reason": "禁止删除"}

options = ClaudeAgentOptions(
    hooks={"pre_tool_use": before_tool}
)
```

类似 hook 还有 `pre_model`、`post_tool_use`、`on_message` 等——和 Claude Code 同一套。

#### Streaming + Interrupt

```python
async for msg in query(prompt="...", options=options):
    if msg.type == "text":
        print(msg.text, end="", flush=True)
    elif msg.type == "tool_use":
        print(f"\n[调用工具] {msg.name}({msg.input})")
    # 用户按 Esc → 调 client.interrupt()
```

#### 接 MCP

```python
options = ClaudeAgentOptions(
    mcp_servers={
        "obsidian": {"command": "python",
                      "args": ["/path/obsidian_mcp.py"]}
    }
)
```

Agent 启动时自动连接，所有 MCP tools 直接可用。

### OpenAI Agents SDK

#### 设计哲学

> "**Agent 是一等公民，handoff 是核心抽象，guardrail 是安全网。**"

#### 安装

```bash
pip install openai-agents
# TypeScript: npm i @openai/agents
```

#### 最小例子

```python
from agents import Agent, Runner

agent = Agent(
    name="Helper",
    instructions="你是一个友善助理",
    model="gpt-5"
)

result = Runner.run_sync(agent, "你好，介绍一下自己")
print(result.final_output)
```

#### 工具

```python
from agents import Agent, function_tool, Runner

@function_tool
def get_weather(city: str) -> str:
    """查天气"""
    return f"{city} 24度晴"

agent = Agent(
    name="Weatherer",
    instructions="只回答天气问题",
    tools=[get_weather]
)
print(Runner.run_sync(agent, "北京天气？").final_output)
```

#### Handoff（核心抽象）

```python
from agents import Agent, handoff, Runner

billing_agent = Agent(name="Billing", instructions="只处理账单问题")
tech_agent = Agent(name="Tech", instructions="只处理技术问题")

triage = Agent(
    name="Triage",
    instructions="按用户意图把对话交给 Billing 或 Tech",
    handoffs=[billing_agent, tech_agent]
)

result = Runner.run_sync(triage, "我账单不对")
print(result.final_output)        # 由 Billing 接管后的回答
print(result.last_agent.name)     # "Billing"
```

handoff **会把完整对话历史**一起交给目标 Agent，比 Claude SDK 的 handoff 更"换人"。

#### Guardrail（输入/输出守门）

```python
from agents import Agent, Runner, input_guardrail, GuardrailFunctionOutput

@input_guardrail
async def block_pii(ctx, agent, user_input: str):
    if "身份证" in user_input:
        return GuardrailFunctionOutput(
            output_info="包含 PII",
            tripwire_triggered=True
        )
    return GuardrailFunctionOutput(output_info="ok",
                                     tripwire_triggered=False)

agent = Agent(name="A", instructions="...",
                input_guardrails=[block_pii])
```

tripwire 触发时直接 raise，调用方 catch 后给用户友好提示。

#### Tracing（开箱可观察）

```python
from agents import Runner, trace

with trace("my-conversation"):
    Runner.run_sync(agent, "...")
```

打开 OpenAI 平台 Traces 页面，能看到完整调用图、token、延迟、handoff 路径。

#### 接 MCP

```python
from agents.mcp import MCPServerStdio

async with MCPServerStdio(
    params={"command": "python", "args": ["obsidian_mcp.py"]}
) as obs:
    agent = Agent(name="A", instructions="...", mcp_servers=[obs])
    print((await Runner.run(agent, "列我的笔记")).final_output)
```

## 第 4 步 · 适配层可以宣布成功吗

### 何时用谁？

| 场景 | 推荐 |
|---|---|
| 只用 Claude，要做"编码 / 文件操作 / 终端" Agent | **Claude Agent SDK** |
| 要灵活切换 OpenAI / 兼容模型，要 handoff | **OpenAI Agents SDK** |
| 要图式状态机、复杂分支循环 | **LangGraph** |
| 要极致定制、最小依赖 | **手写**（第 63 课） |
| 跨厂商工具集成 | **MCP**（无关 SDK） |

对照 `pair` 的两行输出。先收到 c8 仍可全部配齐，结果是空列表。删掉 c7 的回单，剩余列表是 `['c7']`，这时应报告缺少结果。即使工具真的查到了 F2，也要等关联关系和结束信号核对完才能把本轮判为完成。

### 本课实战：同一任务用三种方式做

任务：**"给我一份 X 公司的简短调研报告"**

要求：调用 web_search → 写报告 → 自我评审 → 输出 markdown。

#### 实现 1：Claude Agent SDK

```python
import anyio
from claude_agent_sdk import query, tool, ClaudeAgentOptions

@tool("web_search", "搜网页", {"q": str})
async def web_search(args):
    # 调 Brave Search API（略）
    return {"content": [{"type": "text", "text": fake_search(args["q"])}]}

SYS = """你是研究员。流程：
1. 用 web_search 查公司信息（最多 3 次）
2. 写 300 字报告
3. 自我审视：信息准确否？需要再查否？
4. 终稿用 markdown 输出
"""

options = ClaudeAgentOptions(system_prompt=SYS, tools=[web_search],
                                allowed_tools=["web_search"])

async def main():
    async for msg in query(prompt="调研：Anthropic 公司", options=options):
        if msg.type == "text":
            print(msg.text, end="", flush=True)

anyio.run(main)
```

#### 实现 2：OpenAI Agents SDK

```python
from agents import Agent, Runner, function_tool

@function_tool
def web_search(q: str) -> str:
    return fake_search(q)

researcher = Agent(name="Researcher",
                    instructions="查公司信息，输出 5 条要点",
                    tools=[web_search])

writer = Agent(name="Writer",
                instructions="把要点写成 300 字报告")

reviewer = Agent(name="Reviewer",
                  instructions="审稿，给 PASS 或 FAIL+理由",
                  handoffs=[writer])  # FAIL 时把任务交回 writer

main = Agent(name="Lead",
              instructions="先 handoff 给 Researcher，再交 Writer，再交 Reviewer。",
              handoffs=[researcher, writer, reviewer])

print(Runner.run_sync(main, "调研：Anthropic 公司").final_output)
```

#### 对比观察

- 代码量：两家差不多
- 心智差异：Claude 偏"一个 Agent 多步走"，OpenAI 偏"多个 Agent handoff"
- 调试：OpenAI 的 Traces 页直接看图，Claude 需自加 trace

<details>
<summary>按需展开 · 前六周小结</summary>

走完 第 62–67 课：

1. **会判断**何时用 workflow / agent / 多 agent（第 62 课）
2. **能从零手写**一个 mini-agent（第 63 课）
3. **会用 LangGraph** 画状态机式 Agent，含 checkpointer / interrupt / streaming（第 64 课+第 65 课）
4. **会写 MCP server** 并接到 Claude Desktop / Cursor / 自家 Agent（第 66 课）
5. **会用官方 SDK**（Claude / OpenAI）以最少代码搭 Agent（第 67 课）

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 参考（用到再查）</summary>

- Anthropic Claude Agent SDK 文档
- claude-agent-sdk-python 仓库
- OpenAI Agents SDK 文档（openai.github.io/openai-agents-python）
- openai-agents-python 仓库
- 本路线 第 63 课（手写） / 第 65 课（LangGraph） / 第 66 课（MCP）

</details>

<details>
<summary>原课开篇导言（保留原文备查）</summary>

> 2025 年底，Anthropic 和 OpenAI **同期推出官方 Agent SDK**。它们把 第 63 课 你手写的"循环 + 工具 + handoff + guardrail"打磨成了开箱即用的库。本课对比学习两家。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 官方 SDK 封装了什么**

说出 SDK 里至少两个你在第 63 课手写过的部分。

**自测 2 · handoff 不是普通函数调用**

子 Agent 接手后，是把结果 `return` 给原 Agent 继续总结，还是直接接管后续对话？用“控制权是否归还”区分二者。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 官方 SDK 封装了什么**

- 直觉：把 Agent 循环、工具分发、会话状态、追踪和重试封装起来；先手写循环再看 SDK，才知道黑盒里发生了什么。
- 卡点：只会调 SDK 不会排查循环为什么停、为什么重复调工具。

**2. handoff 不是普通函数调用**

- 直觉：handoff 是把控制权连同上下文交给另一个 Agent，由它继续完成对话；普通函数调用只是取一个返回值。
- 卡点：把 handoff 当成普通函数调用，以为原 Agent 还会拿着返回值继续往下走；实际上控制权已经移交，不会再回到原调用栈继续执行。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 官方 Agent SDK 把循环、工具注册、会话管理、子 Agent、权限回调（permission hook）封装起来；核心仍是：工具权限控制、预算/步数限制、人工审批与可观测性。
- SDK 的差异主要在工具定义方式、消息格式与钩子机制；理解了手写 Agent 循环与 MCP 协议后，用任何 SDK 都是映射关系，不要只背某个 SDK 的 API。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**checklist**

- [ ] Claude Agent SDK Hello world
- [ ] 自定义 tool + hook 跑通
- [ ] Claude SDK 接 第 66 课 的 Obsidian MCP
- [ ] OpenAI Agents SDK Hello world
- [ ] handoff 在 Triage 里跑通
- [ ] guardrail 触发过一次 tripwire
- [ ] OpenAI Traces 平台看到调用图
- [ ] 同一调研任务两边各做一遍并对比

</details>

## 本课验收

固定同一份只读工具描述，对两种 SDK 列出工具参数、调用 ID、结束信号和失败状态。使用模拟响应做对照，不要求注册付费服务。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

可用两组假数据对照。Anthropic 的 tool_use.id 对应 tool_result.tool_use_id，OpenAI Responses 的 function_call.call_id 对应 function_call_output.call_id。再各测坏参数、工具失败和正常终止，失败不能当成空答案。

</details>

---

原作者 Karovia · [W06-Claude与OpenAI-Agent-SDK](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W06-Claude%E4%B8%8EOpenAI-Agent-SDK.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./66-MCP协议、实现与迁移.md)　·　[主线目录](./index.md)　·　[下一课 · 68 多Agent协作 →](./68-多Agent协作.md)
