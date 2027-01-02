# 47 WebSocket、SSE 与流式问答

> React 与流式交互　·　主课　·　本课焦点：把任意网络块还原成事件　·　含验收约 3.5 小时

## 引子 · 收到一次网络数据，就能显示一条消息吗？

假设发送端先后写了两个事件，浏览器却先读到 `data: 申`，下一次才读到“请”、空行和下一个完整事件。

**学到什么程度**　必须掌握解码、分帧、中断与恢复。双向协作功能可以等有需求时再学。

## 第 1 步 · 先决定是谁需要主动说话

一次提问后服务端持续发送文字，和聊天室里双方随时发言，所需的通信方向不同。先让服务台只发送回答。区分一个 HTTP 响应、一次读取和一个完整事件。

### 为什么要长连接

短轮询：每秒发一个 HTTP，浪费 + 实时性差。
长轮询：服务端 hang 住直到有事。改善但仍每事一连。
**WebSocket** 建立连接后双方都能主动发送消息，连接也可能被网络或服务端关闭。
**SSE** 在一个 HTTP 响应中连续下发事件。有限的问答流会正常结束，长期订阅则需要约定断线和恢复的行为。

选型口诀：
- 双向、低延迟、二进制 → **WebSocket**（聊天、协作、游戏）
- 服务端单向推、走 HTTP/HTTPS、自动重连 → **SSE**（行情、AI 流式回复）
- 偶尔一次推送 → 短轮询足够

### SSE：服务端单向流

SSE 通过 HTTP 响应连续发送事件，一个事件可以包含多行 `data:`。解析器读到空行才分发事件，流结束时未完成的事件会被丢弃。浏览器原生 `EventSource` 在连接断开后通常会尝试重连。一次性问答应约定完成事件，收到后主动关闭连接。参见 [HTML 事件流解析规则](https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream)。

```python
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio, json, time

router = APIRouter()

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

### WebSocket vs SSE vs Long Polling

| 场景 | 选 | 理由 |
|---|---|---|
| 双向高频（聊天 / 游戏） | WebSocket | 全双工 |
| 服务端推为主（行情 / AI 流式） | SSE | 简单 + 自动重连 + HTTP 友好 |
| 偶尔有事（评论数刷新） | 短轮询 | 实现成本最低 |
| 浏览器不支持 WS（极少） | Long Polling | fallback |

测试流式显示要经过实际代理链路。若直连时逐条到达，经代理后却一次性出现，先检查代理的响应缓冲和压缩，再测空闲时是否断连。HTTP/2 可以在同一连接上传输多个响应，但不能保证每次 yield 都立刻到达页面。

## 第 2 步 · 把一个汉字从字节中间切开

用 Node 22 执行。第一块在“申”的第一个字节后结束。先预测分别解码和连续解码哪一组能还原原文。
```js
const wire = "data: 申\n\ndata: 请\n\n"
const bytes = new TextEncoder().encode(wire)
const parts = [bytes.slice(0, 7), bytes.slice(7)]
console.log(parts.map(p => new TextDecoder().decode(p)).join("") === wire)
const decoder = new TextDecoder()
const text = parts.map(p => decoder.decode(p, {stream:true})).join("") + decoder.decode()
console.log(text === wire, text.split("\n\n").filter(Boolean))
```
第一行是 false，第二行是 true 和两段数据。把切点从 7 改为 10，字节已完整，第一块仍缺事件结束的空行。这里只处理示例的 LF 换行，正式解析还要考虑 CRLF、多行 data 和不完整尾部。

### 案例推演 · 先预测结果，再看演示

对手动读取的 UTF-8 字节流，先用同一个解码器持续解码，避免半个汉字变成乱码。再把新文本接到上次残留后，按行处理，到空行才派发事件。一次读取可能凑不齐一个事件，也可能同时凑齐两个。

现在只改最后两个换行。`split` 会留下没有结束符的最后一段，直接 `filter(Boolean)` 会误把它也算进来。下面只处理本题的单行 data 和 LF 换行，逐字节输入，把最后一段留到下次再判断。
```js
function collect(input) {
  const decoder = new TextDecoder()
  const events = []
  let pending = ""
  for (const byte of new TextEncoder().encode(input)) {
    pending += decoder.decode(Uint8Array.of(byte), { stream: true })
    const parts = pending.split("\n\n")
    pending = parts.pop()
    for (const frame of parts) {
      if (frame.startsWith("data: ")) events.push(frame.slice(6))
    }
  }
  decoder.decode()
  return events
}
console.log(collect("data: 申\n\n"), collect("data: 申\n"))
```
第一组只有“申”，第二组为空。字符已经完整和事件已经结束是两次独立判断。再把第一组换成两个连续事件，确认顺序和数量。

## 第 3 步 · 收齐一帧就算回答成功了吗

### 实战：AI 流式回复（SSE）

先用固定文本验证传输，排除模型速度和计费的干扰。下面是独立练习，仓库的 `examples.helpdesk` 仍然提供普通 JSON 的 `/ask`。先激活已安装项目依赖的 Python 环境。在仓库根目录把下面内容保存为 `stream_demo.py`，执行 `python -m uvicorn stream_demo:app --host 127.0.0.1 --port 8010`。

```python
import asyncio
import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI()

class ChatIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    prompt: str = Field(min_length=1, max_length=200)

def frame(event, body):
    return f"event: {event}\ndata: {json.dumps(body, ensure_ascii=False)}\n\n"

@app.post("/chat/stream")
async def chat_stream(body: ChatIn):
    async def gen():
        for text in ("收到问题", body.prompt):
            yield frame("token", {"text": text})
            await asyncio.sleep(0.2)
        yield frame("done", {"complete": True})
    return StreamingResponse(gen(), media_type="text/event-stream")
```

另开终端，在同一目录把下面内容保存成 `read_stream.mjs`，运行 `node read_stream.mjs`。浏览器原生 EventSource 无法携带这里的 POST 请求体，因此用 fetch。把原始字节交给第 32 课涉及的异步读取流程和仓库的增量解析器。

```js
import { createSseParser } from "./examples/principles_web.mjs"

const response = await fetch("http://127.0.0.1:8010/chat/stream", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({prompt: "VPN 在哪申请？"}),
  signal: AbortSignal.timeout(5000)
})
if (!response.ok) throw Error("HTTP " + response.status)
if (!response.body || !response.headers.get("content-type")?.startsWith("text/event-stream"))
  throw Error("预期收到 SSE")

const parser = createSseParser()
let done = false
function consume(events) {
  for (const {event, data} of events) {
    if (done) throw Error("完成后仍有数据")
    const part = JSON.parse(data)
    if (event === "token" && typeof part.text === "string") console.log(part.text)
    else if (event === "done" && part.complete === true) done = true
    else throw Error("无法识别的事件")
  }
}
for await (const chunk of response.body) consume(parser.feed(chunk))
consume(parser.end())
if (!done) throw Error("响应中断，不能当作完整答复")
console.log("接收完成")
```

应该依次看到“收到问题”、原始问题和“接收完成”。注释掉后端最后一个 yield，重启服务再跑一次。即使前两行文字都出现，也应得到“响应中断”。再把 prompt 换成空白串，应该在读取流之前看到 422。这里的 done 只证明传输协议完整，不能替代对答案和来源的核验。

#### 把模拟片段换成模型输出

若已有可用的模型服务，可保留上面的路由、事件格式和客户端，只替换 gen 的内部逻辑。下面以已安装 Anthropic SDK、在服务端配置好密钥与可用模型名为前提，展示替换后的生成器片段。不要把密钥送到浏览器。

```python
import os
from anthropic import AsyncAnthropic

