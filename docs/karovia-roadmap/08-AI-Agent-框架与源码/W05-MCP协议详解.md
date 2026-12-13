---
courseOwned: true
---

# Day88.1 · MCP 工具协议

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 两个程序怎样约定一个可调用的工具？

在自己的脚本里，直接写函数名就能调用。换成另一个程序，它从哪里知道有哪些函数、参数该怎么填？MCP 约定了发现工具和调用工具的方式。下面只看一次调用的关键字段。

```json
{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"lookup_policy","arguments":{"day":"2026-07-01"}}}
```

`method` 表示要调用工具，`name` 指定工具，`arguments` 提供业务参数。响应带回同一个 `id`，客户端就能把结果和请求配对。工具实际查哪些资料，仍由服务端根据当前身份决定。

下方实验按 [2025 版初始化流程](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)编写。[2026-07-28 版](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)把版本等信息放到每次请求中，不再先做初始化握手。上面的片段省略了新版元数据。

### 请求编号怎样和工具参数配合

同一客户端要同时查 6 月和 7 月的制度。把两个请求分别编号为 7、8。请求 8 先返回 20，客户端先用编号 8 找到等待中的 7 月查询，再把 20 填进去。稍后 7 返回 30，归入 6 月。

从这次过程可以读出两套信息。通信双方用 `id` 关联本次请求，工具实现用 `day` 选择资料。即使两个日期相同，两次正在进行的请求仍要能独立配对。试着删掉记录中的编号，看看返回顺序颠倒后还能依据什么对应。

### 从一条消息追到另一条消息

把开篇消息按用途分成三层。最外面一层让双方知道它是一条有编号的协议请求。`tools/call` 让接收方进入调用工具的处理逻辑。最里面的日期才是业务函数需要的数据。

| 改动 | 应该观察什么 |
| --- | --- |
| 只把请求编号 7 换成 8 | 同一次练习的响应编号也应改成 8，查询日期保持原值 |
| 把日期改到前一天 | 编号仍能配对，适用制度可能变化 |
| 省去必填日期 | 工具不应按猜测的日期返回一份看似成功的资料 |

请求编号帮助客户端匹配这一轮通信。审批动作在不同连接之间重试时，要复用的是业务动作的身份。两个编号的使用范围不同。接入下一节的本地服务后，可以一边观察客户端输入，一边对照最终业务函数拿到的参数。

### 课后练习

**试一试**　工具的名字一样，就可以直接换一个服务端吗？

<details class="course-answer">
<summary>核对思路</summary>

还要核对协议版本、必填参数、单位、错误类型和访问范围。一个返回整数百分数，另一个返回小数比例，名字相同也会算错。

</details>

**独立练习**

写出一次工具发现和一次实际调用各自需要的字段。给查询换一个请求编号，确认结果仍能配回原请求。

<!-- /course-reading -->

<details class="course-reference">
<summary>深入阅读 · 工具、资源和提示分工、哪些消息需要回复等</summary>

<!-- course-material -->

<a id="原理深挖-1--三原语是三种控制权谁发现谁触发谁执行"></a>

<a id="原理深挖-1--工具资源与提示的职责"></a>

## 原理深挖 1 · 工具、资源和提示分工

<!-- course-supplement: 原理深挖 1 · 工具、资源和提示分工 -->
查询函数可以作为工具，客户端提交参数后得到结果。制度原文可以作为资源，通过地址读取。常用的审查问题则可保存成提示模板，按任务填入变量。三者分别解决调用、读取和组织输入的问题。

用字典模拟三类原语的注册表与三条触发路径。这是机制模拟，协议细节以 MCP 规范为准。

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

发现能力不等于取得权限。资源是读取接口，也可能暴露敏感内容或带入提示注入。检查具体操作与数据范围。
<!-- /course-supplement -->

<a id="原理深挖-2--三种消息形态与-id-配对请求响应通知"></a>

## 原理深挖 2 · 哪些消息需要回复

<!-- course-supplement: 原理深挖 2 · 哪些消息需要回复 -->
JSON-RPC 请求带编号，响应带回相同编号，方便同时处理多次调用。合法通知没有请求编号，接收方不发送响应。若消息本身无法解析，则按协议处理解析错误，不能简单当成通知。

[JSON-RPC 规则](https://www.jsonrpc.org/specification)

用字典构造三种消息形态，断言结构约束与乱序配对。这是机制模拟，协议细节以 MCP 规范与 JSON-RPC 2.0 规范为准。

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

通知不要求响应，响应不能同时含 result 与 error。批量、无效消息与错误码的处理按 JSON-RPC 及对应 MCP 版本核对。
<!-- /course-supplement -->

<a id="原理深挖-3--传输与分帧stdio-的换行边界与-stdout-纯净性"></a>

## 原理深挖 3 · 标准输出为什么不能混进调试日志

<!-- course-supplement: 原理深挖 3 · 标准输出为什么不能混进调试日志 -->
用 stdio 传输 MCP 消息时，一行表示一条 JSON-RPC 消息。接收方按换行读取，再解析 JSON。把普通调试文字写到标准输出，接收方也会尝试解析它。日志应写到标准错误流。

[传输定义](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

用 `io.StringIO` 模拟 stdout/stderr 两条流与逐字节到达的换行分帧。这是机制模拟，协议细节以 MCP 规范为准。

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

换行分帧只适用于这里的 stdio 约定，不能套到所有传输。一次 write 不保证一次 read，stdout 也不能混入普通日志。
<!-- /course-supplement -->

<a id="原理深挖-4--跨进程信任边界授权发生在配置时内容永远不可信"></a>

<a id="原理深挖-4--本地进程权限与调用授权"></a>

## 原理深挖 4 · 能启动工具就能访问全部文件吗

<!-- course-supplement: 原理深挖 4 · 能启动工具就能访问全部文件吗 -->
工具进程实际能接触哪些资源，受它运行时的系统权限影响。应用还要根据当前用户和任务判断本次允许读哪份文件。发现工具、允许调用和允许访问具体资料是三次不同的判断。

模拟授权闸门、结构化确认弹窗与路径最小权限。这是机制模拟，协议细节以 MCP 规范为准。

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

确认弹窗不是万能的——用户会习惯性点"允许"，高危操作还应配合两步 prepare/confirm（第十一节）或直接禁用。HTTPS + 鉴权只解决远程传输与身份问题，不解决内容注入。"server 是开源的所以安全"也不成立，它读取的外部数据仍然不可信。信任边界画在"谁能执行什么"上，而不是画在"代码来自哪里"上。
<!-- /course-supplement -->

<a id="原理深挖-5--initialize-能力协商的生命周期先握手再干活"></a>

<a id="原理深挖-5--2025-版协议的初始化与会话"></a>

## 原理深挖 5 · 为什么有的示例先调用 initialize

<!-- course-supplement: 原理深挖 5 · 为什么有的示例先调用 initialize -->
下方示例采用 2025 版 MCP。客户端先用 initialize 协商版本与能力，完成初始化后再列出工具。2026-07-28 版改为每次请求携带版本、身份与能力信息。读代码时先确认双方采用哪一版，再核对消息顺序。

[2025 生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) · [新版版本机制](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)

用字典模拟握手状态机与能力交集。这是机制模拟，协议细节以 MCP 规范为准。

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

2025 版的能力声明不等于操作授权，重连按该版本重新初始化。2026-07-28 版使用另一套逐请求机制，不套用这里的握手实验。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W05-MCP%E5%8D%8F%E8%AE%AE%E8%AF%A6%E8%A7%A3.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
