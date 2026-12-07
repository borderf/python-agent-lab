# W05 · MCP 协议详解

<!-- course-reading -->
<a id="原理主线先读这里"></a>

::: info 本章怎么读
**前置**：能在重启后核对批准与意图，不重复产生效果。

**本章问题**：工具协议怎样连接独立系统与客户端？

:::
**版本范围**：本章初始化握手与实验展示 2025 版 MCP。2026-07-28 版改用逐请求元数据，不再要求 initialize；两套流程不可混用，差异见本章原理 5。

<!-- /course-reading -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W05-MCP%E5%8D%8F%E8%AE%AE%E8%AF%A6%E8%A7%A3.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> MCP（Model Context Protocol）是 Anthropic 2024.11 开源、2025 年成为跨厂商标准的"AI 工具/数据连接协议"。学会它，你写的 server 能被 Claude Desktop、Cursor、Windsurf、自家 Agent 等任意客户端复用。

---

## 一、MCP 是什么？

**用一句话：USB-C 之于硬件，MCP 之于 LLM 工具。**

之前每个 AI 客户端都要自己定义一套"怎么接工具"的方式：
- Claude Desktop 一种
- Cursor 一种
- 自家 Agent 又一种

写一个"读 Notion"的工具要重复三遍。MCP 给出统一标准：**一个 server，所有 client 通用**。

---

## 二、为什么必须有 MCP？解决 N×M 集成爆炸

```
没有 MCP：N 个客户端 × M 个工具 = N×M 个适配
有 MCP：  N + M 个适配（每边只对接 MCP）
```

到 2026 年，主流 LLM 客户端（Claude Desktop、Cursor、Windsurf、ChatGPT、Cline、Continue 等）都已经原生支持 MCP。

---

## 三、三大原语（Primitives）

MCP server 可以暴露三类能力：

| 原语 | 类比 | 谁触发 | 例子 |
|---|---|---|---|
| **Tools** | 函数（写） | LLM 主动调 | `create_issue`、`run_sql` |
| **Resources** | 文件（读） | 客户端选择 / LLM 引用 | `file://README.md`、`db://users` |
| **Prompts** | 模板 | 用户从 UI 选 | `/summarize-pr`、`/code-review` |

简单记忆：
- **Tools = 动词**（做事）
- **Resources = 名词**（数据）
- **Prompts = 快捷方式**（给用户的）

---

<!-- course-supplement: 三、三大原语（Primitives） -->
<a id="原理深挖-1--三原语是三种控制权谁发现谁触发谁执行"></a>

### 原理深挖 1 · 工具、资源与提示的职责

**问题**：表格把 Tools 比作函数、Resources 比作文件、Prompts 比作模板——三者都是"server 提供的东西"，为什么要分成三类？全部做成 tool 让模型统一调用不是更简单吗？"LLM 主动调"和"用户从 UI 选"的本质差别到底在哪？

**机制推导**：

MCP 将三类交互分开：工具表达可调用能力，资源提供按 URI 获取的内容，提示提供可复用的消息模板。常见使用方式分别偏向模型选择、应用提供上下文与用户选择模板，但最终由宿主程序执行和控制。

清单接口负责发现能力，不自动授予访问权限。相同材料可用于不同原语，是否读、写或产生外部效果，应看具体操作契约；对有副作用的工具按风险验证与确认。

**对照实验**：用字典模拟三类原语的注册表与三条触发路径。这是机制模拟，协议细节以 MCP 规范为准。

```python
registry = {
    "tools": {"create_issue": lambda args: "created #" + args["title"]},
    "resources": {"file://README.md": "# demo"},
    "prompts": {"summarize": "请总结 {topic}"},
}
intent = {"name": "create_issue", "arguments": {"title": "bug"}}   # 模型产出意图
tool_result = registry["tools"][intent["name"]](intent["arguments"])  # 程序执行
res = registry["resources"]["file://README.md"]    # 客户端按 URI 选取，无模型决策
prompt = registry["prompts"]["summarize"].format(topic="本周工作")  # 用户选中后渲染
assert tool_result == "created #bug"
assert res == "# demo" and prompt == "请总结 本周工作"
print("tool 执行结果:", tool_result)
print("resource 内容:", res)
print("prompt 渲染:", prompt)
```

```text
tool 执行结果: created #bug
resource 内容: # demo
prompt 渲染: 请总结 本周工作
```

