# 26 Docker部署

> 后端、数据库与部署　·　主课　·　本课焦点：说明如何从空机器启动服务　·　含验收约 2 小时

## 引子 · 只改一行提示语，为什么又下载了一遍依赖？

如果先复制整个项目再安装依赖，提示语文件一变，后面的安装步骤也可能失去缓存。

**学到什么程度**　能判断环境、数据和网络各自的边界。镜像仓库与发布平台按需选。

## 第 1 步 · 先分清构建时和启动时

### 镜像 vs 容器

- **镜像（Image）**：只读模板。"菜谱 + 食材"。
- **容器（Container）**：镜像运行起来的实例。"做出来的那盘菜"。
- 一镜多容器：从同一镜像可启 N 个容器，互不影响。

镜像是分层的：每条 Dockerfile 指令产生一层。多个镜像可共享底层（Linux base），所以拉镜像比看起来快。

**镜像里的 Python 环境**：主仓库锁定 Python 3.12 与 requirements。Dockerfile 无论用 `pip install -r requirements.txt` 还是 `uv sync --frozen`，都要先复制依赖清单安装依赖、再复制业务代码，利用镜像层缓存。务必写 `.dockerignore` 排除 `.venv`、`.env` 和 `.git`：本机 Windows 的 `.venv` 打进 Linux 镜像会直接跑不起来，`.env` 打进去则会把密钥永久留在镜像层里。

把“安装依赖”和“读一份制度文件”写到两个时间点。一次构建可以启动许多容器，哪一步应该随每次部署而变化？

### Dockerfile 全语法

```dockerfile
FROM python:3.12-slim AS base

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

### 多阶段构建（必学）

构建期 vs 运行期分离，把编译产物拷出来，丢掉编译器：

多阶段构建让 Stage 1 装编译器（如 `libpq-dev`）和全部依赖，Stage 2 只拷 `.venv` 或 `dist` 等运行产物，镜像才能从约 600MB 瘦到 150MB。先 `COPY pyproject.toml uv.lock` 再装依赖、最后拷业务代码是为了吃层缓存（改代码不重装依赖）。Node 示例 Stage 2 若整个拷 `node_modules` 会带进 devDependencies，严格瘦身需先裁剪生产依赖。

```dockerfile
# ----- Stage 1: 构建 -----
FROM python:3.12-slim AS builder

ENV UV_LINK_MODE=copy
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# ----- Stage 2: 运行 -----
FROM python:3.12-slim AS runtime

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

## 第 2 步 · 改一个文件，沿着构建步骤往后找

画两种顺序。第一种先复制整个项目再安装，第二种先复制依赖清单、安装，再复制源码。把提示语写在源码里，圈出两种顺序中最早能看到变化的步骤。它之前的步骤才有机会直接复用。

### 案例推演 · 先预测结果，再看演示

先复制依赖清单和锁文件，按锁文件安装第三方包，再复制业务源码。连续构建两次，第二次只改提示语，观察安装步骤是否命中缓存。若安装项目本身还需要源码，把那一步放到复制源码之后。

### .dockerignore 必写

`.dockerignore` 最关键的两项是 `.venv` 和 `node_modules`：它们是在 Windows/macOS 宿主机上装的，若被 `COPY . .` 覆盖进 Linux 镜像，会顶掉容器里装好的 Linux 二进制依赖，启动时报 `Exec format error`。排除 `.git` 减小构建上下文传输体积，排除 `.env` 防本地密码被打进镜像层。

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

### 缓存层优化

Docker 按指令缓存：上面没变的层复用，下面失效。**把变得最少的放上面**：

1. base image
2. 系统 apt 安装
3. 依赖清单拷贝 + 安装
4. 代码拷贝
5. 启动命令

99% 改代码不会让前 3 步重跑，构建几秒搞定。

再做一次对照，只修改依赖清单。这次安装步骤应该重新执行。若两次改动总会触发相同工作，检查第一次 COPY 带进了哪些文件。

## 第 3 步 · 镜像没有变化，文件为何消失了

### Volumes / Networks / Env / Secrets

- **Volumes**：数据持久化（PG 数据、上传文件）。命名卷比 bind mount 更可控。
- **Networks**：默认 compose 建一个，服务之间用服务名互通（`http://api:8000`）。
- **Env**：`env_file:` 指 `.env`，**永远不要**把 `.env` 提交到 git。`.env.example` 留模板。
- **Secrets**：生产用 `docker secret` 或平台级（Fly secrets / GH Actions secrets），不要写在 compose 里。

### 原理推演 · 镜像里有文件，挂载后为什么看不见？

假设构建时把示例制度复制到 `/app/data`。运行时把宿主机一个空目录绑定挂载到同一路径，进程看到的就是这个空目录。去掉挂载重建容器，镜像里的文件又可见。把只读样例、可更新的数据和临时输出分开设路径，才能明确哪些内容要随镜像升级，哪些要随部署保留。

## 第 4 步 · 从容器里能访问，宿主机呢

### docker compose（多服务编排）

`compose.yml`：

Compose 给服务建了内部网络，容器之间用**服务名**互访：api 连数据库主机名写 `db`，写 `localhost` 会连到 api 容器自己。`ports: ["8000:8000"]` 冒号前是宿主机端口；只本机练习写 `"127.0.0.1:8000:8000"` 避免暴露局域网。`depends_on` 配 `condition: service_healthy` 等数据库就绪再启 api。`down` 保留数据卷，`down -v` 连库数据一起删。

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

区分应用在容器内监听的地址与宿主机发布的端口。只供本机练习时，将宿主机端口绑定到 127.0.0.1。用同一条查询分别验证启动、访问和重启后的数据。

