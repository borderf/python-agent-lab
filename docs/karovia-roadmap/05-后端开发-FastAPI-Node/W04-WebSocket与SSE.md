# W04 · WebSocket 与 SSE：让服务端"主动说话"

<!-- course-reading -->

### 怎样让用户边等边看到回答？

普通查询拿到完整列表才显示。生成一段长回答时，用户可能想先读第一句。服务器发送事件（SSE）让同一个响应分多次传回消息。这里先用进度文字模拟。

如果浏览器只需接收进度，服务端可以用 SSE 在一个 HTTP 响应中连续发送事件。下面是两条事件的正文，空行标记一条事件结束。

```text
id: 1
data: 正在检索

id: 2
data: 找到两份资料

```

浏览器用 `new EventSource("/progress")` 订阅，通过 `onmessage` 逐条读取。一次网络读取可能只拿到半条，也可能拿到几条，必须按协议边界解析。若客户端还要频繁发送实时操作，例如多人协同编辑，可以考虑双向的 WebSocket。

**试一试**　连接中断后只知道最后收到编号 1，怎样避免漏掉编号 2？

<details class="course-answer">
<summary>核对思路</summary>

重连时利用最后事件编号，请服务端从后续事件补发。前提是服务端保存了可重放的记录。没有记录时就重新拉取完整状态。

</details>

**独立练习**　把第二条事件拆成两段交给解析器。空行到达前不显示完整事件。模拟断开连接，不能凭连接关闭就提示任务成功。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[为什么要长连接](#1-为什么要长连接) · [WebSocket 协议](#2-websocket-协议) · [FastAPI WebSocket 基础](#3-fastapi-websocket-基础) · [ConnectionManager：管理多客户端](#4-connectionmanager管理多客户端) · [鉴权 + 房间聊天](#5-鉴权--房间聊天) · [心跳保活](#6-心跳保活) · [Redis Pub/Sub：多机分发](#7-redis-pubsub多机分发) · [SSE：服务端单向流](#8-sse服务端单向流) · [实战：AI 流式回复（SSE](#9-实战ai-流式回复sse) · [WebSocket vs SSE vs Long Polling](#10-websocket-vs-sse-vs-long-polling) · [文件上传 + 静态文件](#11-文件上传--静态文件) · [实战：实时聊天 + AI 流式问答](#实战实时聊天--ai-流式问答) · [综合案例：把本章知识连起来](#综合案例把本章知识连起来)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W04-WebSocket%E4%B8%8ESSE.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 类比：HTTP 请求像"敲门递条子"——你问一句我答一句；WebSocket 像"装好对讲机"——挂着随时双向喊话；SSE 像"广播电台"——只有我说你听，但持续地说。

## 1. 为什么要长连接

短轮询：每秒发一个 HTTP，浪费 + 实时性差。
长轮询：服务端 hang 住直到有事。改善但仍每事一连。
**WebSocket**：一次握手永久全双工。
**SSE**：一次握手永久服务端→客户端单向流。

选型口诀：
- 双向、低延迟、二进制 → **WebSocket**（聊天、协作、游戏）
- 服务端单向推、走 HTTP/HTTPS、自动重连 → **SSE**（行情、AI 流式回复）
- 偶尔一次推送 → 短轮询足够

## 2. WebSocket 协议

握手是一次特殊的 HTTP 请求：

```
GET /ws HTTP/1.1
Host: api.example.com
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13
```

服务端回 101：

```
HTTP/1.1 101 Switching Protocols
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=
```

之后 TCP 连接不再说 HTTP，改说 WebSocket 帧（opcode + mask + payload）。

## 3. FastAPI WebSocket 基础

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()

@app.websocket("/ws/echo")
async def echo(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            text = await ws.receive_text()
            await ws.send_text(f"echo: {text}")
    except WebSocketDisconnect:
        print("bye")
```

浏览器测：

```js
const ws = new WebSocket("ws://localhost:8000/ws/echo");
ws.onmessage = e => console.log(e.data);
ws.onopen = () => ws.send("hi");
```

也能 `receive_json()` / `send_json()`。

## 4. ConnectionManager：管理多客户端

```python
from collections import defaultdict
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, set[WebSocket]] = defaultdict(set)

    async def join(self, room: str, ws: WebSocket):
        await ws.accept()
        self.rooms[room].add(ws)

    def leave(self, room: str, ws: WebSocket):
        self.rooms[room].discard(ws)
        if not self.rooms[room]:
            del self.rooms[room]

    async def broadcast(self, room: str, message: dict, exclude: WebSocket | None = None):
        dead = []
        for ws in self.rooms.get(room, set()):
            if ws is exclude: continue
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.leave(room, ws)

manager = ConnectionManager()
```

## 5. 鉴权 + 房间聊天

WebSocket 没法用普通 `Authorization` 头（浏览器原生 API 不让设），常见做法：
- 拼到查询参数 `?token=`（注意日志泄漏）
- 用 Cookie（同源情况下浏览器会带）
- 连上后第一条消息发 token 鉴权

```python
from fastapi import Query, status

async def ws_user(ws: WebSocket, token: str = Query(...)):
    try:
        uid = parse_token(token)
    except Exception:
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        return None
    return uid

@app.websocket("/ws/rooms/{room}")
async def chat(ws: WebSocket, room: str, token: str = Query(...)):
    uid = await ws_user(ws, token)
    if uid is None: return
    await manager.join(room, ws)
    await manager.broadcast(room, {"type": "join", "user": uid})
    try:
        while True:
            msg = await ws.receive_json()
            await manager.broadcast(room, {"type": "msg", "from": uid, "text": msg["text"]})
    except WebSocketDisconnect:
        manager.leave(room, ws)
        await manager.broadcast(room, {"type": "leave", "user": uid})
```

## 6. 心跳保活

中间网关（Nginx / Cloudflare）默认 60s 没流量就断。两端都做 ping/pong：

```python
# 服务端：定期发 ping
import asyncio
async def ping_loop(ws: WebSocket):
    while True:
        await asyncio.sleep(20)
        try: await ws.send_json({"type": "ping"})
        except: break
```

客户端收到 `ping` 回 `pong`。WebSocket 协议层也有 ping/pong 帧，但 FastAPI 暴露起来略麻烦，应用层自己发更直观。

## 7. Redis Pub/Sub：多机分发

部署多副本时，房间里的连接散落在不同进程。用 Redis 做"广播总线"：

```bash
uv add "redis[hiredis]"
```

```python
import asyncio, json
from redis.asyncio import Redis

redis = Redis.from_url("redis://localhost:6379")

async def fan_out(room: str, message: dict):
    await redis.publish(f"room:{room}", json.dumps(message))

async def subscribe_loop():
    pubsub = redis.pubsub()
    await pubsub.psubscribe("room:*")
    async for msg in pubsub.listen():
        if msg["type"] != "pmessage": continue
        room = msg["channel"].decode().split(":", 1)[1]
        data = json.loads(msg["data"])
        # 给本进程内该房间的连接全推一份
        await manager.broadcast(room, data)
```

发消息走 `fan_out`，启动时 `asyncio.create_task(subscribe_loop())`。每个进程自己只管本地连接，跨进程靠 Redis。

## 8. SSE：服务端单向流

SSE = HTTP 响应永远不结束，每条事件一行 `data: ...\n\n`。浏览器原生 `EventSource` 自动重连。

```python
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio, json

@router.get("/sse/clock")
async def clock():
    async def gen():
        while True:
            yield f"data: {json.dumps({'now': time.time()})}\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(gen(), media_type="text/event-stream")
```

事件可命名 + id：

```
event: token
id: 42
data: {"text": "hello"}

```

客户端：

```js
const es = new EventSource("/sse/clock");
es.onmessage = e => console.log(JSON.parse(e.data));
es.addEventListener("token", e => render(JSON.parse(e.data)));
```

<!-- course-supplement: 8. SSE：服务端单向流 -->


<!-- /course-supplement -->

## 9. 实战：AI 流式回复（SSE）

调 Anthropic / OpenAI 的流式接口，把 token 转推到前端。下面用 Anthropic SDK 演示：

```bash
uv add anthropic
```

```python
from anthropic import AsyncAnthropic
client = AsyncAnthropic()  # 读 ANTHROPIC_API_KEY

@router.post("/chat/stream")
async def chat_stream(body: ChatIn):
    async def gen():
        async with client.messages.stream(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": body.prompt}],
        ) as stream:
            async for text in stream.text_stream:
                yield f"event: token\ndata: {json.dumps({'text': text})}\n\n"
            final = await stream.get_final_message()
            yield f"event: done\ndata: {json.dumps({'usage': final.usage.model_dump()})}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")
