# 20 FastAPI入门

> 后端、数据库与部署　·　主课　·　本课焦点：跑通真实的只读接口　·　含验收约 3 小时

## 引子 · 问题只有三个空格，要让模型回答吗？

一次请求从 HTTP 报文变成 Python 对象，中间有一个成本很低的拦截点。先让空问题在这里停住。

**学到什么程度**　能按请求解释校验、依赖创建与清理。首轮不用研究框架的路由匹配源码。

## 第 1 步 · 让一次请求真的进到函数里

**实验边界**　配套应用已实现 `POST /ask`。在终端启动服务后，在浏览器访问 `http://127.0.0.1:8000/docs`。创建工单、登录和健康检查是要自己增加的项目功能。原课的 Conduit 示例另用一套数据模型，可用同样的接口设计方法练习。

### 安装与第一个 API

用主线第 02、14 课学过的 `uv`：

```bash
uv init blog-api && cd blog-api
uv add fastapi "uvicorn[standard]" pydantic-settings
```

`main.py`：

```python
from fastapi import FastAPI

app = FastAPI(title="Blog API", version="0.1.0")

@app.get("/")
def root():
    return {"hello": "world"}
```

跑起来：

```bash
uv run uvicorn main:app --reload
```

打开 http://127.0.0.1:8000 看到 JSON，打开 /docs 看到交互文档。一行注解都没写，OpenAPI 就有了——这就是"类型驱动"的力量。

### 路径参数 / 查询参数 / 请求体

```python
from fastapi import FastAPI, Query, Path
from pydantic import BaseModel, Field

app = FastAPI()

class ArticleIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str
    tags: list[str] = []

class ArticleOut(ArticleIn):
    id: int

@app.get("/articles/{article_id}")
def get_article(
    article_id: int = Path(ge=1),                   # 路径参数 + 校验
    include_comments: bool = Query(False),          # 查询参数
):
    return {"id": article_id, "title": "Hello", "body": "...", "tags": []}

@app.post("/articles", response_model=ArticleOut, status_code=201)
def create_article(payload: ArticleIn):             # 请求体（自动 422）
    return {"id": 1, **payload.model_dump()}
```

记住三条铁律：
1. 类型是 `int / float / bool / str / Enum / UUID / datetime` 等基础类型 → 路径或查询参数
2. 类型是 Pydantic `BaseModel` → 请求体
3. `response_model` 永远写上，它才是真正"出门检查"

客户端传来的是一段 JSON。路由匹配决定找谁处理，参数声明告诉框架从哪里取值。先只观察处理函数有没有被调用。

<details>
<summary>按需展开 · 为什么是 FastAPI</summary>

- **异步原生**：基于 ASGI（Starlette），单进程并发上万连接
- **类型即合约**：Pydantic 模型一处定义，三处复用（校验 / 文档 / 序列化）
- **自动 OpenAPI**：访问 `/docs` 直接交互式调试
- **依赖注入**：清晰的可测试架构
- **生态**：SQLModel / SQLAlchemy / Tortoise / Beanie 任选

直接对比 Flask：Flask 你要自己写 Marshmallow / apispec / pytest fixtures，FastAPI 全部内置。

</details>

## 第 2 步 · 为什么长度大于零也要拒绝

### 案例推演 · 先预测结果，再看演示

只设最短长度为 1，三个空格也够长。先去除首尾空白，再检查长度，合法输入才交给查询函数。给查询函数装一个计数器，连续送入空白和 `" VPN "`，期望只调用一次，收到的内容是 VPN。

下面把模型调用缩成列表追加，完全在内存中模拟两次请求。先把 `str_strip_whitespace=True` 改成 False 试一次，再恢复它。
```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI()
seen = []

class Ask(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1)

@app.post("/ask")
def ask(data: Ask):
    seen.append(data.question)
    return {"received": data.question}

with TestClient(app) as client:
    for q in ["   ", " VPN "]:
        print(client.post("/ask", json={"question": q}).status_code)
assert seen == ["VPN"]
```
先关闭清洗时两次都是 200，最后的断言应失败，因为 `seen` 多了一条空白记录。恢复清洗并从头运行，应依次看到 422 和 200，`seen` 只剩 `["VPN"]`。这里只验证路由内的操作，不能由此推断其他依赖都没执行。

