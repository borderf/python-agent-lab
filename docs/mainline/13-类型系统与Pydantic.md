# 13 类型系统与Pydantic

> Python 与工程化　·　主课　·　本课焦点：分清缺字段、零和字符串　·　含验收约 3.5 小时

## 引子 · 没填、填了零、填了文字，后端该怎么分？

约定重试次数缺省为 2，显式传 0 表示关闭。若只写 `value or 2`，用户明明关了重试，请求却又发了两遍。

**学到什么程度**　能区分接口约束、静态检查和运行时校验。高级泛型先学到能读懂错误信息。

**本课主线**　这一课分两截：前半段是“给代码写契约让 mypy 看”，后半段的 mypy、Ruff、Pydantic 是三种不同时间点的检查者。理解静态检查（运行前）与运行时校验（进数据那一刻）的分工，typing 里的 TypeVar、Protocol、TypedDict 就不会像一堆孤立符号。

**阅读提示（版本与勘误）**

- Pydantic v1 的 `@validator`/`class Config` 写法已过时；本仓库锁定 `pydantic==2.14.3`，统一用 v2 的 `model_config`/`field_validator`。

## 第 1 步 · 先证明零是在哪一步丢掉的

```python
for row in [{}, {"retries": 0}, {"retries": "0"}, {"retries": None}]:
    print(row, repr(row.get("retries") or 2), repr(row.get("retries", 2)))
```
看第二行输出。两列分别是 `2` 和 `0`。前者用真假判断做选择，后者只在找不到键时采用默认值。改用 get 的默认参数能保住整数零，却也放过了字符串和显式的 None。现在需要一份约定来描述允许的数据。

### 为什么需要类型注解？

**类比**：写代码 = 签合同。
- 没注解：合同上写"甲方给乙方东西"——给啥？什么时候？数量？全凭口头约定，扯皮起步。
- 有注解：合同上写"甲方在 2026/06/19 前给乙方 100 个苹果"——一目了然。

```python
# 没注解（传错了运行时才炸）
def add(a, b):
    return a + b

add("1", 2)        # 运行时 TypeError

# 有注解（IDE / mypy 提前告诉你错了）
def add(a: int, b: int) -> int:
    return a + b
```

> 💡 **划重点**：Python 是**动态类型**语言，注解**不会在运行时检查**（除非你用 Pydantic / typeguard）。它是给**人和工具**看的。

### 基础类型注解

```python
name: str = "Alice"
age: int = 18
height: float = 1.75
is_student: bool = True

scores: list[int] = [90, 80, 70]                 # Python 3.9+ 直接用内置类型
profile: dict[str, str | int] = {"name": "A", "age": 18}
point: tuple[float, float] = (1.0, 2.0)

def greet(name: str, times: int = 1) -> None:
    for _ in range(times):
        print(f"hi {name}")
```

> ⚠️ Python 3.8 及之前要 `from typing import List, Dict, Tuple`，写 `List[int]`。3.9+ 推荐用小写内置 `list[int]`。**本教程默认 3.12**。

## 第 2 步 · 写出约定后，谁来发现错误

给函数标上 `retries: int`，然后传字符串。普通 Python 调用不会自动检查这条注解。开发时可以检查已写出的调用，但外部明天发来的 JSON 还没出现。

### TypedDict：给字典加结构

`TypedDict` 只是给普通字典贴了一张“键值结构说明书”，运行起来 `u` 的 `type` 依然是 `dict`。下面 `bad` 既把 `id` 传成了字符串 `"1"`，又漏了 `name` 和 `email`：mypy 会把这两处都标错，但你直接 `python` 运行它根本不会抛异常。另外默认 `total=True` 要求键全齐，可选字段用 `NotRequired[...]` 包起来（如 `age: NotRequired[int]`）。

```python
from typing import TypedDict

class User(TypedDict):
    id: int
    name: str
    email: str

u: User = {"id": 1, "name": "Alice", "email": "a@x.com"}    # ✅
bad: User = {"id": "1"}                                       # mypy 报错
```

适合处理 JSON / API 响应。

