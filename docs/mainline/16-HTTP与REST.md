# 16 HTTP与REST

> 后端、数据库与部署　·　主课　·　本课焦点：说明一次请求的结果是否已知　·　含验收约 3 小时

## 引子 · 点了提交，页面转了五秒后超时。再点一次会建两张单吗？

先画三格。第 1 秒后端收到申请，第 2 秒数据库提交，第 3 秒响应在路上丢失。此时浏览器和数据库各知道什么？

**学到什么程度**　能解释重试、版本冲突和 HTTP 状态的边界。报文二进制格式可以后查。

## 第 1 步 · 把客户端看到的和服务器做过的分开

这里的“提交”有两个时刻。点击按钮只表示客户端打算发出请求，数据库提交才表示服务端已把这次变更保存下来。先假设中途没有撤销。

用纸把时间线从中间遮住，只留下浏览器里的“超时”。如果让你根据这两个字决定是否再发一次，你还缺哪条证据？

### HTTP 是什么

HTTP 是**应用层协议**。客户端发出请求，服务端返回响应。一条连接可以承载多次请求。HTTP/1.1 和 HTTP/2 通常运行在 TCP 上，HTTP/3 使用 QUIC。

[无状态](https://www.rfc-editor.org/rfc/rfc9110.html#section-3.3)指每个请求的语义可以独立理解。比如连续两次查看工单，服务器可以在数据库中保存会话，但每次请求都要带上可验证的身份凭据，不能凭“还连着上次那条连接”认定用户身份。

为什么要无状态？因为简单。一台机器挂了，请求扔到另一台也能处理；要扩容只需多加机器。所有"记住用户"的能力（Cookie / Session / Token）都是后来"贴"在无状态之上的补丁。

#### 一次请求长这样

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

### 原理精讲 · 四层模型：每一层只兑现自己的承诺

```text
浏览器 fetch / Python httpx
        │  构造方法、URL、Header、Body，处理状态码与超时
        ▼
HTTP（应用层语义：方法、状态码、缓存、内容协商、Cookie）
        │
TLS（机密性、完整性、服务器身份认证；证书链与域名 SNI 匹配）
        │
TCP（可靠、有序的字节流；重传、滑动窗口、拥塞控制；不保证消息边界）
        │
IP / 路由 / DNS（把主机名解析为 IP，把包尽力送达下一跳；UDP 另走无连接模型）
```

**关键推论一：TCP 是字节流，没有“一次 send 对应一次 recv”。** 应用层协议必须自己定义消息边界：HTTP/1.1 用 `Content-Length` 或分块编码（`Transfer-Encoding: chunked`），SSE 用空行分隔事件帧，JSON-RPC over stdio 常用换行分隔 JSON。框架替你做了，但你写自定义协议或 SSE 解析器时必须知道边界在哪里。

**关键推论二：连接断开不代表请求没执行。** 客户端发出 `POST /tickets` 后超时，可能是：
- 请求根本没到服务器（未执行）；
- 服务器已提交数据库事务，但响应包在路上丢了（**已执行**）；
- 服务器执行了一半尚未提交事务，随后回滚（未生效，但可能触发了非事务外部副作用）。

因此**超时后无脑重试非幂等 POST，是重复建单、重复扣款最常见的根因**。安全做法是先用原请求号查询状态，再用同一幂等键重放。

### 案例推演 · 先预测结果，再看演示

把故障移到第 1 秒之前。用户仍只看见超时，数据库却从一条变成零条。两种历史产生同一现象，所以客户端需要保留第一次就生成的请求号，用它查询处理结果。

### OpenAPI 3.1（API 的"图纸"）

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

好消息：第 20 课 起 FastAPI 会**自动**生成这个文档，你只要写 Pydantic 模型即可。

## 第 2 步 · 收到响应时，可以推断多少

分别演练三次。第一次创建成功并拿到单号，第二次参数无效并收到错误响应，第三次客户端没收到响应。先分清哪两种可以查看状态码，再看请求方法约定了什么。

### 9 大方法与幂等性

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

### 状态码地图

记住"百位数语义"：
- **1xx** 信息（很少见）
- **2xx** 成功
- **3xx** 重定向
- **4xx** 客户端错误（你写错了）
- **5xx** 服务端错误（我崩了）

先区分成功、客户端错误和服务端错误，其余状态码用到再查。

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

### 原理精讲 · HTTP 方法与状态码：语义比“返回 200”更重要

HTTP 方法的两个独立属性经常被混淆：

- **安全（Safe）**：不应改变服务端资源状态，如 `GET`、`HEAD`。注意“安全”是对客户端预期而言，服务端记录访问日志仍算允许副作用。
- **幂等（Idempotent）**：同一请求执行一次和重复执行 N 次，对服务端目标资源产生的**预期效果相同**。`PUT`（整体替换为指定状态）、`DELETE`（删不存在的目标结果仍是已删除）按规范是幂等的；`POST` 默认不幂等。

注意：**幂等 ≠ 返回响应逐字节相同，也 ≠ 内部不执行任何代码。** `DELETE` 第一次返回 200、第二次返回 404 仍然满足幂等；但“创建工单”返回新工单 ID，重试产生第二张工单，就违反幂等。

状态码是通信契约，不是摆设：

| 状态码 | 含义与客户端正确动作 |
| --- | --- |
| 200 / 201 / 204 | 成功；201 表示已创建资源，建议带 `Location`；204 不应带响应体 |
| 400 | 服务器认为请求有误，例如请求语法错误。先修正请求，再考虑重试 |
| 401 | 未认证或凭证失效：需要重新登录/刷新 token（不是“换个参数再试”） |
| 403 | 已认证但无权限：**重试不会变成有权限** |
| 404 | 资源不存在；在多租户系统里也常用于隐藏“存在但你无权知道”的对象，防枚举 |
| 409 | 状态冲突（版本号不匹配、幂等键被不同参数占用、重复提交冲突）；客户端应重新读取状态 |
| 422 | FastAPI/Pydantic 默认的请求体校验错误码，结构清晰的 `detail` |
| 429 | 限流：查看 `Retry-After`，遵守退避与抖动，**不要瞬时齐射重试** |
| 502 / 503 / 504 | 网关/上游错误：503 服务不可用、504 网关等待上游超时；上游已部分执行的可能仍存在 |

现在假定服务端按用户和请求号保存回执。第二次用同一请求号提交完全相同的内容，可以返回第一次的单号。若用户换了工单类别，旧回执就不能直接用。

## 第 3 步 · 两个人分别提交合法请求，为什么仍会丢数据

### 关键 Headers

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

#### Cookie / Session / Token

- **Cookie**：浏览器存储的小块数据，每次自动随请求发到同源服务器。
- **Session**：服务端存"sid → 用户信息"，下发 sid 到 Cookie。**有状态**，扩容要共享存储（如 Redis）。
- **Token (JWT)**：服务端不存，用户每次自带；**无状态**，但很难主动失效（要靠黑名单或短过期）。

### 原理推演 · 重放保护能阻止覆盖别人的修改吗？

甲乙都读到草稿版本 v3。甲先提交，服务器保存为 v4。乙的请求号是新的，单靠去重无法识别它仍基于 v3。若读取时返回强 ETag，修改时带 `If-Match: "v3"`，服务端在执行更新时核对当前版本，不匹配就返回 412。请求号回答“这次操作做过没有”，版本条件回答“依据的数据还有效吗”。

### REST 是什么

Roy Fielding 2000 年博士论文提出的 6 条架构约束：

1. **Client-Server**：前后端分离
2. **Stateless**：每个请求自带所有信息
3. **Cacheable**：响应必须能被缓存（通过 headers 控制）
4. **Uniform Interface**：URL 标识资源 + HTTP 方法表达动作
5. **Layered System**：客户端不知道中间有几层网关
6. **Code on Demand**（可选）：服务端可下发代码到客户端执行

工业界 99% 说的"RESTful"只是**第 4 条**：用 URL 表示资源、用方法表达动作。真严格的 REST 还要 HATEOAS（响应里包含可继续操作的链接），但太繁琐，少有人用。

#### 资源命名规范

- 用名词复数：`/users`, `/articles`，不是 `/getUser`
- 嵌套表达从属：`/articles/42/comments`
- 集合用 GET，创建用 POST，单个资源用 PUT/PATCH/DELETE
- 过滤排序分页用查询参数：`/articles?tag=python&page=2&size=20&sort=-created_at`
- 动作型接口（少用）：`/articles/42/publish` 用 POST

把原请求号、资源编号、资源版本写在三张纸上。重复发送用第一张，定位工单用第二张，判断能否覆盖已保存的修改用第三张。

## 第 4 步 · 换了传输方式，刚才的判断还成立吗

### HTTPS 与 TLS（30 秒版）

明文 HTTP 谁都能偷看。HTTPS = HTTP + TLS。TLS 握手简化：
1. 客户端打招呼：我支持哪些加密套件 + 一个随机数
2. 服务端：选定套件 + 证书（含公钥）+ 一个随机数
3. 客户端验证证书（CA 签的吗？域名对吗？没过期吗？），生成"预主密钥"，用公钥加密发回
4. 双方各自算出对称密钥，之后所有通信用对称加密（快）

证书免费签发：**Let's Encrypt**（第 26 课 用 Caddy 自动签）。

### HTTP/1.1 vs 2 vs 3

- **1.1** 支持持久连接。若采用[流水线请求](https://www.rfc-editor.org/rfc/rfc9112.html#section-9.3.2)，可以连续发送多个请求，响应仍需按请求顺序返回。
- **2**：二进制分帧，一个连接多路复用，头部压缩（HPACK）；但仍跑在 TCP 上
- **3**：基于 QUIC（UDP），解决 TCP 队头阻塞；移动网络切换 IP 不断流

知道差别就够，写应用代码很少直接感知。

### 原理精讲 · HTTP/1.1、HTTP/2、HTTP/3 与 SSE 实际差异

- **HTTP/1.1 持久连接**可以节省重复握手。假设在同一条连接上按顺序发出 A、B 两个流水线请求，A 需要 2 秒，B 只需 10 毫秒。即使服务器提前算出 B，也要先返回 A。这是 HTTP 层的响应顺序限制。TCP 自身还要求字节按序交付，丢包时后续字节也可能等待。
- **HTTP/2**：单条 TCP 连接上多路复用二进制 stream，缓解 HTTP 层队头阻塞，但 TCP 层丢包队头阻塞仍存在。
- **HTTP/3（QUIC over UDP）**：把可靠传输和流复用移到用户态 QUIC，减少 TCP 丢包队头阻塞，并内建 TLS 1.3。
- **SSE vs WebSocket**：SSE 本质仍是 HTTP 长响应流，单向服务端推送，协议简单、天然过普通 HTTP 代理；WebSocket 是双向全双工帧协议，适合房间聊天/协同编辑，但需要自己管理心跳、重连与房间状态。AI 对话“客户端发一个问题、服务端持续吐 token 和事件”的典型形态，用 **POST + fetch ReadableStream 读 SSE 帧**比原生 `EventSource`（只支持 GET、自定义请求头受限）更可控。

即使每个字节都通过加密连接发送，客户端仍可能在业务提交后失联。再画一次开头的时间线，圈出只能由业务回执回答的问题。

### 实战练习

#### 任务 A：用 curl 调 GitHub API

`curl -d` 默认 Content-Type 是表单格式 `application/x-www-form-urlencoded`，发 JSON 建议显式加 `-H "Content-Type: application/json"`（很多框架不加会解析失败或报 422）。`$GH_TOKEN` 先在终端 export 再引用，别直接写进命令历史；`-I` 发 HEAD 请求只看响应头，用 `X-RateLimit-Remaining` 看 GitHub 接口剩余额度。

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

#### 任务 B：设计博客 REST API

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

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 调试工具对比（用到再查）</summary>

- **curl**：必学，所有服务器都有
- **HTTPie**：`http GET api.example.com/users name==alice`，人类友好
- **Postman**：图形化，团队共享集合，有 mock 和测试
- **Bruno**：开源 + 文件存储 + 走 git，新宠

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 类比：HTTP 是邮局的"信件协议"。你写的不是信，是按格式填的明信片：
> 第一行写"做什么 + 寄给谁"（method + URL），中间写收件须知（headers），最后才是正文（body）。对方收到后，回一张同样格式的明信片，第一行写"成功了 / 失败了"（status code）。

学会任何后端框架之前，先把"信件格式"看懂。这一周不写一行业务代码，但会决定你后面 7 周写得有多稳。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 幂等到底在说什么**

为什么支付接口常要求客户端生成幂等键，而不是简单重试？

**自测 2 · 401、403、404 怎么选**

普通用户访问管理员接口，返回 403 与 404 各有什么取舍？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 幂等到底在说什么**

- 直觉：幂等指同一请求执行一次和多次对服务器状态的影响相同；GET、PUT、DELETE 幂等，POST 通常不幂等。
- 卡点：把"幂等"理解成"返回相同响应"；重试 POST 会重复下单。

**2. 401、403、404 怎么选**

- 直觉：401 是没认证或凭证无效，403 是认证了但没权限，404 是资源不存在。
- 卡点：为了不泄露资源是否存在，有时对无权限也返回 404；前后端要约定一致。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- HTTP 语义：方法 + 状态码 + 幂等性 + 可缓存性；GET/HEAD/PUT/DELETE 应幂等，POST 通常非幂等，但业务可通过幂等键让 POST 安全重试。**超时后调用方不知道服务端是否已执行**，所以写操作不能盲目重试。
- 状态码语义：400 参数格式错、401 未认证（你是谁）、403 已认证但无权限、404 资源不存在、409 冲突（版本/幂等键参数不一致）、422 校验失败、429 限流、5xx 服务端错误；不要把业务失败一律 200 返回。
- REST 资源建模与分页/过滤/版本化：列表接口必须有稳定排序与分页上限，避免全量扫描拖垮服务；时间用 UTC ISO-8601，金额用整数分或 decimal。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课 Checklist**

- [ ] 能口述 HTTP 请求/响应四部分
- [ ] 9 大方法及其幂等性写在脑子里
- [ ] 16 个状态码闭着眼能用
- [ ] 区分 401 vs 403、Cookie vs Token
- [ ] 看懂 TLS 握手大致流程
- [ ] 能写 OpenAPI 描述 10+ 端点
- [ ] curl 三件套（GET/POST/带 header）熟练
- [ ] GitHub API 跑通 3 个调用

</details>

## 本课验收

画出请求发出、事务提交、响应丢失三个时点。如果员工点了两次提交，需要用哪个稳定标识查询结果？解释为何 200 和读超时都不足以单独判断业务状态。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

同一次意图沿用同一请求号。服务端按身份范围和请求号去重，已成功就返回原回执，同号不同参数报冲突。即便收到 200，也要按接口约定核对业务状态和工单号。

</details>

---

原作者 Karovia · [W01-HTTP与REST](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W01-HTTP%E4%B8%8EREST.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./15-CPython源码导读.md)　·　[主线目录](./index.md)　·　[下一课 · 17 SQL与PostgreSQL →](./17-SQL与PostgreSQL.md)