### Pydantic v2 关键技巧

校验顺序是先跑 `EmailStr`、`min_length=8` 再进 `@field_validator`；validator 里抛 `ValueError` 会被 Pydantic 包成校验错误（FastAPI 返回 422），且末尾必须 `return v`——漏写会返回 None 把合法输入变成 None！`UserCreate` 收密码、`UserOut` 只含公开字段，拆成两个模型从结构上杜绝把密码哈希序列化返回前端。

```python
from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
from datetime import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("password must contain a digit")
        return v

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # 可从 ORM 对象转

    id: int
    email: EmailStr
    created_at: datetime
```

`from_attributes=True`（旧名 `orm_mode`）让你能 `UserOut.model_validate(user_orm_obj)` 直接转换 SQLAlchemy 对象。

## 第 3 步 · 把列表换成数据库，出错时谁归还连接

### 依赖注入

**Depends 是 FastAPI 的灵魂**。它做四件事：

- 把"如何获得一个东西"和"如何用它"分开
- 自动在文档里展示出来（如 OAuth2、Header 校验）
- 自动 cache 同一请求中重复依赖
- 测试时可一行替换（`app.dependency_overrides`）

```python
from fastapi import Depends, Header, HTTPException

def get_db():
    db = SessionLocal()
    try:
        yield db          # yield 之前是"建立"，之后是"清理"
    finally:
        db.close()

def get_current_user(token: str = Header(alias="Authorization"), db = Depends(get_db)):
    user = decode_and_lookup(token, db)
    if not user:
        raise HTTPException(401)
    return user

def require_admin(user = Depends(get_current_user)):
    if not user.is_admin:
        raise HTTPException(403)
    return user

@router.delete("/articles/{id}")
def delete_article(id: int, _: None = Depends(require_admin)):
    ...
```

观察：`require_admin` 嵌套依赖了 `get_current_user`，后者又嵌套了 `get_db`。FastAPI 会按拓扑顺序执行，并把同一请求的 `get_db` 共享。

### 原理推演 · 同一个查询服务能共用，数据库会话也能共用吗？

把依赖分成两类。进程启动时可以建立可并发复用的连接池，每个请求再从池中取得独立的工作会话。甲的事务回滚不应让乙失去未提交的修改。用含 yield 和 finally 的依赖表达借出与归还，测试时让业务函数主动抛错，核对连接是否仍归还。事务是否提交是另一项明确的业务决定。

### lifespan：启动 / 关闭

`lifespan` 里 `yield` 前的代码在接请求前跑一次，适合把 Redis 连接池挂到 `app.state` 上（路由里用 `request.app.state.redis` 取）；`yield` 后的清理等服务处理完在途请求才执行。建议写成 `try: yield finally: ...` 保证关机异常时也释放连接。若 yield 前抛错，应用直接启动失败退出，不会带病接流量。

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动：连数据库、连 Redis、预热模型
    app.state.redis = await create_redis_pool()
    yield
    # 关闭：优雅释放
    await app.state.redis.close()

app = FastAPI(lifespan=lifespan)
```

### 模块化：APIRouter + 项目结构

参考社区 [`fastapi-best-practices`](https://github.com/zhanymkanov/fastapi-best-practices)：

```
blog/
├── main.py
├── core/
│   ├── config.py          # pydantic-settings
│   ├── db.py              # 数据库连接
│   └── security.py
├── modules/
│   ├── users/
│   │   ├── router.py      # 路由
│   │   ├── schemas.py     # Pydantic
│   │   ├── service.py     # 业务
│   │   └── models.py      # ORM
│   └── articles/
│       └── ...
└── tests/
```

`modules/users/router.py`：

```python
from fastapi import APIRouter, Depends
from .schemas import UserOut, UserCreate
from .service import UserService, get_user_service

router = APIRouter(prefix="/users", tags=["users"])

@router.post("", response_model=UserOut, status_code=201)
async def create(payload: UserCreate, svc: UserService = Depends(get_user_service)):
    return await svc.create(payload)
```

`main.py`：

```python
from fastapi import FastAPI
from modules.users.router import router as users_router
from modules.articles.router import router as articles_router

app = FastAPI()
app.include_router(users_router, prefix="/api")
app.include_router(articles_router, prefix="/api")
```

## 第 4 步 · 给调用方一个可判断的结果

### 全局异常处理

```python
from fastapi import Request
from fastapi.responses import JSONResponse

