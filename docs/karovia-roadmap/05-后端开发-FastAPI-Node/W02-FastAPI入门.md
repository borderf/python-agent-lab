# W02 · FastAPI 入门：用类型把 API 写"自动"

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 写一个能用浏览器查询的 FastAPI 接口

要让浏览器查制度，先解决两个小问题。用什么规则找标题？浏览器怎么把关键词交给这个规则？

### 先在终端找到标题

输入是一个词，输出是所有匹配的标题。在仓库根目录新建 `main.py`，运行 `uv run --frozen python main.py`。

```python
titles = ["采购制度", "差旅报销"]

def find_titles(word):
    matches = []
    for title in titles:
        if word in title:
            matches.append(title)
    return matches

print(find_titles("采购"))
print(find_titles("火星"))
```

第一行输出只含“采购制度”的列表，第二行是空列表。试着传入空字符串，会发现两条都匹配。我们希望提醒用户填词，所以在接收请求时先检查。

### 让浏览器使用同一条规则

保留列表和函数，删掉两行打印，把下面这段追加到同一个文件。

```python
from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/search")
def search(q: str = Query(min_length=1)):
    return {"items": find_titles(q)}
```

运行 `uv run --frozen --group web python -m uvicorn main:app`。Uvicorn 负责接收请求，`main:app` 表示加载 `main.py` 里名为 `app` 的应用。等终端提示启动完成，在浏览器打开 `http://127.0.0.1:8000/search?q=采购`。

1. `@app.get("/search")` 把这条路径上的 GET 请求交给 `search`。
2. `?q=采购` 把“采购”交给参数 `q`。FastAPI 先检查参数是否存在、长度是否至少为 1。
3. `find_titles` 返回列表，FastAPI 把外层字典变成 JSON。浏览器会看到 `{"items":["采购制度"]}`。

把关键词换成“火星”，会收到 200 和空列表。删掉整个 `?q=采购`，参数缺失会得到 422。访问 `/docs` 可以在页面里反复试请求。完成后按 Ctrl+C 停止。

**试一试**　输入一个空格能通过 `min_length=1` 吗？

<details class="course-answer">
<summary>核对思路</summary>

能。长度为 1。若业务禁止纯空白，先对 `q` 调用 `strip()`，结果为空时返回明确的参数错误，避免空串匹配所有标题。

</details>

