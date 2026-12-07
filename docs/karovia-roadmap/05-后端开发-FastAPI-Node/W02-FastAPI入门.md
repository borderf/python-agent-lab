# W02 · FastAPI 入门：用类型把 API 写"自动"

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W02-FastAPI%E5%85%A5%E9%97%A8.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

> 类比：FastAPI 像"会自动给文件夹生成索引"的图书管理员。你只要把书（路由）放上架并贴上标签（Pydantic 类型），它就替你写好"目录"（OpenAPI 文档）、"借阅卡"（请求校验）、"归还单"（响应序列化）。

## 原理主线（先读这里）

本章 6 个原理深挖按 3 个阶段递进：先看请求怎样进入函数（签名与校验），再看请求经过哪些层（依赖与中间件），最后看应用与资源的生命周期（后台任务、lifespan）。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 请求入口 | 函数签名凭什么成为合约，Pydantic 在哪里拦截坏数据？ | [签名即合约：参数解析、校验与响应过滤](#原理深挖-1--签名即合约参数解析校验与响应过滤) → [Pydantic：构造即校验与类型转换的边界](#原理深挖-2--pydantic构造即校验与类型转换的边界) |
| 2 请求流水线 | 依赖与中间件各按什么顺序、什么作用域执行？ | [依赖注入：按请求解析、缓存与替换](#原理深挖-3--依赖注入按请求解析缓存与替换) → [中间件与请求生命周期：洋葱模型](#原理深挖-4--中间件与请求生命周期洋葱模型) |
| 3 生命周期 | 响应之后还能做什么，进程启停怎样挂资源？ | [后台任务：响应之后执行与可靠性边界](#原理深挖-5--后台任务响应之后执行与可靠性边界) → [lifespan：进程级资源与启动关闭钩子](#原理深挖-6--lifespan进程级资源与启动关闭钩子) |

深挖 1–2 是"数据进函数前"的两道关；深挖 3–4 是"函数前后"的两层包装，洋葱模型决定异常与日志的包裹顺序；深挖 5–6 把时间轴拉出单次请求，分别覆盖响应之后与进程级资源。

---

## 1. 为什么是 FastAPI

- **异步原生**：基于 ASGI（Starlette），单进程并发上万连接
- **类型即合约**：Pydantic 模型一处定义，三处复用（校验 / 文档 / 序列化）
- **自动 OpenAPI**：访问 `/docs` 直接交互式调试
- **依赖注入**：清晰的可测试架构
- **生态**：SQLModel / SQLAlchemy / Tortoise / Beanie 任选

直接对比 Flask：Flask 你要自己写 Marshmallow / apispec / pytest fixtures，FastAPI 全部内置。

## 2. 安装与第一个 API

用 W04 章学过的 `uv`：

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

## 3. 路径参数 / 查询参数 / 请求体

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

<!-- course-supplement: 3. 路径参数 / 查询参数 / 请求体 -->
### 原理深挖 1 · 签名即合约：参数解析、校验与响应过滤

**问题**：代码只是给参数写了 `: int` 和 `payload: ArticleIn`，FastAPI 怎么知道哪个从路径取、哪个从查询串取、哪个从请求体取？校验失败时处理函数为什么一行都不执行？`response_model` 凭什么叫"出门检查"？

**机制推导**：Python 的类型注解没有强制力：解释器不据此检查任何东西，它们只是存在 `__annotations__` 里的元数据。FastAPI 把元数据变成合约——**应用启动时**（装饰器执行那一刻）读取路由函数签名，逐个参数分类：名字出现在路径模板 `{article_id}` 里的是路径参数；int、str、bool 等标量类型是查询参数；Pydantic `BaseModel` 类型是请求体。分类只做一次，结果编译成该路由专属的校验模型。

**请求到达时**才进入第二阶段：从路径和查询串取出原始字符串、把请求体解析成 JSON，交给 Pydantic 做"转换 + 约束检查"（`"3"` → `3`、`ge=1`、`min_length`）。任何字段不合格就返回 422 和逐字段错误清单，处理函数根本不被调用，函数体内因此可以放心假设 `article_id` 已是合法 int。

返程还有一道闸门：返回值再经 `response_model` 过滤，没声明的字段被剥掉。这就是"永远写上 response_model"的原因：它不是装饰，而是防止内部字段（如密码哈希）混进响应的出门检查。

**对照实验**：用 TestClient 进程内离线发请求（不开端口、不联网），验证三道闸门。

```python
from fastapi import FastAPI, Path, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()
called = []

class ArticleIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str
    tags: list[str] = []

class ArticleOut(ArticleIn):
    id: int

@app.get("/articles/{article_id}")
def get_article(article_id: int = Path(ge=1), include_comments: bool = Query(False)):
    called.append("get")
    return {"id": article_id, "title": "Hello", "body": "...", "tags": []}

@app.post("/articles", response_model=ArticleOut, status_code=201)
def create_article(payload: ArticleIn):
    called.append("post")
    return {"id": 1, "secret": "internal", **payload.model_dump()}

client = TestClient(app)

r = client.get("/articles/abc")
assert r.status_code == 422
print("路径参数不是数字:", r.status_code)

r = client.get("/articles/3?include_comments=true")
assert r.status_code == 200 and r.json()["id"] == 3
print("字符串被转换:", r.status_code, r.json()["id"], type(r.json()["id"]).__name__)

r = client.post("/articles", json={"title": "T", "body": "B"})
assert r.status_code == 201 and "secret" not in r.json()
print("响应多余字段:", r.status_code, "secret" in r.json())

before = len(called)
r = client.post("/articles", json={"title": "", "body": "B"})
assert r.status_code == 422 and len(called) == before
print("非法请求体:", r.status_code, "处理函数被调用次数增量:", len(called) - before)
```

```text
路径参数不是数字: 422
字符串被转换: 200 3 int
响应多余字段: 201 False
非法请求体: 422 处理函数被调用次数增量: 0
```

非法输入挡在门外（422），合法输入转换后进门，多余字段出门时被剥掉。

**边界与常见误解**：两个坑。其一，注解不是静态检查：绕过 HTTP 直接调用 `get_article("abc")`，Python 不会拦——校验只在请求路径上。其二，`tags: list[str] = []` 在普通函数里会被多次调用共享，但 Pydantic 为每个实例深拷贝默认值，请求间互不污染；这是框架行为，不是语言保证。另外 422 是"校验失败"的约定，与 404"资源不存在"别混用。

**对应基础知识**：本节"三条铁律"即第一段的分类规则；Pydantic 内部细节见原理深挖 2；状态码语义回看 W01《HTTP 与 REST》；422 响应也穿过中间件，原理深挖 4 有实验。

<!-- /course-supplement -->

## 4. Pydantic v2 关键技巧

```python
from pydantic import BaseModel, EmailStr, field_validator, ConfigDict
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

<!-- course-supplement: 4. Pydantic v2 关键技巧 -->
### 原理深挖 2 · Pydantic：构造即校验与类型转换的边界

**问题**：`UserCreate(email="x")` 在哪一步报错——定义类、构造对象，还是读字段时？为什么 `"18"` 有时变成 18 有时被拒？`field_validator` 和 `min_length` 谁先执行？

**机制推导**：Pydantic 的校验发生在**构造时**。类定义阶段，元类收集带注解的字段，编译成校验器（核心是 Rust 实现的 pydantic-core）；每次调用 `UserCreate(...)` 或 `model_validate(...)` 才真正运行它。这是运行时行为，与 mypy 等静态检查互不相干：类不会被"检查一次就定型"，每次构造都重新校验。

每个字段顺序过三道关卡：先**转换**（宽松模式 `"18"` → `18`、`"true"` → `True`），再**约束检查**（`min_length`、`ge`），最后自定义 `field_validator`。某关失败只标记该字段，其余继续——`ValidationError` 一次收集全部错误，`errors()` 给出位置与类型，前端能一次标红所有非法输入。约束没过，自定义校验器轮不到执行。

`from_attributes=True` 改变的是**数据来源**：不从 dict 的键取值，改从对象属性取值，ORM 行对象可直接喂给 `model_validate`。它只是输入端开关，后面的关卡完全一样。

**对照实验**：不经过 HTTP，直接验证构造时校验、错误收集、严格模式与属性转换。

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

class UserCreate(BaseModel):
    age: int
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("password must contain a digit")
        return v

u = UserCreate(age="18", password="abcd1234")
assert u.age == 18
print("宽松转换:", u.age, type(u.age).__name__)

try:
    UserCreate(age="x", password="short")
except ValidationError as e:
    print("一次收集的错误数:", e.error_count())
    for err in e.errors():
        print(" ", err["loc"][0], err["type"])

class StrictUser(BaseModel):
    model_config = ConfigDict(strict=True)
    age: int

try:
    StrictUser(age="18")
except ValidationError:
    print("严格模式拒绝字符串")

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str

class FakeORM:
    def __init__(self):
        self.id, self.email = 7, "a@b.com"

out = UserOut.model_validate(FakeORM())
assert out.id == 7
print("从对象属性转换:", out.model_dump())

u.password = "x"
print("构造后赋值不触发校验:", u.password)
```

```text
宽松转换: 18 int
一次收集的错误数: 2
  age int_parsing
  password string_too_short
严格模式拒绝字符串
从对象属性转换: {'id': 7, 'email': 'a@b.com'}
构造后赋值不触发校验: x
```

password 只报 `string_too_short`：约束失败后自定义校验器不再执行，错误按字段收集。

**边界与常见误解**：最大误解是把 Pydantic 当静态类型系统：构造后赋值 `u.password = "x"` 默认不触发校验，要开启需设 `validate_assignment=True`。另一边界是转换模式：宽松接受 `"18"`，严格拒绝；对外契约常用严格更安全。转换细则随类型与版本变化，别凭记忆，写实验验证。

**对应基础知识**：本节 `field_validator` 与 `from_attributes` 对应第二、三段；原理深挖 1 的 422 正是 `ValidationError` 的 HTTP 包装；Python 侧基础见 Python 卷 W08《类型系统与 Pydantic》。

<!-- /course-supplement -->

## 5. 模块化：APIRouter + 项目结构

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

## 6. 依赖注入（核心！）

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

<!-- course-supplement: 6. 依赖注入（核心！） -->
### 原理深挖 3 · 依赖注入：按请求解析、缓存与替换

**问题**：`get_db` 只是普通函数，没人显式调用，谁执行它？三处依赖它，为什么一个请求只开一次连接？`dependency_overrides` 凭什么一行换掉实现而上层毫无察觉？

**机制推导**：`Depends(get_db)` 本质是标记对象，只记录"我需要这个可调用对象的结果"。启动时 FastAPI 递归扫描路由与依赖的签名，构建依赖树；请求到达时**深度优先**解析——先算叶子 `get_db`，再算 `get_user`、`get_admin`，最后把结果作为参数交给处理函数。依赖自己的参数（如 `Header`）也走与路由参数相同的解析校验。

关键在缓存的**作用域**：每个请求一份缓存字典，以依赖函数为键。同一函数被多处依赖只执行一次，后续节点复用结果——所以是"每请求一个连接"，不是"每应用一个"，更不是"每个依赖点一个"。请求结束缓存丢弃，下个请求从零开始。

`yield` 型依赖切成两半：之前的代码在解析阶段执行，之后的登记为清理回调，在响应生成之后执行；即使路由抛 `HTTPException`，`finally` 也运行，连接不泄漏。`dependency_overrides` 则在解析前替换"函数对象 → 实现"的映射：树不变，叶子被换，上层拿到的就是假实现——这是测试一行替换的原理。

**对照实验**：用日志记录执行顺序，验证缓存共享、按请求隔离、清理时机与覆盖替换（TestClient 进程内离线）。

```python
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
log = []

def get_db():
    log.append("open")
    try:
        yield "db-conn"
    finally:
        log.append("close")

def get_user(db=Depends(get_db)):
    log.append("user")
    return {"name": "u", "db": db}

def get_admin(user=Depends(get_user)):
    log.append("admin")
    return user

@app.get("/a")
def a(user=Depends(get_user), admin=Depends(get_admin), db=Depends(get_db)):
    log.append("handler")
    return {"same": user["db"] is db is admin["db"]}

client = TestClient(app)

r = client.get("/a")
assert r.status_code == 200 and r.json() == {"same": True}
print(r.status_code, r.json())
assert log == ["open", "user", "admin", "handler", "close"]
print(log)

log.clear()
client.get("/a")
print("第二次请求 open/close 次数:", log.count("open"), log.count("close"))

app.dependency_overrides[get_db] = lambda: "fake-db"
log.clear()
r = client.get("/a")
assert r.json() == {"same": True}
print("替换后:", r.json(), log)
```

```text
200 {'same': True}
['open', 'user', 'admin', 'handler', 'close']
第二次请求 open/close 次数: 1 1
替换后: {'same': True} ['user', 'admin', 'handler']
```

`open` 只出现一次且三处拿到同一对象；`close` 排在 `handler` 之后；第二次请求重新开合；替换后 `open/close` 消失，解析顺序不变。

**边界与常见误解**：别把 `Depends` 当全局单例——承诺是"同一请求内共享"，跨请求天然隔离；进程级共享用 lifespan（原理深挖 6），同请求多份实例用 `use_cache=False`。细节：overrides 的键是**原函数对象**，包一层函数就失配；`yield` 清理在响应生成后，别指望它改响应。

**对应基础知识**：本节"四件事"与推导逐条对应；`require_admin → get_current_user → get_db` 就是实验这棵树；原理深挖 5 的 `BackgroundTasks` 也是特殊依赖；测试侧用法见 W07《测试》。

<!-- /course-supplement -->

## 7. 中间件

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

<!-- course-supplement: 7. 中间件 -->
### 原理深挖 4 · 中间件与请求生命周期：洋葱模型

**问题**：先 `add_middleware` A 再 add B，为什么请求先经过 B？中间件包住的只是处理函数，还是连路由匹配、参数校验也在内？422 错误响应能带上 `X-Request-ID` 吗？

**机制推导**：ASGI 应用本质是一个异步可调用对象，接收 scope（请求元数据）、receive、send。`add_middleware` 不是往列表里插代码，而是把当前应用整个包进新一层：**后添加的中间件在外层**。请求从最外层向内走，响应从最内层向外回，像洋葱也像函数调用栈：B-in → A-in → 内层处理 → A-out → B-out。

被包在里面的是完整路由流水线：URL 匹配、参数解析校验（原理深挖 1）、依赖解析（原理深挖 3）、处理函数执行、异常到响应的转换。中间件在校验**之前**看到请求，在校验**之后**看到最终响应——无论 200、422 还是 404 都沿洋葱逐层穿出，所以请求 ID、耗时头对错误响应同样生效。

`call_next` 是"交给内层"的开关：不调用它而直接返回响应，内层就完全不执行——这是中间件做限流、鉴权短路的机制。反过来，内层未捕获的异常沿洋葱向外传播；第 8 节的全局异常处理器位于中间件内侧，先把业务异常转成响应再交回各层，所以中间件看到的通常是成品响应而非裸异常。

**对照实验**：包两层记录中间件，观察正常、校验失败、路径不存在三种请求的进出顺序（TestClient 进程内离线）。

```python
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI()
trace = []

class Trace(BaseHTTPMiddleware):
    def __init__(self, app, name):
        super().__init__(app)
        self.name = name

    async def dispatch(self, request, call_next):
        trace.append(self.name + "-in")
        response = await call_next(request)
        trace.append(self.name + "-out")
        return response

app.add_middleware(Trace, name="A")
app.add_middleware(Trace, name="B")

@app.get("/items")
def items(n: int = Query()):
    trace.append("handler")
    return {"n": n}

client = TestClient(app)

r = client.get("/items?n=5")
assert r.status_code == 200
print(r.status_code, trace)

trace.clear()
r = client.get("/items?n=abc")
assert r.status_code == 422
print(r.status_code, trace)

trace.clear()
r = client.get("/nope")
assert r.status_code == 404
print(r.status_code, trace)
```

```text
200 ['B-in', 'A-in', 'handler', 'A-out', 'B-out']
422 ['B-in', 'A-in', 'A-out', 'B-out']
404 ['B-in', 'A-in', 'A-out', 'B-out']
```

后添加的 B 在外层；422 与 404 同样穿过全部中间件，只是没走到 `handler`。

**边界与常见误解**：最常见的误解是"中间件只包住成功的请求"——实验证明错误响应一样经过。另一边界：`add_middleware` 必须在应用开始处理请求前调用，启动后再加会抛 `RuntimeError`。还有实现取舍：`BaseHTTPMiddleware` 把内层处理放进单独任务，直观但在高并发流式场景有额外开销；纯 ASGI 中间件直接操作 scope/receive/send，没有这层负担——这是实现差异，不是框架承诺的差异。

**对应基础知识**：本节 `RequestIDMiddleware` 正是"出站路径上贴头"的应用；422 的来源见原理深挖 1；异常处理在内层的位置见本章第 8 节；请求-响应模型回看 W01《HTTP 与 REST》。

<!-- /course-supplement -->

## 8. 全局异常处理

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

## 9. 后台任务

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

注意：BackgroundTasks 是**同进程**任务，崩了就没。要可靠投递走 W06 的任务队列。

<!-- course-supplement: 9. 后台任务 -->
### 原理深挖 5 · 后台任务：响应之后执行与可靠性边界

**问题**：`bg.add_task(send_welcome_email, ...)` 之后邮件立刻发出去了吗？响应已回到客户端手里，任务再失败还能改状态码吗？为什么正文强调"崩了就没"？

**机制推导**：`BackgroundTasks` 是 FastAPI 注入的**每请求**容器（本质是特殊依赖，见原理深挖 3）。`add_task` 只做一件事：把（函数, 参数）追加进内部列表，此刻没有任何执行。处理函数返回后，FastAPI 把列表挂到 Response 对象上，随响应进入发送流程。

执行时机写在 Starlette 的响应发送逻辑里：先把状态行、响应头、响应体完整发给客户端，**然后**按注册顺序执行任务列表。客户端感知到"接口很快返回"，耗时的发邮件发生在响应之后——但仍在同一进程、同一事件循环里：async 任务被直接 await，同步任务丢进线程池，避免阻塞循环。

由此推出可靠性边界：任务列表只在内存，没有持久化与重试。进程崩溃或部署重启，未执行的任务直接消失；任务抛异常时响应早已发出，状态码无法更改，服务端只能记日志。这正是"可靠投递走任务队列"的原因——队列先写 broker 再消费，是另一种可靠性契约。

**对照实验**：用日志验证执行顺序，再让一个任务抛异常，观察它在 TestClient 里如何冒泡（进程内离线）。

```python
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
log = []

def send_email(addr: str):
    log.append("email:" + addr)

def boom():
    raise RuntimeError("smtp down")

@app.post("/users")
def register(bg: BackgroundTasks):
    log.append("handler")
    bg.add_task(send_email, "a@b.com")
    bg.add_task(send_email, "c@d.com")
    return {"ok": True}

@app.post("/fail")
def fail(bg: BackgroundTasks):
    bg.add_task(boom)
    return {"ok": True}

client = TestClient(app)

r = client.post("/users")
assert r.status_code == 200 and r.json() == {"ok": True}
assert log == ["handler", "email:a@b.com", "email:c@d.com"]
print(r.status_code, log)

try:
    client.post("/fail")
except RuntimeError as e:
    print("任务异常冒泡到测试:", e)
```

```text
200 ['handler', 'email:a@b.com', 'email:c@d.com']
任务异常冒泡到测试: smtp down
```

`handler` 在前、两封"邮件"按注册顺序在后。TestClient 等整个 ASGI 调用结束才返回，拿到响应时任务已跑完；真实部署里响应先发出。失败任务的异常在测试中冒泡，而处理函数早已正常返回 `{"ok": True}`。

**边界与常见误解**：别把 `add_task` 当 `asyncio.create_task`——后者立即调度，前者等响应发送之后。也别用它做"重要的写操作"：它适合通知、统计这类尽力而为的副作用，关键投递必须走队列（W06）。还有一个细节：任务异常不影响已发出的响应，但 TestClient 默认把服务端异常重新抛给测试代码——这是测试工具为暴露问题做的选择，不是生产行为。

**对应基础知识**：本节末尾"同进程"警告是第三段的直接推论；`BackgroundTasks` 的注入方式见原理深挖 3；同步任务进线程池的并发基础见 Python 卷 W07《并发与异步》；可靠投递的队列方案见 W06《限流缓存日志》。

<!-- /course-supplement -->

## 10. lifespan：启动 / 关闭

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

<!-- course-supplement: 10. lifespan：启动 / 关闭 -->
### 原理深挖 6 · lifespan：进程级资源与启动关闭钩子

**问题**：Redis 连接池为什么放 lifespan 里，而不是每请求建一个？`yield` 后的代码何时执行？为什么有人的测试从没触发过 startup？

**机制推导**：ASGI 在请求通道之外定义了 lifespan 通道：服务器开始接受请求前发送 startup 事件，FastAPI 据此运行你的 `asynccontextmanager` 直到 `yield`；进程收到优雅退出信号时发送 shutdown 事件，`yield` 之后的代码接着执行。两半代码横跨**整个进程生命周期**：启动一次、关闭一次，与 `Depends` 的每请求执行（原理深挖 3）完全不同。

启动时创建的资源挂在 `app.state` 上——属于应用实例的命名空间对象，所有请求共用同一份。由此得到两层资源模型：**进程级共享资源**（连接池、模型权重）放 lifespan，**请求级临时资源**（数据库会话、当前用户）放 Depends。共享侧必须并发安全，临时侧天然隔离；放错层就互相污染。

失败语义：`yield` 前抛异常则 startup 失败，应用不服务——宁可拒绝启动也不带病运行；`yield` 后只在优雅退出时执行，`kill -9` 或断电不给机会，关键状态别只靠关闭钩子落盘。

**对照实验**：用计数"连接池"验证资源共享与 shutdown 时机，再故意不用 with 观察 startup 缺席（TestClient 进程内离线）。

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.testclient import TestClient

log = []

class Pool:
    def __init__(self):
        self.uses = 0

def make_app():
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        log.append("startup")
        app.state.pool = Pool()
        yield
        log.append("shutdown")

    app = FastAPI(lifespan=lifespan)

    @app.get("/ping")
    def ping():
        app.state.pool.uses += 1
        return {"uses": app.state.pool.uses}

    return app

with TestClient(make_app()) as client:
    r1 = client.get("/ping")
    r2 = client.get("/ping")
    assert r1.json() == {"uses": 1} and r2.json() == {"uses": 2}
    print(r1.json(), r2.json())
assert log == ["startup", "shutdown"]
print(log)

log.clear()
client = TestClient(make_app(), raise_server_exceptions=False)
r = client.get("/ping")
print("不用 with:", r.status_code, log)
```

```text
{'uses': 1} {'uses': 2}
['startup', 'shutdown']
不用 with: 500 []
```

`uses` 累加到 2：两请求共享同一个池；退出 with 块才触发 shutdown。第二个应用没进 lifespan，`app.state.pool` 不存在，请求 500——TestClient 只有用作上下文管理器才触发 lifespan。

**边界与常见误解**：最常见的测试陷阱即最后一条：`TestClient(app)` 不加 with，startup 永远不跑，报错像业务 bug，其实是资源没初始化。另一误解是把 lifespan 当"每请求初始化"——它一个进程只跑一次。还有，`app.state` 只是普通对象，挂什么、怎么取自己约定，框架不校验。

**对应基础知识**：本节 redis 示例正是两层资源模型的用法；请求级对照见原理深挖 3；`yield` 两半式写法见 Python 卷 W05《装饰器与上下文》、W06《迭代器与生成器》；优雅退出见 W08《Docker 部署》。

<!-- /course-supplement -->

## 实战：CRUD（用户 / 文章 / 评论）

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

打开 /docs，点 Authorize 输入 token，逐个端点点 Try it out 跑通。

## ✅ 本周 Checklist

- [ ] 能默写最小 FastAPI 应用
- [ ] 路径参数 / 查询参数 / 请求体三种参数熟练
- [ ] Pydantic v2 校验、`response_model`、`from_attributes` 都用过
- [ ] 项目按 modules 拆分，至少 3 个模块
- [ ] Depends 嵌套至少 3 层（db → user → admin）
- [ ] CORS、GZip、自定义中间件各一个
- [ ] 全局异常处理输出统一结构
- [ ] BackgroundTasks 发了一封"邮件"（先 print 即可）
- [ ] CRUD 三资源全部跑通，/docs 可交互测试

下周：把"谁能进来"和"谁能干嘛"这两件事讲透。