```

前端用 `EventSource` 或 fetch + ReadableStream（POST 用后者）。

<!-- course-supplement: 9. 实战：AI 流式回复（SSE） -->


<!-- /course-supplement -->

## 10. WebSocket vs SSE vs Long Polling

| 场景 | 选 | 理由 |
|---|---|---|
| 双向高频（聊天 / 游戏） | WebSocket | 全双工 |
| 服务端推为主（行情 / AI 流式） | SSE | 简单 + 自动重连 + HTTP 友好 |
| 偶尔有事（评论数刷新） | 短轮询 | 实现成本最低 |
| 浏览器不支持 WS（极少） | Long Polling | fallback |

SSE 优势常被低估：能复用 HTTP 中间件、CDN、鉴权；HTTP/2 下还能多路复用；Cloudflare / Nginx 默认放行。

## 11. 文件上传 + 静态文件

```python
from fastapi import UploadFile, File

@router.post("/upload")
async def upload(file: UploadFile = File(...)):
    if file.size and file.size > 10 * 1024 * 1024:
        raise HTTPException(413, "too large")
    path = f"./uploads/{file.filename}"
    with open(path, "wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)
    return {"path": path, "size": file.size}
```

静态目录：

```python
from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory="static"), name="static")
```

大文件分片：前端切块（5MB / 块）+ 各自带 `chunk_index / total / upload_id`，全收到后合并。或直接走 S3 `multipart_upload` 让客户端直传，后端只签 URL。

## 实战：实时聊天 + AI 流式问答

最少两端点：
1. `WS /ws/rooms/{room}?token=` — 房间聊天，跨进程靠 Redis Pub/Sub
2. `POST /chat/stream` — SSE 流式 AI 回复

bonus：
- WS 收到的消息持久化到 PostgreSQL（W02 已学）
- 上线时拉最近 50 条历史
- "正在输入..." 提示（broadcast typing 事件）

跑两个 uvicorn 进程（端口 8000 / 8001），前端连 8000，后端用 Redis 转发，两边都收到——这才叫"过了横向扩展这一关"。

## ✅ 本周 Checklist

- [ ] 看懂 WebSocket 握手报文
- [ ] FastAPI 写 echo / 房间聊天
- [ ] ConnectionManager 处理掉队连接
- [ ] WebSocket 鉴权（query / first message 任选）
- [ ] 心跳保活逻辑两端都有
- [ ] 跨两个进程跑 Redis Pub/Sub 广播
- [ ] SSE clock 端点正常自动重连
- [ ] AI 流式接口跑通，前端 token 一字一字出
- [ ] 三种长连接选型能口述

下周：去 Node 那边走一遭，看看同样的事 Hono 怎么做。


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

### 深入精讲：HTTP、SSE 与流式 AI 响应

<!-- lesson-begin: typescript-book-06 -->

#### TS06 · 1. 学习目标与前置知识

能区分请求没发成功、HTTP返回错误和响应内容不合格。读取模型的流式回答时，能把分批到达的字节正确拼成文字和SSE事件，处理中文字符与一行事件被切开的情况，并支持中止。前置：第1–5章。

**本章从这里开始：** 模型回答不是一次性返回，而是逐段到达。浏览器收到的是字节流，可能把一行 SSE 切成两半，也可能把中文字符切在 UTF-8 中间。类型和异步都正确，界面仍可能显示乱码或丢字。

#### TS06 · 2. 基础知识讲解

##### TS06 · 2.1 HTTP 响应不是“有 body 就成功”

```ts
async function requestJson(url: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(url, init);
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${text.slice(0, 200)}`);
  }
  return JSON.parse(text) as unknown;
}
```

网络失败或主动中止可以使 `fetch` 拒绝；收到 404/500 时 Promise 仍可能正常返回 Response，必须检查 `response.ok` 或 `status`。错误体可能是 JSON，也可能是 HTML；先读文本，再按 `Content-Type` 解析，避免 `response.json()` 在错误页上再抛一次。

##### TS06 · 2.2 SSE 的线格式

SSE（`text/event-stream`）按行传输：

```text
event: token
data: {"text":"预"}

event: token
data: {"text":"付款"}

event: done
data: {"answerId":"A1","needsReview":true}
```

一条事件由若干 `field: value` 行组成，空行分隔事件。`data:` 后可有一个可选空格，内容可能跨多行；`:` 开头是注释；`[DONE]` 是某些 API 的结束标记，不是 SSE 标准。解析器要按行缓冲，不能在任意 chunk 边界直接 `split("\n")` 后丢弃半行。

##### TS06 · 2.3 字节、行与事件分开处理

网络块不等于字符、行或事件。先用流式TextDecoder保留未完成的UTF-8字节，再缓冲完整行，最后由空行派发事件。LF、CRLF和CR都要识别；分隔完成前的EOF不能伪造成成功事件。

以下直接展示[同一份可执行源码](../../../typescript-examples/src/sse.ts)，不是另写的参考答案：

<<< ../../../typescript-examples/src/sse.ts

本客户端选择严格拒绝非法UTF-8，并给缓冲设置教学上限。协议这里只处理event、data和注释；没有实现id/retry重连。释放reader锁与取消剩余读取是两项操作；两者都不证明远端模型已停止计费。

写一个分块反例。让第一块结束在汉字的 UTF-8 字节中间，第二块才补齐，再让空行结束 SSE 事件。正确解码应只有完整汉字，且在空行出现后只交付一个事件。把同一事件换三种分块方式重跑，业务输出应一致。

##### TS06 · 2.4 线格式通过后，再校验业务事件

事件名来自event行；data不再额外要求type。token携带text，citation携带包含sourceId、version、quote的citation，done必须有answerId和needsReview，error必须有message和布尔retryable。未知事件名允许跳过，已知事件的坏载荷拒绝。

<<< ../../../typescript-examples/src/stream-events.ts

##### TS06 · 2.5 供应商流式不是应用事件

浏览器最终消费的是本项目的应用协议：

```text
应用事件：token / citation / done / error
```

供应商协议可能完全不同：

| 供应商形态 | 线格式 | 适配器要做什么 |
| --- | --- | --- |
| Ollama `/api/chat` | NDJSON，每行一个 JSON | 按行拆包、UTF-8 增量解码、映射 message.content/done |
| OpenAI 兼容 | SSE，`data: {...}` + `[DONE]` | 解析 data 帧、识别结束哨兵、错误事件 |
| 工具调用流 | 参数 JSON 分片 | 先累积完整参数，再校验/执行；不能收到半段就调用 |

适配器要分开四层：**字节 → 行/帧 → 供应商事件 → 应用事件**。不要直接在 React 组件里解析供应商 JSON。

必须处理：

- 一个多字节汉字被拆到两次网络读取；用 `TextDecoder({stream:true})` 或增量解码器；
- 结束状态：`done`、`[DONE]`、连接关闭分别代表什么；
- 错误事件：可重试/不可重试；已输出部分不能简单重跑整次请求；
- 工具参数分片：完整组装并通过 Schema 后才执行；
- 用量：供应商不提供就留空，不用字符数编造精确 token；
- 超时/取消：连接、读取、总预算、用户取消分开；停止后保留已有内容。

**当前仓库已有 Ollama NDJSON 的离线适配器**（`provider-stream.ts` 与测试）：覆盖跨字节 UTF-8、done/用量、tool_calls 与错误行；**真实 Ollama 调用仍未验证**。应用 SSE 解析器（`sse.ts`/`stream-events.ts`）也已实现；第14章把 `tool/tool_result` 标为扩展目标。真实供应商联调前，不能把“离线夹具/应用 SSE 测试通过”当成“真实模型流式已打通”。

真实联调记录至少保存：

```text
OLLAMA_MODEL：
请求 URL / 方法：
首 token 时间、总耗时：
结束原因、usage：
错误/断流/取消各一次结果：
未验证项：
```

命令示例（不要写进默认 CI）：

```powershell
$env:OLLAMA_MODEL="你的本地模型"
node --input-type=module -e "const r=await fetch('http://localhost:11434/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model:process.env.OLLAMA_MODEL,messages:[{role:'user',content:'用一句话解释预付款'}],stream:true})}); console.log(r.status, r.headers.get('content-type')); console.log(await r.text())"
```

这条命令用 response.text() 收集整包，只检查本机 Ollama 的响应，不测逐段到达。接进 BFF 时按[切片手册](../09-综合实战-毕业项目/项目-最小全栈切片.md#5-已实现的模型流式协议演示)分别设置 OLLAMA_URL、OLLAMA_MODEL；DOCPILOT_URL 继续指向 Python 搜索服务，凭据也分别管理。

###### TS06 · 先看一次正常流，再改变结束条件

一次流式回答依次经过三道门：

```text
Ollama 写 NDJSON 行
→ streamOllama 解析供应商事件，正常 stop 才算完整
→ BFF 编码 SSE，Node HTTP 入口逐块发送
→ 浏览器解析 token，控制器批量更新 React 状态
```

三个“流”要分别检查。供应商逐段返回，不代表 Node 入口也逐段发送：若入口调用 response.arrayBuffer()，它会等完整回答结束。现在 server.ts 将响应体按流转发，并在下游断开时通知请求取消。HTTP测试先让假供应商只发第一段，等待客户端确实收到，再允许供应商结束；这比检查最终文本中有 token/done 更能证明没有整包缓冲。

接着逐一改条件：没有终止行就断开应为错误；done_reason 为 length 表示达到上限，应保留部分文本并提示未完成；正常 stop 才进入完成态。reader 在正常、异常和取消时都要清理。宿主页直接复用第10章的 useStreamingAnswer，避免重新写一套容易出现旧请求覆盖新请求的状态逻辑。

当前 /api/answer 只是独立模型协议演示，问题没有经过 RAG，也没有已验证引用。工具事件只转发，客户端暂时忽略；参数分片组装和工具执行仍属于第14章扩展。

##### TS06 · 2.6 半行、空行与 EOF 的处理对照

`createSseParser` 接收的是已经解码好的完整行，不负责切字节；`readStream` 才负责增量解码和组行。把两者混用，容易出现重复解码或丢掉半行。

```ts
import { createSseParser, type SseEvent } from "../../typescript-examples/src/sse.js";

const events: SseEvent[] = [];
const parseLine = createSseParser((event) => events.push(event));
parseLine(": ping");       // 注释
parseLine("data: first");
parseLine("data:  second"); // 只去掉冒号后的一个空格
parseLine("");             // 空行派发
console.log(events);
```

**预期输出**为 `[ { event: 'message', data: 'first\n second' } ]`。没有 `event:` 行时使用默认事件名 `message`；两行 `data` 用换行连接。相对导入路径以本章 Markdown 所在目录为基准，实际放进配套源码树时应按项目位置调整，不要照抄到无关目录。

边界对照：

| 输入结尾 | `readStream` 的行为 | 应用层应如何判断 |
| --- | --- | --- |
| 最后是完整空行 | 已派发事件 | 还需检查 done/error 终止语义 |
| 最后只有 `data: x\n` | EOF 不伪造空行，未派发该事件 | `streamAnswer` 会因没有终止事件拒绝 |
| 最后以 `\r` 结束 | EOF 最终刷新时按完整换行处理 | 不能提前把末尾 CR 当作半行丢弃 |
| UTF-8 字节不完整 | `fatal: true` 解码失败 | 保留原始失败，不输出替换字符冒充成功 |

编译/运行过程：先对导入的源码做类型检查，再运行转译后的模块。常见错误是每个网络 chunk 单独 `split("\n")` 并把最后一段当完整行；或自己再 `TextDecoder.decode` 一次，把 `readStream` 已解码的字符串传给解码器。

##### TS06 · 2.7 三种响应读取形式对照

| 调用 | 返回类型 | 适用场景 | 边界 |
| --- | --- | --- | --- |
| `await response.json()` | `Promise<any>` | 已知是 JSON 的 2xx 响应 | 空体、HTML、非法 JSON 会拒绝 |
| `await response.text()` | `Promise<string>` | 先读错误体或需要原始文本 | 大响应会整段驻留内存 |
| `response.body?.getReader()` | `ReadableStreamDefaultReader<Uint8Array> \| null` | SSE、文件下载等增量读取 | `null` 表示没有可读 body，需要显式处理 |

```ts
async function inspectResponses(): Promise<void> {
  const ok = new Response('{"items":[]}', { status: 200 });
  const bad = new Response("<html>missing</html>", { status: 404 });
  console.log(ok.ok, await ok.json());
  console.log(bad.ok, (await bad.text()).slice(0, 4));
}
void inspectResponses();
```

**预期输出**：

```text
true { items: [] }
false <htm
```

执行过程：`Response` 可由浏览器或 Node 的全局 API 构造；先 `pnpm exec tsc --noEmit` 检查 DOM 库，再运行转译代码。这个例子只验证读取形式，没有发网络请求。常见错误是先 `json()` 再检查 `ok`，把 HTTP 404 错报成 JSON 解析错；或对一个 `Response` 连续调用两次 `json()`/`text()`，第二次会因 body 已使用而失败。

#### TS06 · 3. 原理讲解与推导

##### TS06 · 3.1 流式响应的失败边界

普通JSON请求也要按操作幂等性、授权和预算判断是否重试。流式请求还需处理已显示文本与已发生费用：

- 用请求 ID/消息 ID 关联同一次生成；
- 续传需要生成开始时已取得的稳定任务ID，以及服务端定义的游标；字符数不自动等于游标；
- 不支持续传时，明确“重新生成”而不是“自动重试”；
- 浏览器取消本地等待后，由服务端继续传播取消并核对上游状态，不能由abort直接推断远端已停止。

##### TS06 · 3.2 背压与渲染

读取流比渲染快时，事件会堆积；每来一个 token 就触发一次 React 状态更新，可能造成大量重渲染。实际界面应批量合并（例如每 50ms 或每 N 个字符刷新一次），并保留最终完整文本。背压不是“读慢一点”这么简单，要考虑取消和内存上限。

##### TS06 · 3.3 类型边界

SSE 的 `data` 是字符串；`JSON.parse` 后是 `unknown`；必须用第 4 章的校验器。不要因为“这是模型输出”就信任它。`event` 名称是协议字段，可用字面量联合；未知事件应忽略但记录，不能崩溃。

##### TS06 · 一次网络读取能对应几个文本事件

“采”的 UTF-8 编码占三个字节，若第一段只有前两个字节，解码器必须保留未完成序列。即使字符解码成功，SSE 事件还要等空行才完整。一份读取缓冲负责拼字节，另一份按协议拼行和事件。网络任意改变分段，同一条逻辑消息都应还原为相同事件。

#### TS06 · 4. 示例与逐步走查

先用测试构造的Response跑通，不请求并不存在的端点。当前Python两份教学服务仍返回一次性JSON；真实SSE是后续集成任务，不能把这里的客户端通过当作后端已经支持流式。

<<< ../../../typescript-examples/src/stream-client.ts

按顺序走查：检查HTTP与媒体类型→解码并组装事件→校验载荷→通知调用方→检查终止。done结束时取消剩余读取；error先通知界面，再以StreamFailure拒绝Promise；无终止事件的EOF也拒绝。坏事件错误包含事件序号，不把敏感data原文放进提示。

调用方不重复把error记录成两次失败：reducer进入error终态后忽略后续错误动作。身份与来源语义仍由服务端验证，客户端校验不承担授权。

下面的调用使用本地 `Response`，不依赖不存在的端点：

```ts
import { streamAnswer, StreamFailure } from "../../typescript-examples/src/stream-client.js";

async function inspectStream(): Promise<void> {
  const response = new Response(
    'event: token\ndata: {"text":"预付款"}\n\n' +
    'event: done\ndata: {"answerId":"A1","needsReview":true}\n\n',
    { headers: { "Content-Type": "text/event-stream" } },
  );
  try {
    await streamAnswer("fixture", {}, (event) => console.log(event.type), new AbortController().signal,
      async () => response);
  } catch (error) {
    if (error instanceof StreamFailure) console.log(error.message, error.retryable);
    else throw error;
  }
}
void inspectStream();
```

**预期输出**为 `token`、`done` 两行。注入的 fetcher 仍使用 `typeof fetch` 的调用形式，只是忽略 URL 并返回夹具。若删除末尾 done 事件，Promise 会以 `流在done/error之前结束` 拒绝，且 `retryable` 为 `true`；但“可重试”只是协议标记，不代表浏览器应无条件自动重跑，仍需结合已显示内容和费用决定。

#### TS06 · 5. 练习

##### TS06 · 练习一：跟写

用 `readStream` 和 `createSseParser` 解析一段被拆成多个 chunk 的 SSE 文本，其中包含中文、`\r\n`、注释行和多行 `data:`；断言最终事件数与内容。

##### TS06 · 练习二：改造

给 `streamAnswer` 增加“每 50ms 批量回调”的包装，避免每个 token 都触发 UI 更新；保留 `done` 和 `error` 的即时性。

##### TS06 · 练习三：独立

设计断线恢复：先问任务ID何时取得、游标由谁产生。仅在done才收到answerId时，不能用它恢复中途断线；服务不支持续传就明确提供重新生成，并说明费用与重复风险。

#### TS06 · 6. 验收与自测

运行 `pnpm --dir typescript-examples test`，测试对同一字节流按1/2/3/5/7字节切块，也检查本章和附录的事件样本。

**行为验收：** 非 2xx 不进入流解析；错误 content-type 被拒绝；跨 chunk 行与中文不乱码；中止后不再回调；坏事件带序号/内容定位。

**原理验收：** 能解释 `TextDecoder` 的 `stream` 选项、SSE 空行分隔、流式重试的风险和背压。

##### TS06 · 6.1 先预测，再查看解释

一个 UTF-8 中文字符被拆到两个 chunk，`decoder.decode(chunk1)` 不加 `{stream:true}` 会怎样？

<details>
<summary>完成预测后查看解释</summary>

默认解码器可能产生替换字符U+FFFD；fatal模式会拒绝非法编码。stream:true等待后续字节，最终decode冲刷；若仍不完整，按所选策略替换或报错。

</details>

#### TS06 · 7. 面试问答与参考回答

**问：`fetch` 什么时候会 reject？**

通常只在网络层失败或请求被中止时；404/500 是已完成的 HTTP 响应，`fetch` 不会自动 reject，必须检查 `response.ok`。

**问：SSE 和 WebSocket 怎么选？**

SSE在HTTP响应上单向推送，WebSocket支持双向消息。原生EventSource不能任意设置Authorization头；fetch流可用POST和请求头，但需自行解析与恢复。代理缓冲、超时、认证与CORS均需按实际环境验证。

**问：流式响应为什么不能直接重试？**

已经渲染/计费的部分无法撤回，重试可能重复文本或重复调用模型。需要请求 ID、游标续传或明确“重新生成”，并处理取消与服务端清理。

#### TS06 · 8. 本章小结与参考

##### TS06 · 8.1 一页知识地图

**本章主问题：** 模型回答逐段到达，一行 SSE 可能被切成两半，中文字符也可能被切在 UTF-8 中间——到哪一步才算一条完整事件？

**一条主线：**

```text
HTTP 状态与 content-type → 字节流 → TextDecoder(stream) → 行缓冲/空行分派 → 业务事件校验 → 渲染或中止
```

**三个关键词：** SSE、增量解析、失败边界。SSE 以空行分隔事件，增量解析要跨 chunk 保住字节和半行，失败边界决定续传、重新生成还是放弃。

**最容易错：**

- 200 就当成功，不读错误体，也忽略 error 事件、错误的 content-type 和没有 done 的断流。
- 直接 `split("\n")` 丢半行，或 `TextDecoder` 不加 `{stream:true}` 让中文变 U+FFFD。
- 只认 LF，漏掉 CRLF 和 CR；未知事件名直接崩溃，或 EOF 前没有终止事件却当成正常完成。
- 把流式请求当普通请求自动重试，重复渲染、重复计费。

**与前后章：** 前置案例的 signal 用于取消 reader，超时与重试边界继续沿用；后续相关课程需要把解析器和事件类型打包成可发布的 ESM 模块。

**学完应能：**

- 用 1/2/3/5/7 字节切块喂同一个解析器，事件数与内容不变；
- 在 error 事件后先通知界面，再以 `StreamFailure` 拒绝并取消剩余读取；
- 解释为什么客户端 abort 不等于远端模型停止计费；
- 给 token 渲染加 50ms 批量，同时保住 done 和 error 的即时性。

##### TS06 · 8.2 参考与后续学习

参考：[Fetch API](https://developer.mozilla.org/docs/Web/API/Fetch_API)、[Server-sent events](https://developer.mozilla.org/docs/Web/API/Server-sent_events)、[TextDecoder](https://developer.mozilla.org/docs/Web/API/TextDecoder)。

<!-- lesson-end -->

### 深入精讲：流式 AI 界面：token、引用与待复核

<!-- lesson-begin: typescript-book-10 -->

#### TS10 · 1. 学习目标与前置知识

能把第 6 章的 SSE 事件接到 React 状态机，边收边渲染文本与引用，支持停止、失败保留部分结果、引用去重和可访问性；能解释为什么不能每个 token 都触发一次重渲染。前置：第 6、8–9 章；React/事件循环不熟先读[附录D](../02-JavaScript-从零到源码/TS-附录D-JavaScript与浏览器基础.md)。

**本章从这里开始：** 模型文字逐段到达，引用可能稍后出现。收到文字时追加显示，收到引用时加入来源列表，用户停止时保留已收到的内容。我们先定义界面有哪些状态，再为每种事件规定怎样更新，这就是本章要实现的状态机。

#### TS10 · 2. 基础知识讲解

##### TS10 · 2.1 先定义事件，再定义状态

先把事件看成服务端发来的几种消息：新增文字、新增引用、回答完成或出错。第6章、附录B和配套工程使用同一套格式：SSE的`event`行说明事件名；`citation`的内容包含来源、版本和引文；`done`包含`answerId`与`needsReview`。类型定义见`stream-state.ts`，接收后检查消息内容的代码见`stream-events.ts`。

##### TS10 · 2.2 reducer只处理当前运行允许的转换

<<< ../../../typescript-examples/src/stream-state.ts

回答已经完成、失败或停止后，后到的事件不应再改变它；尚未开始时，也不能仅凭一条`done`就显示完成。这些转换由reducer检查，也就是根据“当前状态＋事件”计算新状态的函数。运行控制器还要检查消息属于哪一次请求，防止旧请求更新新回答。引用只有在来源、版本和引文都相同时才去重，同一来源的不同引文仍保留。

##### TS10 · 2.3 每轮拥有自己的缓冲、定时器与取消信号

<<< ../../../typescript-examples/src/stream-controller.ts

用连续搜索A、B来检查：开始B之前，先把A标记为已失效，并清理A的计时器。B使用自己的文字缓冲区。即使A稍后报错或进入`finally`，也只能清理A的Run对象；否则旧请求可能把B尚未显示的文字删掉。因此必须先判断是哪次请求，再操作它的缓冲区。

零碎文字先暂存在当前请求的缓冲区，再成批更新界面。处理引用、完成或错误事件之前，先把这批文字显示出来，避免事件顺序与文字顺序错开。用户点击停止时，也先显示已收到的末尾文字，再记录`stopped`并取消请求。组件卸载时的`dispose`只做清理，不再更新组件；StrictMode重新建立effect后，仍应能启动新请求。

React只绑定这一个控制器，不再复制另一份异步算法：

<<< ../../../typescript-examples/src/hooks.ts#stream-hook

完整导入见[hooks.ts](../../../typescript-examples/src/hooks.ts)。scope须包含当前主体、租户、授权版本等身份范围；传null表示退出。scope或端点变化时，render立即隐藏不属于当前范围的内容，effect清理旧运行。

##### TS10 · 2.4 文本与引用怎样渲染

当前组件使用普通文本和pre-wrap，引用动作用button交给已授权的来源入口，不猜一个尚未实现的链接。模型文本不能直接交给dangerouslySetInnerHTML。同一来源的多段引文各有条目，不能仅按来源+版本丢弃后续证据。

状态节点使用status/alert；正文不每token播报，完成后才提示状态。视觉、焦点与读屏体验仍需第16章在真实浏览器验证。

##### TS10 · 2.5 停止、失败与重试

停止保留已收文本；error事件标记未完成，同时让streamAnswer拒绝Promise，控制器不会重复覆盖已进入的error终态。只有done表示协议完成；业务内容正确仍需核对证据。

浏览器abort不证明服务端或供应商已经停止生成、计费。重试或续传要有服务端协议；仅在done才取得answerId时，不能用它恢复中途断线。

可以用“已收到文本、尚未确认结束”测试界面。随后断流时保留已收到的文字供核对，但把结果标为未完成，控制引用跳转或复核操作的可用性。点击重新生成应创建新一轮，并在界面区分两个版本的结果。

##### TS10 · 2.6 正常序列：事件、缓冲、reducer与UI逐行对应

先记住四个对象各自负责什么：`streamAnswer`把字节解码成事件；`StreamController`决定本轮是否有权接收事件并管理缓冲；`reduceAnswer`只根据状态和动作生成新状态；`AnswerPage`读取同一份状态渲染。下面用一条很短的回答走完四层。时间只是说明调度顺序，不是要求服务端按这个频率发送。

```text
t=0   用户点击开始（本地动作，不是SSE事件）
t=10  收到 token，text="预"
t=60  50ms批量窗口到期
t=70  收到 citation，sourceId="policy-a"，version="2"，quote="预付款≤20%"
t=75  收到 token，text="款"
t=85  收到 done，answerId="A1"，needsReview=true
```

| 时刻 | 控制器动作 | 本轮buffer | reducer后的状态 | 页面可见结果 |
| --- | --- | --- | --- | --- |
| t=0 | `start`建立新Run并dispatch start | `""` | `connecting`，text/citations为空 | 显示“正在连接…”，正文为空 |
| t=10 | token只追加buffer并启动定时器 | `"预"` | 仍为`connecting` | 不新增渲染，正文仍为空 |
| t=60 | 定时器flush，dispatch tokens | `""` | `streaming`，text=`"预"` | 正文出现“预” |
| t=70 | 非token先flush，再dispatch citation | `""` | `streaming`，text=`"预"`，引用1条 | 正文不变，来源条目出现 |
| t=75 | 新token重新启动定时器 | `"款"` | 仍为`streaming`，text=`"预"` | 暂时的落后是批量策略，不是丢字 |
| t=85 | 先flush `"款"`，再dispatch done | `""` | `done`，text=`"预付款"`，answerId=`A1` | 正文完整，显示完成/待复核状态 |
| t=90 | 迟到token被控制器丢弃；直接喂给reducer也会被终态拒绝 | `""` | 保持`done` | 不追加、不改状态 |

关键不是“收到token就setState”，而是**先归入本轮buffer，再在窗口边界或非token事件前发布**。如果t=85错误地先dispatch done、后flush，reducer会因终态忽略tokens，最后的“款”就丢失。

##### TS10 · 2.7 反例一：停止时先保留末尾，再取消

```text
t=0   start → connecting
t=10  token "你" → buffer="你"，页面仍为空
t=20  用户停止 → flush "你" → streaming(text="你") → stopped(text="你") → abort
t=30  旧连接迟到 token "好" → 丢弃
```

预期状态是`stopped`且text仍为`"你"`，不是idle，也不是done。停止按钮在connecting/streaming之外应禁用；再次停止没有当前Run，因此不改变终态。用户停止后即使旧Promise resolve，`finally`也只清自己的Run，不会把停止状态改成成功。

##### TS10 · 2.8 反例二：失败保留部分结果，但不冒充完成

```text
t=0   start → connecting
t=10  token "半句" → buffer="半句"
t=20  event: error，message="上游断开"，retryable=true
```

控制器先flush，页面立即显示“半句”，再进入`error`。`streamAnswer`随后拒绝Promise；控制器catch再次尝试发布error，但reducer看到已是终态，返回原状态。因此错误提示不会把文字清空，也不会重复追加。`retryable=true`只表示可以给用户重试入口，不表示已经自动重试，更不表示半句内容已经核验。若失败后迟到done，仍保持error；只有用户显式开始新一轮，才通过start清空旧文本。

##### TS10 · 2.9 反例三：迟到事件与A/B请求都不能跨轮写入

```text
A start → A收到token "旧"（仍在A的buffer）
B start → A立即失效，A的timer/buffer清理
B收到token "新" → B的buffer="新"
A迟到error或resolve → 只清理A，不发布、不动B
B收到done → 先flush "新"，再进入done
```

这里有两道门：控制器用`this.current === run`检查运行归属；reducer用`status`检查状态归属。前者防跨请求，后者防同请求终态后追加。只关AbortController不够，因为忽略signal的旧runner仍可能回调；只在reducer里判断terminal也不够，因为旧请求可能发生在B尚未done时。

##### TS10 · 2.10 反例四：引用去重必须比较完整证据

```text
citation(policy-a, v2, "条款甲")
citation(policy-a, v2, "条款乙")
citation(policy-a, v2, "条款甲")
```

预期 citations 为`[条款甲, 条款乙]`，长度2。完全相同的来源、版本、引文才算重复；同源同版本的另一段引文要保留，同源不同版本也要保留。去重键可以用`JSON.stringify([sourceId, version, quote])`，与页面列表key一致。不能用sourceId或“sourceId+version”单独去重，否则会丢掉后续证据。引用去重也不代表内容支持结论，`needsReview`仍按协议显示。

#### TS10 · 3. 原理讲解与推导

##### TS10 · 3.1 事件顺序与状态机

SSE 可能交错 `token` 和 `citation`；`done` 之后不应再有 token。reducer 对乱序事件要保守：`done` 后收到 token 可以忽略并记录，而不是继续追加。真实服务应在协议层保证顺序，前端仍要防御。

##### TS10 · 3.2 增量渲染与一致性

文本、引用、状态必须来自同一个 reducer。分别用三个 `useState` 更新会出现“文字已到、引用还没到”的中间态；这不是 bug，但 UI 要能表达。引用可能在文本之后到达，所以完成前允许引用列表为空；`done` 后再做完整性校验。

##### TS10 · 3.3 工具轨迹

Agent 回答还会发工具事件：

```ts
type ToolTrace = {
  name: string;
  status: "start" | "finish";
  detail?: string;
};
```

工具轨迹应显示“调用了什么、参数摘要、结果状态”，不要显示完整敏感参数。它和 token 一样是事件，但通常立即渲染、不做 50ms 合并；审批按钮属于单独的动作状态，不能因为文本流结束就自动批准。

##### TS10 · 3.4 为什么缓冲不能放进reducer

reducer应是可重复的纯计算：同一state和action得到同一结果，不读时钟、不启动定时器。50ms窗口、AbortController和“哪一轮”都属于控制器副作用。若把缓冲塞进reducer，测试就要伪造时间，stop/error也很难保证先发布尾字。

一次事件的实际调用边界如下：

```text
SSE字节 → parser → parseStreamEvent → receive(event)
  token:     run.buffer += text；需要时设置timer
  非token:   flush(run)；publish(event)；done/error标记run.terminal
flush:      读取并清空run.buffer；仅当前轮且text非空时dispatch tokens
publish:    reduceAnswer(state, action) → emit(state, scope) → React渲染
```

`clear(run)`先清buffer再发布，避免flush重入；`publish`即使reducer忽略动作也会emit，因此React可能多一次渲染，但状态内容不会错。优化emit属于后续测量，不能为此改变终态顺序。

##### TS10 · 为什么取消后还需标记请求代次

请求 A 已经排入一次界面更新，用户停止它并启动 B。取消 A 的网络读取只影响后续工作，已经排队的回调仍可能被调用。让事件携带本次请求标识，提交状态前核对是否仍是当前代次，才能保留 B 的输出和 A 已确认停止的状态。

#### TS10 · 4. 示例与逐步走查

<<< ../../../typescript-examples/src/answer-page.tsx

endpoint是调用方明确配置的流式地址，当前Python参考服务尚无该端点。测试通过注入runner控制逐步到达与错误；接入真实后端时，继续运行相同SSE契约。scopeKey用于隔离客户端状态，不承担服务端授权。

先在tests/react.test.mjs复现“A迟到取消、B已收到文字”，确认B保留；再测试停止前末尾文字、退出、卸载。React DOM+jsdom回归不代表已经通过Playwright或公网模型验证。

##### TS10 · 4.1 把第2节序列变成断言

不需要再写一个完整组件。用现有`StreamController`注入runner，按固定顺序调用receive/stop/resolve，断言三件事：

1. 停止前buffer中的“停止前”已经进入state.text，status为stopped；
2. A拒绝发生在B收到token之后，最终状态仍为B的done和B的text；
3. 直接对stopped状态reducer迟到done，返回的状态与停止状态相同。

这些断言分别证明flush顺序、运行归属和终态保护。只断言`signal.aborted`无法区分“取消了但旧回调仍写入”的错误实现。

##### TS10 · 4.2 浏览器里的可见证据

生成回答后，正文与引用来自同一个`state`；停止时正文保留并出现`role="status"`；失败时出现`role="alert"`且正文仍在。打开来源按钮只把Citation交给`onOpenSource`，组件本身没有来源详情路由。验收时不要把“按钮存在”写成“原文授权页已实现”。

#### TS10 · 5. 练习

##### TS10 · 练习一：跟写

给 reducer 增加 `tool` 事件，维护 `tools: ToolTrace[]`；`start` 时清空，`done` 时保留。为“同一工具重复 start”写一个去重规则。

##### TS10 · 练习二：改造

把 50ms 批量改成可配置参数；用 `performance.now()` 记录渲染次数和首 token 时间，比较 0/50/100ms 的差异。不要只看“感觉更快”。

##### TS10 · 练习三：独立

实现“停止后重新生成”：保留旧文本作为历史，新一轮从空文本开始；旧 `answerId` 仍可反馈。写一个 reducer 测试覆盖 streaming→stopped→start→streaming。

#### TS10 · 6. 验收与自测

**行为验收：** 首 token 尽快出现；停止保留文本；中途失败保留部分内容；引用按来源、版本和引文去重；完成前不误判成功；卸载后不再更新状态。

**原理验收：** 能解释事件→reducer→UI 的数据流、批量更新与 `aria-live` 的取舍；能说出“每个 token 一次 setState”的代价。

| 操作 | 预期结果 | 可核对证据 |
| --- | --- | --- |
| start后只发一个token，50ms内不触发其他事件 | 先在buffer，窗口到期后才出现正文 | `stream-controller.ts`的timer/flush；受控时钟或可观察emit序列 |
| 停止前让最后一个token留在buffer | 先出现尾字，再变stopped | `react.test.mjs`“停止保留末尾文字” |
| A开始、B开始、B收token、A晚拒绝 | B文本与done不被A清理 | `react.test.mjs`与`core.test.mjs`的旧取消用例 |
| 连续发送相同引用和同源不同引文 | 完全重复项消失，不同引文保留 | `core.test.mjs`引用去重用例 |
| done/error后注入token | 状态、文本、answerId均不变 | `core.test.mjs`终态与迟到token用例 |
| 无引用却发送needsReview=false的done | 流以失败结束，不显示无需复核 | `stream-client.ts`检查与`core.test.mjs`反例 |

“可核对证据”定位现有实现和测试，不等于本章文档编辑过程重新运行了全部测试；扩展后的行为要在改动后单独运行并记录结果。

##### TS10 · 6.1 先预测，再查看解释

`done` 事件已经到达，但最后 30ms 的 token 还在缓冲区，直接 dispatch `done` 会怎样？

<details>
<summary>完成预测后查看解释</summary>

最后一段文字会丢失，因为 `done` 先把状态设为完成，缓冲区里的 token 之后才被 flush，而 reducer 在 `done` 状态会忽略 token（或需要额外处理）。应在 dispatch `done` 前先 flush，保证文本完整。

</details>

#### TS10 · 7. 面试问答与参考回答

**问：流式回答为什么不能每个 token 都 setState？**

每个 token 触发一次渲染和协调，token 密集时会造成大量重复工作、输入卡顿和电量消耗。用时间窗口/帧合并，同时保证 `done`/`error` 立即处理。

**问：停止和失败有什么区别？**

停止是用户主动取消，属于正常结果，保留已生成内容即可；失败是生成中断，需要错误提示和是否可重试。两者都不能把已显示文本清空。

**问：为什么以 `done` 事件而不是流关闭判断成功？**

流关闭可能是网络断开、代理超时或服务端异常；`done` 带业务完成信号和 `answerId`，才能区分“完整回答”和“半截文本”。

#### TS10 · 8. 本章小结与参考

##### TS10 · 8.1 一页知识地图

**本章主问题：** 怎样把逐段到达的 SSE 事件，变成可停止、可失败、可追溯的界面状态？

**一条主线：**

```text
token/citation/done/error 事件
→ 单 reducer + 每轮独立 buffer/timer/signal
→ 文本 + 去重引用 + stopped/error/done 终态
```

**三个关键词：** 状态机、批量冲刷、引用去重。reducer拒绝非法转换，控制器负责缓冲与运行归属，完整证据键防止误删引用。

**最容易错：**
- 收到token立即setState，或先done后flush，造成渲染风暴/尾字丢失。
- 旧Run的catch/finally清理新Run；终态后仍接受迟到事件。
- 只按sourceId或sourceId+version去重；把流关闭、前端abort当成服务端完成或停止计费。
- 把模型文本当HTML，或把打开来源按钮当成已实现授权原文页。

**与前后章：** 第9章提供身份范围与错误显示；第11章负责把流式请求接入BFF，并区分HTTP错误与已开始流内的错误。

**学完应能：** 按事件顺序推导buffer/state/UI；为停止、失败、迟到和去重各写一个反例；用真实Hook测试证明旧轮不能覆盖新轮。

##### TS10 · 8.2 参考与后续学习

参考：[React: Reducer](https://react.dev/learn/extracting-state-logic-into-a-reducer)、[SSE](https://developer.mozilla.org/docs/Web/API/Server-sent_events)、[ARIA live regions](https://developer.mozilla.org/docs/Web/Accessibility/ARIA/ARIA_Live_Regions)。

<!-- lesson-end -->

<!-- /course-capstones -->

</details>