async def model_events(prompt):
    async with AsyncAnthropic() as client:
        async with client.messages.stream(
            model=os.environ["CHAT_MODEL"],
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            async for text in stream.text_stream:
                yield frame("token", {"text": text})
            final = await stream.get_final_message()
            if final.stop_reason == "end_turn":
                yield frame("done", {"complete": True})
```

路由中把 `StreamingResponse(gen(), …)` 的第一个参数改为 `model_events(body.prompt)`。本例只接受普通文本自然结束。达到输出上限等其他终止原因时，客户端不会收到成功标志。真实应用还应为截断和服务故障约定独立的错误事件，并在用户取消时释放上游资源。

### 原理精讲 · AI 前端核心链路：POST SSE 流解析与取消

浏览器原生 `EventSource` 只支持 GET，且不能方便地携带自定义 `Authorization` Header。因此 AI 问答通常用：

```text
fetch('/ask', { method: 'POST', headers, body: JSON.stringify(question), signal: controller.signal })
  ↓ response.body.getReader() 读取字节，复用同一个 decoder.decode(chunk, {stream: true})
字节块（可能把一个汉字拆在两个网络包里！）
  ↓ 流式 TextDecoder 拼回字符串，放进行缓冲区
按空行切分 SSE 事件块 → 每块内按行解析 event: / data:（多行 data 用 \n 连接）
  ↓
根据 event 类型更新 UI：token → 追加文本；citation → 更新引用；error → 显示业务错误；done → 收尾
```

最容易写错的三个地方（都已在 `examples/principles_web.mjs` 写好并有测试）：
1. **UTF-8 多字节跨块截断**：一个中文字符 3 个字节，网络包第 1 个 chunk 末尾可能只到前 2 个字节。必须 `decoder.decode(chunk, { stream: true })`，不能每块单独 `new TextDecoder().decode(chunk)`（否则出现乱码 `�`）。
2. **网络 chunk ≠ SSE 事件边界**：一个 chunk 里可能有半条事件，也可能有 5 条完整事件。必须保留未遇到空行的尾部字符串拼接到下一轮，只有空行 `\n\n`（兼容 `\r\n\r\n`）才触发分发。
3. **取消要前后端配合**：前端 `controller.abort()` 中止读取后，HTTP 连接关闭或收到取消信号，后端应尽快停止消费模型流并释放上游连接；后端写 SSE 循环里捕获断连/取消（`asyncio.CancelledError`）做好资源清理。对已经执行过的非幂等动作，取消网络读取≠回滚数据库事务（这正是工具调用幂等键与审批恢复机制要解决的问题）。

### 原理推演 · 一条流断开时，怎样知道回答完整了？

假设协议依次发送两段文字、引用列表和完成事件。网络在第二段后结束，用户已经能读到整句话，却没有来源。把正常完成定义成“收到协议约定的结束标志，且引用校验通过”。普通连接关闭只说明没有更多字节。需要断点续传时，服务端还要保存可重放事件，客户端按事件编号去重。

让服务端发出两个片段后分别正常结束、主动报错、直接断流。只有符合约定的完成事件才把界面标成完成。对 POST 请求用 fetch 读取流，原生 EventSource 的 GET 示例单独运行。

## 第 4 步 · 如果客户端也需要随时发消息

### WebSocket 协议

握手是一次特殊的 HTTP 请求：

WS 握手是普通 HTTP GET 带 `Upgrade: websocket` 与随机 `Sec-WebSocket-Key`；服务端拼固定 GUID 做 SHA-1 再 base64 回 `Sec-WebSocket-Accept` 并返回 **101 Switching Protocols** 同意升级，此后这条 TCP 改传二进制帧不再说 HTTP。细节：浏览器发往服务端的帧必须加掩码（防代理缓存投毒），服务端不加；HTTPS 站点用 `wss://`。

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

### FastAPI WebSocket 基础

WS 路由用 `@app.websocket` 不能 return dict：先 `await ws.accept()`，循环 `receive_text()` 挂起等消息不占 CPU；浏览器断开抛 `WebSocketDisconnect`，try/except 接住正常退循环。JS 端 `new WebSocket` 刚建处于 CONNECTING，`send` 必须放在 `onopen` 回调里执行，立刻发会抛 InvalidStateError。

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

### 心跳保活

浏览器、反向代理和服务端各自可能设置空闲超时。读部署配置，找出链路中最短的超时，再留出网络抖动余量。下面发送的是应用层 JSON 消息。若要识别半开连接，还要记录最近一次收到 pong 的时间，超过约定期限就关闭连接。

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

把需求改成客服与员工同时在线。写下双方都可能主动发出的消息，再选择连接方式。无论用哪一种，断线后都要根据消息编号或请求状态决定如何恢复。

### ConnectionManager：管理多客户端

`defaultdict(set)` 访问新房间名自动建空 set；`leave` 用 `discard(ws)` 而非 `remove` 保证幂等（重复清理不抛 KeyError）。广播生产细节：遍历快照或对发送用 `gather` 并发防慢客户端拖住全房间，发送失败的死连接顺手清出集合。最大限制：`manager` 只是单进程内存对象，`--workers 4` 时 1 号进程广播不到另外 3 个进程——多实例需用 Redis Pub/Sub 转发。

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

### 鉴权 + 房间聊天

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

### 实战：实时聊天 + AI 流式问答

最少两端点：
1. `WS /ws/rooms/{room}?token=` — 房间聊天，跨进程靠 Redis Pub/Sub
2. `POST /chat/stream` — SSE 流式 AI 回复

bonus：
- WS 收到的消息持久化到 PostgreSQL（主线第 17 课已学）
- 上线时拉最近 50 条历史
- "正在输入..." 提示（broadcast typing 事件）

跑两个 uvicorn 进程（端口 8000 / 8001），前端连 8000，后端用 Redis 转发，两边都收到——这才叫"过了横向扩展这一关"。

<details>
<summary>按需展开 · Redis Pub/Sub：多机分发</summary>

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

</details>

<details>
<summary>按需展开 · 文件上传 + 静态文件</summary>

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

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 类比：HTTP 请求像"敲门递条子"——你问一句我答一句；WebSocket 像"装好对讲机"——挂着随时双向喊话；SSE 像"广播电台"——只有我说你听，但持续地说。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · SSE 和 WebSocket 怎么选**

一个"用户只提问、服务端逐字返回"的场景，用 SSE 还是 WebSocket？为什么？

**自测 2 · 为什么流式响应会被缓冲**

流式接口上线后变成整段返回，你会按哪几层排查？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. SSE 和 WebSocket 怎么选**

- 直觉：SSE 是服务端到客户端的单向流，走普通 HTTP，文本协议，浏览器自动重连；WebSocket 是全双工，需要协议升级。
- 卡点：LLM 流式输出只需要单向推送，SSE 更简单、过代理更友好；聊天室和协同编辑需要双向才用 WebSocket。

**2. 为什么流式响应会被缓冲**

- 直觉：反向代理和框架默认可能攒够缓冲再发；需要关闭缓冲（如 X-Accel-Buffering: no）并逐块 flush。
- 卡点：本地能流式，部署到 Nginx 后变成一次性返回。

</details>

**原理闭卷自测 · 浏览器渲染、React 状态快照与流式交互**

1. 为什么按钮连续快速点击三次 `setCount(count + 1)` 只加了 1，而 `setCount(c => c + 1)` 加了 3？
2. 用数组下标做 key 在哪些情况下会出 bug？根因是 key 重复还是组件身份错位？
3. 搜索框输入后自动发请求，同时做两件事才能避免旧结果覆盖新结果，分别是什么？
4. 为什么 SSE 解析不能对每个网络 chunk 直接 `JSON.parse` 或直接 `decode`？列出至少三种边界情况。
5. 乐观更新审批状态后接口返回 409 冲突，正确的前端处理步骤是什么？

<details>
<summary>展开核对 · 浏览器渲染、React 状态快照与流式交互 自测参考答案</summary>

1. 同一次渲染快照里 `count` 都是同一个旧值，三次直接值更新后入队的都是同一个结果；函数式更新接收队列上一个状态递推，所以累加三次。
2. 列表头部插入、删除中间项、重新排序时会错；根因是业务项换了位置而 key 没变，React 复用了原本属于另一项的组件实例及其内部 state，产生身份错位。
3. 对上一个请求调 `AbortController.abort()`；同时给请求分配递增序号，仅最新序号响应允许更新 state。
4. 网络 chunk 是任意字节切片：可能把一个 UTF-8 汉字切开、把半行 `data:` 切开、一次包含多条事件、包含 `: ping` 心跳注释或多行 `data` 字段；要用流式 TextDecoder + 行缓冲 + 空行事件边界解析。
5. 取消相关在途查询 → 回滚到 mutation 前的快照数据 → 提示具体冲突原因（如“工单已被他人更新”）→ 主动重新拉取最新工单数据与版本号供用户确认后重试，而不是盲目自动重发。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- SSE（Server-Sent Events）是**单向**服务端推送，基于普通 HTTP 长连接、文本 `text/event-stream`、自动重连与 `Last-Event-ID`；WebSocket 是**全双工**长连接（HTTP Upgrade），适合双向实时交互，但鉴权、代理与重连要自己处理。
- SSE 帧格式：`event:`、`data:`（多行用 `\n` 拼接）、`id:`、`retry:`、空行分隔一次事件、`:` 开头是注释心跳；客户端必须按字节流解码 UTF-8（`decoder.decode(chunk, {stream:true})`），不能按网络 chunk 当事件边界。
- POST SSE（带请求体的流式问答）不能用原生 `EventSource`（只支持 GET），要用 `fetch` + `ReadableStream` 手动解析；流式响应必须考虑客户端断开后的取消传播，避免后端继续烧模型 token。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课 Checklist**

- [ ] 看懂 WebSocket 握手报文
- [ ] FastAPI 写 echo / 房间聊天
- [ ] ConnectionManager 处理掉队连接
- [ ] WebSocket 鉴权（query / first message 任选）
- [ ] 心跳保活逻辑两端都有
- [ ] 跨两个进程跑 Redis Pub/Sub 广播
- [ ] SSE clock 端点正常自动重连
- [ ] AI 流式接口跑通，前端 token 一字一字出
- [ ] 三种长连接选型能口述

</details>

## 本课验收

把一条含汉字的 SSE 事件逐字节喂给解析器，应只收到一条完整消息。删掉结尾空行应收到零条。这个实验使用模拟流，原有 `/ask` 返回完整 JSON。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

要点有三：用 `TextDecoder` 的 `{stream: true}` 缓存跨 chunk 的半个 UTF-8 汉字；按行缓冲并处理 `\r\n` 跨界；只有遇到**空行**才派发事件，流结束仍没等到空行的半截事件直接丢弃。保存为 `sse.mjs` 用 `node sse.mjs` 运行（与 `examples/principles_web.mjs` 的 `createSseParser` 同一规范）。

```javascript
import assert from "node:assert/strict"

function createMiniSse() {
  const decoder = new TextDecoder("utf-8")
  let buf = "", dataLines = []
  function feed(chunk) {
    buf += typeof chunk === "string" ? chunk : decoder.decode(chunk, { stream: true })
    const out = []
    let start = 0
    const handleLine = (l) => {
      if (l === "") {
        if (dataLines.length) out.push(dataLines.join("\n"))
        dataLines = []
        return
      }
      if (l.startsWith(":")) return // 心跳注释
      const c = l.indexOf(":")
      const field = c === -1 ? l : l.slice(0, c)
      let val = c === -1 ? "" : l.slice(c + 1)
      if (val.startsWith(" ")) val = val.slice(1)
      if (field === "data") dataLines.push(val)
    }
    for (let i = 0; i < buf.length; i++) {
      if (buf[i] === "\n") {
        let l = buf.slice(start, i)
        if (l.endsWith("\r")) l = l.slice(0, -1)
        handleLine(l); start = i + 1
      } else if (buf[i] === "\r") {
        if (i === buf.length - 1) break // 等下一个 chunk 看是否 \n
        handleLine(buf.slice(start, i))
        if (buf[i + 1] === "\n") i++
        start = i + 1
      }
    }
    buf = buf.slice(start)
    return out
  }
  return { feed }
}

const full = new TextEncoder().encode('data: {"text":"你好，VPN"}\r\n\r\n')
const p1 = createMiniSse()
const got = []
for (let i = 0; i < full.length; i++) got.push(...p1.feed(full.slice(i, i + 1)))
assert.deepEqual(got, ['{"text":"你好，VPN"}'])
assert.deepEqual(JSON.parse(got[0]), { text: "你好，VPN" })

// 删掉结尾空行：只有 data 行没有派发边界，必须收到 0 条
const cut = new TextEncoder().encode('data: {"text":"半截"}\n')
const p2 = createMiniSse()
const partial = []
for (let i = 0; i < cut.length; i++) partial.push(...p2.feed(cut.slice(i, i + 1)))
assert.equal(partial.length, 0)
console.log("逐字节汉字事件 1 条完整收到；缺结尾空行 0 条")
```

若把汉字按字节 `String.fromCharCode` 硬转，多字节序列会被拆成乱码，这就是必须用流式 `TextDecoder` 的原因。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
node --test tests/test_web_principles.mjs
```

---

原作者 Karovia · [W04-WebSocket与SSE](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W04-WebSocket%E4%B8%8ESSE.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./46-路由与表单.md)　·　[主线目录](./index.md)　·　[下一课 · 48 测试与质量 →](./48-测试与质量.md)