class BizError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        self.code, self.message, self.status = code, message, status

@app.exception_handler(BizError)
async def biz_error_handler(req: Request, exc: BizError):
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"code": exc.code, "message": exc.message}},
    )
```

业务里直接 `raise BizError("EMAIL_TAKEN", "邮箱已注册", 409)`，前端拿到统一结构。

刚才的小程序只返回 `received`，不能拿它做课末的引用检查。现在切换到仓库服务的 `/ask`。依次发送空白、VPN 申请入口、VPN 报销标准。后两次都能成功处理，一个有引用，一个缺证据。要区分它们，除了 HTTP 状态码还要查看响应体中的 status。

### 中间件

中间件像洋葱：后 `add_middleware` 加的在最外层先执行。CORS 最大坑是同时开 `allow_credentials=True` 和 `allow_origins=["*"]`——浏览器规范直接拒绝这个组合，必须像代码里列明确域名。自定义中间件在 `call_next` 前后包住路由：把 `X-Request-ID` 写回响应头、用 `X-Process-Time` 记录耗时，查线上日志时按这个 ID 一串就能定位整条请求链。

```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourapp.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

自定义中间件（请求 ID + 耗时）：

```python
import time, uuid
from starlette.middleware.base import BaseHTTPMiddleware

class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        rid = request.headers.get("X-Request-ID", uuid.uuid4().hex)
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.3f}"
        return response

app.add_middleware(RequestIDMiddleware)
```

### 后台任务

```python
from fastapi import BackgroundTasks

def send_welcome_email(email: str):
    ...  # 真正发邮件，可能耗时

@router.post("/users")
def register(payload: UserCreate, bg: BackgroundTasks, svc=Depends(get_user_service)):
    user = svc.create(payload)
    bg.add_task(send_welcome_email, user.email)   # 响应返回后才执行
    return user
```

注意：BackgroundTasks 是**同进程**任务，崩了就没。要可靠投递走 第 23 课 的任务队列。

<details>
<summary>按需展开 · 实战：CRUD（用户 / 文章 / 评论）</summary>

最小可用 SQLite + SQLModel：

```bash
uv add sqlmodel
```

```python
# core/db.py
from sqlmodel import SQLModel, create_engine, Session

engine = create_engine("sqlite:///app.db")

def init_db(): SQLModel.metadata.create_all(engine)
def get_session():
    with Session(engine) as s: yield s
```

```python
# modules/articles/models.py
from sqlmodel import SQLModel, Field
from datetime import datetime

class Article(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    body: str
    author_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

```python
# modules/articles/router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from core.db import get_session
from .models import Article
from .schemas import ArticleIn, ArticleOut

router = APIRouter(prefix="/articles", tags=["articles"])

@router.get("", response_model=list[ArticleOut])
def list_articles(skip: int = 0, limit: int = 20, db: Session = Depends(get_session)):
    return db.exec(select(Article).offset(skip).limit(limit)).all()

@router.post("", response_model=ArticleOut, status_code=201)
def create(payload: ArticleIn, db: Session = Depends(get_session), me=Depends(get_current_user)):
    article = Article(**payload.model_dump(), author_id=me.id)
    db.add(article); db.commit(); db.refresh(article)
    return article

@router.get("/{id}", response_model=ArticleOut)
def get(id: int, db: Session = Depends(get_session)):
    a = db.get(Article, id)
    if not a: raise HTTPException(404)
    return a

@router.put("/{id}", response_model=ArticleOut)
def update(id: int, payload: ArticleIn, db: Session = Depends(get_session), me=Depends(get_current_user)):
    a = db.get(Article, id)
    if not a: raise HTTPException(404)
    if a.author_id != me.id: raise HTTPException(403)
    for k, v in payload.model_dump().items(): setattr(a, k, v)
    db.add(a); db.commit(); db.refresh(a)
    return a

@router.delete("/{id}", status_code=204)
def delete(id: int, db: Session = Depends(get_session), me=Depends(get_current_user)):
    a = db.get(Article, id)
    if not a: raise HTTPException(404)
    if a.author_id != me.id: raise HTTPException(403)
    db.delete(a); db.commit()
