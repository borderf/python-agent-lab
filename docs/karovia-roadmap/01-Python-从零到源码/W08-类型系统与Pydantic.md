# W08 · 类型系统与 Pydantic 📐

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W08-%E7%B1%BB%E5%9E%8B%E7%B3%BB%E7%BB%9F%E4%B8%8EPydantic.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 本周目标：让你的代码"自带说明书"。读 100 行别人的代码，从看 5 分钟变看 30 秒；从"运行时炸了"变"写代码时 IDE 就标红"；学会用 **Pydantic** 优雅地校验输入数据。

---

## 1. 为什么需要类型注解？📜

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

---

<!-- course-supplement: 1. 为什么需要类型注解？📜 -->
### 本节原理 1

#### 深入推导 python-09-31

<!-- theory-begin: python-09-31 -->
def read_count(n: int) 在有注解的情况下仍会接受传入 "3"，Python 把同一个字符串绑定给 n。若函数做 n * 2，得到的是 "33"。静态工具依据注解发现调用点的不一致；运行时需要显式检查或将外部文本转换为整数。

TypedDict 描述字典应有的字段，执行中仍按普通字典访问。用缺字段字典演示会得到 KeyError，说明注解不能在运行时补齐输入。下面的原实验同时观察注解和实际绑定。

##### 注解不改变对象绑定，所以运行时仍要验证

形参注解不会转换实参，也不会在调用时插入检查。类型信息主要给读者和静态工具；真正拒绝坏值的是函数体、验证器或框架执行的代码。TypedDict 构造后仍是 dict，因此注解存在不代表字段已经可信。

```python
# experiment: E18
from typing import TypedDict
def echo(value: int) -> int:
    return value
assert echo("text") == "text"  # type: ignore[arg-type]
class Record(TypedDict):
    count: int
record = Record(count="wrong")  # type: ignore[typeddict-item]
assert type(record) is dict and record["count"] == "wrong"
assert echo.__annotations__["return"] is int
print(echo("text"), type(record).__name__, record["count"], echo.__annotations__["return"] is int)
```

```text
text dict wrong True
```

这里的错误标注只用于观察边界，不是推荐写法。静态工具应直接报告普通调用中的错误，不需要先忽略再运行。
<!-- theory-end -->
<!-- /course-supplement -->

## 2. 基础类型注解 🧱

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

> ⚠️ Python 3.8 及之前要 `from typing import List, Dict, Tuple`，写 `List[int]`。3.9+ 推荐用小写内置 `list[int]`。**本教程默认 3.10+**。

---

<!-- course-supplement: 2. 基础类型注解 🧱 -->
### 本节原理 2

**容器注解为何不能替你检查每项**

list[int] 描述列表元素应为整数，实际对象仍是普通 list。外部值可能含字符串，入口要遍历验证或交给校验模型。

可变 list 的类型关系也要考虑写入，不能任意把 list[子类] 当作可写 list[父类]。
<!-- /course-supplement -->

## 3. typing 模块进阶 🛠️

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

### 🎯 动手练习 8.1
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

---

<!-- course-supplement: 3. typing 模块进阶 🛠️ -->
### 本节原理 3

#### 深入推导 python-09-35

<!-- theory-begin: python-09-35 -->
若返回 data、error 两个可空字段，会出现两者同时为空或都有值的组合。将结果拆成 success 必带 data、invalid 必带原因，再用不可混淆的 kind 值标记。调用方按标签分支后，才能安全使用这类结果独有的字段。

沿一次坏输入追踪标签如何从校验走到 HTTP 或 CLI。若入口把空结果与非法输入映射为相同状态，会丢失控制信息；增加新标签时也要检查全部消费者是否处理它。
<!-- theory-end -->
<!-- /course-supplement -->

## 4. 泛型 TypeVar：给容器一个"占位符" 📦

如果你写了一个"装任何类型的栈"，你不希望写两次（一次给 int 一次给 str）：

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

---

<!-- course-supplement: 4. 泛型 TypeVar：给容器一个"占位符" 📦 -->
### 本节原理 4

**泛型保存输入输出的哪种关系**

first(items: list[T]) -> T 把输入元素类型连到返回，传订单列表就能推断订单。若返回 object，这层关系丢失。

