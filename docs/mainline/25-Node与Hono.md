# 25 Node与Hono

> 后端、数据库与部署　·　深入　·　本课焦点：比较两种后端的请求契约　·　首轮约 1 小时，精读约 2 小时

## 引子 · 同一个提问框，换后端后为什么不再提示输入错误？

旧服务拒绝空问题，新服务直接返回空答案。浏览器没换，变化藏在请求校验和错误响应里。

**学到什么程度**　能沿中间件链追踪一次请求和一次拒绝。暂时掌握一套框架即可。

## 第 1 步 · 换语言前，先冻结浏览器能看到的结果

### 案例推演 · 先预测结果，再看演示

先从旧实现保存一份 HTTP 样本。按方法、路径、请求体送给另一端，再逐项比较状态码和用户界面读到的字段。框架能替你解析 JSON，哪些值允许通过仍要由两端共同约定。

列三行输入，正常问题、只有空格、多传 tenant。旧接口分别为 200、422、422。对第一行再记下来源字段，避免只比较状态码。

**练习隔离**：本机已有 Node 22，单文件 ESM 代码可直接 `node 文件名.mjs` 运行。原课示例使用 `pnpm add hono zod` 等第三方包——请在你的个人练习目录初始化 `package.json` 后再装，不要在主仓库根目录执行 `pnpm add`（会改动根目录依赖文件）。本课核心验收只做“同一请求契约在两种后端语义一致”的对照，不装包也能用纸面契约表或 Node 原生 `http` 模块完成。

JavaScript 的系统讲解在第 28 课开始。现在只认三处写法，`const` 给值起名字，`=>` 右侧是调用函数时执行的内容，`return` 把结果交回调用方。先把 Hono 的 `app.post` 和 FastAPI 的 `@app.post` 并排看。两边都要说清请求从哪里进、哪些输入会被拒绝。

### Node.js 是什么

- V8（Chrome 的 JS 引擎）+ libuv（异步 IO 库）+ 标准库
- **单线程执行 JS**，但 IO 由 libuv 线程池处理
- 事件循环六大阶段：timers → pending callbacks → idle/prepare → **poll** → check（setImmediate）→ close callbacks
- `process.nextTick` / Promise 微任务在每个阶段之间清空

与浏览器事件循环差异：浏览器只有宏/微任务两层；Node 多了几个内部阶段，所以 `setTimeout(0)` 与 `setImmediate` 顺序在不同阶段会变。

<details>
<summary>按需展开 · 现代 Node 项目脚手架</summary>

2026 主流：**pnpm + tsx + TypeScript**。

```bash
mkdir conduit && cd conduit
pnpm init
pnpm add -D typescript tsx @types/node
pnpm tsc --init  # 调到 "module": "ESNext", "moduleResolution": "Bundler"
```

`package.json`：

```json
{
  "type": "module",
  "scripts": {
    "dev": "tsx watch src/index.ts",
    "start": "node --import tsx src/index.ts"
  }
}
```

`tsx` 替代 `ts-node`：更快、零配置、原生 ESM。

</details>

### 三大基础模块

```js
// Buffer：处理二进制
const buf = Buffer.from("hello", "utf8");  // <Buffer 68 65 6c 6c 6f>

// Stream：流式处理大数据
import { createReadStream, createWriteStream } from "node:fs";
import { pipeline } from "node:stream/promises";
import { createGzip } from "node:zlib";

await pipeline(createReadStream("big.log"), createGzip(), createWriteStream("big.log.gz"));

// EventEmitter：观察者模式
import { EventEmitter } from "node:events";
const bus = new EventEmitter();
bus.on("login", user => console.log("welcome", user));
bus.emit("login", { id: 1 });
```

Stream 四种：Readable / Writable / Duplex（双工，如 Socket）/ Transform（边读边变）。

<details>
<summary>按需展开 · Edge runtime（Cloudflare Workers）</summary>

Hono 同一份代码可部署到 CF Workers——免费、全球节点、冷启动 0ms。注意：CF Workers 没 Node API（没 `fs`），数据库走 D1 / Hyperdrive / Neon serverless driver。

```bash
pnpm add -D wrangler
pnpm wrangler deploy src/index.ts
```

适合 API gateway / 鉴权 / SSR 边缘渲染；重数据/长连接用回 Node。

</details>

## 第 2 步 · 能解出 JSON，为什么还要一层校验

