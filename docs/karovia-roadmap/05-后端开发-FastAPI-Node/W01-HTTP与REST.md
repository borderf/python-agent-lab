# W01 · HTTP 与 REST：所有后端的"母语"

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W01-HTTP%E4%B8%8EREST.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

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
### 原理深挖 1 · 报文分帧与无状态：字节流里如何切出一条请求

**问题**：上面的示例报文里，空行被标注为"必须"——为什么少一个空行都不行？TCP 已经可靠地把数据送到了，服务器怎么知道 headers 到哪里结束、body 该读多少字节？还有，"无状态"说服务器不记得你是谁，那登录状态又是怎么存在的？

**机制推导**：TCP 提供的是**字节流**：它保证有序、不丢失地送达，但没有"一条消息"的概念——一条请求的边界必须由 HTTP 自己划出来，这件事叫**分帧**。HTTP/1.1 是文本协议，分帧规则是：请求行和每个 header 都以 CRLF（`\r\n`）结尾，**连续两个 CRLF（即一个空行）**标志元数据区结束；之后的内容是 body。body 不再是文本行，它可能是 JSON、图片或任意字节，所以不能用"读到空行"找终点，而要靠 `Content-Length` 声明字节数（或 `Transfer-Encoding: chunked` 按块划界）。空行和 Content-Length 不是格式上的讲究，而是接收方从无边界的字节流里切出一条完整请求的边界协议。

注意 Content-Length 数的是**字节而不是字符**：UTF-8 下一个汉字占 3 字节。如果按字符数填写，接收方要么苦等永远不来的剩余数据，要么少读字节、把本条 body 的残余误当成下一条请求的开头——分帧错误会顺着连接污染之后的所有请求。

无状态则是一条**语义承诺**：理解任何一条请求，都不依赖之前请求的上下文。服务器处理当前请求时不需要记得"上一条是谁发的"，于是任何一台机器都能处理任何一条请求，挂掉一台就把流量切给别的。登录状态并没有消失，而是被搬进了每条请求里：浏览器自动带 Cookie，或客户端手动带 `Authorization`，服务器从**当前请求**里读出凭证、查询存储恢复身份。状态放在数据库和缓存里，不放在协议的连接里。

**对照实验**：手工构造一条含中文 body 的请求并逐步解析；再用一个"只读当前请求"的函数模拟无状态处理器。这是机制模拟，不涉及真实网络。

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

第一行证明 15 个字符在 UTF-8 下是 19 字节，Content-Length 必须填 19；handle 的三次调用显示：同一个函数，带凭证就是登录用户、不带就是匿名——输出只取决于当前输入，服务器不需要记得上一次调用。

**边界与常见误解**：keep-alive 让多条请求复用同一条 TCP 连接，那是传输层优化，连接上的请求依然彼此独立，不要把"连接复用"当成"有状态"。空行分帧是 HTTP/1.1 文本实现特有的；HTTP/2 改用二进制分帧，不再有空行，但方法、头部、状态码的语义层不变（见原理深挖 5）。最常见的误解是把"无状态"理解成"服务器不能记住用户"——协议承诺的只是"理解请求不依赖前文"，记住用户是应用层的事。

**对应基础知识**：本节"一次请求长这样"的四部分拆解与两条示例报文，和实验的解析步骤一一对应；凭证头 Cookie 与 Authorization 见第 4 节"关键 Headers"清单及 Cookie/Session/Token 对比；分帧方式的演进在原理深挖 5 展开。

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
### 原理深挖 2 · 方法语义与幂等性：协议承诺了什么，没承诺什么

**问题**：表里说 DELETE 幂等，可第二次删除返回 404，响应明明不一样，凭什么算"相同"？PUT 幂等而 PATCH"约定俗成不保证"，同样是改资源，差别到底从哪来？