### 类型别名：给复杂类型起小名

`type UserId = int` 是 Python 3.12 才支持的类型别名语法（3.11 直接 SyntaxError），它只是给 `int` 起了个好听的名字，不是新类型——所以 `add_one` 传普通 int 即可，传错类型 Python 运行时不拦。最后一行 `type JSON` 用 `|` 联合和引号包着的递归引用 `"JSON"`，精确表达了“JSON 可以是嵌套字典、列表或基本值”的树状结构。

```python
type UserId = int                       # Python 3.12+ 新语法
type Vector = list[float]
type JSON = dict[str, "JSON"] | list["JSON"] | str | int | float | bool | None

def add_one(uid: UserId) -> UserId:
    return uid + 1
```

### 机制串讲 · 这些类型工具都在描述“数据形状”，但检查的时间点不同

typing 模块里最该建立的心智是：注解只是写在函数和变量旁边的契约文本，Python 解释器运行时默认根本不检查它。那么泛型、Protocol、TypedDict 各自在补哪块拼图？普通注解 `def f(x: int)` 只能固定一个具体类型；当你写“传入列表装什么类型，返回元素就是什么类型”时，需要一个占位变量，这就是 TypeVar——它描述的是参数与返回值之间的类型关系，而不只是某个固定类型。Protocol 和 TypedDict 则对应两类没有继承关系的结构：前者检查“有没有实现这些方法”，后者检查“这个普通字典的键和值类型对不对”。

为什么 Python 会同时有 Protocol 和继承自父类的类型检查？因为 Python 本来就是鸭子类型：一个函数调用 `items.append(x)` 时，它真正依赖的是“有 append 方法”这个行为，而不是 `items` 必须继承 `list` 这个血统。Protocol 把这份隐含的行为契约显式写出来让 mypy 检查，但又不需要像 Java 的 interface 那样强迫调用方在类定义里写 `implements`。

### mypy：静态类型检查

安装：

mypy 只读代码做静态分析、不执行程序。这段例子最有意思的对比是：`add("1", 2)` 在 Python 运行时会因 `"1" + 2` 报 TypeError，而 `add("1", "2")` 运行时会悄悄拼出字符串 `"12"` 不报错——后者正是 mypy 能提前救你的地方。装完在 `pyproject.toml` 里逐步开严格规则（比如强制函数写返回类型），老项目别一下全开。

```bash
pip install mypy
mypy your_file.py
```

例子：

```python
# bad.py
def add(a: int, b: int) -> int:
    return a + b

print(add("1", 2))
```

```bash
$ mypy bad.py
bad.py:4: error: Argument 1 to "add" has incompatible type "str"; expected "int"
Found 1 error in 1 file
```

常用配置 `pyproject.toml`：

```toml
[tool.mypy]
python_version = "3.12"
strict = true                  # 全部最严格
disallow_untyped_defs = true   # 函数必须写注解
```

### typing 模块进阶

| 注解 | 含义 | 例子 |
|------|------|------|
| `Optional[X]` 或 `X \| None` | X 或 None | `name: str \| None = None` |
| `Union[A, B]` 或 `A \| B` | A 或 B | `x: int \| str` |
| `Literal["a", "b"]` | 只能是这几个具体值 | `mode: Literal["r", "w"]` |
| `Any` | 任何类型（关掉检查） | `data: Any` |
| `Callable[[int, str], bool]` | 一个吃 (int, str) 返回 bool 的函数 | 见下 |
| `Final[int]` | 常量，不能再赋值 | `PI: Final = 3.14` |

```python
from typing import Literal, Callable

def open_file(path: str, mode: Literal["r", "w", "a"] = "r") -> None:
    print(path, mode)

open_file("a.txt", "x")    # mypy 报错：Literal 只允许 r/w/a

def apply(fn: Callable[[int], int], x: int) -> int:
    return fn(x)

print(apply(lambda n: n * 2, 5))      # 10
```

#### 动手练习 8.1
写一个 `parse_age(value: str | int) -> int`，传字符串和整数都能解析，非数字字符串抛 `ValueError`。

