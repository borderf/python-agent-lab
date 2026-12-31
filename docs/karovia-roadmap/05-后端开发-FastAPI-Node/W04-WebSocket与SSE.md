# W04 · WebSocket 与 SSE：让服务端"主动说话"

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W04-WebSocket%E4%B8%8ESSE.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[后端　从 FastAPI 到可重试的工单事务](../../practice/backend.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 45 分钟 · 先修：[01　网络、HTTP 与浏览器安全边界](../../foundations/01-web-http-network.md) · [04　浏览器渲染、React 状态快照与流式交互](../../foundations/04-browser-react-state.md) · [原课 05 W03](W03-%E8%AE%A4%E8%AF%81%E6%8E%88%E6%9D%83.md)

**核心原理（先懂再写）**
- SSE（Server-Sent Events）是**单向**服务端推送，基于普通 HTTP 长连接、文本 `text/event-stream`、自动重连与 `Last-Event-ID`；WebSocket 是**全双工**长连接（HTTP Upgrade），适合双向实时交互，但鉴权、代理与重连要自己处理。
- SSE 帧格式：`event:`、`data:`（多行用 `\n` 拼接）、`id:`、`retry:`、空行分隔一次事件、`:` 开头是注释心跳；客户端必须按字节流解码 UTF-8（`decoder.decode(chunk, {stream:true})`），不能按网络 chunk 当事件边界。
- POST SSE（带请求体的流式问答）不能用原生 `EventSource`（只支持 GET），要用 `fetch` + `ReadableStream` 手动解析；流式响应必须考虑客户端断开后的取消传播，避免后端继续烧模型 token。

**最小动手验收**
- 读 `node --test tests/test_web_principles.mjs` 中 SSE 分帧测试，并手写一个 FastAPI `StreamingResponse` 的 `/chat/stream` 接口按 SSE 格式输出事件。
- 用 `curl -N` 或浏览器验证：心跳注释行不触发事件、中文不因跨 chunk 乱码、断开连接后服务端停止生成。

**主线下一步**：[原课 05 W05](W05-Node%E4%B8%8EHono.md) · [01　网络、HTTP 与浏览器安全边界](../../foundations/01-web-http-network.md) —— 对照 Node/Hono 理解另一种后端生态
:::

> 类比：HTTP 请求像"敲门递条子"——你问一句我答一句；WebSocket 像"装好对讲机"——挂着随时双向喊话；SSE 像"广播电台"——只有我说你听，但持续地说。

## 1. 为什么要长连接

短轮询：每秒发一个 HTTP，浪费 + 实时性差。
长轮询：服务端 hang 住直到有事。改善但仍每事一连。
**WebSocket** 建立连接后双方都能主动发送消息，连接也可能被网络或服务端关闭。
**SSE** 在一个 HTTP 响应中连续下发事件。有限的问答流会正常结束，长期订阅则需要约定断线和恢复的行为。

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

## 9. 实战：AI 流式回复（SSE）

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

### 把模拟片段换成模型输出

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

## 10. WebSocket vs SSE vs Long Polling

| 场景 | 选 | 理由 |
|---|---|---|
| 双向高频（聊天 / 游戏） | WebSocket | 全双工 |
| 服务端推为主（行情 / AI 流式） | SSE | 简单 + 自动重连 + HTTP 友好 |
| 偶尔有事（评论数刷新） | 短轮询 | 实现成本最低 |
| 浏览器不支持 WS（极少） | Long Polling | fallback |

测试流式显示要经过实际代理链路。若直连时逐条到达，经代理后却一次性出现，先检查代理的响应缓冲和压缩，再测空闲时是否断连。HTTP/2 可以在同一连接上传输多个响应，但不能保证每次 yield 都立刻到达页面。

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
- WS 收到的消息持久化到 PostgreSQL（主线第 17 课已学）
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