还要处理空输入：抛明确错误或返回 T | None。类型参数不会自动检查数据、复制对象或生成运行时代码。
<!-- /course-supplement -->

## 5. Protocol：结构化类型 = 鸭子类型 + 检查 🦆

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

---

<!-- course-supplement: 5. Protocol：结构化类型 = 鸭子类型 + 检查 🦆 -->
### 本节原理 5

#### 深入推导 python-09-32

<!-- theory-begin: python-09-32 -->
一个函数只需按 ID 查找订单，Protocol 可以描述 get，内存实现和数据库实现都能满足该形状。把调用方的需求收窄到该能力，可替换的范围就清楚。协议不能仅凭签名确认超时、空结果或权限语义，还要用共同契约测试。

泛型把具体类型的对应关系保留下来。first(items: list[T]) -> T 的调用者可从传入的订单列表推断结果为订单。返回 object 会丢失这层信息。泛型依旧需要指定空列表行为，例如显式返回 T | None。
<!-- theory-end -->
<!-- /course-supplement -->

## 6. TypedDict：给字典加结构 📋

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

---

<!-- course-supplement: 6. TypedDict：给字典加结构 📋 -->
### 本节原理 6

**TypedDict 为什么仍会缺字段**

它供静态工具解释字典键，运行时创建的仍是 dict。缺键直接读取会 KeyError，可选键访问仍需存在性检查。

必填、可空、允许缺省是不同维度。部分更新时，缺键表示不改，None 是否表示清空由业务约定。

先预测以下程序的输出，再运行核对。

```python
from typing import TypedDict
class Order(TypedDict):
    cents: int

raw: Order = {}  # A static checker should reject this assignment.
assert type(raw) is dict
try:
    raw["cents"]
except KeyError:
    print("runtime validation is still needed")
else:
    raise AssertionError("expected a missing key")
```

预期输出如下。

```text
runtime validation is still needed
```
<!-- /course-supplement -->

## 7. 类型别名：给复杂类型起小名 🏷️

```python
type UserId = int                       # Python 3.12+ 新语法
type Vector = list[float]
type JSON = dict[str, "JSON"] | list["JSON"] | str | int | float | bool | None

def add_one(uid: UserId) -> UserId:
    return uid + 1
```

---

<!-- course-supplement: 7. 类型别名：给复杂类型起小名 🏷️ -->
### 本节原理 7

**类型别名何时求值有版本差异**

旧式 Name = ... 复用一个类型表达式，Python 3.12 的 type 语句定义类型别名对象并支持延迟求值。Python 3.14 默认注解延迟求值，引入 annotationlib 供工具读取，和仓库 3.12 的普通求值行为不同。

