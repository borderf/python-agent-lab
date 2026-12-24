# 47 WebSocket、SSE 与流式问答

> React 与流式交互　·　主课　·　把任意网络块还原成事件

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

### 原理 · AI 前端核心链路：POST SSE 流解析与取消

浏览器原生 `EventSource` 只支持 GET，且不能方便地携带自定义 `Authorization` Header。因此 AI 问答通常用：

```text
fetch('/ask', { method: 'POST', headers, body: JSON.stringify(question), signal: controller.signal })
  ↓ response.body.getReader() + TextDecoder({stream: true})
字节块（可能把一个汉字拆在两个网络包里！）
  ↓ 流式 TextDecoder 拼回字符串，放进行缓冲区
按空行切分 SSE 事件块 → 每块内按行解析 event: / data:（多行 data 用 \n 连接）
  ↓
根据 event 类型更新 UI：token → 追加文本；citation → 更新引用；error → 显示业务错误；done → 收尾
```

最容易写错的三个地方（都已在 `examples/principles_web.mjs` 写好并有测试）：
1. **UTF-8 多字节跨块截断**：一个中文字符 3 个字节，网络包第 1 个 chunk 末尾可能只到前 2 个字节。必须 `decoder.decode(chunk, { stream: true })`，不能每块单独 `new TextDecoder().decode(chunk)`（否则出现乱码 `�`）。
2. **网络 chunk ≠ SSE 事件边界**：一个 chunk 里可能有半条事件，也可能有 5 条完整事件。必须保留未遇到空行的尾部字符串拼接到下一轮，只有空行 `\n\n`（兼容 `\r\n\r\n`）才触发分发。
3. **取消要前后端配合**：前端 `controller.abort()` 中止读取后，HTTP 连接关闭或收到取消信号，后端应尽快停止消费模型流并释放上游连接；后端写 SSE 循环里捕获断连/取消（`asyncio.CancelledError`）做好资源清理。对已经执行过的非幂等动作，取消网络读取≠回滚数据库事务（呼应第 11、13 篇）。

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

<details>
<summary>原课加练清单（选做）</summary>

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

## 原理复盘

### 浏览器渲染、React 状态快照与流式交互 · 闭卷自测

1. 为什么按钮连续快速点击三次 `setCount(count + 1)` 只加了 1，而 `setCount(c => c + 1)` 加了 3？
2. 用数组下标做 key 在哪些情况下会出 bug？根因是 key 重复还是组件身份错位？
3. 搜索框输入后自动发请求，同时做两件事才能避免旧结果覆盖新结果，分别是什么？
4. 为什么 SSE 解析不能对每个网络 chunk 直接 `JSON.parse` 或直接 `decode`？列出至少三种边界情况。
5. 乐观更新审批状态后接口返回 409 冲突，正确的前端处理步骤是什么？

### 浏览器渲染、React 状态快照与流式交互 · 自测参考

1. 同一次渲染快照里 `count` 都是同一个旧值，三次直接值更新后入队的都是同一个结果；函数式更新接收队列上一个状态递推，所以累加三次。
2. 列表头部插入、删除中间项、重新排序时会错；根因是业务项换了位置而 key 没变，React 复用了原本属于另一项的组件实例及其内部 state，产生身份错位。
3. 对上一个请求调 `AbortController.abort()`；同时给请求分配递增序号，仅最新序号响应允许更新 state。
4. 网络 chunk 是任意字节切片：可能把一个 UTF-8 汉字切开、把半行 `data:` 切开、一次包含多条事件、包含 `: ping` 心跳注释或多行 `data` 字段；要用流式 TextDecoder + 行缓冲 + 空行事件边界解析。
5. 取消相关在途查询 → 回滚到 mutation 前的快照数据 → 提示具体冲突原因（如“工单已被他人更新”）→ 主动重新拉取最新工单数据与版本号供用户确认后重试，而不是盲目自动重发。

### 网络、HTTP 与浏览器安全边界 · 动手验证与实验落点

纯函数与网络语义实验见 `examples/principles_lab.py` 中的 `TokenBucket`、`retry_with_budget` 与错误分类测试 `tests/test_helpdesk.py`（用 mock 模拟 429、403、超时、截断，不访问外网）：

```bash
python -m unittest tests.test_helpdesk tests.test_principles_lab -v
```

自测实验：用 FastAPI 写两个端点，一个 `GET /echo` 返回查询参数，一个 `POST /tickets` 不建幂等键。用 `TestClient` 并发发 5 次相同 POST 看产生几条记录，再加上数据库唯一约束看结果差异。

### 网络、HTTP 与浏览器安全边界 · 闭卷自测

1. 为什么客户端收到 `ReadTimeout` 不能直接断定“工单没创建”？正确补救流程是什么？
2. 浏览器 CORS 预检失败时，目标 POST 一定执行了吗？如果是一个无自定义头的简单跨源 `POST text/plain` 呢？
3. 为什么“清空 `__builtins__` 的 eval”或“把 JSON 解析放在 try 里”都不等于接口安全？
4. SSE 和 WebSocket 在 AI 流式问答中怎么选？为什么不能只用原生 `EventSource` 做带复杂过滤条件的对话请求？
5. `HttpOnly` Cookie 能防住 XSS 带来的全部危害吗？

### 网络、HTTP 与浏览器安全边界 · 自测参考

1. 超时只说明“客户端在截止时间内没拿到结果”，不知道服务端是否已提交。补救：带稳定 `Idempotency-Key` 重试（服务端按键去重并返回首次结果），或先按业务单号查询状态再决定是否重发。
2. 预检 OPTIONS 失败时真正的非简单请求不会发出；但简单跨源 POST（如 `text/plain`、表单编码）**不会预检，会直接发到服务器**，只是响应可能被浏览器拦截不让 JS 读。所以防 CSRF 必须靠 SameSite、Origin/CSRF Token 校验，不能靠 CORS。
3. 前者仍可借 Python 对象继承图绕过；后者只防语法错误，不防字段类型错误、越界候选 ID 或语义越权。
4. 单向服务端 token/事件流优先 POST SSE（或普通 GET SSE 仅限简单查询）；`EventSource` 只支持 GET，自定义 `Authorization` 头等场景受限，且自动重连若不做幂等/恢复点设计会重复消费。
5. 不能。`HttpOnly` 只阻止 JS 读取 Cookie 值；XSS 仍可在已登录页面上下文里直接调用接口、篡改页面或读取页面上的敏感数据。

## 本课验收

把一条含汉字的 SSE 事件逐字节喂给解析器，应只收到一条完整消息。删掉结尾空行应收到零条。这个实验使用模拟流，原有 `/ask` 返回完整 JSON。

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
node --test tests/test_web_principles.mjs
```

---

原作者 Karovia · [W04-WebSocket与SSE](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W04-WebSocket%E4%B8%8ESSE.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./46-路由与表单.md)　·　[主线目录](./index.md)　·　[下一课 · 48 测试与质量 →](./48-测试与质量.md)
