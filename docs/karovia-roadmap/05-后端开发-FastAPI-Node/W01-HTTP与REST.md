# W01 · HTTP 与 REST：所有后端的"母语"

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 浏览器提交关键词后，服务器收到了什么？

在仓库根目录启动示例服务，打开终端给出的网址，查询“采购”。按 Ctrl+C 停止。

```sh
uv run --frozen python -X utf8 practice/product_labs/search_slice/server.py
```

在浏览器网络面板里找到 `GET /api/search?q=...`。方法 `GET` 表达读取意图，路径指出资源，查询参数给出筛选条件。响应里，状态码说明请求处理结果，`Content-Type` 提示怎样读取正文。

搜索“火星报销”。集合查询成功但没有匹配项，可以返回 200 和空列表。若按唯一编号获取一份不存在的文件，常用 404。创建一份新记录通常用 POST，把输入放进请求体。

**试一试**　同一条 GET 发两次，第二次结果不同，是否违反幂等性？

<details class="course-answer">
<summary>核对思路</summary>

不一定。幂等性关心重复请求对服务端产生的预期效果。期间有人更新了资料，两次读取就可能看到不同内容。

</details>

**独立练习**　打开网络面板，分别搜“采购”和“火星报销”。找到两次响应中的 items，前者有结果，后者是空列表。再停服务，对照第三次请求。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[一次读取就是一条请求吗](#原理深挖-1--一次读取就是一条请求吗) · [重复发送为什么不一定得到相同响应](#原理深挖-2--重复发送为什么不一定得到相同响应) · [收到错误状态码后该做什么](#原理深挖-3--收到错误状态码后该做什么) · [已经缓存了文件为什么还发请求](#原理深挖-4--已经缓存了文件为什么还发请求) · [请求的时间花在哪里](#原理深挖-5--请求的时间花在哪里)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W01-HTTP%E4%B8%8EREST.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 类比：HTTP 是邮局的"信件协议"。你写的不是信，是按格式填的明信片：
> 第一行写"做什么 + 寄给谁"（method + URL），中间写收件须知（headers），最后才是正文（body）。对方收到后，回一张同样格式的明信片，第一行写"成功了 / 失败了"（status code）。

学会任何后端框架之前，先把"信件格式"看懂。这一周不写一行业务代码，但会决定你后面 7 周写得有多稳。

## 1. HTTP 是什么

HTTP（HyperText Transfer Protocol）是**应用层协议**，跑在 TCP 之上。它的核心模型只有一句话：**客户端发请求，服务端发响应，连接结束**。这是"无状态"的本质——每个请求都是独立的，服务器默认不记得你是谁。

为什么要无状态？因为简单。一台机器挂了，请求扔到另一台也能处理；要扩容只需多加机器。所有"记住用户"的能力（Cookie / Session / Token）都是后来"贴"在无状态之上的补丁。

### 一次请求长这样

```
POST /api/articles HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer eyJhbGciOi...
Content-Length: 58

{"title": "Hello", "body": "First post"}
```

四部分：
1. **请求行**：`method  路径  协议版本`
2. **Headers**：每行 `Key: Value`，一直到空行
3. **空行**（必须）
4. **Body**：可选，根据 `Content-Length` 或 `Transfer-Encoding` 判断长度

响应同理：

```
HTTP/1.1 201 Created
Content-Type: application/json
Location: /api/articles/42

{"id": 42, "title": "Hello"}
```

第一行是 `协议  状态码  原因短语`，后面同样是 headers + 空行 + body。

<!-- course-supplement: 1. HTTP 是什么 -->
<a id="原理深挖-1--报文分帧与无状态字节流里如何切出一条请求"></a>

### 原理深挖 1 · 一次读取就是一条请求吗

TCP 交付连续的字节，一次读取可能只拿到半条消息，也可能包含两条。HTTP/1.1 解析器按起始行、首部和正文长度等规则确定边界。复用同一个连接发送下一个请求，仍需带上处理该请求所需的信息。

手工构造一条含中文 body 的请求并逐步解析。再用一个"只读当前请求"的函数模拟无状态处理器。这是机制模拟，不涉及真实网络。

```python
# 机制模拟：手工构造并解析一条 HTTP/1.1 请求报文
body = '{"title": "你好"}'
raw = (
    "POST /api/articles HTTP/1.1\r\n"
    "Host: api.example.com\r\n"
    "Content-Type: application/json\r\n"
    f"Content-Length: {len(body.encode('utf-8'))}\r\n"
    "\r\n" + body
)
head, sep, payload = raw.partition("\r\n\r\n")   # 空行 = 元数据区结束
assert sep == "\r\n\r\n" and payload == body
lines = head.split("\r\n")
method, path, version = lines[0].split(" ")
headers = dict(line.split(": ", 1) for line in lines[1:])
assert (method, path, version) == ("POST", "/api/articles", "HTTP/1.1")
assert int(headers["Content-Length"]) == len(payload.encode("utf-8"))
print("body 字符数:", len(body), " UTF-8 字节数:", len(body.encode("utf-8")))

# 机制模拟：无状态处理器——输出只取决于当前这条请求
def handle(req_headers):
    return "已登录用户" if req_headers.get("Authorization") else "匿名访客"

print(handle({}))
print(handle({"Authorization": "Bearer t1"}))
print(handle({}))
```

```text
body 字符数: 15  UTF-8 字节数: 19
匿名访客
已登录用户
匿名访客
```

第一行证明 15 个字符在 UTF-8 下是 19 字节，Content-Length 必须填 19；handle 的几次调用输出只取决于当前输入，服务器不需要记得上一次调用。

keep-alive 让多条请求复用同一条 TCP 连接，那是传输层优化，连接上的请求依然彼此独立，不要把"连接复用"当成"有状态"。空行分帧是 HTTP/1.1 文本实现特有的。HTTP/2 改用二进制分帧，但方法、头部、状态码的语义层不变。最常见的误解是把"无状态"理解成"服务器不能记住用户"——协议只承诺"理解请求不依赖前文"，记住用户是应用层的事。


<!-- /course-supplement -->

## 2. 9 大方法与幂等性

| 方法 | 用途 | 安全 | 幂等 | 有 Body |
|---|---|---|---|---|
| GET | 读取资源 | 是 | 是 | 否 |
| HEAD | 只取响应头 | 是 | 是 | 否 |
| OPTIONS | 询问支持的方法（CORS 预检） | 是 | 是 | 否 |
| POST | 创建资源 / 触发动作 | 否 | **否** | 是 |
| PUT | 整体替换资源 | 否 | 是 | 是 |
| PATCH | 局部更新 | 否 | 否（约定俗成不保证） | 是 |
| DELETE | 删除资源 | 否 | 是 | 否 |
| TRACE | 调试回显 | 是 | 是 | 否 |
| CONNECT | 建立隧道（HTTPS 代理） | 否 | 否 | 否 |

**幂等（idempotent）**：同样请求发 1 次或 N 次，服务器最终状态相同。GET 当然幂等；DELETE 也是幂等的（删第二次只是 404）；PUT 把资源整体替换为某个值，自然幂等；POST 每次创建一个新资源，所以**不幂等**。

为什么要懂幂等？**网络重试只能重试幂等方法**。前端、网关、运维做超时重试时，POST 必须特别小心，否则一笔订单付两次。

<!-- course-supplement: 2. 9 大方法与幂等性 -->
<a id="原理深挖-2--方法语义与幂等性协议承诺了什么没承诺什么"></a>

### 原理深挖 2 · 重复发送为什么不一定得到相同响应

第一次 DELETE 删除一条记录，第二次可能只收到“找不到”。两次之后的目标状态都是记录已删除，这符合幂等的含义。创建订单的 POST 若要支持重试，就要另行约定怎样识别同一笔操作。

用字典当资源存储，把四种方法各连发 3 次，观察响应序列与最终状态。这是机制模拟。

```python
# 机制模拟：用字典当资源存储，对比四种方法连发 3 次的效果
def make_server():
    return {"articles": {}, "next_id": 1}

def post_article(s, body):          # 追加新成员
    aid = s["next_id"]; s["next_id"] += 1
    s["articles"][aid] = dict(body)
    return 201

def put_article(s, aid, body):      # 整体替换
    code = 200 if aid in s["articles"] else 201
    s["articles"][aid] = dict(body)
    return code

def delete_article(s, aid):         # 删除
    if aid in s["articles"]:
        del s["articles"][aid]
        return 204
    return 404

def patch_increment(s, aid):        # "计数加 1"式局部修改
    s["articles"][aid]["views"] += 1
    return 200

s = make_server()
codes = [post_article(s, {"title": "Hello"}) for _ in range(3)]
print("POST   响应:", codes, " 最终资源数:", len(s["articles"]))

s = make_server()
codes = [put_article(s, 42, {"title": "Hello"}) for _ in range(3)]
print("PUT    响应:", codes, " 最终状态:", s["articles"])

s = make_server(); put_article(s, 42, {"title": "Hello"})
codes = [delete_article(s, 42) for _ in range(3)]
print("DELETE 响应:", codes, " 最终状态:", s["articles"])

s = make_server(); put_article(s, 42, {"title": "Hello", "views": 0})
codes = [patch_increment(s, 42) for _ in range(3)]
print("PATCH  响应:", codes, " 最终状态:", s["articles"])
```

```text
POST   响应: [201, 201, 201]  最终资源数: 3
PUT    响应: [201, 200, 200]  最终状态: {42: {'title': 'Hello'}}
DELETE 响应: [204, 404, 404]  最终状态: {}
PATCH  响应: [200, 200, 200]  最终状态: {42: {'title': 'Hello', 'views': 3}}
```

POST 造出 3 个资源；PUT 三次响应不同但最终只有一份状态；DELETE 响应从 204 变 404 而状态始终为空；PATCH 的"加 1"执行三次 views 变 3——直观说明"幂等看状态，不看响应"。

GET 被承诺"安全"（只读语义），但实现里写访问日志、更新计数器并不违背语义——这些附带效果不算资源状态的变化，不要反过来要求安全等于零副作用。若某服务器把 PUT 实现成追加，那是实现违背契约，客户端和网关仍会按幂等去重试它，事故责任在实现方。另一个高频误解是"幂等 = 每次返回相同结果"，实验里的 DELETE 与 PUT 都否定了它。状态码如何参与重试决策，见原理深挖 3。


<!-- /course-supplement -->

## 3. 状态码地图

记住"百位数语义"：
- **1xx** 信息（很少见）
- **2xx** 成功
- **3xx** 重定向
- **4xx** 客户端错误（你写错了）
- **5xx** 服务端错误（我崩了）

必背 16 个：

| 码 | 含义 | 何时用 |
|---|---|---|
| 200 OK | 通用成功 | GET 成功 |
| 201 Created | 已创建 | POST 创建资源后，配合 `Location` |
| 204 No Content | 成功但无返回 | DELETE 成功 |
| 301 / 302 | 永久 / 临时重定向 | 旧 URL 搬家 |
| 304 Not Modified | 未变更（缓存有效） | 带 If-None-Match 时 |
| 400 Bad Request | 请求格式错 | JSON 解析失败 |
| 401 Unauthorized | 未认证 | 没带或带错 Token |
| 403 Forbidden | 已认证但无权限 | 普通用户访问管理员接口 |
| 404 Not Found | 资源不存在 | id 找不到 |
| 409 Conflict | 冲突 | 注册重名邮箱 |
| 422 Unprocessable | 校验失败 | Pydantic / Zod 校验未过 |
| 429 Too Many Requests | 限流 | 刷接口被挡 |
| 500 Internal Server Error | 服务器自身 bug | 未捕获异常 |
| 502 Bad Gateway | 网关上游错 | Nginx 后端挂了 |
| 503 Service Unavailable | 服务不可用 | 维护中、过载 |

**401 vs 403 永远搞混**：401 = "你是谁？"，403 = "我知道你是谁，但你不行。"

<!-- course-supplement: 3. 状态码地图 -->
<a id="原理深挖-3--状态码是分类协议首位数字决定客户端的下一步"></a>

### 原理深挖 3 · 收到错误状态码后该做什么

2 开头一般表示成功，3 开头常与跳转或缓存有关，4 开头先查请求，5 开头先查服务。但是否重试还得看具体原因。参数无效时原样重发没有用，暂时限流时则可以按服务端提示等待。

写一个"只看百位 + 少数特例"的决策函数，喂给它未知码。再用最小授权模型模拟 401/403 的分界。这是机制模拟。

```python
# 机制模拟：客户端只按“百位类别 + 少数特例”决定下一步
def category(code):
    return {1: "信息", 2: "成功", 3: "重定向",
            4: "客户端错误", 5: "服务端错误"}[code // 100]

def next_action(code, idempotent):
    if code // 100 == 2:
        return "处理结果"
    if code == 304:
        return "使用本地缓存副本"
    if code == 429 or code // 100 == 5:
        return "退避后重试" if idempotent else "不可盲目重试（方法不幂等）"
    if code == 401:
        return "补充凭证后重发"
    if code // 100 == 4:
        return "修改请求，原样重试无意义"
    return "按类别继续处理"

for code in (201, 304, 404, 499, 401, 429, 503):
    print(code, category(code), "->", next_action(code, True))
print("503 + 不幂等 ->", next_action(503, False))

# 机制模拟：401 与 403 的分界——“补上凭证能否改变结果”
def access(token, owner):
    if token is None:      # 没有有效凭证：你是谁？
        return 401
    if token != owner:     # 知道你是谁，但不许：你不行
        return 403
    return 200

print("无凭证:", access(None, "alice"),
      " 他人凭证:", access("bob", "alice"),
      " 本人凭证:", access("alice", "alice"))
```

```text
201 成功 -> 处理结果
304 重定向 -> 使用本地缓存副本
404 客户端错误 -> 修改请求，原样重试无意义
499 客户端错误 -> 修改请求，原样重试无意义
401 客户端错误 -> 补充凭证后重发
429 客户端错误 -> 退避后重试
503 服务端错误 -> 退避后重试
503 + 不幂等 -> 不可盲目重试（方法不幂等）
无凭证: 401  他人凭证: 403  本人凭证: 200
```

499 不在任何教材里，决策函数仍按百位给出正确动作；同一个 503，方法幂等与否得出不同决策；access 复现"无凭证 401、他人凭证 403、本人凭证 200"。

分类是兜底而非全部语义——304 属 3xx 却是缓存校验响应，意思是"你的副本仍有效"（见深挖 4），所以列为特例。404 有时替代 403 避免泄露"资源存在"，这是安全权衡而非误用。最大误区是"统一返回 200、成败放 body"：缓存会把错误当成功存下、网关不触发故障转移、监控不报警，每个客户端都得再写私有逻辑补救。


<!-- /course-supplement -->

## 4. 关键 Headers

- `Content-Type: application/json` — 告诉对方 body 的格式
- `Accept: application/json` — 我希望你回什么格式
- `Authorization: Bearer <token>` — 凭证
- `Cookie: sid=xxx` — 由浏览器自动带上
- `Set-Cookie: sid=xxx; HttpOnly; Secure; SameSite=Lax` — 服务端下发
- `Cache-Control: max-age=3600, public` — 缓存策略
- `ETag: "abc123"` + `If-None-Match` — 协商缓存
- `Access-Control-Allow-Origin: https://app.com` — CORS 核心
- `X-Request-ID: <uuid>` — 链路追踪自定义头
- `X-Forwarded-For` — 客户端真实 IP（经反代后）

### Cookie / Session / Token

- **Cookie**：浏览器存储的小块数据，每次自动随请求发到同源服务器。
- **Session**：服务端存"sid → 用户信息"，下发 sid 到 Cookie。**有状态**，扩容要共享存储（如 Redis）。
- **Token (JWT)**：服务端不存，用户每次自带；**无状态**，但很难主动失效（要靠黑名单或短过期）。

<!-- course-supplement: 4. 关键 Headers -->
<a id="原理深挖-4--缓存协商新鲜度与验证的两层机制"></a>

### 原理深挖 4 · 已经缓存了文件为什么还发请求

缓存仍在有效期内且规则允许时，浏览器可以直接使用副本。过期后可以带上原来的 ETag 询问服务器。若收到 304，继续用本地内容，只省去正文传输，仍花了一次往返时间。

用字典和假时钟模拟两层缓存：新鲜期内直接命中、过期后 304 续期、资源变更后 200 全量。这是机制模拟，不涉及真实网络。

```python
# 机制模拟：新鲜度 + 验证两层缓存协商
import hashlib

class Origin:
    def __init__(self, body):
        self.set(body)
        self.requests = 0                 # 真正到达源服务器的请求数
    def set(self, body):
        self.body = body
        self.etag = '"' + hashlib.sha1(body.encode("utf-8")).hexdigest()[:8] + '"'
    def get(self, headers):
        self.requests += 1
        if headers.get("If-None-Match") == self.etag:
            return 304, ""                # 版本未变：无 body
        return 200, self.body

origin = Origin("v1 内容")
cache = {}                                # 本地副本：body + etag + 到期时刻
now = 0

def fetch():
    if cache and now < cache["expires"]:  # 第一层：新鲜度，未过期不发请求
        return "本地副本(零请求)", cache["body"]
    headers = {"If-None-Match": cache["etag"]} if cache else {}
    code, body = origin.get(headers)      # 第二层：验证
    if code == 304:
        cache["expires"] = now + 60       # 续期，body 继续用旧副本
        return "304 续期(零 body)", cache["body"]
    cache.update(body=body, etag=origin.etag, expires=now + 60)
    return "200 全量", body

r1 = fetch();               print("t=0  ", r1)
now = 30;  r2 = fetch();    print("t=30 ", r2)
now = 90;  r3 = fetch();    print("t=90 ", r3)
origin.set("v2 内容")
now = 200; r4 = fetch();    print("t=200", r4)
print("到达源服务器的请求数:", origin.requests)
assert r1[0].startswith("200") and r2[0].startswith("本地")
assert r3[0].startswith("304") and r3[1] == "v1 内容"
assert r4 == ("200 全量", "v2 内容") and origin.requests == 3
```

```text
t=0   ('200 全量', 'v1 内容')
t=30  ('本地副本(零请求)', 'v1 内容')
t=90  ('304 续期(零 body)', 'v1 内容')
t=200 ('200 全量', 'v2 内容')
到达源服务器的请求数: 3
```

四次读取只有三次到达源服务器：t=30 在免检期内，零请求；t=90 过期但资源未变，304 无 body 仍拿到旧内容；t=200 资源已变，必须 200 取新 body——两层机制各省一样东西。

最常见的误解是"加了 ETag 接口就快"——验证仍要一次完整往返，小响应省下的传输可能抵不上验证开销。要零请求必须给足 max-age。另一个误解是把 `no-cache` 读成"不缓存"：它的真实语义是"每次使用前必须向源服务器验证"（跳过第一层、保留第二层），`no-store` 才是禁止存储。带 Authorization 的个性化响应默认不应被共享缓存存储，须用 `Cache-Control: private` 或 `no-store` 显式声明，否则可能把 A 用户的数据发给 B。


<!-- /course-supplement -->

## 5. HTTPS 与 TLS（30 秒版）

明文 HTTP 谁都能偷看。HTTPS = HTTP + TLS。TLS 握手简化：
1. 客户端打招呼：我支持哪些加密套件 + 一个随机数
2. 服务端：选定套件 + 证书（含公钥）+ 一个随机数
3. 客户端验证证书（CA 签的吗？域名对吗？没过期吗？），生成"预主密钥"，用公钥加密发回
4. 双方各自算出对称密钥，之后所有通信用对称加密（快）

证书免费签发：**Let's Encrypt**（W08 用 Caddy 自动签）。

## 6. HTTP/1.1 vs 2 vs 3

- **1.1**：文本协议，一个 TCP 连接一次只能跑一个请求（队头阻塞）；可 keep-alive 复用 TCP
- **2**：二进制分帧，一个连接多路复用，头部压缩（HPACK）；但仍跑在 TCP 上
- **3**：基于 QUIC（UDP），解决 TCP 队头阻塞；移动网络切换 IP 不断流

知道差别就够，写应用代码很少直接感知。

<!-- course-supplement: 6. HTTP/1.1 vs 2 vs 3 -->
<a id="原理深挖-5--连接超时与重试预算一次请求背后的成本"></a>

### 原理深挖 5 · 请求的时间花在哪里

第一次访问可能要查地址、建立连接、协商加密，然后才发送请求并等响应。复用连接能省掉部分准备过程。设置总时限时还要把排队和重试算进去，否则每一步都没超时，用户仍可能等太久。

模拟握手成本摊销、三层重试放大、共享预算递减。这是机制模拟，不涉及真实网络。

```python
# 机制模拟一：握手成本摊销（RTT=100ms，TCP 1 RTT + TLS 2 RTT）
RTT = 100
def latency(new_conn, server_ms=20):
    return (3 * RTT if new_conn else 0) + RTT + server_ms  # 请求/响应本身 1 RTT

fresh = sum(latency(True) for _ in range(5))
reuse = sum(latency(i == 0) for i in range(5))
print("每次新建连接 5 次请求:", fresh, "ms")
print("keep-alive 复用 5 次请求:", reuse, "ms")
assert fresh == 2100 and reuse == 900

# 机制模拟二：三层各自"最多试 3 次"，最下游收到多少请求
def build(depth, attempts, counter):
    def call():
        for _ in range(attempts):         # 假设每次都失败，触发重试
            if depth == 0:
                counter["n"] += 1         # 最下游服务收到一次真实请求
            else:
                build(depth - 1, attempts, counter)()
    return call

counter = {"n": 0}
build(2, 3, counter)()                    # 网关 → 服务 → 客户端库，共三层
print("三层各试 3 次，最下游收到:", counter["n"], "个请求")
assert counter["n"] == 27

# 机制模拟三：共享重试预算——重试花令牌，成功才补令牌
tokens = 3.0
def call_with_retry(max_attempts=3):
    global tokens
    retries = 0
    for attempt in range(max_attempts):
        if attempt > 0:
            if tokens < 1.0:              # 预算耗尽：立即失败，不添乱
                break
            tokens -= 1.0
            retries += 1
        ok = False                        # 模拟下游持续 503，全部失败
        if ok:
            tokens = min(tokens + 0.1, 5.0)
            break
    return retries

results = [call_with_retry() for _ in range(6)]
print("6 次调用的实际重试次数:", results, " 剩余预算:", tokens)
assert results == [2, 1, 0, 0, 0, 0] and tokens == 0.0
```

```text
每次新建连接 5 次请求: 2100 ms
keep-alive 复用 5 次请求: 900 ms
三层各试 3 次，最下游收到: 27 个请求
6 次调用的实际重试次数: [2, 1, 0, 0, 0, 0]  剩余预算: 0.0
```

同样 5 次请求，复用连接省下 1200ms；每层"只多重试两次"叠起来就是 27 倍打击；持续失败时没有成功流量补令牌，重试次数迅速归零——预算保证故障不被越滚越大。

keep-alive 是传输层优化，不改变无状态语义（原理深挖 1）。HTTP/2 消除的是应用层队头阻塞，TCP 层丢包照样卡住所有流，"换了 2 就不阻塞"是误解。预算只限次数、不改语义：不幂等的 POST 有预算也不能盲目重试，去重仍靠幂等键（原理深挖 2）。另一个边界：读超时不是总超时，SSE 这类流式响应天然长间隔，要靠总预算或心跳约定，不能照搬短读超时。


<!-- /course-supplement -->

## 7. REST 是什么

Roy Fielding 2000 年博士论文提出的 6 条架构约束：

1. **Client-Server**：前后端分离
2. **Stateless**：每个请求自带所有信息
3. **Cacheable**：响应必须能被缓存（通过 headers 控制）
4. **Uniform Interface**：URL 标识资源 + HTTP 方法表达动作
5. **Layered System**：客户端不知道中间有几层网关
6. **Code on Demand**（可选）：服务端可下发代码到客户端执行

工业界 99% 说的"RESTful"只是**第 4 条**：用 URL 表示资源、用方法表达动作。真严格的 REST 还要 HATEOAS（响应里包含可继续操作的链接），但太繁琐，少有人用。

### 资源命名规范

- 用名词复数：`/users`, `/articles`，不是 `/getUser`
- 嵌套表达从属：`/articles/42/comments`
- 集合用 GET，创建用 POST，单个资源用 PUT/PATCH/DELETE
- 过滤排序分页用查询参数：`/articles?tag=python&page=2&size=20&sort=-created_at`
- 动作型接口（少用）：`/articles/42/publish` 用 POST

## 8. OpenAPI 3.1（API 的"图纸"）

OpenAPI 是描述 REST API 的 YAML/JSON 规范，写完可以：
- 自动生成文档（Swagger UI / Redoc）
- 自动生成客户端 SDK（任意语言）
- Mock 服务、契约测试

最小例子：

```yaml
openapi: 3.1.0
info:
  title: Blog API
  version: 1.0.0
paths:
  /articles:
    get:
      summary: 列出文章
      parameters:
        - name: tag
          in: query
          schema: { type: string }
      responses:
        '200':
          description: OK
          content:
            application/json:
              schema:
                type: array
                items: { $ref: '#/components/schemas/Article' }
    post:
      summary: 创建文章
      security: [{ bearerAuth: [] }]
      requestBody:
        required: true
        content:
          application/json:
            schema: { $ref: '#/components/schemas/ArticleCreate' }
      responses:
        '201':
          description: Created
components:
  schemas:
    Article:
      type: object
      required: [id, title, body]
      properties:
        id: { type: integer }
        title: { type: string }
        body: { type: string }
    ArticleCreate:
      type: object
      required: [title, body]
      properties:
        title: { type: string, minLength: 1 }
        body: { type: string }
  securitySchemes:
    bearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
```

好消息：W02 起 FastAPI 会**自动**生成这个文档，你只要写 Pydantic 模型即可。

## 9. 调试工具对比

- **curl**：必学，所有服务器都有
- **HTTPie**：`http GET api.example.com/users name==alice`，人类友好
- **Postman**：图形化，团队共享集合，有 mock 和测试
- **Bruno**：开源 + 文件存储 + 走 git，新宠

## 实战练习

### 任务 A：用 curl 调 GitHub API

```bash
# 1. 列出某用户的仓库
curl -i https://api.github.com/users/torvalds/repos

# 2. 用 token 创建一个 issue（先去 GitHub 设置 PAT）
curl -X POST \
  -H "Authorization: Bearer $GH_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  -d '{"title":"hello","body":"from curl"}' \
  https://api.github.com/repos/<你>/sandbox/issues

# 3. 看 rate limit
curl -I -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/users/octocat
# 关注响应头里的 X-RateLimit-Limit / X-RateLimit-Remaining
```

### 任务 B：设计博客 REST API

资源：User / Article / Comment / Tag。要求：
- 用 OpenAPI 3.1 描述至少 8 个端点
- 包含分页、排序、过滤
- 给出 4 个错误响应（401/403/404/422）
- 用 [editor.swagger.io](https://editor.swagger.io) 在线校验通过

提示端点：
```
POST   /auth/register
POST   /auth/login
GET    /articles?tag=&page=&author=
POST   /articles
GET    /articles/{slug}
PUT    /articles/{slug}
DELETE /articles/{slug}
POST   /articles/{slug}/comments
GET    /articles/{slug}/comments
DELETE /comments/{id}
GET    /tags
```

## ✅ 本周 Checklist

- [ ] 能口述 HTTP 请求/响应四部分
- [ ] 9 大方法及其幂等性写在脑子里
- [ ] 16 个状态码闭着眼能用
- [ ] 区分 401 vs 403、Cookie vs Token
- [ ] 看懂 TLS 握手大致流程
- [ ] 能写 OpenAPI 描述 10+ 端点
- [ ] curl 三件套（GET/POST/带 header）熟练
- [ ] GitHub API 跑通 3 个调用

下一周：用 FastAPI 把这套 OpenAPI"翻译"成可运行的服务。

</details>