<details>
<summary>👀 参考答案</summary>

```python
def parse_age(value: str | int) -> int:
    if isinstance(value, int):
        return value
    if value.isdigit():
        return int(value)
    raise ValueError(f"非法年龄：{value!r}")

print(parse_age(18), parse_age("20"))     # 18 20
```
</details>

### 泛型 TypeVar：给容器一个"占位符"

如果你写了一个"装任何类型的栈"，你不希望写两次（一次给 int 一次给 str）：

`T = TypeVar("T")` 是一个“类型占位变量”，配合 `Generic[T]` 声明这是一个泛型栈。当你写 `s: Stack[int]` 时，就等于告诉 mypy 这个实例里 `T` 固定是 `int`，于是 `s.push("oops")` 传字符串会被 mypy 直接报错，而 `pop` 返回值也被推断成 `int`。和 TypedDict 一样，这套约束只在 mypy/pyright 静态检查阶段有效，直接运行 Python 不会拦。

```python
from typing import TypeVar, Generic

T = TypeVar("T")                                 # T 是占位符

class Stack(Generic[T]):
    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, x: T) -> None:
        self._items.append(x)

    def pop(self) -> T:
        return self._items.pop()

s: Stack[int] = Stack()
s.push(1)
s.push("oops")     # mypy 报错：期望 int，得到 str
```

## 第 3 步 · 在数据进门时执行一次检查

**认准 Pydantic v2 写法**：仓库锁定 `pydantic==2.14.3`。本课与后面 FastAPI 代码统一用 v2 API：`model_validate()`、`model_dump()`、`field_validator`；网上常见的 `parse_obj`、`dict()`、`class Config` 属于 v1 写法，混用会得到弃用警告或直接报错。课内表格里的 `EmailStr` 需要额外安装 `pydantic[email]`（不在主仓库依赖里），本仓库练习用普通 `str` 校验即可。

### 案例推演 · 先预测结果，再看演示

用 `retries: int = Field(default=2, ge=0, strict=True)` 描述这条规则。缺字段才取默认值，数字 0 原样保留，字符串 `"0"` 和 null 都会失败。去掉 strict 再送一次字符串，就能看出类型转换发生在哪一步。

把这一行放进完整模型，沿用第一层的四组输入。`ge=0` 规定下界，`strict=True` 要求直接给整数。
```python
from pydantic import BaseModel, Field, ValidationError

class Options(BaseModel):
    retries: int = Field(default=2, ge=0, strict=True)

for row in [{}, {"retries": 0}, {"retries": "0"}, {"retries": None}]:
    try:
        print(Options.model_validate(row).retries)
    except ValidationError:
        print("拒绝")
```
依次得到 2、0、拒绝、拒绝。再加上 `{"retries": True}`，确认布尔值也被拒绝。

### Pydantic v2：数据校验之王

把年龄 `"18"` 交给一个只写了 `age: int` 的普通 dataclass，自动生成的构造函数会直接保存字符串。Pydantic 会按字段规则解析输入，默认的整数校验可以把它转成 18。若开启严格校验，字符串就会被拒绝。选哪种取决于协议是否允许客户端用文字表示数字。

下例还使用了 `EmailStr`，在单独的练习环境中需要安装邮件地址校验依赖。

安装：

```bash
python -m pip install "pydantic[email]>=2,<3"
```

```python
from pydantic import BaseModel, Field, EmailStr, field_validator

class User(BaseModel):
    id: int
    name: str = Field(min_length=1, max_length=20)
    age: int = Field(ge=0, le=150)        # ge=大于等于, le=小于等于
    email: EmailStr                        # 自动校验邮箱格式
    tags: list[str] = []

    @field_validator("name")
    @classmethod
    def name_no_space(cls, v: str) -> str:
        if " " in v:
            raise ValueError("name 不能含空格")
        return v.strip()

# 字符串自动转 int
u = User(id="1", name="Alice", age=18, email="a@x.com")
print(u)

# 校验失败
try:
    User(id="x", name="A B", age=-1, email="not-an-email")
except Exception as e:
    print(e)
```

