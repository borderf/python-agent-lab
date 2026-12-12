# W08 · Docker 与部署：让世界访问到你写的服务

<!-- course-reading -->

### 把搜索服务装进容器

在包含 `main.py` 和 `requirements.txt` 的练习目录创建 `Dockerfile`，依赖文件中列出所需的 FastAPI 和 Uvicorn 版本。

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY main.py .
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

运行 `docker build -t search-demo .`，再运行 `docker run --rm -p 127.0.0.1:8080:8000 search-demo`。从本机打开 `http://127.0.0.1:8080/docs`。左边的 8080 属于宿主机，右边的 8000 属于容器。

先复制依赖清单再复制源码，是为了只改代码时有机会复用安装层。镜像保存运行程序需要的文件，容器是据此启动的一次运行。

**试一试**　把订单数据库放在容器自身的可写层里，删掉容器后还能拿回来吗？

<details class="course-answer">
<summary>核对思路</summary>

不能依赖该层保存数据。把需要保留的文件放入独立卷或外部数据库，并实际验证恢复流程。

</details>

**独立练习**　从新容器访问一次搜索接口，记录端口映射和返回值。重建后再查一次，列出哪些内容来自镜像、哪些需要另外保存。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[镜像 vs 容器](#1-镜像-vs-容器) · [Dockerfile 全语法](#2-dockerfile-全语法) · [多阶段构建（必学](#3-多阶段构建必学) · [.dockerignore 必写](#4-dockerignore-必写) · [缓存层优化](#5-缓存层优化) · [docker compose（多服务编排](#6-docker-compose多服务编排) · [Volumes / Networks / Env / Secrets](#7-volumes--networks--env--secrets) · [反向代理：Nginx vs Caddy](#8-反向代理nginx-vs-caddy) · [CI/CD：GitHub Actions](#9-cicdgithub-actions) · [部署平台对比](#10-部署平台对比) · [部署到 Fly.io（实战](#11-部署到-flyio实战) · [蓝绿 / 金丝雀（概念](#12-蓝绿--金丝雀概念) · [监控与告警](#13-监控与告警) · [实战：把 Conduit + 聊天后端部署上线](#实战把-conduit--聊天后端部署上线) · [综合案例：把本章知识连起来](#综合案例把本章知识连起来)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W08-Docker%E9%83%A8%E7%BD%B2.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 类比：**集装箱**。古代船运每家货物形状不同，装卸要重新摆放，又慢又乱。集装箱标准化之后，码头机器一抓一放——管它是袜子还是冰箱。Docker 就是软件的集装箱：你的应用 + 依赖 + 系统库都打成一个标准包，谁的机器都能跑。

## 1. 镜像 vs 容器

- **镜像（Image）**：只读模板。"菜谱 + 食材"。
- **容器（Container）**：镜像运行起来的实例。"做出来的那盘菜"。
- 一镜多容器：从同一镜像可启 N 个容器，互不影响。

镜像是分层的：每条 Dockerfile 指令产生一层。多个镜像可共享底层（Linux base），所以拉镜像比看起来快。

## 2. Dockerfile 全语法

```dockerfile
FROM python:3.13-slim AS base

# 元数据
LABEL maintainer="you@example.com"

# 环境变量
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

# 工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# 拷贝依赖清单（先拷依赖，提高缓存命中）
COPY pyproject.toml uv.lock ./
RUN pip install uv && uv sync --frozen --no-dev

# 拷代码
COPY . .

# 暴露端口（声明用，实际靠 -p 映射）
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# 启动命令
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

要点：
- `RUN`：构建时执行，产生一层。能合并就合并（`&&`），层少镜像小。
- `COPY` vs `ADD`：默认用 `COPY`，`ADD` 多了解压 + URL 拉取，反而易出问题。
- `CMD` vs `ENTRYPOINT`：`ENTRYPOINT ["python"]` + `CMD ["main.py"]` = `python main.py`，且参数可被 `docker run` 覆盖。简单场景只写 `CMD` 即可。
- `HEALTHCHECK`：Docker 自动探活，结合 compose 决定服务是否 ready。

## 3. 多阶段构建（必学）

构建期 vs 运行期分离，把编译产物拷出来，丢掉编译器：

```dockerfile
# ----- Stage 1: 构建 -----
FROM python:3.13-slim AS builder

ENV UV_LINK_MODE=copy
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# ----- Stage 2: 运行 -----
FROM python:3.13-slim AS runtime

ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app

# 只装运行时需要的系统库（不要 build-essential）
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/.venv /app/.venv
COPY . .

USER 1000:1000   # 不用 root 跑业务进程
EXPOSE 8000
HEALTHCHECK CMD curl -f http://localhost:8000/health || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

效果：单阶段镜像 ~600MB → 多阶段 ~150MB。

Node/Hono 同理：

```dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM node:22-alpine AS runtime
WORKDIR /app
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules ./node_modules
COPY package.json .
USER node
CMD ["node", "dist/index.js"]
```

<!-- course-supplement: 3. 多阶段构建（必学） -->


<!-- /course-supplement -->

## 4. .dockerignore 必写

```
.git
.venv
__pycache__
*.pyc
.pytest_cache
htmlcov
.env
.env.*
node_modules
dist
.DS_Store
```

不写的话 `COPY . .` 会把上百兆文件塞进镜像 + context，构建巨慢。

## 5. 缓存层优化

Docker 按指令缓存：上面没变的层复用，下面失效。**把变得最少的放上面**：

1. base image
2. 系统 apt 安装
3. 依赖清单拷贝 + 安装
4. 代码拷贝
5. 启动命令

99% 改代码不会让前 3 步重跑，构建几秒搞定。

## 6. docker compose（多服务编排）

`compose.yml`：

```yaml
services:
  api:
    build: ./api
    image: conduit/api:dev
    env_file: ./api/.env
    ports: ["8000:8000"]
    depends_on:
      db: { condition: service_healthy }
      redis: { condition: service_started }
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      retries: 5

  worker:
    build: ./api
    command: arq app.tasks.WorkerSettings
    env_file: ./api/.env
    depends_on: [redis]

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
      POSTGRES_DB: conduit
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "app"]
      interval: 5s

  redis:
    image: redis:7-alpine
    volumes: [redisdata:/data]

  caddy:
    image: caddy:2-alpine
    ports: ["80:80", "443:443"]
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddydata:/data
    depends_on: [api]

volumes:
  pgdata:
  redisdata:
  caddydata:
```

操作：

```bash
docker compose up -d --build
docker compose logs -f api
docker compose exec db psql -U app conduit
docker compose down       # 保留卷
docker compose down -v    # 删卷（清数据）
```

## 7. Volumes / Networks / Env / Secrets

- **Volumes**：数据持久化（PG 数据、上传文件）。命名卷比 bind mount 更可控。
- **Networks**：默认 compose 建一个，服务之间用服务名互通（`http://api:8000`）。
- **Env**：`env_file:` 指 `.env`，**永远不要**把 `.env` 提交到 git。`.env.example` 留模板。
- **Secrets**：生产用 `docker secret` 或平台级（Fly secrets / GH Actions secrets），不要写在 compose 里。

## 8. 反向代理：Nginx vs Caddy

**Caddy** 更省事，自动 Let's Encrypt：

```caddy
api.example.com {
    reverse_proxy api:8000
    encode gzip zstd
    log {
        output file /data/access.log
    }
}

example.com, www.example.com {
    redir https://app.example.com{uri}
}

app.example.com {
    root * /srv/app
    try_files {path} /index.html
    file_server
    encode gzip zstd
}
```

启动：`docker compose up -d caddy`，DNS A 记录指过来——HTTPS 自动签好。

Nginx 同样能做但要手动管证书（certbot）+ 写更多配置。新项目首选 Caddy。

## 9. CI/CD：GitHub Actions

`.github/workflows/deploy.yml`：

```yaml
name: build-and-deploy

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.13" }
      - run: pip install uv && uv sync
      - run: uv run pytest --cov=app

  build-and-push:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/build-push-action@v5
        with:
          context: ./api
          push: true
          tags: |
            ghcr.io/${{ github.repository }}/api:latest
            ghcr.io/${{ github.repository }}/api:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  deploy:
    needs: build-and-push
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: superfly/flyctl-actions/setup-flyctl@master
      - run: flyctl deploy --remote-only
        env:
          FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}
```

`cache-from/to: gha` 让构建跨 PR 共享缓存，CI 从 5 分钟降到 1 分钟。

## 10. 部署平台对比

| 平台 | 类型 | 上手 | 适合 |
|---|---|---|---|
| Vercel | Serverless | 极易 | 前端 + Edge API |
| Cloudflare Workers / Pages | Edge | 易 | Hono、JAMstack、全球分发 |
| Fly.io | 容器 + 全球 | 易 | 全栈 + 实时（WebSocket 友好） |
| Railway | 容器 PaaS | 极易 | MVP / 个人项目 |
| Render | 容器 PaaS | 极易 | 类 Heroku 替代 |
| AWS ECS / Fargate | 容器 + 大全套 | 中 | 企业级 |
| GCP Cloud Run | 容器 Serverless | 中 | Google 生态 |
| 自建 VPS（Hetzner / DigitalOcean） | 裸 | 中 | 学习 / 极致省钱 |

教学路径：MVP 用 Fly/Railway，规模上来再考虑 AWS/GCP。

## 11. 部署到 Fly.io（实战）

```bash
brew install flyctl
flyctl auth signup
cd api
flyctl launch --no-deploy   # 生成 fly.toml
```

`fly.toml` 关键：

```toml
app = "conduit-api"
primary_region = "nrt"

[build]
  dockerfile = "Dockerfile"

[env]
  PORT = "8000"

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = "stop"
  auto_start_machines = true
  min_machines_running = 1

[[services.tcp_checks]]
  interval = "15s"
  timeout = "2s"
  grace_period = "10s"
```

```bash
flyctl secrets set DATABASE_URL=... JWT_SECRET=... ANTHROPIC_API_KEY=...
flyctl postgres create --name conduit-db --region nrt
flyctl postgres attach conduit-db
flyctl deploy
flyctl logs
flyctl certs add api.example.com    # 然后 DNS 加 CNAME
```

WebSocket、SSE 在 Fly 都原生支持。`min_machines_running=1` 防止冷启动。

## 12. 蓝绿 / 金丝雀（概念）

- **蓝绿**：两套环境（蓝旧 / 绿新），切流量瞬时；要双倍资源
- **金丝雀**：先把 5% 流量打给新版本，盯指标 → 50% → 100%

云平台多内置（Fly machines、AWS CodeDeploy、Argo Rollouts）。新手上线知道有这玩意，先用平台默认滚动更新即可。

## 13. 监控与告警

- **可用性**：UptimeRobot / Better Stack 每分钟探活
- **错误率**：Sentry（W06）
- **指标**：Prometheus + Grafana（Fly 内置 metrics）
- **日志**：Loki / Better Stack
- **告警**：Slack / 邮件 / 飞书 webhook

入门最少装两个：UptimeRobot（免费）+ Sentry（已学）。

## 实战：把 Conduit + 聊天后端部署上线

里程碑：
1. `docker compose up -d` 本地一键起 api + worker + db + redis + caddy
2. 写好 `.dockerignore`，镜像 ≤ 200MB
3. GitHub Actions：push main → 跑测试 → 构建推 ghcr → 部署 Fly
4. Fly 上配置 secrets，挂 PG，加自定义域名 + HTTPS
5. 浏览器打开 https://api.<你域名>/docs 能用
6. UptimeRobot 加监控，故意停一下 Fly machine 看告警

## ✅ 本周 Checklist

- [ ] 写过多阶段 Dockerfile（API 镜像 ≤ 200MB）
- [ ] `.dockerignore` 完整
- [ ] compose 起 5 个服务一键跑通
- [ ] Caddy 自动 HTTPS
- [ ] GitHub Actions 跑通 test → build → deploy
- [ ] Fly.io 部署成功，自定义域名 HTTPS 可访问
- [ ] WebSocket 在线上能正常连
- [ ] Sentry / UptimeRobot 告警链路打通
- [ ] 写一份 README，新人 5 分钟能跑起本地环境

恭喜！你已具备独立交付一个生产级后端服务的能力。下一章建议：**数据库进阶**（索引 / 事务 / 复制 / 分库分表）和**系统设计**面试材料。


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

### 深入精讲：部署、回滚与 Capstone

<!-- lesson-begin: typescript-book-18 -->

#### TS18 · 1. 学习目标与前置知识

能把 TypeScript 全栈应用打成可复现的构建产物，用容器/环境变量/迁移/健康检查部署，设计回滚与兼容迁移；能按验收矩阵交付 DocPilot Console，而不是“本机能跑”。前置：第 7、11–17 章。

**本章从这里开始：** 本地 `pnpm dev` 正常，CI 构建失败；数据库迁移先删列，旧实例还在写；发布后健康检查通过，但用户搜索全 500。部署不是“传上去”，是**构建、迁移、启动、验证、回滚**一整套可重复流程。

**当前起点：** 配套工程已有 esbuild 构建的 React 宿主页、Node 监听入口和流式协议演示；迁移脚本、生产会话、完整来源页与 Docker 交付仍未补齐。本章先复用现有入口，再给出生产构建与发布模板。模板中的 dist/client、dist/server 布局不同于当前 dist/ 与 host/，需要完成相应改造后才能构建镜像。不要用 pnpm start 的离线脚本代替 pnpm serve。

#### TS18 · 2. 基础知识讲解

##### TS18 · 2.1 构建产物与运行环境

先按[配套工程说明](../../../typescript-examples/README.md)准备根目录与子工程依赖，再在 typescript-examples 中执行：

```powershell
pnpm install --frozen-lockfile
pnpm typecheck
pnpm test
pnpm build
pnpm serve
```

独立完成部署工程时，`vite build`只产出浏览器资源；BFF/服务端代码还需构建。下列是**待实现的配置设计**，相应依赖、入口与配置要一起建立并锁定，不直接覆盖配套工程现有脚本：

```json
{
  "scripts": {
    "build:client": "vite build",
    "build:server": "tsc -p tsconfig.server.json",
    "build": "pnpm build:client && pnpm build:server"
  }
}
```

`tsconfig.server.json` 设置 `outDir: "dist/server"`、`rootDir: "src/server"`、`module: "NodeNext"`；Vite 的 `outDir` 设为 `dist/client`。不要让 Docker 去猜 `.output` 或 `dist/server.js`，构建脚本和镜像路径必须一致。

##### TS18 · 2.2 沿已有宿主完成浏览器主路径

先阅读并修改已有文件，走通浏览器搜索 → BFF → Python → 结果与来源摘要，不另建平行的 apps/web 工程：

```text
typescript-examples/host/index.html
typescript-examples/src/host-client.tsx  挂载搜索与来源摘要
typescript-examples/src/server.ts       HTTP入口与逐块响应转发
typescript-examples/src/bff.ts          身份、校验、协议适配
```

继续改造时保留这些约束：

- 用 `textContent` 渲染用户/模型文本，不把返回内容拼进 `innerHTML`；
- 当前来源面板是命中引文预览；完整原文入口需经 BFF 请求 Python，重新授权并核对 source/version；
- 请求失败显示错误与重试，不显示空列表冒充“没有结果”。

当前可运行命令（执行目录为 typescript-examples，Python 启动步骤见切片手册）：

```powershell
pnpm build
pnpm serve
```

Playwright 尚未安装；自行接入后先用 page.route 固定结果验证交互，再增加真实 BFF + Python 冒烟。来源全文、正式会话与写审批分别扩展；已有 `/api/answer` 是独立模型协议演示，不能代替有证据的 RAG 回答。

当前实现、协议和浏览器待验项统一见[最小全栈切片](../09-综合实战-毕业项目/项目-最小全栈切片.md)。本地 HTTP 测试通过与浏览器交互验收分别记录。

##### TS18 · 2.3 多阶段 Dockerfile

```dockerfile
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY . .
RUN pnpm build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build /app/dist/client ./dist/client
COPY --from=build /app/dist/server ./dist/server
COPY --from=build /app/node_modules ./node_modules
COPY package.json ./
EXPOSE 8787
CMD ["node", "dist/server/server.js"]
```

真实项目要处理非 root 用户、只复制生产依赖、健康检查、时区/证书。镜像构建也应在 CI 完成并打 digest，部署用 digest 而不是 `latest`。

##### TS18 · 2.4 配置与密钥

```ts
function required(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`缺少环境变量 ${name}`);
  return value;
}

const port = Number(process.env.PORT ?? 8787);
if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new RangeError("PORT 必须是 1–65535 的整数");
}

export const config = {
  port,
  databaseUrl: required("DATABASE_URL"),
  docpilotUrl: required("DOCPILOT_URL"),
  sessionSecret: required("SESSION_SECRET"),
};
```

启动时失败优于运行时 `undefined`。示例在启动时检查端口为1–65535范围的整数，不能只用 `Number` 接受 NaN 或小数。密钥用平台 secret/环境变量注入，不进镜像、不进仓库、不进日志。不同环境用不同配置，但构建产物尽量一致。

##### TS18 · 2.5 健康检查

```ts
app.get("/health", (c) => c.json({ ok: true }));

app.get("/ready", async (c) => {
  const dbOk = await checkDatabase();
  const upstreamOk = await checkUpstream();
  return dbOk && upstreamOk
    ? c.json({ ok: true })
    : c.json({ ok: false }, 503);
});
```

`/health` 表示进程活着；`/ready` 表示能接流量（数据库/上游/迁移完成）。liveness 不应依赖外部上游，否则上游抖动会重启所有实例。

##### TS18 · 2.6 迁移与兼容发布

数据库迁移分“扩展/收缩”：

1. 加新列/新表（兼容旧代码）；
2. 双写/回填；
3. 切换读路径；
4. 旧实例退出后删旧列。

不要在发布同一刻执行破坏性迁移；回滚代码不会撤销已写数据。迁移脚本要版本化、可重复执行（幂等），并在预发环境跑过。

##### TS18 · 2.7 发布策略与回滚

- **滚动**：逐批替换，适合大多数；
- **蓝绿**：两套环境切换，回滚快，成本高；
- **金丝雀**：小流量验证指标，逐步放量；
- 回滚要能回到上一个镜像 digest + 兼容的数据库状态；准备“前滚修复”方案。

发布后检查：错误率、P95、TTFT、成本、关键业务成功率；指标异常先回滚，再定位。

##### TS18 · 2.8 当前产物与生产模板不要混用

| 项目 | 当前配套工程 | 本章生产模板 | 改造前不能声称 |
| --- | --- | --- | --- |
| 浏览器资源 | `host/index.html`、`host/app.js` | `dist/client` | Docker已包含当前宿主 |
| 服务端JS | `dist/server.js`及dist模块 | `dist/server/server.js` | 当前CMD能启动 |
| 构建命令 | tsc build + build-host | Vite client + server tsc | 同一构建脚本产出两种布局 |
| Web依赖 | Node原生`node:http` | 示例`@hono/node-server` | 当前依赖可直接跑模板 |
| 健康检查 | `/health` | `/health` + `/ready` | 当前已有依赖就绪检查 |
| 监听地址 | `127.0.0.1` | 容器需从容器外访问 | 当前端口已映射可用 |

`server.ts`只服务`/`和`/app.js`两个静态文件，并绑定127.0.0.1。Docker端口映射不能越过容器内回环地址；部署改造必须同时调整监听地址、静态产物路径和启动脚本。只把文件复制进镜像不会自动得到生产应用。

##### TS18 · 2.9 配置输入与启动失败边界

| 变量 | 当前读取者 | 当前行为 | 生产注意 |
| --- | --- | --- | --- |
| `BFF_PORT` | server入口 | 默认8787，Number转换 | 未做1–65535启动校验 |
| `DOCPILOT_URL` | buildBff | 默认本地8000 | 生产用内部服务地址 |
| `DOCPILOT_MODE` | buildBff | persistent或core | 必须与Python响应契约一致 |
| `BFF_TIMEOUT_MS` | buildBff→transport | 默认15000，forwardSearch校验正数 | NaN会到请求期失败，应启动期拒绝 |
| `OLLAMA_URL`/`OLLAMA_MODEL` | buildBff | 同时存在才配置模型 | 只配一个会被视为未配置 |
| `OLLAMA_API_KEY` | streamOllama | 作为供应商Bearer | 不进镜像/日志/前端 |
| `DEV_TENANT`/`DEV_UPSTREAM_TOKEN` | 教学authenticate | 固定demo浏览器身份 | 不得作为生产会话 |
| `DATABASE_URL`/`SESSION_SECRET` | 仅模板config | 当前server不读取 | 实现持久会话/迁移后再要求 |

启动配置应在进程接流量前验证并失败，而不是等用户请求后出现500。不同环境可注入不同值，但同一镜像 digest不变；秘密由平台secret注入，不写进Dockerfile或构建参数历史。

##### TS18 · 2.10 发布与回滚的状态矩阵

| 阶段 | 数据库状态 | 代码状态 | 回滚条件 |
| --- | --- | --- | --- |
| 扩展 | 新列可空/新表存在，旧代码不依赖 | 旧版+迁移job | 迁移失败则停止，不启动新版 |
| 双写/回填 | 新旧字段都写，校验一致性 | 新版 | 可回旧代码，旧字段仍完整 |
| 切读 | 新字段成为真相，仍保留旧写路径 | 新版 | 指标异常回旧镜像并读旧字段 |
| 收缩 | 旧实例退出、无旧读后删列 | 新版 | 通常只能前滚修复，不能恢复已删列 |

镜像回滚只恢复代码，不恢复数据库。每次发布记录commit、镜像digest、迁移版本和上一兼容digest；不能只记录可覆盖的latest tag。

做一次回滚演练时保存三项标识：运行镜像摘要、当前数据库迁移编号、读取的资料索引版本。切回旧镜像后分别验证健康、查询和引用回查。若旧应用无法读取已迁移的数据或索引，即使容器可以启动，也需要先恢复兼容的读路径。

#### TS18 · 3. 原理讲解与推导

##### TS18 · 3.1 不可变产物

同一份构建产物在测试/预发/生产运行，只换配置。不要在服务器上重新构建或改代码；“在我机器上能跑”无法复现。

##### TS18 · 3.2 数据库是发布中最难回滚的部分

代码可以切回旧镜像，数据迁移往往不可逆。先兼容、再切换、最后清理；删除列/表要等旧实例完全退出并确认无读。

##### TS18 · 3.3 验收矩阵

Capstone 不只演示成功路径，要给出：

| 维度 | 证据 |
| --- | --- |
| 功能 | 搜索/回答/引用/停止/审批主路径 |
| 失败 | 401/403/404/422/429/504 各一条 |
| 流式 | 首 token、完成、停止、断线 |
| 数据 | 重启后仍在、迁移、回滚 |
| 安全 | 跨租户 404、密钥不进前端、CSP |
| 质量 | 单测/集成/契约/E2E 结果 |
| 运维 | 日志/指标/追踪/告警截图 |
| 成本 | 一次请求 token/成本估算 |

##### TS18 · 3.4 回滚决策先看兼容性，再看新旧程度

```text
发布后指标异常
  → 失败来自代码还是迁移？
  → 当前数据库是否仍兼容上一镜像？
      是：切回上一digest，摘除/重启异常实例，复验health与主路径
      否：停止破坏性操作，前滚修复或从备份恢复，并记录数据影响
```

`/health`只证明进程响应；回滚后还要验证`/api/search`合法请求、错误码和一条关键浏览器路径。数据库已写入的新格式可能让旧代码报错，所以“镜像能启动”不是回滚成功。回滚过程本身也要有requestId/日志和固定digest记录。

##### TS18 · 浏览器里的旧页面参与了哪次发布

服务器已经切换到新版本，昨天打开的标签页仍可能按旧契约请求数据。只在刷新后的页面做冒烟测试会漏掉这个混合窗口。发布前保存一份旧请求和一个新请求，在升级与回滚两种服务上各跑一次，先确定哪一对必须兼容，再安排字段的加入与删除。

#### TS18 · 4. 示例与逐步走查

```ts
// server.ts
import { serve } from "@hono/node-server";
import app from "./app.js";
import { config } from "./config.js";

serve({ fetch: app.fetch, port: config.port }, (info) => {
  console.log(JSON.stringify({ level: "info", event: "started", port: info.port }));
});
```

部署命令示例：

```powershell
$imageTag = "docpilot-console:$(git rev-parse --short HEAD)"
docker build -t $imageTag .
docker run --rm -p 8787:8787 `
  -e DATABASE_URL=... -e DOCPILOT_URL=... -e SESSION_SECRET=... `
  $imageTag
```

逐步检查：

1. 构建用lockfile，以commit SHA作便于识别的tag；tag可被覆盖，不是镜像digest。推送后记录仓库返回的sha256内容digest，部署与回滚再引用它；
2. 启动前跑迁移（单独 job/init container），失败阻止发布；
3. `/ready` 通过后再接流量；
4. 发布后看错误率/P95/TTFT；
5. 异常回滚到上一个 digest，确认数据库兼容。

##### TS18 · 4.1 当前命令实际产出什么

| 命令 | 实际行为 | 验证点 |
| --- | --- | --- |
| `pnpm typecheck` | tsc --noEmit | 类型与导入 |
| `pnpm test` | build后运行Node测试，含真实HTTP流 | 7个测试文件退出码 |
| `pnpm build` | 编译dist并生成host/app.js | dist/server.js与宿主资源存在 |
| `pnpm serve` | 启动Node BFF，默认127.0.0.1:8787 | `/health`、`/`、`/api/search` |
| `pnpm start` | 运行离线dist/main.js | 不是Web服务，不能用于部署验收 |

当前没有`/ready`、数据库迁移或Docker镜像。步骤3中的ready是模板目标；在实现前只能用现有health和真实搜索请求记录，不能勾选生产就绪。容器化后还要验证非root、只读文件系统、秘密注入和外部可达监听。

#### TS18 · 5. 练习

本节只计三项练习：练习一是5.1的Capstone交付；练习二由5.2与5.3两个步骤组成，完成容器与兼容迁移；练习三是5.4的完整演示。保留5.2–5.4原标题作为定位锚点，不把每个步骤另算一项。

##### TS18 · 5.1 Capstone：DocPilot Console

交付一个可运行的全栈切片：

下面是完整交付目标，当前回归只覆盖其中的状态、路由与数据库切片。逐项记录“现有基线、自己实现、真实环境验证”，不把整张目标表勾成已完成。Vitest迁移可选，已有Node测试可以继续使用；关键是保留相同失败案例。

- 登录/登出，HttpOnly 会话；
- 搜索制度，显示来源、版本、有效期；
- 提问，SSE 流式回答，引用可打开；
- 停止/失败保留部分文本；
- 一次写操作走审批，幂等执行；
- 重启后资料/会话/审批仍在；
- 测试：单测/集成/契约（Node或Vitest）+ Playwright主路径；
- 观测：requestId、错误率、P95、TTFT、成本；
- 部署：Docker/环境变量/迁移/回滚说明。

**演示脚本（5 分钟）：**

1. 未登录访问受保护页 → 401/跳转；
2. 登录，搜索“预付款”，打开引用；
3. 提问，展示流式、引用、停止；
4. 制造一次 504/断流，展示保留部分内容和重试；
5. 审批一次写操作，重复提交不重复执行；
6. 重启服务，查询仍在；
7. 展示测试/指标/成本面板；
8. 说明已知限制和下一步。

**验收原则：** 每个“完成”都要有命令、输出、失败案例和限制；不要用框架名代替证据。

##### TS18 · 5.2 跟写

**练习二，第一步：** 写多阶段 Dockerfile 和 `.dockerignore`。先按2.8改造产物布局和监听地址，再构建镜像并以非 root 运行；用 `/health` 做容器健康检查，`/ready`只有在实现依赖检查后才加入。记录镜像digest，不用latest作为验收证据。

##### TS18 · 5.3 改造

**练习二，第二步：** 设计一次兼容迁移：给 `documents` 加 `checksum` 列，双写/回填/切换读/旧实例退出后再删旧逻辑。分别写前进与回滚命令，并说明哪一步之后不能再回旧镜像。把第二步的迁移版本与第一步的digest放进同一发布记录。

##### TS18 · 5.4 独立

**练习三：** 按验收矩阵做一次完整演示，录屏/截图/命令记录；请另一人按 README 从干净环境启动，记录卡点。演示必须使用练习二记录的固定digest和迁移版本，并实际执行一次兼容回滚，不能只口头说明。

#### TS18 · 6. 验收与自测

先检查主路径，再检查边界，最后检查交付。每一步同时记录操作、预期和证据；没有实现的端点不能填“通过”。

| 操作 | 预期 | 证据 |
| --- | --- | --- |
| 登录后搜索、打开来源 | 结果/版本/引文可见 | 请求响应、requestId、浏览器截图 |
| 流式提问后停止 | 已收文本保留，状态stopped | SSE事件、页面状态、runner/服务日志 |
| 制造504或上游断流 | error可见，不伪装done；可按策略重试 | 错误码/事件与时间线 |
| 提交一次审批并重复提交 | 仅一次副作用，第二次有明确状态 | 动作账本、数据库行、供应商调用数 |
| 未登录/跨租户/坏输入 | 401/404/422，响应不泄露 | 集成测试与真实请求 |
| 429/504 | 用户可理解，日志有分类 | 状态码、错误体、requestId |
| 干净库与已有库各跑迁移 | 都到同一schema版本 | 迁移命令、版本、退出码 |
| 重启后查资料/会话/审批 | 仍存在；过期会话仍拒绝 | 重开存储后的查询/请求 |
| 切回上一digest | 代码恢复且数据库兼容，主路径复验 | digest、迁移版本、回滚记录 |

最后确认回滚命令引用固定镜像 digest，且数据库处于兼容状态。配套测试通过只证明已覆盖的切片，不替代真实模型、浏览器 E2E、Docker运行或正式安全验收；表中未执行项保持“待验证”。

#### TS18 · 7. 面试问答与参考回答

**问：为什么部署要用不可变镜像？**

保证测试/预发/生产运行同一份产物，只换配置；避免服务器现场构建导致“我机器上能跑”。回滚也只需切回上一个 digest。

**问：数据库迁移怎样支持回滚？**

用扩展/收缩：先加兼容结构、双写/回填、切读、旧实例退出后再删。代码可回滚，数据迁移通常不可逆；破坏性变更要分多次发布。

**问：健康检查和就绪检查有什么区别？**

health/liveness 表示进程活着，失败可重启；ready 表示能接流量（依赖/迁移就绪），失败只摘流量，不重启。liveness 不应依赖外部上游。

#### TS18 · 8. 本章小结与参考

##### TS18 · 8.1 一页知识地图

**本章主问题：** 怎样把“本机能跑”变成可复现构建、兼容迁移、可回滚发布和能被逐项验收的 Capstone？

**一条主线：**

```text
锁文件构建 + 启动时配置校验
→ 迁移/健康检查/发布
→ 固定 digest + 验收矩阵与回滚方案
```

**三个关键词：** 不可变产物、兼容迁移、验收矩阵。同一digest跨环境，扩展/收缩保护回滚，逐项证据区分已实现与待验证。

**最容易错：**
- 把当前dist/host直接套进dist/client/server模板；忽略127.0.0.1容器监听。
- 用latest/服务器现场构建；缺配置到请求期才500，密钥进镜像或日志。
- 发布同刻删列，或只回滚代码不检查数据库兼容；把health当ready。
- 用`pnpm start`代替serve；Capstone只展示成功路径或把模板目标勾成完成。

**与前后章：** 第17章提供requestId、TTFT、成本和风险检查；附录A把发布与回滚决策讲成可追问的工程答案。

**学完应能：** 说明当前产物/模板差异，记录构建→迁移→健康→发布→回滚；用三项练习和验收矩阵交付可复现证据。

##### TS18 · 8.2 参考与后续学习

参考：[Docker multi-stage](https://docs.docker.com/build/building/multi-stage/)、[The Twelve-Factor App](https://12factor.net/)、[Kubernetes probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)。

<!-- lesson-end -->

<!-- /course-capstones -->

</details>
