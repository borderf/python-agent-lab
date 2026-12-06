# W08 · 类型系统与 Pydantic 📐

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W08-%E7%B1%BB%E5%9E%8B%E7%B3%BB%E7%BB%9F%E4%B8%8EPydantic.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“原理深挖”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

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
### 原理深挖 1 · 注解是元数据：求值一次，检查零次

**问题**：上面说"注解不会在运行时检查"，可 `add(a: int, b: int)` 明明写了 `int`，Python 为什么不在调用时拒绝 `add("1", 2)`？注解这行字到底在什么时候被谁"用掉"了？

**机制推导**：执行 `def` 语句时，解释器做几件事：求值默认参数、求值注解表达式并把结果存进函数对象的 `__annotations__` 字典、创建函数对象并绑定函数名。注意注解只是**普通表达式**——求值后作为元数据存放，仅此而已。而函数调用的执行路径（绑定实参 → 执行函数体）根本不读 `__annotations__`，没有任何一步拿实参和注解比对。所以注解的命运是"定义时求值一次，调用时检查零次"：`scale("3")` 把字符串原样绑定给 `n`，`n * 2` 走的是字符串重复语义，得到 `"33"`。

那注解给谁用？给**另一条路径**上的工具：mypy 或 IDE 读取源码中的签名，在调用点推断实参类型并与形参注解比对，在执行之前就报告不匹配。同一段注解，静态工具消费它做推理，解释器只把它存起来。这解释了渐进类型（gradual typing，允许有注解与无注解代码混用）的收益边界：检查强度取决于类型信息的完整度——从已知函数返回的 `int` 能沿调用链传播，而从无类型库或 `Any` 进入的数据是盲区，任何操作都被放行。