**运行结果**：
```
id=1 name='Alice' age=18 email='a@x.com' tags=[]
4 validation errors for User
id
  Input should be a valid integer ...
name
  Value error, name 不能含空格 ...
age
  Input should be greater than or equal to 0 ...
email
  value is not a valid email address ...
```

#### 序列化：model_dump / model_dump_json

Pydantic 实例不能直接丢给标准库 `json.dumps`，要用这两个导出方法。`model_dump()` 返回 Python 字典（嵌套模型也递归转字典），但里面若含 `datetime` 等对象仍是原类型，直接 `json.dumps` 可能报错，要加 `mode="json"` 把值也转成 JSON 兼容格式。`model_dump_json(indent=2)` 一步到位直接返回 JSON **字符串**（不是写文件）。

```python
print(u.model_dump())              # 转 dict
print(u.model_dump_json(indent=2)) # 转 JSON
```

#### 反序列化

`data` 是一个装 JSON 文本的字符串，`model_validate_json` 一口气做两件事：先把 JSON 解析成字典，再按 `User` 模型校验字段是否齐全、类型对不对，通过后返回真正的 `User` 实例 `u2`。这和 `json.loads` 的差别就在第二步——后者只给普通字典不管内容对不对。一旦缺字段或类型不对会抛 `ValidationError` 并列出具体字段原因；若你手里已经是字典，改用 `model_validate(dict)`。

```python
data = '{"id": 2, "name": "Bob", "age": 30, "email": "b@x.com"}'
u2 = User.model_validate_json(data)
print(u2)
```

### 机制串讲 · 为什么有了 mypy 还要 Pydantic：信任边界不一样

这一课最容易被看成“先学 typing 再学 Pydantic 两套库”，其实两者处理的时间点完全不同。mypy 在你还没运行程序时扫描代码，看的是函数之间传递的类型是否匹配；程序一旦上线运行，外部世界（HTTP 请求体、配置文件、大模型输出）送来的就是一个普通 dict 或 JSON 字符串，mypy 在运行时完全不在场。Pydantic 的工作就是在“数据进门的瞬间”按 BaseModel 定义的字段类型做运行时校验和转换，不合格立刻抛出结构化错误，合格的转成 Python 对象供业务代码放心使用。

把这条边界想清楚，后面 FastAPI 和 Pydantic 结合的逻辑就水到渠成：路由函数签名里写 `payload: UserIn`，框架在进路由函数之前就替你完成了 Pydantic 校验，路由内部拿到的已经是合法对象；错误处理函数把 ValidationError 统一转成 422 或业务错误码。你学到的不是一个 Pydantic 语法清单，而是“静态检查管内部代码，运行时模型管外部输入”这条所有生产系统通用的架构原则。

试着把默认值删掉，缺字段也会失败。重试次数可缺省，剩余额度必须上报。字段类型一样，缺失时的处理不同，这就是课末验收要改的条件。

### 实战：用 Pydantic 重构一个 todo 小程序

下面的 todo 示例用 list of dict 记录任务，没校验，乱传值会出各种问题。我们用 Pydantic 重写（选做练习，不依赖前面课程的项目）：

```python
# todo.py
from pydantic import BaseModel, Field
from datetime import datetime
from pathlib import Path
from typing import Literal
import json

class Task(BaseModel):
    id: int
    title: str = Field(min_length=1, max_length=80)
    status: Literal["todo", "doing", "done"] = "todo"
    created_at: datetime = Field(default_factory=datetime.now)

class TaskList(BaseModel):
    tasks: list[Task] = []

    def add(self, title: str) -> Task:
        new_id = max((t.id for t in self.tasks), default=0) + 1
        t = Task(id=new_id, title=title)
        self.tasks.append(t)
        return t

    def done(self, tid: int) -> None:
        for t in self.tasks:
            if t.id == tid:
                t.status = "done"
                return
        raise ValueError(f"任务不存在 id={tid}")

    def save(self, path: Path) -> None:
        path.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "TaskList":
        if not path.exists():
            return cls()
        return cls.model_validate_json(path.read_text(encoding="utf-8"))

# 主程序
if __name__ == "__main__":
    db = Path("tasks.json")
    tl = TaskList.load(db)
    tl.add("写 W08 教程")
    tl.add("学 Pydantic")
    tl.done(1)
    tl.save(db)
    print(tl.model_dump_json(indent=2))
```