读取不可信注解可能执行表达式，应明确工具边界。[annotationlib 文档](https://docs.python.org/3.14/library/annotationlib.html)
<!-- /course-supplement -->

## 8. mypy：静态类型检查 🔍

安装：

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

---

<!-- course-supplement: 8. mypy：静态类型检查 🔍 -->
### 本节原理 8

**mypy 怎样使用可见契约**

它分析源文件和 stub 描述的类型，依赖信息缺失或出现 Any 会削弱检查。返回注解与实际返回不一致能被查出，是否真的超时和数据库约束仍需执行测试。

记录检查范围与配置，避免只检查一小块就推断整个服务类型安全。
<!-- /course-supplement -->

## 9. ruff：超快的代码风格 + 类型检查工具 ⚡

ruff 用 Rust 写，比 flake8 / black / isort 快 10-100 倍。**一个工具替代三个**。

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

---

<!-- course-supplement: 9. ruff：超快的代码风格 + 类型检查工具 ⚡ -->
### 本节原理 9

**Ruff 的检查边界**

Ruff 做 lint 与格式处理，可发现未使用导入等问题，完整的类型关系分析仍需 mypy 或其他类型检查器。格式化调整源码排版，不能判断金额是否应包含退款。

让格式、lint、类型和行为测试各给出可复现反馈，知道一个绿灯具体覆盖了什么。
<!-- /course-supplement -->

## 10. Pydantic v2：数据校验之王 🛡️

类比：dataclass 是"自动写 `__init__` 的傻瓜模式"，Pydantic 是"dataclass + 在运行时检查类型 + 自动转换 + 错误信息漂亮"。

安装：

```bash
pip install pydantic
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

### 序列化：model_dump / model_dump_json

```python
print(u.model_dump())              # 转 dict
print(u.model_dump_json(indent=2)) # 转 JSON
```

### 反序列化

```python
data = '{"id": 2, "name": "Bob", "age": 30, "email": "b@x.com"}'
u2 = User.model_validate_json(data)
print(u2)
```

---

<!-- course-supplement: 10. Pydantic v2：数据校验之王 🛡️ -->
### 本节原理 10

#### 深入推导 python-09-34

<!-- theory-begin: python-09-34 -->
模型验证读取字段，然后按模型规则验证、转换，最后产出可读取的结构。宽松校验可能把 "1990" 转成 1990；订单 JSON 要拒绝文本金额时应使用严格约束。运行时验证也有层次：单字段类型能通过，同一对象的金额和币种组合仍可能非法。

写两条反例，一条类型错误，一条跨字段条件错误，并检查它们在不同规则处失败。未知字段是否允许由接口契约确定，新增只读展示字段与执行写操作对宽松度的需求可能不同。
<!-- theory-end -->
<!-- /course-supplement -->

## 11. 实战：用 Pydantic 重构 W3 的 cli-todo 🎯

W3 的 todo 是一个 list of dict，没校验，乱传值会出各种问题。我们用 Pydantic 重写：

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

### 🎯 动手练习 8.2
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

---

<!-- course-supplement: 11. 实战：用 Pydantic 重构 W3 的 cli-todo 🎯 -->
### 本节原理 11

#### 深入推导 python-09-33

<!-- theory-begin: python-09-33 -->
row.get("amount_cents") 会把缺字段和明确 null 读成相同的 None。新增操作可以一起拒绝；部分更新需要区分缺字段沿用旧值、null 请求清空。先用成员检查区分存在性，再验证值。

0 分可以合法，if not amount 会把它也判缺失。bool 又是 int 的子类，isinstance(True, int) 成立；若金额必须是精确的整数类型，用 type(value) is int 再检查非负范围。

用下方实验核对上述结果。先预测每个断言，再运行。

```python
# theory-example: P09C
missing = {}
explicit_null = {"cents": None}
zero = {"cents": 0}
assert missing.get("cents") is explicit_null.get("cents") is None
assert "cents" not in missing and "cents" in explicit_null
assert not zero["cents"] and type(zero["cents"]) is int
assert isinstance(True, int) and type(True) is not int
```
<!-- theory-end -->
<!-- /course-supplement -->

## ✅ 本周检查清单

- [ ] 能给函数参数和返回值加正确的类型注解
- [ ] 知道 `Optional[X]` = `X | None`
- [ ] 用过 `Literal` 限定字符串取值
- [ ] 写过一个用 `TypeVar` 的泛型类
- [ ] 写过一个 `Protocol` 接口
- [ ] 在项目里跑过 mypy 和 ruff
- [ ] 用 Pydantic 写过一个 `BaseModel` 并触发过校验错误
- [ ] 把 W03 的 cli-todo 用 Pydantic 重构了

## 🐛 常见错误集合

| 错误 | 原因 | 解决 |
|------|------|------|
| `name 'list' is not subscriptable` | Python < 3.9 | 用 `from __future__ import annotations` 或 `from typing import List` |
| `Optional[int]` 还能传 None | 注解只是给工具看 | 用 mypy 检查 / Pydantic 运行时校验 |
| Pydantic v1 用法在 v2 报错 | API 大改 | 看官方迁移指南：v1 `dict()` → v2 `model_dump()` |
| `EmailStr` ImportError | 没装 | `pip install "pydantic[email]"` |
| mypy 太严格、报老代码错 | 一开始就 strict | 渐进开严：先 `disallow_untyped_defs`，再加其他 |

## 📚 延伸阅读

- 官方 typing：https://docs.python.org/zh-cn/3/library/typing.html
- mypy 官方文档：https://mypy.readthedocs.io/
- Pydantic v2 文档：https://docs.pydantic.dev/
- ruff 文档：https://docs.astral.sh/ruff/
- PEP 484（类型注解）：https://peps.python.org/pep-0484/
- PEP 544（Protocol）：https://peps.python.org/pep-0544/

> 🎉 学完本章，你的代码已经"自带说明书"。下周我们把它**打包发布到 PyPI**，让全世界 `pip install` 你的工具。