**独立练习**　关掉示例，新增订单号搜索。用 A、Z、空白分别验证有匹配、成功但无结果、拒绝无效参数。别让空白匹配全部订单。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[FastAPI 怎样读函数参数](#原理深挖-1--fastapi-怎样读函数参数) · [校验通过就说明原始类型正确吗](#原理深挖-2--校验通过就说明原始类型正确吗) · [同一次请求要查几次当前用户](#原理深挖-3--同一次请求要查几次当前用户) · [中间件按什么顺序执行](#原理深挖-4--中间件按什么顺序执行) · [响应发出后任务一定做完了吗](#原理深挖-5--响应发出后任务一定做完了吗) · [什么时候适合创建共享资源](#原理深挖-6--什么时候适合创建共享资源)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W02-FastAPI%E5%85%A5%E9%97%A8.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 类比：FastAPI 像"会自动给文件夹生成索引"的图书管理员。你只要把书（路由）放上架并贴上标签（Pydantic 类型），它就替你写好"目录"（OpenAPI 文档）、"借阅卡"（请求校验）、"归还单"（响应序列化）。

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
<a id="原理深挖-1--签名即合约参数解析校验与响应过滤"></a>

### 原理深挖 1 · FastAPI 怎样读函数参数

路径里的 `{item_id}` 对应函数参数 `item_id`。声明为整数后，框架会尝试把路径文本转换成整数，失败时返回校验错误。声明响应模型后，输出也会按约定的字段和类型处理。

用 TestClient 进程内离线发请求（不开端口、不联网），验证三道闸门。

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

两个坑。其一，注解不是静态检查：绕过 HTTP 直接调用 `get_article("abc")`，Python 不会拦——校验只在请求路径上。其二，`tags: list[str] = []` 在普通函数里会被多次调用共享，但 Pydantic 为每个实例深拷贝默认值，请求间互不污染。这是框架行为，不是语言保证。另外 422 是"校验失败"的约定，与 404"资源不存在"别混用。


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
<a id="原理深挖-2--pydantic构造即校验与类型转换的边界"></a>

### 原理深挖 2 · 校验通过就说明原始类型正确吗

Pydantic 的普通整数字段可能把文本 `"12"` 转换成整数 12。校验成功说明得到的字段满足要求。若要拒绝这种转换，就要使用严格规则，再测试实际接收数据的入口。

不经过 HTTP，直接验证构造时校验、错误收集、严格模式与属性转换。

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

最大误解是把 Pydantic 当静态类型系统：构造后赋值 `u.password = "x"` 默认不触发校验，要开启需设 `validate_assignment=True`。另一边界是转换模式：宽松接受 `"18"`，严格拒绝。对外契约常用严格更安全。转换细则随类型与版本变化，别凭记忆，写实验验证。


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
<a id="原理深挖-3--依赖注入按请求解析缓存与替换"></a>

### 原理深挖 3 · 同一次请求要查几次当前用户

两个依赖都需要当前用户时，FastAPI 通常可以在一次请求内复用同一个依赖的结果。下一次请求还要重新判断。测试中可以替换这个依赖，用固定用户验证不同角色的响应。

用日志记录执行顺序，验证缓存共享、按请求隔离、清理时机与覆盖替换（TestClient 进程内离线）。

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

不要把 `Depends` 当全局单例——承诺是"同一请求内共享"，跨请求天然隔离。进程级共享用 lifespan（原理深挖 6），同请求多份实例用 `use_cache=False`。细节：overrides 的键是**原函数对象**，包一层函数就失配。`yield` 清理在响应生成后，别指望它改响应。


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
<a id="原理深挖-4--中间件与请求生命周期洋葱模型"></a>

### 原理深挖 4 · 中间件按什么顺序执行

假设外层记录耗时，内层检查身份。请求先开始计时，再检查身份，最后才到接口函数。响应沿原路返回，外层计时就包含身份检查的时间。若身份检查提前返回，接口函数不会运行。

包两层记录中间件，观察正常、校验失败、路径不存在三种请求的进出顺序（TestClient 进程内离线）。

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

最常见的误解是"中间件只包住成功的请求"——实验证明错误响应一样经过。另一边界：`add_middleware` 必须在应用开始处理请求前调用，启动后再加会抛 `RuntimeError`。还有实现取舍：`BaseHTTPMiddleware` 把内层处理放进单独任务，直观但在高并发流式场景有额外开销。纯 ASGI 中间件直接操作 scope/receive/send，没有这层负担——这是实现差异，不是框架承诺的差异。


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
<a id="原理深挖-5--后台任务响应之后执行与可靠性边界"></a>

### 原理深挖 5 · 响应发出后任务一定做完了吗

后台任务可以在发出响应后继续工作，用户不必一直等。但进程若在任务完成前退出，这项工作可能丢失。必须完成的操作先保存任务记录，再让工作进程执行并记录结果。

用日志验证执行顺序，再让一个任务抛异常，观察它在 TestClient 里如何冒泡（进程内离线）。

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

不要把 `add_task` 当 `asyncio.create_task`——后者立即调度，前者等响应发送之后。也别用它做"重要的写操作"：它适合通知、统计这类尽力而为的副作用，关键投递必须走队列（W06）。还有一个细节：任务异常不影响已发出的响应，但 TestClient 默认把服务端异常重新抛给测试代码——这是测试工具为暴露问题做的选择，不是生产行为。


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
<a id="原理深挖-6--lifespan进程级资源与启动关闭钩子"></a>

### 原理深挖 6 · 什么时候适合创建共享资源

每次请求新建连接池会反复支付初始化成本。用 lifespan 在应用启动时创建，关闭时释放。不同工作进程通常各有一份池，因此计算连接总数时要把进程数乘进去。

用计数"连接池"验证资源共享与 shutdown 时机，再故意不用 with 观察 startup 缺席（TestClient 进程内离线）。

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

最常见的测试陷阱即最后一条：`TestClient(app)` 不加 with，startup 永远不跑，报错像业务 bug，其实是资源没初始化。另一误解是把 lifespan 当"每请求初始化"——它一个进程只跑一次。还有，`app.state` 只是普通对象，挂什么、怎么取自己约定，框架不校验。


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

</details>