**机制推导**：先把定义纠正到位：幂等比较的是**对服务器资源状态的影响**，不是响应内容。协议承诺"同一请求发送 N 次，对服务器状态的效果等于发送 1 次"。第一次 DELETE 把资源从"存在"变成"不存在"，之后的 DELETE 发现资源已经不存在，状态维持"不存在"——状态效果相同，所以幂等；204 变 404 只是服务器如实报告当前状态，协议从没承诺响应相同。

幂等与否可以从方法**契约**推出来。PUT 的契约是"用请求中的表示整体替换目标 URI 上的资源"：最终状态只由请求内容决定，与旧状态、与执行次数都无关，同一份替换发十遍结果一样。POST 的契约是"让目标资源按自身语义处理随请求附上的表示"，典型实现是往集合里追加新成员，每执行一次就多一个资源，状态必然不同。PATCH 的契约是"把请求体描述的一组变更施加到资源上"，而变更本身可以是不幂等的——"计数加 1"执行三次就加 3——所以协议不承诺 PATCH 幂等；如果你把补丁文档设计成"把字段设为某值"，效果恰好幂等，但那是你的设计选择，不是方法的保证。

"承诺"两个字是关键：安全与幂等是协议为方法语义定义的**预期**，实现应当遵守，但协议无法物理阻止某个服务器把 GET 写成增删改。幂等的工程价值在重试：请求超时时，客户端分不清"服务器没收到"和"处理完了但响应丢了"，唯一安全的策略是重发，而只有幂等方法重发才无副作用。POST 要重试就必须靠应用层去重，例如客户端生成幂等键（idempotency key），服务器按键拒绝重复提交。

**对照实验**：用字典当资源存储，把四种方法各连发 3 次，观察响应序列与最终状态。这是机制模拟。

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

**边界与常见误解**：GET 被承诺"安全"（只读语义），但实现里写访问日志、更新计数器并不违背语义——这些附带效果不算资源状态的变化，不要反过来要求安全等于零副作用。若某服务器把 PUT 实现成追加，那是实现违背契约，客户端和网关仍会按幂等去重试它，事故责任在实现方。另一个高频误解是"幂等 = 每次返回相同结果"，实验里的 DELETE 与 PUT 都否定了它。状态码如何参与重试决策，见原理深挖 3。

**对应基础知识**：本节表格的"安全/幂等"两列正是上面推导的语义承诺；"网络重试只能重试幂等方法"的结论来自第三段的超时二义性；404 的含义见第 3 节状态码表；方法契约如何构成 REST 的统一接口，见第 7 节「REST 是什么」。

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
### 原理深挖 3 · 状态码是分类协议：首位数字决定客户端的下一步

**问题**：状态码有几十个还在不断增加，为什么客户端遇到从没见过的码也能"正确处理"？401 和 403 都是"不让你访问"，本质区别在哪？为什么不该统一返回 200、把错误塞进 body 字段？

**机制推导**：状态码是三位整数，协议的核心承诺写在**百位**上：1xx 信息、2xx 成功、3xx 需要进一步动作才能完成请求、4xx 客户端错误、5xx 服务端错误。规范要求：客户端遇到不认识的具体码，必须按其百位类别处理——未知的 499 按"客户端错误"对待。这是一种可扩展性设计：类别是稳定契约，具体码是类别内的细化，新增码不会破坏旧客户端。原因短语（"OK""Not Found"）只是给人看的注释，语义全在数字里；HTTP/2 干脆取消了原因短语，所以程序绝不能靠解析短語做判断。

4xx/5xx 的分界在工程上意味着**谁该改变行为**：4xx 说明请求本身有问题，原样重试大概率再失败，应该修改请求；5xx 说明服务器未能履行一个看似有效的请求，问题可能是暂时的，重试可能成功。这条分类直接驱动通用重试组件，并与方法幂等性联动：只有"幂等方法 + 可重试类别"才允许自动重发。429 是 4xx 里的特例——请求没错，只是太快了，退避之后可以重试。

