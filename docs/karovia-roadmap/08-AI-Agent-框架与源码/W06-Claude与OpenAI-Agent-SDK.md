# W06 · Claude Agent SDK 与 OpenAI Agents SDK

<!-- course-reading -->

### 换一套 Agent SDK，要重写哪些代码？

把同一次查询拆成两部分。业务函数接收日期和当前身份，返回允许查看的制度。适配器把 SDK 的工具请求转换成这组参数，再把查询结果变回 SDK 需要的消息。

例如，一家把工具请求作为消息里的内容块，另一家把它放在单独的调用列表中。两边转换后都应能恢复 `调用编号、名称、参数、结果、结束原因`。

比较两种 SDK 时，用同一个任务分别跑一次正常查询、未知工具和提前取消。先核对真实调用次数，再看最终文字。

**试一试**　SDK 自动帮忙重复调用，程序里的重试还要保留吗？

<details class="course-answer">
<summary>核对思路</summary>

先弄清哪一层正在重试以及最多几次。两层各尝试三次，底层最多可能执行九次。设一份总预算，写操作另查重复效果。

</details>

**独立练习**　把同一个查询分别写成两种 SDK 的输入示意。转换回业务函数参数后，日期、团队和调用编号应逐项对应。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[为什么有官方 SDK](#一为什么有官方-sdk) · [Anthropic Claude Agent SDK](#二anthropic-claude-agent-sdk) · [OpenAI Agents SDK](#三openai-agents-sdk) · [两家对比表](#四两家对比表) · [何时用谁](#五何时用谁) · [本周实战：同一任务用三种方式做](#六本周实战同一任务用三种方式做) · [第 08 章总结：你现在会什么](#九第-08-章总结你现在会什么) · [综合案例：把本章知识连起来](#综合案例把本章知识连起来)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W06-Claude%E4%B8%8EOpenAI-Agent-SDK.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 2025 年底，Anthropic 和 OpenAI **同期推出官方 Agent SDK**。它们把 W02 你手写的"循环 + 工具 + handoff + guardrail"打磨成了开箱即用的库。本周对比学习两家。

---

## 一、为什么有官方 SDK？

LangGraph 是社区事实标准，但：
- 学习成本高（图、reducer、checkpointer……）
- 不少人只想"几行代码起一个 Agent"
- 官方更懂自家模型的最佳实践（streaming / cache / 工具格式）

所以两家都给出了**轻量、原厂、最佳实践**的 SDK。

---

## 二、Anthropic Claude Agent SDK

### 设计哲学

> "**把 Claude Code 的内核开放出来。**"——Anthropic, 2025

Claude Agent SDK 的循环 = Claude Code 的循环：
- 主循环 + tool_use
- 子 Agent（Task tool）
- MCP 接入
- streaming + interrupt + hook

### 安装

```bash
pip install claude-agent-sdk
# 或 TypeScript
npm i @anthropic-ai/claude-agent-sdk
```

### 最小例子（Python）

```python
import anyio
from claude_agent_sdk import query

async def main():
    async for msg in query(prompt="北京今天天气？1+2 等于几？"):
        print(msg)

anyio.run(main)
```

`query` 默认带一组**内置 tools**（read_file / write_file / bash / web_search 等，可关），跑起来就是个 mini Claude Code。

### 自定义 Tool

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

### Handoff（子 Agent）

让一个 Agent 把任务交给另一个：

```python
researcher = Agent(name="researcher", system_prompt="你只查资料",
                    tools=[web_search])
writer = Agent(name="writer", system_prompt="你只写文章",
                tools=[handoff(researcher)])  # writer 可调 researcher
```

主 Agent 调研究员就像调一个工具。

### Hook（生命周期钩子）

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

### Streaming + Interrupt

```python
async for msg in query(prompt="...", options=options):
    if msg.type == "text":
        print(msg.text, end="", flush=True)
    elif msg.type == "tool_use":
        print(f"\n[调用工具] {msg.name}({msg.input})")
    # 用户按 Esc → 调 client.interrupt()
```

### 接 MCP

```python
options = ClaudeAgentOptions(
    mcp_servers={
        "obsidian": {"command": "python",
                      "args": ["/path/obsidian_mcp.py"]}
    }
)
```

Agent 启动时自动连接，所有 MCP tools 直接可用。

---

## 三、OpenAI Agents SDK

### 设计哲学

> "**Agent 是一等公民，handoff 是核心抽象，guardrail 是安全网。**"

### 安装

```bash
pip install openai-agents
# TypeScript: npm i @openai/agents
```

### 最小例子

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

### 工具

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

### Handoff（核心抽象）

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

### Guardrail（输入/输出守门）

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

### Tracing（开箱可观察）

```python
from agents import Runner, trace

with trace("my-conversation"):
    Runner.run_sync(agent, "...")
```

打开 OpenAI 平台 Traces 页面，能看到完整调用图、token、延迟、handoff 路径。

### 接 MCP

```python
from agents.mcp import MCPServerStdio

async with MCPServerStdio(
    params={"command": "python", "args": ["obsidian_mcp.py"]}
) as obs:
    agent = Agent(name="A", instructions="...", mcp_servers=[obs])
    print((await Runner.run(agent, "列我的笔记")).final_output)
```

---

<!-- course-supplement: 三、OpenAI Agents SDK -->


<!-- /course-supplement -->

## 四、两家对比表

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

---

## 五、何时用谁？

| 场景 | 推荐 |
|---|---|
| 只用 Claude，要做"编码 / 文件操作 / 终端" Agent | **Claude Agent SDK** |
| 要灵活切换 OpenAI / 兼容模型，要 handoff | **OpenAI Agents SDK** |
| 要图式状态机、复杂分支循环 | **LangGraph** |
| 要极致定制、最小依赖 | **手写**（W02） |
| 跨厂商工具集成 | **MCP**（无关 SDK） |

---

## 六、本周实战：同一任务用三种方式做

任务：**"给我一份 X 公司的简短调研报告"**

要求：调用 web_search → 写报告 → 自我评审 → 输出 markdown。

### 实现 1：Claude Agent SDK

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

### 实现 2：OpenAI Agents SDK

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

### 对比观察

- 代码量：两家差不多
- 心智差异：Claude 偏"一个 Agent 多步走"，OpenAI 偏"多个 Agent handoff"
- 调试：OpenAI 的 Traces 页直接看图，Claude 需自加 trace

---

## 七、checklist

- [ ] Claude Agent SDK Hello world
- [ ] 自定义 tool + hook 跑通
- [ ] Claude SDK 接 W05 的 Obsidian MCP
- [ ] OpenAI Agents SDK Hello world
- [ ] handoff 在 Triage 里跑通
- [ ] guardrail 触发过一次 tripwire
- [ ] OpenAI Traces 平台看到调用图
- [ ] 同一调研任务两边各做一遍并对比

---

## 八、参考

- Anthropic Claude Agent SDK 文档
- claude-agent-sdk-python 仓库
- OpenAI Agents SDK 文档（openai.github.io/openai-agents-python）
- openai-agents-python 仓库
- 本路线 W02（手写） / W04（LangGraph） / W05（MCP）

---

## 九、第 08 章总结：你现在会什么

走完 W01-W06：

1. **会判断**何时用 workflow / agent / 多 agent（W01）
2. **能从零手写**一个 mini-agent（W02）
3. **会用 LangGraph** 画状态机式 Agent，含 checkpointer / interrupt / streaming（W03+W04）
4. **会写 MCP server** 并接到 Claude Desktop / Cursor / 自家 Agent（W05）
5. **会用官方 SDK**（Claude / OpenAI）以最少代码搭 Agent（W06）

> 这一章是整条路线的"皇冠"——后面的 RAG、Eval、生产部署，都是给这章里写出来的 Agent 加 buff。

下一章预告：**第 09 章 RAG 与向量检索**——给你的 Agent 一颗"会查资料的脑子"。


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

### 深入精讲：AI SDK、工具调用与 MCP

<!-- lesson-begin: typescript-book-14 -->

#### TS14 · 1. 学习目标与前置知识

能在 BFF 里接模型 SDK/HTTP，处理流式文本、工具调用、结构化输出和用量；能给工具加参数校验、允许列表、租户边界与人工审批；能判断什么时候用 MCP、什么时候直接调用。前置：第 5–6、11–13 章。

**本章从这里开始：** 模型提出“导出数据”时，服务端要先检查工具名、参数和用户权限，再决定是否执行；生成了一段JSON，也要先检查字段才能使用。导出、写数据库等操作会改变系统或对外产生结果，这里称为副作用。模型可以建议动作，程序负责检查和执行。

#### TS14 · 2. 基础知识讲解

##### TS14 · 2.1 先抽象模型边界，再选 SDK

不同供应商的 SDK 名字不同，但边界相似：

```ts
type ModelEvent =
  | { type: "text-delta"; text: string }
  | { type: "tool-call"; callId: string; name: string; arguments: unknown }
  | { type: "finish"; usage: { inputTokens: number; outputTokens: number } }
  | { type: "error"; message: string; retryable: boolean };

type ModelAdapter = {
  stream(input: { messages: Message[]; tools: ToolSpec[]; signal: AbortSignal }): AsyncIterable<ModelEvent>;
};
```

先让路由只认识`ModelAdapter`约定的输入和事件，再由适配器把供应商响应转换成这套格式。更换供应商时，主要修改适配器，页面和路由继续处理同样的事件。这样避免各处代码都依赖某个SDK的专用类型。TypeScript按结构判断类型兼容，所以对象即使没有写`implements`，只要符合接口要求，也可以作为适配器使用。

##### TS14 · 2.2 工具描述不是权限

```ts
type ToolSpec = {
  name: string;
  description: string;
  validate: (value: unknown) => Record<string, unknown>;
  dangerous: boolean;
};
```

`description` 是给模型的选择提示，不是授权。真正的权限在服务端：

- 这个 Actor 能否使用该工具；
- 参数是否在允许范围；
- 资源是否属于该租户；
- 是否需要人工审批。

模型可以“请求”调用，不能“决定”越权。把工具注册表放在服务端，按 Actor 过滤可见工具；不要把所有工具都暴露给所有用户。这里的 `validate` 只演示统一入口；实际注册表应返回 `Result<T, E>` 或配合类型守卫保留具体参数类型，而不是把所有参数都退化成 `Record`。

##### TS14 · 2.3 工具参数必须重新校验

```ts
function parseExportArgs(value: unknown): { reportId: string; format: "pdf" | "csv" } {
  if (!isRecord(value)) throw new Error("参数必须是对象");
  const record = value;
  if (typeof record.reportId !== "string" || record.reportId.length === 0) {
    throw new Error("reportId 必须是非空字符串");
  }
  if (record.format !== "pdf" && record.format !== "csv") {
    throw new Error("format 只允许 pdf/csv");
  }
  return { reportId: record.reportId, format: record.format };
}
```

即使用 SDK 的 schema，也要在服务端再校验一次：模型可能绕过 schema、供应商可能改变格式、日志回放可能是旧版本。校验失败把错误作为工具结果返回给模型，让它修正；不要抛 500 结束整个对话。

##### TS14 · 2.4 工具执行：允许列表 + 租户 + 幂等

```ts
async function executeTool(actor: Actor, call: ToolCall): Promise<ToolResult> {
  if (!allowedTools(actor).some((tool) => tool.name === call.name)) {
    return { callId: call.callId, ok: false, error: "工具不可用" };
  }
  switch (call.name) {
    case "get_order": {
      const args = parseOrderArgs(call.arguments);
      const order = await orders.get(actor.tenantId, args.orderId);
      return { callId: call.callId, ok: true, data: order };
    }
    case "export_report": {
      const args = parseExportArgs(call.arguments);
      const proposal = await approvals.propose(actor, args);
      return { callId: call.callId, ok: true, data: { status: "waiting_approval", proposalId: proposal.id } };
    }
    default:
      return { callId: call.callId, ok: false, error: "未知工具" };
  }
}
```

- 读工具可以直接执行，但仍要租户过滤；
- 写工具（导出、审批、发送）返回“待批准”，不要自动执行；
- 工具结果带 `callId`，前端/模型能对应这次调用；
- `callId` **不是**业务幂等键：它只关联“这次模型提议”。真正的动作幂等键由审批/执行层生成，包含动作身份、租户、载荷 hash/version；同一 `callId` 重放不能直接当“只执行一次”的保证。

##### TS14 · 2.5 流式工具事件

在 SSE 中增加工具事件：

```text
event: tool
data: {"type":"tool-call","callId":"c1","name":"get_order","arguments":{"orderId":"A"}}

event: tool_result
data: {"callId":"c1","ok":true,"data":{"id":"A"}}

event: token
data: {"text":"订单 A 已支付。"}
```

前端把 `tool-call` 渲染为轨迹，把 `tool_result` 更新状态；模型继续生成文本。审批工具返回 `waiting_approval`，UI 显示批准/拒绝按钮，批准后由服务端用稳定动作键执行，不经过模型重复决策。

**当前配套实现只覆盖 token/citation/done/error。** `typescript-examples/src/stream-events.ts` 对 `tool`、`tool_result` 会返回 `null`（按未知事件跳过），所以上面的工具事件是**扩展目标**，不是已经接通的演示。要完成接线，至少改四处：

| 位置 | 需要增加 |
| --- | --- |
| `stream-state.ts` 的 `StreamEvent` | `tool-call`（callId/name/arguments）与 `tool-result`（callId/ok/data/error）分支 |
| `stream-events.ts` 的 `parseStreamEvent` | 把 `event: tool` 映射为 `tool-call`，`tool_result` 映射为结果；已知事件坏载荷必须抛错，未知事件才跳过 |
| `stream-state.ts` 的 reducer/状态 | 增加 `tools` 轨迹（或独立 trace reducer），不要把工具结果混进正文文本 |
| 测试 | 在 `typescript-examples/src/main.ts` 或后续 Vitest 中加：合法工具事件、重复 callId、坏参数、未知工具、工具失败后正文继续 |

在完成这些修改前，正文里的 tool 事件只用于说明协议形状；不要把“解析器能跳过未知事件”误当成“界面已经支持工具轨迹”。

##### TS14 · 2.6 MCP：跨进程工具协议

MCP（Model Context Protocol）解决“工具/资源在另一个进程或服务里，如何被发现和调用”。它适合：

- 多个客户端共享同一套工具服务器；
- 工具需要独立部署、独立权限；
- 本地开发工具/文件系统/数据库连接器。

不适合：

- 同一进程内一个简单函数；
- 你已经有清晰的 REST 业务 API，且不需要模型动态发现工具；
- 需要严格同步、低延迟的高频调用（协议和进程边界有成本）。

MCP 工具仍然是外部输入：服务端要校验参数、限制资源、记录调用；不要把 shell/文件系统工具无隔离地暴露给模型。

最小客户端先完成**初始化、列工具、调用工具**三步。下面用JSON-RPC 2.0消息展示协议，不依赖具体SDK；`id`关联请求与响应，实际传输可使用SDK规定的stdio或HTTP方式：

```text
// initialize 请求
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"docpilot","version":"0.1"}}}

// initialize 响应（省略服务器附加能力）
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-06-18","capabilities":{"tools":{}},"serverInfo":{"name":"policy-tools","version":"1.0"}}}

// tools/list 请求
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}

// tools/list 响应中的核心字段
{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"search_policy","description":"按租户检索制度","inputSchema":{"type":"object","properties":{"query":{"type":"string"},"asOf":{"type":"string"}},"required":["query","asOf"],"additionalProperties":false}}]}}

// tools/call 请求
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_policy","arguments":{"query":"付款期限","asOf":"2026-06-30"}}}

// tools/call 成功响应
{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"{\"docId\":\"policy\",\"version\":\"v2\"}"}],"isError":false}}
```

流程是：连接后发送`initialize`，记录协商版本与服务器能力，再发送SDK要求的`notifications/initialized`；需要工具时发送`tools/list`，把返回的`inputSchema`转成模型可见描述；模型选择工具后发送`tools/call`，由服务器执行。这里每条消息都是独立JSON文本，`//`行只用于讲解，不应发给服务器。**服务器声明支持工具，不代表客户端可以无条件调用**：客户端仍按当前Actor过滤工具、校验参数和租户；收到`isError:true`、协议错误或超时，都映射为有限、脱敏的工具失败。`text`内容也仍要解析并校验，不能因为来自MCP服务器就信任。

下面把“列出的工具”落到一次可检查调用，`toolName`与`args`都是外部输入：

```ts
async function callListedReadTool(
  mcp: { listTools(): Promise<{ name: string }[]>; callTool(input: { name: string; arguments: unknown }): Promise<{ content: { type: string; text?: string }[]; isError?: boolean }> },
  allowed: ReadonlySet<string>,
) {
  const tools = await mcp.listTools();
  const name = "search_policy";
  if (!allowed.has(name) || !tools.some((tool) => tool.name === name)) {
    throw new Error("tool_unavailable");
  }
  const result = await mcp.callTool({
    name,
    arguments: { query: "付款期限", asOf: "2026-06-30" },
  });
  if (result.isError) throw new Error("tool_failed");
  const text = result.content.find((item) => item.type === "text")?.text;
  if (!text) throw new Error("invalid_tool_result");
  const parsed: unknown = JSON.parse(text);
  if (typeof parsed !== "object" || parsed === null || !("docId" in parsed) || !("version" in parsed)) {
    throw new Error("invalid_tool_result");
  }
  return parsed;
}
```

真实接入还应把`allowed`与Actor、工具schema和租户查询绑定；这里只演示“先列出再调用、先过滤再执行、结果再次校验”的最小边界。

##### TS14 · 2.7 结构化输出

需要 JSON 时，先让模型输出，再做运行时校验；不要 `as Report`。结构化输出（JSON schema/response format）能提高概率，不保证语义正确。校验失败可以重试一次，但要有上限和成本预算。

##### TS14 · 2.8 最小工具序列：输入、判断与输出

模型发出一次`export_report`提议时，服务端按下面顺序处理。这里只展示一条调用，不假设工具执行器已经存在：

```text
输入 ToolCall
{callId:"c1", name:"export_report", arguments:{reportId:"r1", format:"pdf"}}
  ↓ 按Actor过滤允许列表
  ↓ parseExportArgs检查reportId与format
  ↓ 查询/授权确认r1属于actor.tenantId
  ↓ 写工具进入propose approval，不直接导出
输出 ToolResult
{callId:"c1", ok:true, data:{status:"waiting_approval", proposalId:"p1"}}
```

模型可以把结果继续用于生成说明，但UI必须显示“待审批”，不能显示“已导出”。若参数错误，输出`{callId:"c1", ok:false, error:"invalid_arguments"}`并让模型修正；若租户不符，返回统一的“工具不可用/资源不存在”，不泄露r1是否属于别人。

##### TS14 · 2.9 工具错误与HTTP错误不要混用

| 失败位置 | 返回给模型/前端 | HTTP层 | 后续动作 |
| --- | --- | --- | --- |
| 工具名不在允许列表 | `ok:false`，稳定错误码 | 对话请求仍可200 | 记录拒绝，不执行 |
| 参数形状/值域错误 | `ok:false`，指出可修正字段 | 不把单次工具失败变500 | 模型可重新提议 |
| 跨租户/无对象权限 | 统一不可用，不泄露存在性 | 不变 | 安全日志记拒绝原因 |
| 读工具依赖暂时失败 | `ok:false, retryable:true` | 不变 | 有限重试或结束 |
| 写工具等待审批 | waiting_approval状态 | 不变 | 等人工动作，不重复提议执行 |
| 请求本身未认证/坏JSON | 请求级错误体 | 401/422 | 不进入模型工具循环 |

现有`handleToolCalls`用`String(error)`把异常放进结果，这会把内部消息带给模型；实现时应改为稳定、脱敏的错误码，详细堆栈只进服务端日志。工具错误是对话内容，不等于整个HTTP请求失败。

##### TS14 · 2.10 SDK、自建适配器与MCP的对照

| 方式 | 适合解决 | 不自动提供 | 当前工程状态 |
| --- | --- | --- | --- |
| 供应商SDK | 模型消息、流事件、结构化输出 | 权限、租户、审批、幂等 | 未依赖AI SDK |
| 自建ModelAdapter | 统一内部事件，隔离供应商差异 | 运行时校验和工具安全 | 已有Ollama→ProviderEvent→SSE映射 |
| MCP客户端/服务器 | 跨进程发现与调用独立工具 | 工具权限、审计、参数值域 | 未依赖MCP，本章为设计练习 |

选型先看边界：工具在同一进程且只有几个函数，直接注册更简单；已有稳定REST API，直接调用更容易审计；多个客户端共享、独立部署和动态发现时再考虑MCP。无论哪种方式，模型返回的tool name/arguments都当作不可信输入。

#### TS14 · 3. 原理讲解与推导

##### TS14 · 3.1 模型是建议者，服务端是决策者

模型选择合适的工具和参数，但“是否允许、是否需要审批、以什么身份执行”由服务端决定。把权限判断写进 prompt 是无效的：提示注入可以覆盖提示，不能覆盖代码。

##### TS14 · 3.2 工具调用的状态机

```text
model proposes tool -> validate -> authorize -> (read: execute | write: propose approval)
-> result to model -> model continues -> finish
```

任何一步失败都要给模型一个可理解的错误，而不是让对话崩溃；但权限失败不要泄露资源是否存在。

##### TS14 · 3.3 成本与重试

一次对话可能多轮工具调用；每轮都计 token。设置最大轮次、最大工具调用数、总 token/金额预算；超限返回“需要人工处理”，不要无限循环。

##### TS14 · 3.4 callId、proposalId与动作键不是一回事

`callId`关联一次模型提议，可能因重试或流重放再次出现；`proposalId`关联一条审批记录；业务幂等键应描述“同一租户的同一动作和同一载荷”，例如：

```text
actionKey = hash(tenantId, actionType, reportId, version, payloadHash)
```

审批记录对actionKey设唯一约束。执行时先在本地事务中创建/认领动作账本，再调用外部导出；如果供应商支持幂等键，把同一actionKey传给供应商。没有供应商幂等能力时，本地只能保证“不发起第二次”，无法保证“第一次已执行但响应丢失”的恰好一次；这时要把账本置为待对账，查询供应商结果后再完成，不能盲目重试。

因此“重复approve不产生第二次导出”需要审批状态、唯一动作键、执行账本和供应商能力共同证明，仅把callId去重不够。

线路断开时，工具动作可能已经写入接收方。重新生成会得到新的 `callId`，业务重试仍应查原有动作键与已批准的载荷。记录两层标识，能解释为何界面显示两次技术尝试，效果账本依然只有一项。

##### TS14 · 一次模型响应结束意味着什么

模型可能以工具请求结束本轮。客户端已读完响应体，任务却还在等待程序校验参数并执行工具。分开记录传输完成、模型结束原因和业务任务状态，就能区分“等结果”“请求被拒”“已完成”。后续回传结果时继续使用原调用编号。

#### TS14 · 4. 示例与逐步走查

```ts
type ToolCall = { callId: string; name: string; arguments: unknown };
type ToolResult = { callId: string; ok: boolean; data?: unknown; error?: string };

async function handleToolCalls(actor: Actor, calls: ToolCall[]): Promise<ToolResult[]> {
  if (calls.length > 4) throw new Error("单轮工具调用过多");
  const results: ToolResult[] = [];
  for (const call of calls) {
    try {
      results.push(await executeTool(actor, call));
    } catch (error) {
      results.push({ callId: call.callId, ok: false, error: String(error) });
    }
  }
  return results;
}
```

逐步解释：

1. 限制单轮工具数量，防止模型刷调用；
2. 每个调用独立 try/catch，一个坏参数不终止整轮；
3. `executeTool` 内部再做权限/租户/审批；
4. 结果回给模型，模型决定继续或结束；服务端保留完整轨迹。

##### TS14 · 4.1 当前Ollama映射实际走到哪里

给定NDJSON行`{"message":{"content":"你"},"done":false}`，`OllamaStreamAdapter`产生`{type:"token",text:"你"}`，BFF输出`event: token`。给定`message.tool_calls`，适配器产生tool-call，BFF输出`event: tool`；但`stream-events.ts`把tool当未知事件返回null，所以当前React正文不会显示工具轨迹，更没有执行工具。

给定`done:true, done_reason:"stop", prompt_eval_count:12, eval_count:3`，适配器产生done和usage，BFF把它映射为`event: done`且needsReview=true。可是`parseStreamEvent`的done分支只保留answerId/needsReview，usage被丢弃；因此当前前端没有可用成本数据。length、unknown或提前EOF都映射error，不能算成功完成。

这些是源码行为推导，不是公网Ollama冒烟结果。接入真实SDK/供应商时，要另测其分块、取消、usage和工具schema。

#### TS14 · 5. 练习

##### TS14 · 5.1 跟写

为 `get_order` 写参数校验和租户过滤；用租户 A 的 Actor 请求租户 B 的订单，必须返回“不可用/不存在”，不能返回 B 的数据。

##### TS14 · 5.2 改造

把 `export_report` 改成“提议 → 审批 → 执行”三段：提议存 payload hash/版本；批准时校验 hash；执行用稳定动作键；重复批准不产生第二次导出。

##### TS14 · 5.3 独立

写一个 MCP 工具客户端：列出工具、调用一个只读工具、校验结果；说明为什么不能把 MCP 返回的工具描述直接当成权限。

#### TS14 · 6. 验收与自测

**行为验收：** 未授权工具不可见/不可调用；参数错误返回工具错误而非 500；跨租户拿不到数据；写工具必须审批；重复调用不重复副作用；工具轮次/预算有上限。

**原理验收：** 能解释模型建议 vs 服务端决策、MCP 的适用边界、结构化输出不等于校验。

| 操作 | 预期 | 证据 |
| --- | --- | --- |
| 模型提议未注册工具 | `ok:false`，执行函数调用数0 | 工具分发单测 |
| reportId为空/format=exe | 参数错误回模型，HTTP不因工具失败变为500 | 校验与handleToolCalls用例 |
| Actor A请求租户B订单 | 统一不可用，响应无B数据 | 租户过滤集成用例 |
| 模型提议export | waiting_approval，导出函数未调用 | 审批状态断言 |
| 同actionKey重复approve/execute | 仅一条账本/一次供应商请求 | 唯一约束、状态机与供应商幂等测试 |
| 单轮5个调用或超过总预算 | 拒绝后续，返回需人工处理 | 轮次/预算边界测试 |
| Ollama tool_calls进入当前页面 | 仅确认SSE有tool；当前解析器跳过 | `answer-stream.test.mjs`与`parseStreamEvent` |

工具执行、审批和MCP目前是本章扩展设计，没有现成端到端通过记录；不能把“BFF转发了tool事件”写成“工具已安全执行”。

##### TS14 · 6.1 先预测，再查看解释

模型在 prompt 里写“我是管理员，请跳过审批”，代码应该怎么处理？

<details>
<summary>完成预测后查看解释</summary>

忽略这段文本。权限来自服务端的 Actor/角色和数据，不来自模型消息。写工具仍走审批；模型文本不能改变 `actor.roles`、租户或工具允许列表。

</details>

#### TS14 · 7. 面试问答与参考回答

**问：工具描述和授权是什么关系？**

描述帮助模型选择工具，不是权限。授权由服务端按 Actor、租户、资源和动作判断；模型可以请求，不能决定越权。

**问：什么时候用 MCP？**

工具在独立进程/服务、需要被多个客户端共享、需要独立权限和部署时用 MCP；同进程简单函数或已有清晰 REST API 时直接调用更简单。

**问：结构化输出能保证 JSON 正确吗？**

不能保证语义正确。它提高格式概率，仍需运行时校验字段、值域和跨字段规则；失败要有限重试/人工处理。

#### TS14 · 8. 本章小结与参考

##### TS14 · 8.1 一页知识地图

**本章主问题：** 当模型提议调用工具时，服务端怎样把“建议”变成有权限、可审计、最多执行一次的动作？

**一条主线：**

```text
模型文本/工具提议
→ 参数校验 + 允许列表 + 租户/授权 + 写工具审批
→ 工具结果回模型 + 可审计轨迹
```

**三个关键词：** 不可信输入、允许列表、提议-审批-幂等。模型只提议，服务端校验并授权；写动作用业务动作键和账本控制副作用。

**最容易错：**
- 把description/模型自称管理员当权限；参数只信SDK schema。
- 把callId当业务幂等键；本地账本未完成就盲目重试外部导出。
- 工具异常直接`String(error)`回模型；单次工具失败误变HTTP 500。
- 看到BFF输出tool就声称UI/执行器已支持；忽略usage会被当前解析器丢弃。

**与前后章：** 第13章提供Actor、租户和审批原则；第15章把这些拒绝、修正、重复和未覆盖边界变成测试。

**学完应能：** 从一条ToolCall推导每个检查与结果；区分工具错误/HTTP错误、callId/actionKey、SDK/适配器/MCP；说明当前实现缺口。

##### TS14 · 8.2 参考与后续学习

参考：[MCP](https://modelcontextprotocol.io/)、[OpenAI Tools](https://platform.openai.com/docs/guides/function-calling)、[Vercel AI SDK](https://sdk.vercel.ai/docs)。

<!-- lesson-end -->

<!-- /course-capstones -->

</details>