先把约定写成一个可单独运行的检查。保存为 `ask.mjs`，运行 `node ask.mjs`。这里只练输入校验，200 表示可以交给业务处理。
```js
function check(body) {
  if (!body || typeof body.question !== "string") return 422
  if (Object.keys(body).length !== 1) return 422
  return body.question.trim().length > 0 ? 200 : 422
}
for (const body of [{question:"VPN"}, {question:" "}, {question:"VPN", tenant:"A"}]) {
  console.log(check(body))
}
```
先看第二行输出。空格能通过字符串检查，却过不了去掉首尾空白后的长度检查。第三行多了一个字段，所以在数键时就被拒绝。下面的文章接口用来认路由和校验器的写法。换回问答接口时要把这三条规则和 422 响应一起带过去。

### Hono 入门

Hono 基于 Web 标准 Request/Response，`@hono/node-server` 是 Node 适配器。`app.use(logger(), cors())` 必须写在路由**前面**——挪到路由后面时请求已被路由直接返回，日志和跨域头都加不上。回调里 `c.req.param("id")` 取到的永远是字符串（要数字得自己转并校验），`c.json(...)` 自动带 JSON 响应头。

```bash
pnpm add hono @hono/node-server
pnpm add -D @types/node
```

`src/index.ts`：

```ts
import { Hono } from "hono";
import { serve } from "@hono/node-server";
import { logger } from "hono/logger";
import { cors } from "hono/cors";

const app = new Hono();
app.use(logger(), cors());

app.get("/", c => c.json({ hello: "world" }));

app.get("/users/:id", c => {
  const id = c.req.param("id");          // 类型自动是 string
  return c.json({ id, name: "Alice" });
});

app.post("/articles", async c => {
  const body = await c.req.json<{ title: string; body: string }>();
  return c.json({ id: 1, ...body }, 201);
});

serve({ fetch: app.fetch, port: 8000 }, info => {
  console.log(`http://localhost:${info.port}`);
});
```

跑：`pnpm dev`。

### 类型化路由 + 校验

用 Zod + `@hono/zod-validator` 拿到端到端类型：

```bash
pnpm add zod @hono/zod-validator
```

```ts
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";

const ArticleIn = z.object({
  title: z.string().min(1).max(120),
  body: z.string(),
  tags: z.array(z.string()).default([]),
});

const route = app.post(
  "/articles",
  zValidator("json", ArticleIn),
  c => {
    const data = c.req.valid("json");    // 类型 = z.infer<typeof ArticleIn>
    return c.json({ id: 1, ...data }, 201);
  }
);

// 导出端点类型，前端 npm 包共享
export type AppType = typeof route;
```

前端：

```ts
import { hc } from "hono/client";
import type { AppType } from "../server/src/index";

const client = hc<AppType>("http://localhost:8000");
const res = await client.articles.$post({ json: { title: "Hi", body: "..." } });
```

完全类型化的 RPC，无需 OpenAPI 生成。FastAPI 对应能力要靠 `openapi-typescript-codegen` 后处理，Hono 直接共享 TS 类型，更轻。

换回问答接口 `/ask` 后，依次试 `{}`、`{"question":0}` 和 `{"question":" "}`。它们都能被 JSON 解析器接受，但应分别因缺字段、类型不是字符串、去空白后长度为零而被校验拒绝（返回 422）。先检查类型，再去掉空白，最后检查长度；额外字段（如 tenant）是否允许也要单独约定。

<details>
<summary>按需展开 · Drizzle ORM</summary>

类型友好的 SQL builder + migration，比 Prisma 轻、比裸 SQL 安全。

```bash
pnpm add drizzle-orm postgres
pnpm add -D drizzle-kit
```

`db/schema.ts`：

```ts
import { pgTable, serial, text, timestamp, integer } from "drizzle-orm/pg-core";