401 与 403 的分界问的是"补上凭证能否改变结果"。401 表示请求缺少有效的认证凭证——"你是谁？"——响应应带 `WWW-Authenticate` 告诉客户端如何认证，补上凭证重发就可能通过。403 表示服务器理解了凭证但拒绝授权——"我知道你是谁，但你不行"——换个账号重发通常也无济于事，问题在权限而不在身份。

**对照实验**：写一个"只看百位 + 少数特例"的决策函数，喂给它未知码；再用最小授权模型模拟 401/403 的分界。这是机制模拟。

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

499 不在任何教材里，决策函数仍给出"修改请求"的正确动作；同一个 503，方法幂等与否得出完全不同的决策；access 的三次调用复现"无凭证 401、他人凭证 403、本人凭证 200"。

**边界与常见误解**：分类是兜底而不是全部语义——304 属于 3xx 却不是重定向，而是缓存校验响应，意思是"你的副本仍有效"（见原理深挖 4），实验里把它列为特例正是这个原因。404 有时被故意用来替代 403：避免向无权限者泄露"这个资源存在"，这是安全权衡而非误用。最大的误区是"统一返回 200，成败放 body 字段"：它欺骗了所有按类别工作的通用组件——缓存把错误响应当成功存下、网关不触发故障转移、监控不报警——每个客户端都得再写一套私有逻辑来补救。

**对应基础知识**：本节"百位数语义"清单与 16 码表就是分类契约的具体细化；"401 = 你是谁，403 = 你不行"的口诀对应 access 实验；重试与幂等的联动见原理深挖 2；304 的协商流程见原理深挖 4。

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
### 原理深挖 4 · 缓存协商：新鲜度与验证的两层机制

**问题**：本节清单里 `Cache-Control: max-age=3600` 和 `ETag + If-None-Match` 并排出现——它们不都是让缓存"少发请求"吗，为什么要两套？304 响应没有 body，客户端最终拿到的数据从哪来？它属于 3xx 却不是重定向，又是怎么回事？

**机制推导**：缓存有两层机制，各解决一个问题。第一层是**新鲜度**：`max-age=3600` 是源服务器授予副本的"免检期"——从响应产生起 3600 秒内，缓存直接用本地副本，**一个请求都不发**，这才是零往返的加速。过期后副本变陈旧（stale），但陈旧不等于错误，只是"不能再直接用"，于是进入第二层。

第二层是**验证**：缓存带上条件请求头去问源服务器"我这份还新吗"。ETag 是资源表示的版本标识符——服务器为内容生成的指纹字符串，比如 body 的哈希；`If-None-Match: "abc123"` 的意思是"当前版本若不再是 abc123，才给我全量"。服务器比对：一致就返回 **304 Not Modified，不带 body**，语义是"你的副本仍有效，继续用，并重新起算新鲜度"；不一致则返回 200 + 新 body + 新 ETag。所以 ETag 省的是 **body 传输，不是请求本身**——往返仍要一次。Last-Modified / If-Modified-Since 同理，只是判据换成修改时间，精度只有秒：同一秒内的多次修改、内容改回旧值都识别不出，ETag 更精确，两者并存时协议规定 If-None-Match 优先。

304 的归类也由此说清：3xx 的承诺是"需要进一步动作才能完成请求"，304 的动作是"从本地缓存取数据"，而不是"去另一个 URL"——它是缓存校验响应，不是重定向（原理深挖 3 实验里的特例正来自这里）。注意区分协议与实现：协议只规定验证器的比较规则和 304 的语义；ETag 用哈希、版本号还是时间戳生成，是服务器的实现细节，客户端应把它当不透明字符串整体比较，不要解析其内容。

**对照实验**：用字典和假时钟模拟两层缓存：新鲜期内直接命中、过期后 304 续期、资源变更后 200 全量。这是机制模拟，不涉及真实网络。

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