```

文章 + 评论 + 用户三表自己照着扩。

打开 /docs，逐个端点点 Try it out 跑通。本文的认证依赖用 `Header` 声明 Authorization，Swagger UI 会在对应端点的参数区给出该请求头输入框，填入 token 即可；由于没有注册 OAuth2 安全方案，页面上不会出现全局 Authorize 按钮。

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 配套实验 · 企业 IT 服务台实验

一家虚构企业有四条公开制度，一条仅乙部门可见的公告，一条已废止的旧规。让员工查到正确的原文，证据不足时明确说不知道。需要办事时，先生成草稿，再由有权限的人确认。

#### 在本机跑起来

在已下载的 [项目代码](https://github.com/borderf/python-agent-lab) 根目录激活 Python 3.12 环境。实验无需云端密钥。如果配置过本地模型，在当前 PowerShell 执行 `$env:HELPDESK_MODEL=""`，先使用离线规则。

```powershell
python -m pip install -r requirements.txt
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m uvicorn examples.helpdesk:app --host 127.0.0.1 --port 8000
```

打开 [本机接口调试页](http://127.0.0.1:8000/docs)，展开 POST /ask，点 Try it out，输入 `{"question":"VPN 申请入口"}`，执行后应看到 `quote`、`F2` 和申请原文。改为 `VPN 报销标准` 应返回 `unknown`。用 Ctrl+C 停掉服务。

#### 哪些已经能跑

本课先完成 `/ask` 验证。下表后两项会在 Agent 阶段动手，想预览时可在停止服务后运行下面的命令。

```powershell
python -m pip install -r requirements-agent.txt
python -m examples.approval_lab
python -m examples.mcp_lab
python -m unittest discover -s tests -v
```

最后一条命令应以 `OK` 结束。若显示 `skipped`，检查跳过原因和安装依赖所用的解释器。MCP 测试会启动本地 Python 子进程。LangGraph 演示使用临时 SQLite 文件，结束后自动清理。

| 文件 | 实现范围 | 动手改一个条件 |
| --- | --- | --- |
| `examples/retrieval_lab.py` | 字面检索、手工向量或可选本地嵌入、RRF | 加入没见过的说法 |
| `examples/helpdesk.py` | 只读 FastAPI、规则选文或本地模型选文 | 复现误答并分组评测 |
| `examples/approval_lab.py` | 独立的 LangGraph 审批与模拟工单回执 | 重启和重复提交 |
| `examples/mcp_lab.py` | 本地标准输入输出，只读工具 | 验证兼容性 |

#### 自己完成的毕业项目

沿用制度导入器的数据，先写只读查询，再做提问界面。服务端从登录态确定身份，问答只读，另一个接口保存待确认工单，人工确认时重验权限、写入并返回可查询的单号。保留回放测试。

配套代码没有接入公司身份系统、真实工单平台或生产向量库。`/ask` 不会创建工单。当前先验证查询，毕业演示时再补齐身份校验、审批与重复提交的记录。

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 类比：FastAPI 像"会自动给文件夹生成索引"的图书管理员。你只要把书（路由）放上架并贴上标签（Pydantic 类型），它就替你写好"目录"（OpenAPI 文档）、"借阅卡"（请求校验）、"归还单"（响应序列化）。

</details>

## 项目练习 · V0.1 项目初始化、目录、配置、日志、测试

**给下一阶段留一个可替换的接口。** 跑通健康检查后，用固定数据给 `POST /api/ask` 写两个响应样本。问申请入口返回 `status=answered` 和来源编号，问报销返回 `status=insufficient`、空来源。状态名是项目约定，前后端要用同一份样本。第 24 课把它们写进测试，第 38 课用同一份 JSON 校验页面，第 47 课试着分段发送正文。到第 53 课再替换答案生成函数。

- **目标**：一个能跑、能测、能配置的最小 Python 服务骨架。
- **不变量**：密钥不进代码库；配置来自环境变量；日志不打印密钥/PII；测试不依赖外网。
- **目录建议**：`app/`（API）、`rag/`（解析/检索）、`agent/`、`evaluation/`、`tests/`、`migrations/`；`pyproject.toml` 声明依赖和 Python 版本范围，使用 uv 时提交 `uv.lock` 固定解析结果。
- **实现**：FastAPI `/health`；`Settings`（pydantic-settings）读取 `.env`；JSON 结构化日志含 `request_id`；`pytest`/`unittest` 一个健康检查测试；`.env.example`。
- **验收**：`python -m unittest discover -s tests -v` 通过；`GET /health` 返回 `{"status":"ok"}`；日志含 request_id；密钥不出现在日志。
- **故障分析**：启动时报配置缺失——区分“未设置”与“空字符串”；不要在 import 时连接数据库/模型。
- **练习**：加一个请求耗时中间件，记录 p95 所需的原始延迟日志。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 依赖注入在解决什么**

为什么测试里用 dependency_overrides 能换掉真实数据库依赖？

**自测 2 · async def 路由里用同步阻塞调用会怎样**

如果必须用同步库，路由应该写成 def 还是 async def，为什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 依赖注入在解决什么**

- 直觉：路由只声明"我需要什么"（数据库会话、当前用户、配置），由框架负责创建、复用和清理，方便替换与测试。
- 卡点：把依赖写成全局变量，测试时无法替换；带 yield 的依赖在请求结束后才清理。

**2. async def 路由里用同步阻塞调用会怎样**

- 直觉：async 路由跑在事件循环线程上，阻塞调用会卡住所有请求；同步路由 def 会被框架放到线程池执行。
- 卡点：用同步数据库驱动却写成 async def；两种驱动混用。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- FastAPI 的依赖注入（`Depends`）是认证与租户隔离的天然位置：从 token/会话解析出 principal 后注入路由函数，业务函数永远不接收前端传来的 `tenant_id`/`user_id` 作为权限依据。
- Pydantic 请求/响应模型定义边界契约：`extra='forbid'` 防越权字段、`response_model` 过滤内部字段防泄露；同步路由函数里不能直接调阻塞库（用 `def` 让 FastAPI 放线程池，或全链路 `async` 且用异步客户端）。
- 异常处理要分层：请求校验由 FastAPI 自动 422；业务冲突返回 409；未捕获异常统一 500 且响应不泄露堆栈；日志记录 trace_id 与错误分类，不记录密码/完整隐私文本。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课 Checklist**

- [ ] 能默写最小 FastAPI 应用
- [ ] 路径参数 / 查询参数 / 请求体三种参数熟练
- [ ] Pydantic v2 校验、`response_model`、`from_attributes` 都用过
- [ ] 项目按 modules 拆分，至少 3 个模块
- [ ] Depends 嵌套至少 3 层（db → user → admin）
- [ ] CORS、GZip、自定义中间件各一个
- [ ] 全局异常处理输出统一结构
- [ ] BackgroundTasks 发了一封"邮件"（先 print 即可）
- [ ] CRUD 三资源全部跑通，/docs 可交互测试

</details>

## 本课验收

在 `/docs` 提交 `{"question":"VPN 申请入口"}`，预期引用 F2。再加一个 `tenant` 字段，预期 422。分清示例的 `/ask` 和待开发的项目接口。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

把这段保存到仓库根目录的 `check_ask.py`，执行 `python check_ask.py`。测试客户端直接调用应用，不用占用端口。

```python
from unittest.mock import patch
from fastapi.testclient import TestClient
from examples.helpdesk import app

with patch.dict("os.environ", {"HELPDESK_MODEL": ""}), TestClient(app) as client:
    body = {"question": "VPN 申请入口"}
    ok = client.post("/ask", json=body)
    assert ok.status_code == 200 and ok.json()["source"] == "F2"
    extra = client.post("/ask", json={**body, "tenant": "org-b"})
    assert extra.status_code == 422
    assert extra.json()["detail"][0]["loc"][-1] == "tenant"
    missing = client.post("/ask", json={"question": "VPN 报销标准"})
    assert missing.status_code == 200 and missing.json()["status"] == "unknown"
    print("有依据、非法字段和证据不足都符合预期")
```

第二个请求在字段校验时已被拦截。第三个请求有效，服务端明确给出“缺依据”的业务结果。把两个都统计为请求失败，就无法判断该修调用方还是补制度资料。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_helpdesk.HelpdeskTest.test_api -v
```

---

原作者 Karovia · [W02-FastAPI入门](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W02-FastAPI%E5%85%A5%E9%97%A8.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./19-ORM与迁移.md)　·　[主线目录](./index.md)　·　[下一课 · 21 认证授权 →](./21-认证授权.md)