**运行结果**（`tasks.json`）：
```json
{
  "tasks": [
    {"id": 1, "title": "写 W08 教程", "status": "done", "created_at": "..."},
    {"id": 2, "title": "学 Pydantic", "status": "todo", "created_at": "..."}
  ]
}
```

#### 动手练习 8.2
给 `Task` 增加字段 `priority: Literal["low", "mid", "high"] = "mid"` 和 `due: datetime | None = None`，并加一个校验器：截止时间不能早于创建时间。

<details>
<summary>👀 参考答案</summary>

```python
from pydantic import model_validator

class Task(BaseModel):
    id: int
    title: str
    priority: Literal["low", "mid", "high"] = "mid"
    due: datetime | None = None
    created_at: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def check_due(self):
        if self.due and self.due < self.created_at:
            raise ValueError("due 不能早于 created_at")
        return self
```
</details>

## 第 4 步 · 校验完成后，把调用者的权限缩小

只需要遍历记录的函数若声明接收可写列表，它还可以追加元素。调用方能否接受这种变化？用读取和修改两个操作理解接口能承诺什么。

### Protocol：结构化类型 = 鸭子类型 + 检查

**类比**：你不在乎它**叫什么名字**（class），只在乎它**会不会嘎嘎叫**（方法）。

```python
from typing import Protocol

class Drawable(Protocol):
    def draw(self) -> None: ...

class Circle:
    def draw(self) -> None:
        print("画圆")

class Square:
    def draw(self) -> None:
        print("画方")

def render(items: list[Drawable]) -> None:
    for it in items:
        it.draw()

render([Circle(), Square()])     # ✅ 它们都没继承 Drawable，但都"长得像"
```

> 💡 Protocol 是 Python 类型系统里最优雅的设计之一，比 Java 的 interface 灵活。

### 原理推演 · 为什么能读取的类型，未必能作为可写列表传入？

假设一个函数接收 `list[object]`，在里面追加字符串。若允许把 `list[int]` 直接传给它，调用方拿回的整数列表里就混入了文字。这解释了可写 list 的类型参数为何不能任意放宽。若函数只遍历和展示元素，把参数声明为 `Sequence[object]`，就不再承诺 append 能力。外部 JSON 仍要先做运行时校验。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · Ruff 的代码检查与格式化（用到再查）</summary>

用 `ruff check` 发现未使用的导入等问题，用 `ruff format` 统一排版。函数声明返回整数却返回了字符串，应再用静态类型检查器验证。运行时收到的请求体还需要数据校验。

```bash
pip install ruff
ruff check .          # 静态检查
ruff format .         # 自动格式化
```