export const users = pgTable("users", {
  id: serial("id").primaryKey(),
  email: text("email").notNull().unique(),
  passwordHash: text("password_hash").notNull(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});

export const articles = pgTable("articles", {
  id: serial("id").primaryKey(),
  title: text("title").notNull(),
  body: text("body").notNull(),
  authorId: integer("author_id").references(() => users.id).notNull(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});
```

`db/client.ts`：

```ts
import { drizzle } from "drizzle-orm/postgres-js";
import postgres from "postgres";
import * as schema from "./schema";

const sql = postgres(process.env.DATABASE_URL!);
export const db = drizzle(sql, { schema });
```

查询：

```ts
import { eq, desc } from "drizzle-orm";

const list = await db.select().from(articles).orderBy(desc(articles.createdAt)).limit(20);
const one  = await db.select().from(articles).where(eq(articles.id, 42));
const inserted = await db.insert(articles).values({ title, body, authorId }).returning();
```

迁移：`pnpm drizzle-kit generate` → `pnpm drizzle-kit migrate`。

</details>

## 第 3 步 · 请求被提前拒绝时，还有谁能看到它

### JWT / 中间件 / 错误处理

两个真坑：一是 `Date.now()` 是毫秒，JWT 的 `exp` 要 Unix 秒，`Math.floor(Date.now()/1000) + 1800` 才对，漏除 1000 有效期变几万年；二是底部 `app.onError` 硬编码返回 500，会把 jwt 中间件抛出的 401 吞成服务器错误，应判断 `HTTPException` 保留 `err.status`。`JWT_SECRET!` 的非空断言不防空值，启动时主动检查环境变量。

```ts
import { jwt, sign } from "hono/jwt";
import { HTTPException } from "hono/http-exception";

const SECRET = process.env.JWT_SECRET!;

app.post("/auth/login", async c => {
  const { email, password } = await c.req.json();
  const user = await authenticate(email, password);
  if (!user) return c.json({ error: "bad creds" }, 401);
  const token = await sign({ sub: user.id, exp: Math.floor(Date.now()/1000) + 1800 }, SECRET);
  return c.json({ access_token: token });
});

const protect = jwt({ secret: SECRET });

app.use("/me", protect);
app.get("/me", c => {
  const payload = c.get("jwtPayload");
  return c.json({ id: payload.sub });
});

app.onError((err, c) => {
  console.error(err);
  // jwt 等中间件抛出的 HTTPException 自带状态码（如 401），不能一律吞成 500
  if (err instanceof HTTPException) {
    return c.json({ error: { message: err.message } }, err.status);
  }
  return c.json({ error: { message: err.message } }, 500);
});
```

### 原理推演 · 为什么请求日志记了开始，却漏了耗时？

假设日志中间件包住身份检查，身份检查再包住业务路由。授权成功时顺序是“日志开始 → 鉴权 → 路由 → 日志结束”。若鉴权直接返回 403，路由不会执行，外层仍应记录结束。把耗时统计放在包围 `await next()` 的 finally 中，才能同时覆盖拒绝与抛错。若漏写 await，耗时可能只测到启动调用的时间。

让拒绝分支也留下请求号和耗时。跑回最初三行样本，再检查日志中的请求条数和真正进入业务函数的次数，应该分别是三和一。

### WebSocket / SSE in Hono

Node adapter 下 WebSocket：

WebSocket 双向互发，SSE 只服务器单向推、浏览器原生 `EventSource` 自动重连且底层就是普通 HTTP。WS 示例最容易漏最后一行 `injectWebSocket(server)`：普通 `serve()` 起的 HTTP 服务不处理 `Upgrade` 握手，不注入 ws 适配器握手必失败。SSE 里 `stream.sleep(1000)` 是异步等待，不卡死事件循环。

```ts
import { createNodeWebSocket } from "@hono/node-ws";

const { injectWebSocket, upgradeWebSocket } = createNodeWebSocket({ app });

app.get(
  "/ws/echo",
  upgradeWebSocket(c => ({
    onMessage(evt, ws) { ws.send(`echo: ${evt.data}`); },
    onClose() { console.log("bye"); },
  }))
);

const server = serve({ fetch: app.fetch, port: 8000 });
injectWebSocket(server);
```

SSE 用 `streamSSE`：

```ts
import { streamSSE } from "hono/streaming";

app.get("/sse/clock", c =>
  streamSSE(c, async stream => {
    let i = 0;
    while (true) {
      await stream.writeSSE({ event: "tick", data: String(i++) });
      await stream.sleep(1000);
    }
  })
);
```

### 实战：用 Hono 重做 第 20 课 的 Conduit API

要求：
- Drizzle + PostgreSQL（用 Docker 起）
- 三资源 CRUD（users / articles / comments）
- JWT 登录 + bcrypt（用 `bcryptjs`）
- Zod 校验请求
- 端到端类型导出，前端用 `hc` 调用
- 跑通 /docs 等价物（`@hono/zod-openapi` 自动生成 OpenAPI）

完成后对比：
1. 同样的接口，Python vs TS 写起来分别需要哪些样板？
2. 类型推导在两边的体验差异
3. 部署体积（FastAPI 镜像 ~150MB；Hono Node 镜像 ~80MB；CF Workers 0）

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 框架对比（用到再查）</summary>

| 框架 | 风格 | 性能 | 生态 | 推荐度 |
|---|---|---|---|---|
| Express 5 | 老牌、回调 | 中 | 海量插件 | 维护老项目用 |
| Fastify | schema 驱动 + 插件 | 高 | 完整 | 企业级首选 |
| **Hono** | 类 Web Standards、轻 | 极高 | 增长快 | **2026 新项目首选** |
| Elysia | Bun 原生、类型炫技 | 极高 | 还在长 | Bun 项目用 |
| NestJS | 企业级 IoC | 中 | 完整 | 大团队、Java 风格 |

Hono 优势：
- API 像 Express 一样直观
- TS 类型推导一流（端点类型导出后前端可直接复用）
- 一份代码可跑 Node / Bun / Deno / Cloudflare Workers / AWS Lambda
- Bundle 极小（核心 ~12KB）

</details>

<details>
<summary>速查 · Bun runtime（可选）（用到再查）</summary>

Bun 是 JS 运行时 + 包管理 + bundler。性能比 Node 快 2-4 倍，原生 TS、原生 fetch、内置 SQLite。但生态成熟度仍落后 Node 一截，2026 更适合工具型脚本与 Edge。

```bash
bun init
bun add hono
bun --watch src/index.ts
```

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 类比：FastAPI 是"普通话"，Node/TS 是"广东话"——都讲后端这件事，词不同，文法相通。会两种就能听懂大半个行业。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · Node 单线程为什么能处理很多并发连接**

为什么一个同步死循环接口会把整个 Node 服务卡死？

**自测 2 · 中间件的洋葱模型**

鉴权中间件应该在 next() 之前还是之后返回 401？日志耗时应该在哪两处打点？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. Node 单线程为什么能处理很多并发连接**

- 直觉：JS 执行在一个线程，但网络和文件 IO 交给 libuv（事件循环加线程池），完成后回调；等待期间可以处理别的请求。
- 卡点：CPU 密集计算（大 JSON、加密、图片处理）会占住主线程；要拆 worker 线程或子进程。

**2. 中间件的洋葱模型**

- 直觉：请求按注册顺序进入，遇到 await next() 转给下一层，响应再按相反顺序返回；next() 前后的代码分别处理入站和出站。
- 卡点：在 next() 之后改响应头可能已经太晚；忘记 await 导致顺序错乱。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Node 运行时单线程事件循环 + 非阻塞 I/O，适合高并发 I/O 服务；CPU 密集任务会阻塞事件循环，需拆到 Worker Threads 或独立进程。
- Hono/Express 等框架只是路由与中间件抽象，核心概念与 FastAPI 相通：请求解析、校验、鉴权中间件、错误处理、响应流；跨语言对照学习比多学一个框架 API 更有价值。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课 Checklist**

- [ ] 能口述 Node 事件循环六大阶段
- [ ] 用 Stream + pipeline 处理过一个大文件
- [ ] 用 Hono + Zod 写过 5+ 端点
- [ ] 端到端类型 `hc<AppType>` 跑通
- [ ] Drizzle 完成 schema + migrate + 5 种查询
- [ ] WebSocket / SSE 在 Hono 中各跑过一个
- [ ] 把 Conduit API 用 Hono 重写完成
- [ ] 部署一次到 Cloudflare Workers（hello world 也行）

</details>

## 本课验收

把同一个合法请求、空问题和多余字段分别写成调用样例。若改为 Hono 实现，请让两个后端的状态码及响应字段一致。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

向 `POST /ask` 分别发送 `{"question":"VPN"}`、`{"question":" "}`、`{"question":"VPN","extra":1}`。配套服务会先去掉首尾空白并拒绝多余字段。首条通过入参校验，后两条返回 422。用同一批输入核对 Hono 版的状态和错误字段。

</details>

---

原作者 Karovia · [W05-Node与Hono](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W05-Node%E4%B8%8EHono.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./24-测试.md)　·　[主线目录](./index.md)　·　[下一课 · 26 Docker部署 →](./26-Docker部署.md)