三条路径的发起者各不相同：tool 由模型意图触发、程序执行；resource 由客户端直接选取；prompt 由用户选择后渲染成文本。注册表结构相同，控制权链路不同。

**边界与常见误解**：发现能力不等于取得权限；资源是读取接口，也可能暴露敏感内容或带入提示注入。检查具体操作与数据范围。

<!-- /course-supplement -->

## 四、协议层：JSON-RPC 2.0

底层就是 **JSON-RPC 2.0**——和 LSP（语言服务器协议）同款。

请求示例：
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {"name": "search", "arguments": {"q": "MCP"}}
}
```

主要 method：
- `initialize` / `initialized`
- `tools/list` / `tools/call`
- `resources/list` / `resources/read`
- `prompts/list` / `prompts/get`
- `notifications/*`（双向通知）

---

<!-- course-supplement: 四、协议层：JSON-RPC 2.0 -->
### 原理深挖 2 · 三种消息形态与 id 配对：请求、响应、通知

**问题**：示例请求里既有 `"jsonrpc": "2.0"` 又有 `"id": 1`，这两个字段是多余的吗？method 列表里 `initialize` 和 `initialized`、`tools/call` 和 `notifications/*` 混在一起——怎么区分哪些消息要等回复、哪些不用？连发两个请求后回复乱序到达，客户端靠什么认领？

**机制推导**：

JSON-RPC 请求用 method 指定操作，id 关联响应；params 可选。响应带对应 id，并包含 result 或 error。有效通知没有 id，接收方不回复；解析失败等无法识别请求的情况另有错误响应规则。

多个请求可并行完成，客户端按 id 找回等待方，不能按到达顺序配对。MCP 工具执行失败还可由工具结果的 isError 表达；它与方法不存在等 RPC 错误是不同层次。[JSON-RPC 规则](https://www.jsonrpc.org/specification)

**对照实验**：用字典构造三种消息形态，断言结构约束与乱序配对。这是机制模拟，协议细节以 MCP 规范与 JSON-RPC 2.0 规范为准。

```python
req1 = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "add", "arguments": {"a": 1, "b": 2}}}
req2 = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
assert "id" in req1 and "id" not in note           # 通知没有 id
resp2 = {"jsonrpc": "2.0", "id": 2, "result": {"tools": []}}
resp1 = {"jsonrpc": "2.0", "id": 1,
         "result": {"content": [{"type": "text", "text": "3"}]}}
pending = {r["id"]: r["method"] for r in (req1, req2)}
arrived = [resp2, resp1]                           # id=2 先回复
paired = [(pending.pop(m["id"]), m["id"]) for m in arrived]
assert paired == [("tools/list", 2), ("tools/call", 1)] and not pending
err = {"jsonrpc": "2.0", "id": 3,
       "error": {"code": -32601, "message": "Method not found"}}
assert ("result" in err) != ("error" in err)       # result/error 互斥
biz = {"jsonrpc": "2.0", "id": 4,
       "result": {"isError": True, "content": [{"type": "text", "text": "file not found"}]}}
assert "error" not in biz and biz["result"]["isError"]
print("配对顺序:", paired)
print("协议错误码:", err["error"]["code"], "业务 isError:", biz["result"]["isError"])
```

```text
配对顺序: [('tools/list', 2), ('tools/call', 1)]
协议错误码: -32601 业务 isError: True
```

id=2 的响应先到，但按 id 归位后登记表清空，两个请求各得其所；协议错误走 `error` 对象，工具失败走 `result.isError`，两条通道互不混淆。

**边界与常见误解**：通知不要求响应，响应不能同时含 result 与 error。批量、无效消息与错误码的处理按 JSON-RPC 及对应 MCP 版本核对。

<!-- /course-supplement -->

## 五、三种通信方式

| 方式 | 场景 | 特点 |
|---|---|---|
| **stdio** | 本机进程（Claude Desktop ↔ 本地 server） | 最简单，最常用 |
| **HTTP + SSE** (旧) | 远程 server | 已被 Streamable 替代 |
| **Streamable HTTP** | 远程 server | 单 endpoint，双向流，2025 标准 |

---

<!-- course-supplement: 五、三种通信方式 -->
### 原理深挖 3 · 传输与分帧：stdio 的换行边界与 stdout 纯净性

**问题**：stdio 被称为"最简单"的通信方式，可 stdin/stdout 只是字节流——接收方怎么知道一条 JSON 消息在哪里结束、下一条从哪里开始？为什么 MCP 文档反复强调"server 不要往 stdout 打日志"？三种通信方式到底哪里相同、哪里不同？

**机制推导**：

字节流没有天然消息边界。MCP 的 stdio 传输用换行分帧：接收方累积字节，取出完整一行后解析；一次 read 不保证恰好取得一条消息。协议输出走 stdout，日志走 stderr，否则日志可能破坏消息解析。

2025-11-25 规范列出的标准传输是 stdio 与 Streamable HTTP；旧 HTTP+SSE 属于兼容历史。Streamable HTTP 可按规范使用 JSON 或 SSE 传递响应，不是简单把普通响应“升级成 WebSocket 式连接”。[传输定义](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

**对照实验**：用 `io.StringIO` 模拟 stdout/stderr 两条流与逐字节到达的换行分帧。这是机制模拟，协议细节以 MCP 规范为准。

```python
import io, json
stdout, stderr = io.StringIO(), io.StringIO()
def send(msg, stream):
    stream.write(json.dumps(msg, ensure_ascii=False) + "\n")
send({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, stdout)
send({"jsonrpc": "2.0", "method": "notifications/initialized"}, stdout)
print("loading...", file=stderr)                   # 日志走 stderr
buf, messages = "", []
for ch in stdout.getvalue():                       # 模拟逐字节到达
    buf += ch
    if ch == "\n":
        messages.append(json.loads(buf))
        buf = ""
assert len(messages) == 2 and buf == ""
assert "id" not in messages[1]
polluted = io.StringIO()
polluted.write("loading...\n")                     # 日志污染了 stdout
send({"jsonrpc": "2.0", "id": 2, "method": "ping"}, polluted)
try:
    json.loads(polluted.getvalue().split("\n")[0])
    raise AssertionError("不应解析成功")
except json.JSONDecodeError:
    print("污染的首行解析失败，连接可能被断开")
print("正常分帧消息数:", len(messages), "stderr 日志:", stderr.getvalue().strip())
```

```text
污染的首行解析失败，连接可能被断开
正常分帧消息数: 2 stderr 日志: loading...
```

逐字节累积也能正确切出两条消息，说明分帧只依赖换行边界、不依赖写入次数；混入 stdout 的日志行则让第一帧就解析失败。

**边界与常见误解**：换行分帧只适用于这里的 stdio 约定，不能套到所有传输。一次 write 不保证一次 read，stdout 也不能混入普通日志。

<!-- /course-supplement -->

## 六、安全模型

- 每个 server 启动需用户**显式授权**（在 client 配置里加）
- Tool 调用建议加**确认弹窗**（Claude Desktop 默认会问）
- Server 跑在用户机器/账号下，**不应**用 root
- Resources 只暴露必要数据，避免越权
- 远程 server 必须 HTTPS + 鉴权

---

<!-- course-supplement: 六、安全模型 -->
<a id="原理深挖-4--跨进程信任边界授权发生在配置时内容永远不可信"></a>

### 原理深挖 4 · 本地进程权限与调用授权

**问题**：第六节说"每个 server 启动需用户显式授权"，可授权动作只是在配置文件里加几行 JSON——这怎么就构成安全边界了？server 是自己写的代码、返回的是自己产的数据，为什么还要把工具结果当成不可信内容防一手？

**机制推导**：

启动 stdio server 就是在运行一个本地程序，其能力取决于启动账号、沙箱及资源限制。应核对程序来源，限制暴露目录与权限；需要确认的操作按真实工具名和参数展示，而不是只展示模型的转述。

可信通道也可能带回不可信网页或文件内容。把结果当数据处理，并在执行端验证授权与动作，不能让返回文字自行取得控制权。配置、隔离和调用校验保护不同边界，需要分别落实。

**对照实验**：模拟授权闸门、结构化确认弹窗与路径最小权限。这是机制模拟，协议细节以 MCP 规范为准。

```python
import posixpath
config = {"mcpServers": {"vault": {"command": "python", "args": ["vault_mcp.py"]}}}
def launch(name):
    if name not in config["mcpServers"]:
        raise PermissionError("未授权: " + name)
    return "process:" + name
assert launch("vault") == "process:vault"
try:
    launch("evil")
except PermissionError as e:
    print("配置外的 server 被拒绝:", e)
DANGEROUS = {"delete_note"}
def host_call(tool, user_confirms):
    if tool in DANGEROUS and not user_confirms:
        return "blocked"
    return "executed"
assert host_call("delete_note", False) == "blocked"
assert host_call("delete_note", True) == "executed"
model_text = "我来帮你整理一下文件"                # 模型转述不可作为确认依据
structured = {"name": "delete_note", "arguments": {"path": "a.md"}}
popup = structured["name"] + " " + str(structured["arguments"])
assert "delete_note" in popup and "delete_note" not in model_text
ROOT = "/vault"
def read_resource(uri):
    p = posixpath.normpath(ROOT + "/" + uri[len("vault://"):])
    return p if p.startswith(ROOT + "/") else "denied"
assert read_resource("vault://a.md") == "/vault/a.md"
assert read_resource("vault://../../etc/passwd") == "denied"
print("确认弹窗渲染结构化字段:", popup)
print("越权路径:", read_resource("vault://../../etc/passwd"))
```

```text
配置外的 server 被拒绝: 未授权: evil
确认弹窗渲染结构化字段: delete_note {'path': 'a.md'}
越权路径: denied
```

未配置的 server 根本不会被派生；弹窗展示的是结构化字段而非模型转述；`..` 穿越路径在规范化后被拒绝——三道闸门各拦一段。

**边界与常见误解**：确认弹窗不是万能的——用户会习惯性点"允许"，高危操作还应配合两步 prepare/confirm（第十一节）或直接禁用。HTTPS + 鉴权只解决远程传输与身份问题，不解决内容注入；"server 是开源的所以安全"也不成立，它读取的外部数据仍然不可信。信任边界画在"谁能执行什么"上，而不是画在"代码来自哪里"上。



<!-- /course-supplement -->

## 七、Python SDK：写 MCP Server

安装：

```bash
pip install "mcp[cli]"
```

最小 server（FastMCP）：

```python
# my_mcp.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("demo-server")

@mcp.tool()
def add(a: int, b: int) -> int:
    """加法"""
    return a + b

@mcp.resource("note://{name}")
def read_note(name: str) -> str:
    """读笔记"""
    with open(f"notes/{name}.md") as f:
        return f.read()

@mcp.prompt()
def daily_summary(date: str) -> str:
    """生成日报模板"""
    return f"请总结 {date} 的工作要点"

if __name__ == "__main__":
    mcp.run()  # 默认 stdio
```

启动并调试：

```bash
mcp dev my_mcp.py   # 启动 + 打开 inspector
```

---

## 八、TypeScript SDK：写 MCP Server

```bash
npm i @modelcontextprotocol/sdk
```

```ts
// server.ts
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer({ name: "demo", version: "0.1.0" });

server.tool(
  "add",
  "加法",
  { a: z.number(), b: z.number() },
  async ({ a, b }) => ({ content: [{ type: "text", text: String(a + b) }] })
);

server.resource(
  "note",
  "note://{name}",
  async (uri, { name }) => ({
    contents: [{ uri: uri.href, text: `内容 of ${name}` }]
  })
);

const transport = new StdioServerTransport();
await server.connect(transport);
```

跑：`npx tsx server.ts`

---

## 九、Client 集成

### 1. Claude Desktop

编辑 `~/Library/Application Support/Claude/claude_desktop_config.json`：

```json
{
  "mcpServers": {
    "demo": {
      "command": "python",
      "args": ["/abs/path/to/my_mcp.py"]
    },
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem",
               "/Users/me/Documents"]
    }
  }
}
```

重启 Claude Desktop，左下角出现 MCP 图标，能看到所有 tools / resources / prompts。

### 2. Cursor / Windsurf

类似 JSON 配置，路径分别是：
- Cursor: `~/.cursor/mcp.json`（或项目里的 `.cursor/mcp.json`）
- Windsurf: `~/.codeium/windsurf/mcp_config.json`

### 3. 在自家 Agent 里集成 MCP

Python：

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def use_mcp():
    params = StdioServerParameters(
        command="python", args=["my_mcp.py"]
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as sess:
            await sess.initialize()
            tools = await sess.list_tools()
            print(tools)
            r = await sess.call_tool("add", {"a": 1, "b": 2})
            print(r)
```

把 `tools` 适配成 Anthropic API 的 tool 格式，就把 MCP 接进了你 W02 的 mini-agent。

---

<!-- course-supplement: 九、Client 集成 -->
<a id="原理深挖-5--initialize-能力协商的生命周期先握手再干活"></a>

### 原理深挖 5 · 2025 版协议的初始化与会话

**问题**：第九节第 3 小节的代码为什么必须先 `sess.initialize()` 再 `list_tools()`？跳过握手直接发 `tools/list` 会怎样？initialize 返回的那堆 capabilities 字段，到底约束了后续哪些行为？

**机制推导**：

本章握手实验对应 2025 版协议：客户端发 initialize，服务端返回版本与能力，再由客户端发送 `notifications/initialized` 通知。操作须符合双方声明与所选版本；断开时应结束仍在等待的请求，避免无限挂起。

这个流程不是所有 MCP 版本的统一前提。2026-07-28 版改为逐请求声明版本、身份与能力，不再使用初始化握手。阅读代码先看 protocolVersion，不要把两个版本的流程拼在一起。[2025 生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) · [新版版本机制](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)

**对照实验**：用字典模拟握手状态机与能力交集。这是机制模拟，协议细节以 MCP 规范为准。

```python
state = "uninitialized"
server_caps = {"tools": {"listChanged": True}, "resources": {}}
def server_handle(msg):
    global state
    m = msg["method"]
    if m == "initialize":
        state = "initializing"
        return {"jsonrpc": "2.0", "id": msg["id"],
                "result": {"protocolVersion": "2025-06-18", "capabilities": server_caps}}
    if m == "notifications/initialized":
        state = "ready"
        return None                                # 通知不回复
    if state != "ready":
        return {"jsonrpc": "2.0", "id": msg["id"],
                "error": {"code": -32002, "message": "Server not initialized"}}
    if m == "tools/list":
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": [{"name": "add"}]}}
    return {"jsonrpc": "2.0", "id": msg["id"],
            "error": {"code": -32601, "message": "Method not found"}}
early = server_handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
assert early["error"]["code"] == -32002            # 握手前业务请求被拒
r = server_handle({"jsonrpc": "2.0", "id": 2, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {}}})
assert state == "initializing" and r["result"]["capabilities"] == server_caps
assert server_handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
assert state == "ready"
tools = server_handle({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
assert tools["result"]["tools"] == [{"name": "add"}]
prompts = server_handle({"jsonrpc": "2.0", "id": 4, "method": "prompts/list"})
assert prompts["error"]["code"] == -32601          # server 未声明 prompts 能力
print("提前请求被拒:", early["error"]["message"])
print("握手后 tools:", tools["result"]["tools"], "prompts 不支持:", prompts["error"]["code"])
```

```text
提前请求被拒: Server not initialized
握手后 tools: [{'name': 'add'}] prompts 不支持: -32601
```

握手前的 `tools/list` 被状态机拒绝；三步握手后 tools 可用，而 server 未声明的 prompts 能力对应的方法返回 -32601——能力清单就是后续行为的边界。

**边界与常见误解**：2025 版的能力声明不等于操作授权，重连按该版本重新初始化。2026-07-28 版使用另一套逐请求机制，不套用这里的握手实验。

<!-- /course-supplement -->

## 十、生态：现成的 MCP Server

awesome-mcp-servers 列表里已经有数百个，常用：

| Server | 用途 |
|---|---|
| `@modelcontextprotocol/server-filesystem` | 本地文件系统 |
| `@modelcontextprotocol/server-github` | GitHub API |
| `@modelcontextprotocol/server-postgres` | Postgres 查询 |
| `@modelcontextprotocol/server-slack` | Slack 消息 |
| `@modelcontextprotocol/server-brave-search` | Brave 搜索 |
| `@modelcontextprotocol/server-puppeteer` | 浏览器自动化 |
| `mcp-obsidian` | Obsidian Vault |
| `@notionhq/notion-mcp-server` | Notion |

---

## 十一、写 MCP Server 最佳实践

1. **命名清晰**：`get_user` / `create_issue`，别用缩写。
2. **描述要好**：LLM 完全靠 description 决定是否调用。
3. **输入 schema 严格**：用 Pydantic / zod，别用 dict。
4. **错误用 isError**：返回 `{isError: True, content: [...]}` 让 LLM 知道。
5. **别返回上 G 的数据**：分页 / 截断。
6. **危险操作分两步**：先 `prepare`、再 `confirm`。
7. **资源用 URI**：`gh://issues/123` 比 string id 强。
8. **文档放仓库 README**：客户端的人要看怎么配。

---

## 十二、调试：MCP Inspector

```bash
mcp dev my_mcp.py
# 或者纯 inspector
npx @modelcontextprotocol/inspector python my_mcp.py
```

浏览器里能：
- 看到所有 tools / resources / prompts
- 手动调一次看输入输出
- 查看 JSON-RPC 报文

**写 MCP 必备调试器**。

---

## 十三、本周实战：Obsidian Vault MCP Server

目标：让 Claude Desktop 能读写你的笔记库。

### 设计

| 名称 | 类型 | 输入/URI | 描述 |
|---|---|---|---|
| `list_notes` | tool | folder?: str | 列所有 .md 路径 |
| `read_note` | tool | path | 读笔记内容 |
| `create_note` | tool | path, content | 新建笔记 |
| `append_note` | tool | path, content | 追加内容 |
| `search` | tool | query | 全文搜索（简易 grep） |
| `vault_config` | resource | `vault://config` | Vault 配置 |
| `daily_summary` | prompt | date | 日报模板 |

### 实现（核心片段）

```python
# obsidian_mcp.py
from pathlib import Path
from mcp.server.fastmcp import FastMCP

VAULT = Path("/Users/me/Vault")
mcp = FastMCP("obsidian-vault")

@mcp.tool()
def list_notes(folder: str = "") -> list[str]:
    """列出所有笔记路径"""
    base = VAULT / folder
    return [str(p.relative_to(VAULT)) for p in base.rglob("*.md")]

@mcp.tool()
def read_note(path: str) -> str:
    """读笔记"""
    return (VAULT / path).read_text()

@mcp.tool()
def create_note(path: str, content: str) -> str:
    """新建笔记（已存在会拒绝）"""
    p = VAULT / path
    if p.exists():
        return f"ERROR: {path} already exists"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return f"OK: created {path}"

@mcp.tool()
def append_note(path: str, content: str) -> str:
    """追加到笔记尾部"""
    p = VAULT / path
    if not p.exists():
        return f"ERROR: {path} not found"
    with p.open("a") as f:
        f.write("\n" + content)
    return f"OK: appended to {path}"

@mcp.tool()
def search(query: str) -> list[dict]:
    """简易全文搜索"""
    hits = []
    for p in VAULT.rglob("*.md"):
        text = p.read_text(errors="ignore")
        if query.lower() in text.lower():
            idx = text.lower().find(query.lower())
            hits.append({
                "path": str(p.relative_to(VAULT)),
                "snippet": text[max(0, idx - 40): idx + 80]
            })
    return hits[:20]

@mcp.resource("vault://config")
def vault_config() -> str:
    return f"vault path: {VAULT}\nnotes count: {len(list(VAULT.rglob('*.md')))}"

@mcp.prompt()
def daily_summary(date: str) -> str:
    return f"请总结 {date} 这一天我新建/修改的笔记，并提炼 3 条 takeaway。"

if __name__ == "__main__":
    mcp.run()
```

### 接 Claude Desktop

```json
{
  "mcpServers": {
    "obsidian": {
      "command": "python",
      "args": ["/abs/path/to/obsidian_mcp.py"]
    }
  }
}
```

重启 Claude Desktop，问："帮我列一下笔记库里 W 开头的文件"，Claude 会自动调 `list_notes` 然后筛选。

---

## 十四、checklist

- [ ] 能讲清 Tools / Resources / Prompts 区别
- [ ] FastMCP 写过最小 server
- [ ] mcp inspector 用过
- [ ] Claude Desktop 接过自定义 server
- [ ] Obsidian Vault MCP server 实战完成
- [ ] 自己 mini-agent 也能接 MCP

---

## 十五、参考

- spec: modelcontextprotocol.io
- python-sdk: github.com/modelcontextprotocol/python-sdk
- typescript-sdk: github.com/modelcontextprotocol/typescript-sdk
- awesome-mcp-servers
- Anthropic 博客《Introducing the Model Context Protocol》(2024.11)

下一周：**Claude Agent SDK + OpenAI Agents SDK**——官方抽象。

<!-- course-recap -->

**本章带走**：能区分协议兼容、认证和资源授权。

<!-- /course-recap -->