`pyproject.toml`：

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]  # 错误/未用/import 排序/升级语法/bugbear/简化
```

> 💡 推荐 VSCode 装 "Ruff" 插件，保存自动格式化。

</details>

<details>
<summary>速查 · 常见错误集合（用到再查）</summary>

| 错误 | 原因 | 解决 |
|------|------|------|
| `'type' object is not subscriptable` | Python < 3.9 | 用 `from __future__ import annotations` 或 `from typing import List` |
| `Optional[int]` 还能传 None | 注解只是给工具看 | 用 mypy 检查 / Pydantic 运行时校验 |
| Pydantic v1 用法在 v2 报错 | API 大改 | 看官方迁移指南：v1 `dict()` → v2 `model_dump()` |
| `EmailStr` ImportError | 没装 | `pip install "pydantic[email]"` |
| mypy 太严格、报老代码错 | 一开始就 strict | 渐进开严：先 `disallow_untyped_defs`，再加其他 |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 本课目标：让你的代码"自带说明书"。读 100 行别人的代码，从看 5 分钟变看 30 秒；从"运行时炸了"变"写代码时 IDE 就标红"；学会用 **Pydantic** 优雅地校验输入数据。

**延伸阅读**

- 官方 typing：https://docs.python.org/zh-cn/3/library/typing.html
- mypy 官方文档：https://mypy.readthedocs.io/
- Pydantic v2 文档：https://docs.pydantic.dev/
- ruff 文档：https://docs.astral.sh/ruff/
- PEP 484（类型注解）：https://peps.python.org/pep-0484/
- PEP 544（Protocol）：https://peps.python.org/pep-0544/

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 类型注解写错了为什么程序照样跑**

说明 mypy 报错和 Pydantic 抛 ValidationError 分别发生在什么时候。

**自测 2 · list[int] 为什么不能当 list[float] 用**

解释 TypeVar 如何表达"输入什么类型，返回什么类型"。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 类型注解写错了为什么程序照样跑**

- 直觉：Python 注解只是元数据，运行时默认不检查；mypy 在运行前做静态检查，Pydantic 在运行时校验并转换。
- 卡点：把"有类型注解"当成"运行时安全"；外部 JSON 仍然需要校验。

**2. list[int] 为什么不能当 list[float] 用**

- 直觉：可变容器不变（invariant）：若允许 list[int] 当 list[float]，往里写 1.5 就破坏了原列表的类型。
- 卡点：函数参数写成具体 list 限制了调用方；只读场景用 Sequence 这类协变协议更宽。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Python 类型注解在**运行时默认不强制**（只是元数据，供静态检查器与框架读取）；真正的运行时校验靠 Pydantic 等在边界处解析与验证。
- Pydantic v2 用 `model_config = ConfigDict(...)`、`field_validator`/`model_validator`；`extra='forbid'` 拒绝未声明字段，`str_strip_whitespace=True`、`min_length/max_length` 在入口拦截脏数据，`model_dump()`/`model_validate()` 负责序列化与解析。
- 边界校验不变量：来自网络/LLM 的数据先 `model_validate` 成强类型对象再使用；不要在业务代码里到处 `dict.get()` 猜字段，也不要把校验失败静默吞掉。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课检查清单**

- [ ] 能给函数参数和返回值加正确的类型注解
- [ ] 知道 `Optional[X]` = `X | None`
- [ ] 用过 `Literal` 限定字符串取值
- [ ] 写过一个用 `TypeVar` 的泛型类
- [ ] 写过一个 `Protocol` 接口
- [ ] 在项目里跑过 mypy 和 ruff
- [ ] 用 Pydantic 写过一个 `BaseModel` 并触发过校验错误
- [ ] 选做：把本课实战的 todo 示例用 Pydantic 重构一遍

</details>

## 本课验收

用严格非负整数验证剩余额度。分别传入 `0`、`'0'`、`True`、`-1` 和缺字段。只接受第一个，给另外四个各留一条测试。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

`ge=0` 只约束数值范围。增加 `strict=True` 才能拦住想自动转换为整数的输入。缺字段和传入合法的 0 也要区分。

```python
from pydantic import BaseModel, Field, ValidationError

class Quota(BaseModel):
    remaining: int = Field(strict=True, ge=0)

assert Quota(remaining=0).remaining == 0
for row in [{"remaining": "0"}, {"remaining": True}, {"remaining": -1}, {}]:
    try:
        Quota.model_validate(row)
    except ValidationError as exc:
        print(row, exc.errors()[0]["type"])
    else:
        raise AssertionError(f"误接收 {row}")
```

去掉 `strict=True` 再跑，观察第一条错误接收的输入。不要把 `if not remaining` 当作缺失检查，数值 0 也会被它拦住。

</details>

---

原作者 Karovia · [W08-类型系统与Pydantic](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W08-%E7%B1%BB%E5%9E%8B%E7%B3%BB%E7%BB%9F%E4%B8%8EPydantic.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./12-线程、异步与事件循环.md)　·　[主线目录](./index.md)　·　[下一课 · 14 工程化与发布 →](./14-工程化与发布.md)