由此推出分层设计：外部 JSON、文件、命令行输入先在边界做**运行时验证**（显式检查或 Pydantic），把不可信数据变成可信值；内部逻辑再依赖静态契约传播类型。静态检查、边界校验和测试提供三种不同证据，谁也替代不了谁。[typing 的运行时边界](https://docs.python.org/3.12/library/typing.html)

**对照实验**：先预测输出再运行。第一段钉住"注解不拦截坏值"，第二段用一个带副作用的注解表达式钉住"求值发生在 def 时、且只发生一次"。

```python
def scale(n: int) -> int:
    return n * 2

assert scale("3") == "33"
assert scale.__annotations__ == {"n": int, "return": int}

log = []
def mark():
    log.append("evaluated")
    return int

def f(x: mark()) -> int:
    return x

assert log == ["evaluated"]      # def 语句执行时求值了一次
f("bad"); f(1)
assert log == ["evaluated"]      # 调用时不再求值，更不会检查
print(scale("3"), scale(3), log)
```

```text
33 6 ['evaluated']
```

`scale("3")` 返回 `"33"` 证明调用路径没有检查；两次调用 `f` 后 `log` 仍只有一个元素，证明注解表达式不是每次调用都执行——它只是定义时的一段普通求值。

**边界与常见误解**：`__annotations__` 是普通字典，运行时可以改写，但这既不影响函数行为，也骗不过读源码的静态工具。"def 时求值一次"是 3.13 及之前的行为，3.14 起注解默认惰性求值（PEP 649），读取方式随版本变化（见第 7 节的 annotationlib 链接）。想在运行时强制执行类型，必须有人写执行检查的代码：`isinstance`、Pydantic（第 10 节）或 typeguard 这类第三方库。类型系统也判断不了"金额是否漏算退款"这类业务不变量，那要靠设计与测试。

**对应基础知识**：[PY09 · 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行) · [深入推导 python-09-31](#深入推导-python-09-31)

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


### 深入精讲：类型系统、校验模型与接口契约

<!-- lesson-begin: python-book-09 -->

#### PY09 · 1. 学习目标与前置知识

| 任务卡 | 内容 |
| --- | --- |
| 接收上一章产物 | 第8章的 A/B 订单字典、区间报告和 SQLite 表结构 |
| 本章只新增 | 类型注解、TypedDict、Protocol、运行时校验与 Pydantic 边界模型 |
| 交付 | B09 的订单输入输出契约，以及 F09 的严格 Pydantic `OrderModel` |
| 怎样验收 | 静态检查发现错误调用；字符串或 bool 金额、缺字段、额外字段、非法状态在入口被拒绝 |

**本章从这里开始：** 同一张订单可能来自 JSON、SQLite 或未来的 HTTP。注解能让工具提前发现调用错误，却不能阻止运行时传入坏值。本章把“工具能检查什么”和“入口真正拒绝什么”分开。

前置是第4、6–8章。继续使用 A=Alice、1990 分、paid，B=Bob、1000 分、pending。


**先验证这个问题。** 注解写了整数，为什么 `True` 仍可能通过一次类型判断？对照静态诊断和运行结果，再把同一规则迁移到 [Agent 工具参数](../08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md)。


#### PY09 · 2. 基础知识讲解

##### PY09 · 2.1 注解描述调用关系，不改变执行

[对应原理 3.1 注解与运行值在哪一次调用相遇](#py09--31-注解与运行值在哪一次调用相遇)


用同一份坏金额分别走静态检查和运行入口。比较诊断出现的时刻，以及坏值是否已经交给业务函数。下一步用严格校验把异常固定在外部数据进入系统的位置。

TypedDict 描述字典的键和值类型，运行时仍是普通 dict。`Any` 会放弃重要检查，`object` 则要求先确认类型或能力。注解、静态检查和运行时验证分别解决说明、提前发现和不可信输入三个问题。

| 机制 | 什么时候起作用 | 不能替代什么 |
| --- | --- | --- |
| 注解与mypy | 写代码和检查代码时 | 不会在函数调用处自动拒绝坏值 |
| TypedDict | 静态检查字典字段形状 | 构造时仍是dict，不检查JSON值 |
| Protocol | 静态检查所需调用接口 | 不保证实现的业务行为一致 |
| Pydantic等验证器 | 模型实际接收数据时 | 不证明权限、外部事实和跨表一致性 |

```python
from typing import TypedDict
class Row(TypedDict):
    amount_cents: int
row = Row(amount_cents="1990")
print(type(row).__name__, row, isinstance(True, int))
```

```text
dict {'amount_cents': '1990'} True
```

运行后 `Row(...)` 只是构造普通字典，字符串没有被转换；第二项说明bool能被 `isinstance` 判为整数，因此严格金额还要排除它。这个块用于观察边界，不是合法输入示例。

###### PY09 · 案例推进：先让工具看见契约

把 `total([1, "2"])` 交给 mypy，会在运行前报告列表元素类型不匹配；直接执行则要等 `sum` 遇到字符串才抛 `TypeError`。修复后应保留诊断原文和退出码，不能仅靠 `Any` 或 `type: ignore` 让提示消失。

##### PY09 · 2.2 用 Protocol 表达可替换能力，用泛型保留关系

[对应原理 3.2 协议与泛型分别保留协作者能力和类型关系](#py09--32-协议与泛型分别保留协作者能力和类型关系)


`Mapping`、`Sequence` 表达读取能力，不要求调用方拿到可变 list；`Callable` 表达可调用对象。`Protocol` 声明协作者需要的方法形状，实现无需显式继承。`@runtime_checkable` 也只检查所需成员是否存在，不检查完整签名、类型或业务语义；相同签名仍不保证未知 ID、异常、顺序和副作用一致。

`TypeVar` 或 3.12 的类型参数语法可表达“返回类型与输入元素类型对应”，例如 `first(Sequence[T]) -> T | None`。它不是 `Any`，但也不应为每个简单函数增加抽象。先有真实复用点，再引入泛型。

```python
from typing import Protocol, TypeVar, runtime_checkable
@runtime_checkable
class Named(Protocol):
    def name(self) -> str: ...
class Item:
    def name(self) -> str: return "A"
T = TypeVar("T")
def first(items: list[T]) -> T | None:
    return items[0] if items else None
print(isinstance(Item(), Named), first([1, 2]), first([]))
```

```text
True 1 None
```

`Named` 检查 `name` 成员是否存在，不执行它或检查返回是否为文本；本例返回恰好合法。`TypeVar` 让同一 `first` 用于整数列表时仍声明为返回 `int | None`，不是把所有元素放宽成 `Any`。空列表返回 `None`，调用方必须处理。

##### PY09 · 2.3 外部输入先收窄，再变成可信值

[对应原理 3.3 边界如何区别缺失、空值、零和布尔](#py09--33-边界如何区别缺失空值零和布尔)


类型收窄是逐步确认：先确认是 Mapping，再确认字段存在，最后确认值是非负整数。`bool` 是 `int` 的子类，所以 `isinstance(True, int)` 为真；“只收实际整数”的金额契约要用 `type(value) is int`。`cast` 只改变检查器的看法，不转换或校验对象。

###### PY09 · 案例推进：运行时逐层拒绝坏金额

```python
# study-example: S09E
from collections.abc import Mapping
def read_amount(raw: object) -> int:
    if not isinstance(raw, Mapping) or "amount_cents" not in raw:
        raise ValueError("缺少amount_cents")
    value = raw["amount_cents"]
    if type(value) is not int or value < 0:
        raise ValueError("必须为非负整数分")
    return value
assert read_amount({"amount_cents": 0}) == 0
print(read_amount({"amount_cents": 0}))
for bad in ({}, {"amount_cents": None}, {"amount_cents": True}, {"amount_cents": "10"}):
    try:
        read_amount(bad)
    except ValueError as error:
        print(str(error))
    else:
        raise AssertionError("非法输入不能通过")
```

```text
0
缺少amount_cents
必须为非负整数分
必须为非负整数分
必须为非负整数分
```

0通过；空字典先倒在“键存在”检查，None、True和字符串都倒在“实际整数”检查。`type(value) is not int`不会把bool算作金额；负整数则继续由 `value < 0` 拒绝。

通过校验的字典以后仍可能被其他代码修改；入口通过不等于永久可信。需要封闭规则时，转成受控模型并限制公开修改方式。

##### PY09 · 2.4 Pydantic 把声明变成运行时验证

[对应原理 3.4 Pydantic 在什么时候改变输入](#py09--34-pydantic-在什么时候改变输入)


Pydantic v2 用字段类型、`Field` 约束和模型配置验证输入。`strict=True` 按所选类型严格拒绝不匹配值，`extra="forbid"` 拒绝额外字段；不要把它理解成所有 Python/JSON 入口都绝不转换，应按实际入口核对转换表。

模型验证也不能证明合同金额、身份权限或引用事实。结构检查之后仍要执行跨字段规则、授权和业务校验。

###### PY09 · 案例推进：严格订单模型拒绝三类坏值

```python
# framework-example: F09
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
class OrderModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: str = Field(min_length=1)
    amount_cents: int = Field(ge=0)
    status: Literal["paid", "pending", "cancelled"]
    @classmethod
    def from_row(cls, row):
        model = cls.model_validate(row)
        if not model.id.strip():
            raise ValueError("id去空白后不能为空")
        return model
valid = OrderModel.from_row({"id": "A", "amount_cents": 1990, "status": "paid"})
assert valid.amount_cents == 1990
for bad in (True, "1990", -1):
    try:
        OrderModel.from_row({"id": "A", "amount_cents": bad, "status": "paid"})
    except ValidationError:
        pass
    else:
        raise AssertionError("入口应拒绝非法金额")
for row in ({"id": " ", "amount_cents": 1, "status": "paid"},
            {"id": "A", "amount_cents": 1, "status": "closed"},
            {"id": "A", "amount_cents": 1, "status": "paid", "extra": 1}):
    try:
        OrderModel.from_row(row)
    except (ValidationError, ValueError):
        pass
    else:
        raise AssertionError(row)
```

F09 是框架示例，由文本校验器检查语法；运行它需要项目已有 Pydantic v2 环境。本章不修改依赖文件，也不把它算作标准库离线示例。

###### PY09 · 缺失、None 与零值是三种契约

“键可以不传”与“键必须存在但值可为 None”不同。`NotRequired` 描述键是否必须出现，`str | None` 描述值的类型；0 是实际数值，不能用 `or` 统一吞掉。

```python
# study-example: S09D
from typing import NotRequired, TypedDict
class Change(TypedDict):
    amount_cents: int | None
    note: NotRequired[str]
one: Change = {"amount_cents": None}
two: Change = {"amount_cents": 0, "note": ""}
assert "note" not in one and two["note"] == ""
assert one["amount_cents"] is None and two["amount_cents"] == 0
print(one, two, "note" in one, "note" in two)
```

```text
{'amount_cents': None} {'amount_cents': 0, 'note': ''} False True
```

TypedDict 仍不执行验证；从 JSON 收到缺失 `amount_cents` 时，入口必须拒绝。

同样看到 JSON 中的 `1990` 和 `"1990"`，入口层可以选择拒绝文本，也可以明确支持旧格式并仅在入口转换一次。写两条测试记录这个决定，确保运算层只收到整数分。再加 `true`，核对你的校验是否把 Python 的 `bool` 意外当成金额整数。

##### PY09 · 2.5 用联合类型与标签区分不同结果

[对应原理 3.5 结果标签为什么比几个可空字段稳](#py09--35-结果标签为什么比几个可空字段稳)


查询结果常见为“找到订单”或“没有订单”。用 `Literal` 标签把两种字典形状组成联合类型，调用方先判断 `kind`，再访问对应字段，静态工具也能收窄可选成员。这比返回 `dict | None` 更明确，但运行时仍要由构造函数保证标签与字段一致。
```python
from typing import Literal, TypedDict
class Found(TypedDict):
    kind: Literal["found"]
    order_id: str
class Missing(TypedDict):
    kind: Literal["missing"]
LookupResult = Found | Missing
def lookup(rows, order_id) -> LookupResult:
    return {"kind": "found", "order_id": order_id} if any(row["id"] == order_id for row in rows) else {"kind": "missing"}
found = lookup([{"id": "A"}], "A")
missing = lookup([{"id": "A"}], "B")
if found["kind"] == "found": assert found["order_id"] == "A"
else: raise AssertionError("应找到A")
assert missing == {"kind": "missing"}
print(found, missing)
```

```text
{'kind': 'found', 'order_id': 'A'} {'kind': 'missing'}
```

`found`和`missing`的键集合不同。调用方先按kind分支，找到时才读order_id；只返回 `dict | None` 时，这个区别只能藏在约定里。运行时若收到`{"kind":"found"}`却缺order_id，TypedDict不会替你补齐。

需要表达“值为真就说明它是某类型”时，可用 `TypeGuard` 声明类型收窄谓词；它同样只是给静态工具的承诺，谓词本身写错仍会误判。联合类型也不替代跨字段业务校验，例如找到订单不等于当前用户有权读取。

#### PY09 · 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

##### PY09 · 3.1 注解与运行值在哪一次调用相遇

完整原理与实验已合并到[统一课程的对应位置](#深入推导-python-09-31)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#python-09-31 -->

###### PY09 · 注解不改变对象绑定，所以运行时仍要验证

[阅读合并后的讲解与实验](#深入推导-python-09-31)。

[回看 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行) · [继续 2.2 用 Protocol 表达可替换能力，用泛型保留关系](#py09--22-用-protocol-表达可替换能力用泛型保留关系)

##### PY09 · 3.2 协议与泛型分别保留协作者能力和类型关系

完整原理与实验已合并到[统一课程的对应位置](#深入推导-python-09-32)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#python-09-32 -->

[回看 2.2 用 Protocol 表达可替换能力，用泛型保留关系](#py09--22-用-protocol-表达可替换能力用泛型保留关系) · [继续 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值)

##### PY09 · 3.3 边界如何区别缺失、空值、零和布尔

完整原理与实验已合并到[统一课程的对应位置](#深入推导-python-09-33)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#python-09-33 -->

[回看 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值) · [继续 2.4 Pydantic 把声明变成运行时验证](#py09--24-pydantic-把声明变成运行时验证)

##### PY09 · 3.4 Pydantic 在什么时候改变输入

完整原理与实验已合并到[统一课程的对应位置](#深入推导-python-09-34)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#python-09-34 -->

[回看 2.4 Pydantic 把声明变成运行时验证](#py09--24-pydantic-把声明变成运行时验证) · [继续 2.5 用联合类型与标签区分不同结果](#py09--25-用联合类型与标签区分不同结果)

##### PY09 · 3.5 结果标签为什么比几个可空字段稳

完整原理与实验已合并到[统一课程的对应位置](#深入推导-python-09-35)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#python-09-35 -->

[回看 2.5 用联合类型与标签区分不同结果](#py09--25-用联合类型与标签区分不同结果) · [第 4 节综合走查](#py09--4-示例与逐步走查)

#### PY09 · 4. 示例与逐步走查

B09 给第8章的两行订单补齐输入、仓储和报告契约。输入仍是 A/B；输出仍是 2 单、已支付 1990 分。

##### PY09 · 4.1 输入：字段和状态写成类型

###### PY09 · 案例推进：字段形状先写成声明

`OrderRow` 要求 id/user 为文本，金额为整数，状态为三个 Literal 之一，`paid_at` 可为文本或 None。它描述形状，构造时不自动验证。

##### PY09 · 4.2 边界：仓储只承诺按 ID 查询

###### PY09 · 案例推进：未知 ID 与零金额分开表示

`OrderStore` 是 Protocol，内存实现按 ID 返回订单或 None。业务函数只依赖这个能力，不关心底层是字典、文件还是数据库；未知 ID 与零金额仍由返回值区分。

##### PY09 · 4.3 输出：报告字段固定为整数

###### PY09 · 案例推进：2 单与 1990 分分别断言

`summarize` 只统计已支付订单，返回 `order_count` 和 `paid_amount_cents` 两个整数。结构、业务过滤和持久化正确性是三项独立证据。

```python
# book-example: B09
from typing import Literal, Protocol, TypedDict
Status = Literal["paid", "pending", "cancelled"]
class OrderRow(TypedDict):
    id: str
    user: str
    amount_cents: int
    status: Status
    paid_at: str | None
class Report(TypedDict):
    order_count: int
    paid_amount_cents: int
class OrderStore(Protocol):
    def get(self, order_id: str) -> OrderRow | None: ...
class MemoryStore:
    def __init__(self, rows): self.rows = {row["id"]: row for row in rows}
    def get(self, order_id: str) -> OrderRow | None: return self.rows.get(order_id)
def summarize(store: OrderStore) -> Report:
    orders = [store.get(order_id) for order_id in ("A", "B")]
    if any(order is None for order in orders):
        raise ValueError("订单不存在")
    return {"order_count": len(orders),
            "paid_amount_cents": sum(o["amount_cents"] for o in orders if o and o["status"] == "paid")}
rows: list[OrderRow] = [
    {"id": "A", "user": "Alice", "amount_cents": 1990, "status": "paid",
     "paid_at": "2026-11-04T10:00:00+08:00"},
    {"id": "B", "user": "Bob", "amount_cents": 1000, "status": "pending", "paid_at": None},
]
assert summarize(MemoryStore(rows)) == {"order_count": 2, "paid_amount_cents": 1990}
assert MemoryStore(rows).get("missing") is None
store = MemoryStore(rows)
print(summarize(store), store.get("missing"))
```

```text
{'order_count': 2, 'paid_amount_cents': 1990} None
```

#### PY09 · 5. 动手练习

##### PY09 · 本章累计任务：拒绝不合法外部值

给 B09 增加运行时入口：用 `read_amount` 的逐层检查验证 A/B，拒绝 `"1990"`、True、负数、缺字段和额外字段；状态也必须在三个 Literal 内。保留静态类型声明，不用 `Any` 绕过检查。第10章4.4的 S10D 会用同一张坏输入参数表直接测试你写的入口，函数名按你的实现调整。

##### PY09 · L19：可替换仓储与泛型（P38）

定义按 ID 获取订单的 Protocol，内存和文件实现都让未知 ID 返回 None。再用 TypeVar 或 3.12 类型参数语法实现一个真实需要的通用结果容器。

验收：业务函数切换实现无需改代码；静态检查发现错误返回类型；说明签名匹配不验证所有字段和业务语义。

#### PY09 · 6. 验收与自测

**验收命令：** 将 B09 保存为 `order_contract.py`，运行 `python order_contract.py && uv run --frozen mypy --no-incremental order_contract.py`。断言通过，mypy 应报告 `Success: no issues found`。

| 操作 | 预期 | 证据 |
| --- | --- | --- |
| 运行B09并查询missing | 输出2单、1990分和None | B09最后一行stdout与两个原断言 |
| 把TypedDict金额改成字符串并交给mypy | 检查阶段报类型错误，不运行坏输入 | mypy诊断及非零退出码 |
| 调用read_amount四类坏值 | 缺键一次、非法金额三次被拒绝 | S09E五行输出 |
| 把Found改为缺order_id | 静态检查能发现缺键，运行时构造仍不会自动拒绝 | 类型声明与联合类型输出的区别 |
| 单独运行F09 | 已有Pydantic v2环境才执行；非法金额/状态/额外字段被拒绝 | ValidationError或约定ValueError |

**验收产物：** `order_contract.py` 中的 `OrderRow`、`Report`、`OrderStore` 和可替换的内存实现。F09 单独在已有 Pydantic v2 环境运行，不替代本章离线契约；文本静态验证只检查其语法，不冒充运行通过。

<details>
<summary>先预测，再查看自测答案</summary>

1. TypedDict 不会验证 JSON；运行时仍要检查字段、类型和状态。
2. `isinstance(True, int)` 为真，严格金额入口应使用 `type(value) is int` 并检查范围。
3. 两个 `get` 签名相同，不代表未知 ID、异常和副作用语义相同；用同一组行为案例验证。

</details>

#### PY09 · 7. 面试问答与迁移

**问：Protocol 与继承接口有何区别？** Protocol 按所需成员做结构检查，不要求显式继承；ABC 在显式层次中限制抽象类实例化。两者都不证明业务语义，runtime_checkable 也不等于完整签名和行为验证。

**问：TypedDict、dataclass、Pydantic 能互相替代吗？** 不能。TypedDict 偏字典形状，dataclass 生成对象样板代码，Pydantic 提供运行时验证；可组合使用，但都不能单独证明授权和事实正确。

**问：类型正确为何仍可能破坏业务规则？** 合法整数金额仍可能单位错误，合法 ID 可能属于另一租户，合法日期也可能倒挂。结构、跨字段规则、授权和事实核对要分层。

**迁移：** 把内存仓储换成 SQLite 实现，保持 `get` 的返回和未知 ID 约定；数据库类型转换错误应在适配器变成统一契约错误，不能泄漏为另一种 `None`。

#### PY09 · 8. 本章小结与参考

- 注解描述调用关系，静态检查提前发现错误，运行时验证保护真实入口。
- TypedDict 描述字典形状；Protocol 表达可替换能力，二者都不自动验证行为。
- 泛型保留输入输出类型关系，但应在真实复用点使用。
- 严格金额要排除 bool；缺失、None、零值和额外字段分别处理。
- Pydantic 把字段声明变成运行时验证，之后仍要做业务规则和授权检查。

下一章用 pytest 把 A/B、未知 ID、坏金额和输入副作用变成会失败的断言，再调试失败并用日志保留定位线索。

官方参考：[typing](https://docs.python.org/zh-cn/3.12/library/typing.html)、[类型提示](https://docs.python.org/zh-cn/3.12/library/typing.html)、[Pydantic v2](https://docs.pydantic.dev/latest/)。

<!-- lesson-end -->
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
### 原理深挖 2 · 容器注解与不变性：能写的容器为什么不能"放宽"元素类型

**问题**：`scores: list[int] = [90, "80"]` 赋值那一刻，Python 会逐个检查元素吗？既然狗是动物，为什么不能把 `list[Dog]` 传给期望 `list[Animal]` 的函数？`str | None` 里的"可选"，是不是说参数可以不传？

**机制推导**：容器注解同样是元数据。`list[int]` 这个表达式在运行时产生一个供工具使用的泛型别名对象，而列表本身仍是普通 `list`——没有包装层，没有元素遍历。坏元素 `"80"` 会一直潜伏，直到 `sum` 真正对它做加法才抛 `TypeError`：错误被推迟，爆炸点离注入点很远。这正是"注解不验证"的代价，也是外部列表必须逐元素校验（或用 Pydantic 的 `list[int]` 字段，它会真的遍历）的原因。

不变性（invariance）可以从写入通道推导出来。假设 `list[Dog]` 能当作 `list[Animal]` 用：调用者按 `Animal` 的契约 `append` 一只猫——完全合法，猫也是动物；但原持有者取出元素调用 `.bark()` 就炸了。矛盾的根源是可变容器同时扮演两个角色：**读出来源**希望协变（读出的 Dog 可以当 Animal 用），**写入目标**希望逆变（只有能装任何 Animal 的容器才接受写入）。两个方向的要求同时成立，唯一解就是不变——元素类型必须严格一致。而只读的 `Sequence[Animal]` 没有写入通道，协变是安全的，这就是"参数尽量声明只读接口"的类型论依据。

"可选"一词其实覆盖三种正交含义：`T | None` 描述**值域**（值可能是 None）；默认值描述**参数可否省略**；`NotRequired` 描述**字典键是否必须出现**。`x: int | None = None` 是"可省略且可为 None"，`x: int | None`（无默认值）则必须传、但可以传 None。取成员前要先排除 None，这与参数能否省略是两回事。

**对照实验**：三个反直觉点各钉一个断言——坏元素延迟爆炸、`bool` 混进整数列表、None 取成员失败。

```python
scores: list[int] = [90, "80"]   # 注解不遍历检查元素
assert type(scores) is list and scores[1] == "80"
try:
    sum(scores)
except TypeError:
    print("坏元素直到真正参与运算才爆炸")

flags: list[int] = [True, False]  # bool 是 int 子类，字面量按上下文推断也静态合法
assert sum(flags) == 1
print("sum(flags) =", sum(flags))

def find(name: str) -> str | None:
    return None

value = find("x")
assert value is None
try:
    value.upper()
except AttributeError:
    print("取成员前必须先排除 None")
```

```text
坏元素直到真正参与运算才爆炸
sum(flags) = 1
取成员前必须先排除 None
```

`sum(flags) == 1` 最值得警惕：`bool` 是 `int` 的子类，`True` 被当成 1 参与求和。"只收实际整数"的金额契约必须额外排除 bool（`type(v) is int`），这在 2.3 小节展开。

**边界与常见误解**：不变性针对**可变**容器；`Sequence`、`Mapping` 等只读接口协变，不可变的 `tuple` 也允许元素子类型替换。别把"元素类型注解"当成"元素已验证"——注解只约束静态推断，运行时的坏元素要等到使用才暴露。三种"可选"对应 lesson 里"缺失、None 与零值是三种契约"的讨论：键缺失、值为 None、值为 0 必须分别处理，不能用一个 `or` 统一吞掉。

**对应基础知识**：[PY09 · 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行)（容器注解同样"描述而不执行"） · [PY09 · 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值)（None 与 bool 的边界处理）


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
### 原理深挖 3 · 联合与字面量：把"可能的世界"写进类型，再靠收窄回到确定

**问题**：上表说 `Literal["r", "w", "a"]` 只允许三个值，那真传 `"x"` 会发生什么？`str | int` 两种都收，为什么不能直接对参数调 `.upper()`？`Any` 是"关掉检查"，它和"什么都能装"的 `object` 差在哪？

**机制推导**：联合类型描述的是**可能性的集合**。检查器面对 `str | int` 的值，只允许对"每个成员都合法"的操作放行——`.upper()` 只对 `str` 合法，所以必须先**收窄**（narrowing，把可能类型集合缩小）。收窄是流敏感分析：`isinstance(raw, int)` 为真的分支里，检查器把 `raw` 的类型缩小为 `int`；else 分支里缩小为 `str`。同一个名称在不同程序点可以有不同类型。检查器内置了对 `isinstance`、`is None`、与字面量比较等判断的收窄效果建模；普通业务谓词没有这种建模，返回真也不会自动收窄——`TypeGuard` 就是手工向检查器声明"此谓词有收窄效果"，声明错了，静态推理就建立在错误承诺上。

`Literal` 把类型从"所有 str"缩小到"三个具体值"，让检查器能做穷尽性检查：所有分支处理完后，它知道剩余代码不可达。但它同样只是静态元数据——运行时 `"x"` 照传不误。补救很优雅：`get_args(Mode)` 能在运行时取回允许值元组，一行 `value in get_args(Mode)` 就把静态承诺变成了运行时检查，静态声明与运行时校验共用同一份事实来源。

`Any` 与 `object` 的区别在于**流向**。`Any` 是双向逃生门：任何值能流入，任何操作能流出，错误沿它无声传播；`object` 是类型格的顶端：任何值能流入，但没有任何具体操作能流出，必须先 `isinstance` 收窄才能使用。给外部数据标 `object` 等于强制自己写校验代码；标 `Any` 只是把"未知"抹掉了。`Callable` 则只描述调用签名，不承诺无副作用、不承诺异常行为。

**对照实验**：验证 Literal 不拦截运行时坏值，但允许值可以作为数据取回；再验证 isinstance 收窄后两个分支各自合法。

```python
from typing import Literal, get_args

Mode = Literal["r", "w", "a"]
def open_file(path: str, mode: Mode) -> str:
    return f"{path}:{mode}"

assert open_file("a.txt", "x") == "a.txt:x"   # 非法字面量运行时照样通过
assert get_args(Mode) == ("r", "w", "a")
assert "x" not in get_args(Mode)              # 一行就能补上运行时检查

def parse(raw: str | int) -> int:
    if isinstance(raw, int):
        return raw            # 此分支检查器知道 raw 是 int
    return int(raw)           # 此处收窄为 str

assert parse("20") == 20 and parse(18) == 18
print(open_file("a.txt", "x"), get_args(Mode))
```

```text
a.txt:x ('r', 'w', 'a')
```

`"x"` 顺利通过函数体，证明 Literal 不在运行时拦截；`get_args` 取回的元组让"允许哪些值"变成可编程的事实，而不是只存在于注释里的约定。

**边界与常见误解**：`Literal` 的值必须是编译期常量，网络传来的字符串不受它约束，入口仍要 `in get_args(...)` 或交给 Pydantic 的 Literal 字段。收窄结论对可变数据会失效：检查完列表元素类型后若有人 `append`，之前的结论不再可靠，检查器对此保守处理。联合类型也不替代业务校验——"找到订单"不等于"有权读取"。用 `Literal` 标签把不同结果形状组成联合，是下面的深入推导要展开的工程应用。

**对应基础知识**：[PY09 · 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值) · [PY09 · 2.5 用联合类型与标签区分不同结果](#py09--25-用联合类型与标签区分不同结果) · [深入推导 python-09-35](#深入推导-python-09-35)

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
### 原理深挖 4 · 泛型：类型参数是一次调用内的联立方程

**问题**：`Stack(Generic[T])` 里的 `T` 到底是什么类型？`s: Stack[int] = Stack()` 之后，运行时会不会生成一个"只装 int 的栈"来拦住 `push("oops")`？`first` 返回 `object` 也能接受任何列表，它比 `list[T] -> T` 差在哪？

**机制推导**：`TypeVar` 在运行时只是一个占位符对象，在静态检查时是**约束变量**。检查器对每次调用做"解方程"：`push(1)` 产生约束"T 至少是 int"，与声明 `Stack[int]` 联立得 T=int；`push("oops")` 产生"T 至少是 str"，与 int 矛盾，于是报错。关键在于同一个 `T` 把一次调用中的多个位置**关联**起来：`first(items: list[T]) -> T` 保证"进去的元素类型 = 出来的类型"。返回 `object` 虽然也接受任何输入，但输出类型与输入断开了联系——调用方拿到 `object` 后还得再收窄一次，信息在签名处就丢了。泛型的价值不是"能接受很多类型"，而是"保留类型之间的对应关系"。

运行时则是**擦除**的：`Stack[int]` 产生一个泛型别名对象（它的 `__origin__` 就是 `Stack`），调用它构造的仍是普通 `Stack` 实例——`type(s) is Stack`，没有生成任何特化类，`push` 里也没有插入检查。所以 `push("oops")` 会成功，泛型不提供运行时保护。这是刻意的设计：注解的运行时成本保持为零，强制执行交给静态工具与边界校验。

泛型承诺还必须与真实控制流一致。空列表时函数无法凭空产生一个 `T`：要么显式抛错，要么返回 `T | None` 让调用方处理——不能为了签名好看隐瞒失败分支。约束和上界（如 `TypeVar("T", bound=SupportsRichComparison)`）声明"T 具备什么能力"，有上界才能在函数体里对 `T` 调用比较操作；无约束的 `T` 只能被传递、存放，不能被消费。

**对照实验**：钉住"运行时擦除"和"泛型不拦截"，再验证空输入分支的诚实签名。

```python
from typing import TypeVar, Generic

T = TypeVar("T")

class Stack(Generic[T]):
    def __init__(self) -> None:
        self._items: list[T] = []
    def push(self, x: T) -> None:
        self._items.append(x)
    def pop(self) -> T:
        return self._items.pop()

s: Stack[int] = Stack()
s.push(1)
s.push("oops")                  # 注解承诺 int，运行时不拦
assert s.pop() == "oops"
assert type(s) is Stack         # 没有生成"int 专用栈"类
assert Stack[int].__origin__ is Stack

def first(items: list[T]) -> T | None:
    return items[0] if items else None

assert first([3, 4]) == 3 and first([]) is None
print(type(s).__name__, s.pop(), first([]))
```

```text
Stack 1 None
```

`type(s) is Stack` 与 `__origin__ is Stack` 共同证明特化只存在于类型层面；`first([])` 返回 `None` 而不是抛错，是签名 `T | None` 如实反映的控制流。

**边界与常见误解**：擦除意味着不能 `isinstance(x, Stack[int])`（会抛 `TypeError`），也不能在运行时按 `T` 分派逻辑；需要运行时区分就显式存一个类型字段。别滥用泛型：没有真实复用点、没有输入输出类型对应关系时，写具体类型更清楚——lesson 2.2 强调"先有真实复用点，再引入泛型"。Python 3.12 的 `class Stack[T]:` 新语法与 `TypeVar` 写法语义等价，只是省去了显式声明。

**对应基础知识**：[PY09 · 2.2 用 Protocol 表达可替换能力，用泛型保留关系](#py09--22-用-protocol-表达可替换能力用泛型保留关系) · [深入推导 python-09-32](#深入推导-python-09-32)（其中泛型部分继续展开 first 的类型对应）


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
### 原理深挖 5 · Protocol：按形状匹配，而不是按血缘匹配

**问题**：`Circle` 和 `Square` 都没继承 `Drawable`，为什么能传给 `render`？加上 `runtime_checkable` 后 `isinstance(obj, Store)` 为真，是不是说明这个对象真的实现了接口——可以放心调用？

**机制推导**：子类型判定有两种制度。**名义子类型**（Java interface、Python ABC）看血缘：兼容性由继承声明决定，没声明就不兼容。**结构化子类型**（Protocol）看形状：检查器逐项比对"协议要求的成员集合"是否被"对象提供的成员集合"覆盖，且签名兼容。这正是鸭子类型的静态化——鸭子类型在运行时问"它有没有 draw 方法"，Protocol 在执行前问同样的问题，还额外核对参数与返回类型。收益是解耦：实现者不必知道协议存在，第三方类、内置类型都能直接满足协议；业务层只声明自己需要的**最小能力集合**，文件存储与内存存储因此可以互换。

`runtime_checkable` 的实际算法要弱得多：`isinstance` 只检查协议要求的成员**名字**是否存在于对象或其类上，不比对签名、不检查类型、更不会调用它。所以一个 `get(self)` 无参数的错误实现也能通过检查，真正调用时才抛 `TypeError`。这不是实现偷懒，而是运行时反射的能力边界：完整验证"签名兼容 + 行为语义"约等于把代码执行一遍，`isinstance` 做不到也不该做。

再往深一层：**签名兼容不等于行为兼容**。两个 `get` 签名完全一致，未知 ID 时一个返回 `None`、一个抛 `KeyError`，副作用和超时也可能不同。协议钉得住形状，钉不住语义——语义要靠文档说明，再用同一组契约测试样本跑遍每个实现来验证。这就是 lesson 里"共同契约测试"的类型论依据。

**对照实验**：故意写一个签名错误的实现，看 `isinstance` 放行、调用爆炸；同时验证无需继承即可满足协议。

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Store(Protocol):
    def get(self, order_id: str) -> str | None: ...

class Wrong:
    def get(self):            # 签名完全不对：没有参数
        return 42

class Memory:
    def get(self, order_id: str) -> str | None:
        return {"A": "paid"}.get(order_id)

assert isinstance(Wrong(), Store)     # 只看"有没有 get"，不看签名
assert isinstance(Memory(), Store)
assert issubclass(Memory, Store) and Store not in Memory.__mro__  # 无继承也兼容
assert not isinstance(object(), Store)
assert Memory().get("B") is None
try:
    Wrong().get("A")
except TypeError:
    print("isinstance 通过，调用却炸了")
```

```text
isinstance 通过，调用却炸了
```

`Wrong` 通过了 `isinstance` 却在调用时失败，钉住了"存在性检查 ≠ 签名检查"；`Store not in Memory.__mro__` 证明兼容性与继承血缘无关。

**边界与常见误解**：含非方法成员的数据协议只能用 `isinstance`，`issubclass` 会抛 `TypeError`；`runtime_checkable` 连属性值都不看——`name = None` 也算"有 name"。不要把 `isinstance(obj, SomeProtocol)` 当成插件安全审查，外部插件的真实交互仍需受控验证。与 ABC 的分工：ABC 靠显式继承并能阻止抽象类实例化，Protocol 靠形状匹配让既有代码免改造接入，两者可以组合使用。

**对应基础知识**：[PY09 · 2.2 用 Protocol 表达可替换能力，用泛型保留关系](#py09--22-用-protocol-表达可替换能力用泛型保留关系) · [深入推导 python-09-32](#深入推导-python-09-32)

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
### 原理深挖 6 · TypedDict：键的静态形状，运行时的普通字典

**问题**：`class User(TypedDict)` 长得像类，那 `User(id="1", name="A")` 构造出来的到底是 `User` 实例还是 `dict`？mypy 会对缺键、错类型报错，为什么运行时构造照样成功？

**机制推导**：TypedDict 的元类在类创建时把注解收集成 `__required_keys__`、`__optional_keys__` 等元数据，而生成的"构造器"本质上就是 `dict`：`User(id="1")` 等价于 `{"id": "1"}`，`type(u) is dict` 为真。它不生成任何字段校验，也不拦截键访问。所以它是**给检查器看的形状声明**，不是运行时记录类——这是它与 dataclass（生成对象样板代码）、Pydantic（运行时验证）的根本分工，三者不能互相替代。

为什么这样设计？因为 JSON 解析天然产出 dict。TypedDict 让你直接给这些 dict 标形状，零迁移成本、零运行时开销；代价是全部保证止步于静态层。`json.loads` 进来的字典可能缺键、可能类型错，注解帮不上忙：无条件 `raw["id"]` 会抛 `KeyError`；改用 `raw.get("id")` 又引入新歧义——缺键和"键存在但值是 None"都返回 `None`。若业务必须区分两者，只能先用 `in` 判存在性，再取值。

必填与可空是**正交**的两个条件：`id: int` 表示键必须存在且值必须是 int；`NotRequired[str]` 表示键可以缺席，但出现时必须是 str；`str | None` 表示键必须存在而值可为 None。部分更新接口还要进一步约定：缺键表示"不修改"，`None` 表示"清空"还是非法值？这是业务契约，类型只能表达它，不能替你执行它——执行要靠第 11 节那样的边界代码。

**对照实验**：验证构造结果是普通 dict、错类型不拦截、缺键照样 KeyError，以及 get 的歧义。

```python
from typing import TypedDict

class User(TypedDict):
    id: int
    name: str

u = User(id="1", name="A")     # 静态应报错，运行时构造成功
assert type(u) is dict
assert u == {"id": "1", "name": "A"}
assert User.__required_keys__ == frozenset({"id", "name"})

raw = {}                        # 从其他路径来的字典可能缺键
try:
    raw["id"]
except KeyError:
    print("注解不能补齐缺失的键")

assert raw.get("id") is None and {"id": None}.get("id") is None  # get 无法区分两种 None
assert "id" not in raw and "id" in {"id": None}                  # in 才能区分
print(type(u).__name__, User.__required_keys__ == frozenset({"id", "name"}))
```

```text
注解不能补齐缺失的键
dict True
```

`type(u) is dict` 钉住"构造不产生新类型"；两个 `get` 都返回 `None` 而 `in` 结果不同，钉住"存在性与值是两回事"。

**边界与常见误解**：运行时没有任何键会被拒绝或补齐——多键、缺键、错类型都能构造成功，静态检查也只覆盖它看得见的赋值路径。`total=False` 让全部键可选，与逐键 `NotRequired` 按需选择。需要真正可信的记录时，用 Pydantic 模型（第 10 节）或逐字段入口校验（2.3 小节的 `read_amount` 模式）；通过校验的字典之后仍可能被别的代码修改，入口通过不等于永久可信。

**对应基础知识**：[PY09 · 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行)（TypedDict 仍是普通 dict 的实验在那里） · [PY09 · 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值)（存在性检查与逐层收窄）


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
### 原理深挖 7 · 类型别名与 NewType：复用表达式，还是创造身份

**问题**：`type UserId = int` 给整数起了业务名字，检查器就能阻止"把订单号当金额传"吗？3.12 的 `type` 语句和旧式 `UserId = int` 赋值，差别到底在哪？

**机制推导**：别名是类型表达式的**另一个名字**。旧式 `UserId = int` 让 `UserId` 与 `int` 在运行时是同一个对象（`UserId is int` 为真）；检查器处理别名时会完全展开——两个名字指向同一类型，互换完全合法，不提供任何业务区分。别名的价值在复用与可读性：给复杂联合起一次名，到处引用；递归类型（`JSON` 引用自身）则需要 `type` 语句或字符串前向引用才能表达。

想让"订单号与金额不可互换"成为可检查的规则，需要 `NewType`：`Cents = NewType("Cents", int)` 为检查器创造一个**派生自 int 的新类型**。`int` 不能隐式当 `Cents` 用，必须显式 `Cents(x)` 转换；反过来 `Cents` 可以隐式当 `int`（子类型方向）。但运行时 `Cents` 只是一个恒等函数：`Cents(5)` 返回的就是 int `5` 本身，零开销、零校验——区分完全存在于静态层，运行时互换照样发生。这与 `cast` 是同一哲学：改变检查器的看法，不改变对象。

3.12 的 `type` 语句产生 `TypeAliasType` 对象，右侧**惰性求值**（访问 `__value__` 时才计算），天然支持前向引用；旧式赋值别名立即求值。注解的求值策略还在随版本演进（3.14 起函数注解也默认惰性），工具读取注解应按实际解释器与声明方式选择接口，不能把某个版本打印出的注解形式当作跨版本承诺。求值注解会执行其中的表达式，因此不可信来源的注解不能当纯数据无条件求值。[新版注解读取](https://docs.python.org/3.15/library/annotationlib.html)

**对照实验**：钉住"别名是同一对象、NewType 运行时是恒等函数"这组反直觉对照。

```python
from typing import NewType

UserId = int                    # 别名：只是另一个名字
Cents = NewType("Cents", int)   # NewType：给检查器一个新身份

assert UserId is int            # 别名与 int 是同一个对象
assert Cents is not int
uid: UserId = 5
money: Cents = Cents(5)
assert type(money) is int       # 运行时 Cents(5) 就是 int(5)，零开销
assert money == uid == 5        # 运行时也拦不住互换
print(UserId is int, type(money).__name__, Cents.__supertype__ is int)
```

```text
True int True
```

`UserId is int` 证明别名不创造类型；`type(money) is int` 证明 NewType 的"新身份"只存在于静态层——mypy 会拒绝把 `uid` 直接传给期望 `Cents` 的参数，而运行时两者都是 5。

**边界与常见误解**：别名和 NewType 都不校验值——`Cents(-1)` 运行时完全合法，非负约束仍要 `Field(ge=0)` 或入口检查。单位错误（元与分）类型系统一般也管不了，需要量纲设计与行为测试。别名解决表达复用，校验解决数据可信，版本适配解决工具读取方式——三层职责分别确认，不要指望起个名字就获得业务安全。

**对应基础知识**：[PY09 · 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行)（别名同样"描述而不执行"） · [PY09 · 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值)（其中 cast 与 NewType 同属"只改检查器视角"的工具）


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
### 原理深挖 8 · mypy：不运行程序的类型推理，以及它的盲区

**问题**：mypy 不执行代码，怎么知道 `add("1", 2)` 有问题？报告 `Success: no issues found` 到底证明了什么？为什么 `cast(int, "1990")` 能让 mypy 闭嘴，运行时却还是字符串？

**机制推导**：mypy 的流程是：解析源码成语法树 → 收集函数签名与注解 → 沿控制流做**流敏感类型推断**（记录每个程序点上名称的可能类型，`isinstance` 等判断触发收窄）→ 检查每处调用、赋值、操作是否与推断类型兼容。对第三方库，它读 stub（`.pyi`，只有签名的声明文件）或库内联的类型标记，绝不发真实网络请求、也看不到线上 JSON 的内容。它检查的是"所有可能执行"的类型兼容性，测试验证的是"某次具体执行"的行为——两种证据互补，谁也替代不了谁。

结论的强度取决于输入的信息量。未注解函数默认跳过 body 检查；缺失类型的依赖退化为 `Any`，而 `Any` 让任何操作通过并把不确定性向外传播。所以"检查通过"必须连同配置一起解读：查了哪些目录、`strict` 是否开启、哪些路径被排除。`strict = true` 下的通过与默认配置下的通过，证据强度差一个量级——这也是文末"渐进开严"建议的依据。

`cast` 是**类型断言而非转换**：`cast(int, raw)` 运行时原样返回 `raw`（实现本质是 `return val`），只告诉检查器"把它当 int 看"。它把举证责任从工具转移到你身上——断言错了，检查器就在错误前提上继续推理，错误推迟到运行时以更隐蔽的方式出现。修复类型错误的优先级应是：改善真实契约与收窄 > 有理由的 `cast`/`type: ignore`（附注释说明）> 无解释的压制。边界处理正确后，内部类型分析才能持续发现不兼容修改。

**对照实验**：钉住"cast 不转换对象"，并对照一个真正通过检查与运行的函数。

```python
from typing import cast

raw = "1990"
amount = cast(int, raw)         # 只改变检查器的看法
assert type(amount) is str      # 运行时原封不动
assert amount is raw            # 连新对象都没创建
try:
    amount + 1
except TypeError:
    print("cast 不转换对象，运算照样炸")

def total(values: list[int]) -> int:
    return sum(values)

assert total([1, 2]) == 3
print(type(amount).__name__, amount is raw)
```

```text
cast 不转换对象，运算照样炸
str True
```

`amount is raw` 为真是最硬的证据：cast 没有产生任何新对象，"转换"只发生在检查器的类型环境里。

**边界与常见误解**：mypy 通过不证明业务正确——金额单位、权限、跨表一致性都在它的能力之外。stub 本身也是承诺：stub 与库的实际版本不符时，会出现"静态通过、运行时 AttributeError"。随意 `type: ignore` 会遮蔽真实回归，应保留诊断原文并修复根因。把 mypy 与第 9 节的 ruff、第 10 节的 Pydantic 分层使用：静态推理、结构 lint、运行时校验各管一段。

**对应基础知识**：[PY09 · 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行)（mypy 与运行时验证的分工表） · [PY09 · 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值)（cast 只改变检查器看法的原始出处）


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
### 原理深挖 9 · lint 与类型检查：两种静态分析，两类证据

**问题**：ruff 也叫"静态检查工具"，装了 ruff 还需要 mypy 吗？两者都不运行程序，抓到的错误却有本质差别——差别来自哪里？

**机制推导**：两者都不执行程序，但**分析深度**不同。lint（ruff 的 pyflakes 系规则）主要做语法树层面的**结构分析**：导入是否被使用、名称是否已定义、是否存在可疑模式（如可变默认参数）。这类判断只需"收集事实 + 局部匹配"，不需要跨函数的类型推断——这是 ruff 快 10-100 倍的原因之一（另外是 Rust 实现与并行处理）。类型检查则要为整个项目建立类型环境、解约束方程，成本天然更高；它抓的错误（实参类型不匹配、返回分支缺失、联合未收窄）在 lint 眼里完全不可见。

用标准库 `ast` 可以亲手演示 lint 的工作方式：解析 `import os` 加 `x = 1`，收集"导入名集合"与"使用名集合"，做差就得到未使用导入——全程没有问过"x 是什么类型"。反过来，`add("1", 2)` 语法完美、结构正常、风格合规，lint 无从报告；只有类型推断能在执行前发现它。格式化器是第三层：只统一源码呈现，不触碰语义。

由此推出工程结论：把格式、lint、类型检查、行为测试设成**四个独立检查步骤**，每个绿灯携带独立证据——格式通过=呈现一致，lint 通过=无结构坏味道，类型通过=检查范围内契约兼容，测试通过=抽样行为正确。组合起来才能把失败定位到"表达、契约还是运行结果"这一层，一个笼统的"代码检查通过"做不到。[Ruff 官方定位](https://docs.astral.sh/ruff/)

**对照实验**：同一段代码分别展示"类型错但 lint 无感"和"lint 能抓的纯结构事实"。

```python
def add(a: int, b: int) -> int:
    return a + b

assert add(1, 2) == 3
try:
    add("1", 2)     # 语法、结构、风格都合法，只有类型推断能静态发现
except TypeError:
    print("语法与风格都合法，类型不匹配只在运行时爆炸")

import ast
tree = ast.parse("import os\nx = 1\n")
imported = [n.names[0].name for n in ast.walk(tree) if isinstance(n, ast.Import)]
used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
assert "os" in imported and "os" not in used
print("lint 看到的是结构事实：os 被导入却未使用")
```

```text
语法与风格都合法，类型不匹配只在运行时爆炸
lint 看到的是结构事实：os 被导入却未使用
```

第一段没有 mypy 时错误只能等运行时；第二段用十几行 `ast` 复现了 pyflakes 的核心思路——纯结构集合运算，不涉及任何类型。

**边界与常见误解**：ruff 的自动修复分安全等级：删除未使用导入通常直接，但"未使用"的导入可能有副作用（导入即注册插件）或承担 `__init__.py` 的公开导出，不能因为标记为可修复就假定全仓库行为不变。ruff 在扩展部分类型相关规则，但官方定位仍是 linter/formatter，泛型赋值兼容性、分支后的联合收窄等仍应交给 mypy/pyright。四个绿灯缺一不可，且每个都要能解释自己的覆盖范围。

**对应基础知识**：[PY09 · 2.1 注解描述调用关系，不改变执行](#py09--21-注解描述调用关系不改变执行)（其机制分工表把"工具检查"与"运行时拒绝"分开，本块把工具侧再细分为 lint 与类型检查） · [PY09 · 4. 示例与逐步走查](#py09--4-示例与逐步走查)（"结构、业务过滤和持久化正确性是三项独立证据"的同一思想）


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
### 原理深挖 10 · Pydantic：解析即校验，宽松与严格是一条光谱

**问题**：上面 `User(id="1")` 把字符串自动转成了 1——这不是和第 1 节"注解不做运行时检查"矛盾吗？自动转换什么时候是便利、什么时候是事故？`strict=True` 到底关掉了什么？

**机制推导**：不矛盾，因为**多了一段执行检查的代码**。Pydantic 的元类在类创建时读取字段注解、`Field` 约束和 `model_config`，把它们编译成一份验证 schema，交给 Rust 核心（pydantic-core）执行；实例化或 `model_validate` 时，这份 schema 对输入做解析——输出不是原始 dict，而是满足约束的新对象。注解本身仍然不检查（第 1 节的 `scale` 实验依旧成立），是 Pydantic 额外写了"消费注解并强制执行"的程序。这叫**解析即校验**（parse, don't validate）：不是"检查完放行原数据"，而是"把不可信输入变成可信结构"，此后业务层拿到的每个字段都已兑现契约。

宽松（lax）模式是一张**受控转换表**，不是无原则放行：`"1990"` → `1990` 允许（无损文本整数），`True` → `1` 也允许（bool 是 int 子类——2.3 小节的同一个坑在转换表里重现），而 `1990.5` 被拒绝（有损）。strict 模式关掉大部分转换，只接受目标类型本身的值。选择哪一端是**契约决策**：内部可信调用用宽松省样板；金额入口应拒绝 `"1990"` 和 `true`，因为宽松转换会把上游 bug 静默吞掉——你以为收到了整数分，其实上游发错了格式。

输入通道也参与决定接受范围：`model_validate`（Python 对象）与 `model_validate_json`（JSON 文本）的转换表不同——JSON 没有 tuple、datetime 对象，strict 下 datetime 字段在 JSON 通道接受 ISO 字符串、在 Python 通道却要求 datetime 实例。所以"strict 禁了什么"必须用项目实际入口的样本核对，不能背一张万能表。[严格模式边界](https://docs.pydantic.dev/latest/concepts/strict_mode/)

**对照实验**：同一个字段声明，宽松与严格两个模型对照；再看 JSON 通道的独立行为。

```python
from pydantic import BaseModel, ConfigDict, ValidationError

class LaxOrder(BaseModel):
    amount_cents: int

class StrictOrder(BaseModel):
    model_config = ConfigDict(strict=True)
    amount_cents: int

assert LaxOrder(amount_cents="1990").amount_cents == 1990   # 无损文本整数：转换
assert type(LaxOrder(amount_cents="1990").amount_cents) is int
try:
    StrictOrder(amount_cents="1990")
except ValidationError:
    print("strict 模式拒绝文本金额")

assert LaxOrder(amount_cents=True).amount_cents == 1        # 反直觉：bool 被转成 1
try:
    StrictOrder(amount_cents=True)
except ValidationError:
    print("strict 模式也拒绝 bool")

assert StrictOrder.model_validate_json('{"amount_cents": 1990}').amount_cents == 1990
try:
    LaxOrder.model_validate_json('{"amount_cents": 1990.5}')
except ValidationError:
    print("1990.5 不是无损整数，宽松模式也拒绝")
```

```text
strict 模式拒绝文本金额
strict 模式也拒绝 bool
1990.5 不是无损整数，宽松模式也拒绝
```

`True` 被宽松模式转成 1 是最危险的一行：JSON 里的 `true` 会变成 1 分钱订单而不报错。金额入口用 strict（或 `type(v) is int` 检查）正是为了堵这个洞。

**边界与常见误解**：strict 不等于业务正确——非负金额要 `Field(ge=0)`，跨字段不变量要 `model_validator`，权限与租户关系在模型能力之外。`extra="forbid"` 拒绝额外字段，能防配置拼写错误被静默忽略；默认却是忽略额外字段，接口演进时要显式决策。模型创建后直接赋值**默认不再校验**（`validate_assignment` 默认关闭），嵌套可变对象也仍可修改——边界验证建立起点，不永久冻结之后所有修改。

**对应基础知识**：[PY09 · 2.4 Pydantic 把声明变成运行时验证](#py09--24-pydantic-把声明变成运行时验证) · [深入推导 python-09-34](#深入推导-python-09-34)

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
### 原理深挖 11 · 边界模型：缺失、None、零是三种契约，新建、更新、记录是三种形状

**问题**：重构后的 `TaskList.load` 读回的是自己写的 `tasks.json`，为什么也要当成"需要校验的边界"？部分更新时，"没传 due"和"传了 due=None"含义完全不同——代码怎么区分这两种情况？

**机制推导**：边界的判定标准不是"进程内外"，而是**数据是否已被证明满足契约**。命令行文本、HTTP body、读回的磁盘文件都是不可信输入：文件可能被手工改过、可能是旧版本格式、可能上次写到一半进程崩了。所以 `load` 必须和 `add` 一样走 `model_validate_json`——"我自己写的"不是信任理由。把校验集中在这些入口，业务函数只接收已解析的模型，不必每层重新猜测字符串含义，这就是第 10 节"解析即校验"的分层收益：验证一次，处处可信（直到下一次越界修改）。

任务有三种形状，不该由一个模型兼任：**新建输入**尚无 id、created_at（系统生成），创建模型不应要求它们；**部分更新**中缺键表示"保留旧值"，字段应全部可选（`NotRequired`）；**完整记录**必须足以重建状态，字段全必填。用一个模型通吃，会把"允许缺省"扩散到不该缺省的位置——缺 id 的记录也能通过校验，错误推迟到持久化或查询时才爆。

缺失、None、零还必须在**代码层**分别处理：`NotRequired` 描述键是否必须出现，`| None` 描述值是否可为空，而 `0` 和 `""` 是真实值。惯用的 `patch.get(k) or old[k]` 把三者混为一谈：None 的清空请求被 `or` 吞掉，0 和空串也被当成缺失。正确顺序是先用 `in` 判**存在性**，再取**值**——这是两个独立问题，`get` 的一个 `None` 回答不了两个问题。

**对照实验**：同一个"清空 due"的补丁，正确实现与 naive 实现结果相反。

```python
from typing import NotRequired, TypedDict

class TaskUpdate(TypedDict):
    title: NotRequired[str]        # 缺键 = 不修改
    due: NotRequired[str | None]   # None = 清空

record = {"title": "写教程", "due": "2026-12-01"}

def apply(update: TaskUpdate) -> dict:
    result = dict(record)
    for key in ("title", "due"):
        if key in update:          # 先判存在性，再取值
            result[key] = update[key]
    return result

assert apply({}) == record                      # 缺键：保留旧值
assert apply({"due": None})["due"] is None      # None：清空成功
assert apply({"title": ""})["title"] == ""      # 空串也是真实值

naive = dict(record)
patch = {"due": None}
naive["due"] = patch.get("due") or record["due"]  # None 被 or 吞掉
assert naive["due"] == "2026-12-01"               # 清空请求静默失败！
print(apply({"due": None})["due"], naive["due"])
```

```text
None 2026-12-01
```

同一份补丁，正确实现清空了 due，naive 实现却保留旧值——`or` 无法区分"没传"和"传了 None"，这类 bug 不抛异常，只会让用户的操作悄悄失效。

**边界与常见误解**：错误呈现也是边界契约的一部分——`ValidationError` 应翻译成字段级提示与合适的退出码，不能打印原始堆栈，更不能静默退回默认值。旧数据迁移要显式版本化升级，而不是靠宽松模式悄悄补洞。金额为 0 合法、`if not amount` 会误判缺失、`isinstance(True, int)` 为真——这三个坑在 CLI 入口同样适用，下面的深入推导用实验逐一钉住。

**对应基础知识**：[PY09 · 2.3 外部输入先收窄，再变成可信值](#py09--23-外部输入先收窄再变成可信值) · [PY09 · 2.4 Pydantic 把声明变成运行时验证](#py09--24-pydantic-把声明变成运行时验证)（其中"缺失、None 与零值是三种契约"小节直接对应本块） · [深入推导 python-09-33](#深入推导-python-09-33)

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