### 反向代理：Nginx vs Caddy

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

### 实战：把 Conduit + 聊天后端部署上线

主线并未构建 Conduit；本实战的默认对象是你前面完成的 helpdesk 工单服务（`examples/helpdesk.py`）与 WebSocket/SSE 聊天后端，下面里程碑原样适用。只有你额外做过 Conduit 时才部署它。

里程碑：
1. `docker compose up -d` 本地一键起 api + worker + db + redis + caddy
2. 写好 `.dockerignore`，镜像 ≤ 200MB
3. GitHub Actions：push main → 跑测试 → 构建推 ghcr → 部署 Fly
4. Fly 上配置 secrets，挂 PG，加自定义域名 + HTTPS
5. 浏览器打开 https://api.<你域名>/docs 能用
6. UptimeRobot 加监控，故意停一下 Fly machine 看告警

<details>
<summary>按需展开 · CI/CD：GitHub Actions</summary>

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
        with: { python-version: "3.12" }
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

</details>

<details>
<summary>按需展开 · 部署到 Fly.io（实战）</summary>

```bash
# macOS / Linux（Homebrew）
brew install flyctl
```

Windows 在 PowerShell 里安装：

```powershell
iwr https://fly.io/install.ps1 -useb | iex
```

装好后两个平台执行同样的命令：

```bash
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

</details>

<details>
<summary>按需展开 · 蓝绿 / 金丝雀（概念）</summary>

- **蓝绿**：两套环境（蓝旧 / 绿新），切流量瞬时；要双倍资源
- **金丝雀**：先把 5% 流量打给新版本，盯指标 → 50% → 100%

云平台多内置（Fly machines、AWS CodeDeploy、Argo Rollouts）。新手上线知道有这玩意，先用平台默认滚动更新即可。

</details>

<details>
<summary>按需展开 · 监控与告警</summary>

- **可用性**：UptimeRobot / Better Stack 每分钟探活
- **错误率**：Sentry（第 23 课）
- **指标**：Prometheus + Grafana（Fly 内置 metrics）
- **日志**：Loki / Better Stack
- **告警**：Slack / 邮件 / 飞书 webhook

入门最少装两个：UptimeRobot（免费）+ Sentry（已学）。

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 部署平台对比（用到再查）</summary>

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

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 类比：**集装箱**。古代船运每家货物形状不同，装卸要重新摆放，又慢又乱。集装箱标准化之后，码头机器一抓一放——管它是袜子还是冰箱。Docker 就是软件的集装箱：你的应用 + 依赖 + 系统库都打成一个标准包，谁的机器都能跑。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么改一行代码会让依赖重新安装**

调整 Dockerfile 指令顺序，让"只改业务代码"时依赖层仍然命中缓存。

**自测 2 · 容器里的数据为什么丢了**

为什么 compose down 之后数据库数据还在或不在，取决于什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么改一行代码会让依赖重新安装**

- 直觉：镜像按层缓存，某层变了，它和它之后的所有层都失效；COPY 源码放在装依赖之前，每次改代码都会重装依赖。
- 卡点：没有先 COPY 依赖清单再安装；COPY . 把无关文件也带进构建上下文。

**2. 容器里的数据为什么丢了**

- 直觉：容器可写层随容器删除而消失；需要持久化的数据放 volume，配置放环境变量或 secret。
- 卡点：把数据库文件写在容器里；把密钥打进镜像。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 容器镜像分层缓存：把依赖声明（`pyproject.toml`/`requirements.txt`）放前面、源码放后面，先装依赖再复制源码提高缓存命中；用多阶段构建减小镜像、固定基础镜像版本/摘要、以非 root 用户运行。
- 配置与密钥通过环境变量/Secret 注入，不写进镜像与仓库；`docker compose` 编排 API + 数据库 + Redis 时用健康检查（`depends_on: condition: service_healthy`）与持久化卷，优雅关闭处理 SIGTERM。
- 容器安全：绝不把 `/var/run/docker.sock` 挂载进业务容器（等于给容器宿主机 root 权限）；限制容器权限与网络出站；生产数据库迁移与应用启动分离，避免多副本同时跑迁移。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课 Checklist**

- [ ] 写过多阶段 Dockerfile（API 镜像 ≤ 200MB）
- [ ] `.dockerignore` 完整
- [ ] compose 起 5 个服务一键跑通
- [ ] Caddy 自动 HTTPS
- [ ] GitHub Actions 跑通 test → build → deploy
- [ ] Fly.io 部署成功，自定义域名 HTTPS 可访问
- [ ] WebSocket 在线上能正常连
- [ ] Sentry / UptimeRobot 告警链路打通
- [ ] 写一份 README，新人 5 分钟能跑起本地环境

</details>

## 本课验收

为只读服务写 Dockerfile，固定 Python 3.12，容器内监听 0.0.0.0，宿主端口只映射到本机。说明依赖层为什么放在复制业务代码前。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

示例入口为 `app:app` 时，镜像用 `FROM python:3.12-slim`，容器内执行 `python -m uvicorn app:app --host 0.0.0.0 --port 8000`。运行时用 `docker run --rm -p 127.0.0.1:8000:8000 my-helpdesk`，再从宿主机访问本地端口。

</details>

---

原作者 Karovia · [W08-Docker部署](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W08-Docker%E9%83%A8%E7%BD%B2.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./25-Node与Hono.md)　·　[主线目录](./index.md)　·　[下一课 · 27 K8s与监控 →](./27-K8s与监控.md)