**边界与常见误解**：最常见的误解是"加了 ETag 接口就快"——验证仍要一次完整往返，小响应省下的传输可能抵不上验证开销；要零请求必须给足 max-age。另一个误解是把 `no-cache` 读成"不缓存"：它的真实语义是"每次使用前必须向源服务器验证"（跳过第一层、保留第二层），`no-store` 才是禁止存储。边界：带 Authorization 的个性化响应默认不应被共享缓存（CDN、代理）存储，须用 `Cache-Control: private` 或 `no-store` 显式声明，否则可能把 A 用户的数据发给 B。

**对应基础知识**：本节 Headers 清单的 `Cache-Control: max-age=3600, public` 与 `ETag + If-None-Match` 两行正对应两层机制；304 的分类特例呼应原理深挖 3；第 7 节 REST 第三条约束 Cacheable 要求响应显式声明可缓存性，本块是它的机制展开；验证请求仍要付出的往返成本，见原理深挖 5。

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
### 原理深挖 5 · 连接、超时与重试预算：一次请求背后的成本

**问题**：本节特意标注 1.1"可 keep-alive 复用 TCP"、2"一个连接多路复用"——连接复用为什么值得写进协议演进史？一次请求超时了，该等多久、能重发几次，由谁决定？

**机制推导**：发出第一个字节前要先付**握手成本**：TCP 三次握手花 1 个 RTT（Round-Trip Time，往返时延——数据从客户端到服务器再回来的时间），TLS 协商套件与交换密钥再花 1–2 个 RTT（第 5 节的四步）。跨地域链路 RTT 100ms 时，光建连接就要 200–300ms，常比服务器真正的处理还贵。keep-alive 让后续请求复用已建好的连接，把握手成本摊薄到 N 次请求上；HTTP/2 再进一步，改用二进制分帧，让一条连接上的多个请求交错收发（多路复用），消除 1.1"上一个响应没完、下一个请求不能发"的应用层队头阻塞。但 TCP 的可靠字节流意味着丢一个包就卡住连接上所有流，HTTP/3 才换成按流独立管理重传的 QUIC。这正是原理深挖 1 提到的演进：方法、头部等语义不变，变的是分帧与传输。

"超时"不是一个计时器，而是**分层预算**：连接超时管握手，读超时管相邻两次数据到达的间隔，总超时管整次调用。只设读超时会被"每 10 秒吐一个字节"的慢响应绕过——间隔从不超限，总时长却无上界，所以要总预算兜底。预算还要向下传播：上游给你 3 秒，你已花 400ms、要为自己留 300ms，调下游就只该给 2.3 秒；每层各设固定超时，会出现"上游早已放弃、下游还在干活"的浪费。

超时的结果是二义的——分不清"没收到"和"处理完但响应丢了"（原理深挖 2），所以重试只在"幂等方法 + 可重试类别"（原理深挖 3）同时成立时才安全，且**次数必须全局受限**：每层都"最多试 3 次"，三层嵌套会放大成 27 个请求砸向已过载的下游，这叫重试风暴。工程解法是重试预算：重试消耗令牌，成功流量补充令牌，预算耗尽立即失败；再配合指数退避加随机抖动，避免所有客户端在同一瞬间齐刷刷重发。

**对照实验**：模拟握手成本摊销、三层重试放大、共享预算递减。这是机制模拟，不涉及真实网络。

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

**边界与常见误解**：keep-alive 是传输层优化，不改变无状态语义（原理深挖 1）；HTTP/2 消除的是应用层队头阻塞，TCP 层丢包照样卡住所有流，"换了 2 就不阻塞"是误解。预算只限次数、不改语义：不幂等的 POST 有预算也不能盲目重试，去重仍靠幂等键（原理深挖 2）。另一个边界：读超时不是总超时，SSE 这类流式响应天然长间隔，要靠总预算或心跳约定，不能照搬短读超时。

**对应基础知识**：本节 1.1/2/3 三行对比正对应"摊销握手 → 多路复用 → 换传输"的推导；TLS 握手四步见第 5 节；超时二义性与幂等键见原理深挖 2；429/5xx 可重试类别与预算的联动见原理深挖 3；缓存验证仍要付的那次往返成本见原理深挖 4。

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
