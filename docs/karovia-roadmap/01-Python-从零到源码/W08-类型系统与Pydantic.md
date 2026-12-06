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

**类型注解描述程序内部预期的关系，默认不在调用时强制执行。** 给参数写 `int`，不会自动拒绝字符串；返回注解也不负责把错误结果转成指定类型。静态检查器依据源码和可见类型信息推理，运行时仍执行普通 Python 操作。

这使检查能力依赖信息完整度：从已知函数返回的整数容易传播，从无类型库或 `Any` 进入的数据则可能绕开限制。外部 JSON、文件和命令行输入应先经过运行时验证，再交给依赖类型契约的内部逻辑。

类型系统可以阻止部分不兼容组合，却不能一般地判断“金额是否漏算退款”“租户是否有权访问”。单位、权限、不变量与失败语义仍要由明确设计和行为验证承担。静态检查、边界校验和测试分别提供不同证据。[typing 的运行时边界](https://docs.python.org/3.12/library/typing.html)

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
### 本节原理 2

**容器类型同时描述能读什么，以及允许写什么。** `list[int]` 的实际对象仍是普通列表，注解不自动遍历验证元素。把外部列表标成整数列表后，其中若仍有字符串，错误只会被推迟。

可变容器通常不能随意扩大元素类型：假设把 `list[Dog]` 当成可写 `list[Animal]`，调用者就能加入一只猫，原本期待全是狗的代码便不再安全。这解释了列表的类型关系为何比“狗是动物”复杂；只读接口可以提供不同的类型关系与能力边界。

`T | None` 表示值可能为空，取成员前需要排除空值；它不等于调用参数可以省略。参数有没有默认值、字段是否必填和字段值能否为 `None`，应分别说明，避免用一个“可选”词覆盖三种含义。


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

**联合、字面量与 Callable 用于保留更精确的可用操作。** `str | int` 表示值属于两类之一，使用某类专属操作前要先判断；`Literal["paid", "pending"]` 可以限制静态已知状态，但不会自动阻止网络传来其他字符串。`Callable` 描述调用签名，也不保证函数没有副作用。

`Any` 允许许多原本不成立的操作通过检查，容易把错误一路传播；`object` 则要求先证明具体能力再调用。为外部数据选“未知后校验”的接口，通常比直接赋予 `Any` 更能保住检查价值。

收窄来自可被检查器理解的判断，例如 `isinstance` 或明确的类型守卫。一个返回真值的普通业务函数，不一定使检查器自动知道对象类型；声明守卫后，也必须由实现真正保证其结论，否则静态推理会建立在错误承诺上。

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

**泛型表达同一次调用中多个位置的类型关联。** `first(items: list[T]) -> T` 的关键不是“可以接受很多类型”，而是输入元素类型决定输出类型；返回 `object` 也能接受很多输入，却丢失这个对应关系。类型参数由一次调用的约束推断，不会在运行时自动生成不同数据校验器。

如果输入为空，函数仍无法凭注解凭空产生一个 `T`。可以明确抛错，或返回 `T | None`，让调用者处理空输入。泛型承诺应与真实的控制流一致，不能为了好看的签名隐瞒失败分支。

约束和上界决定类型参数具有什么能力；只需要排序能力时，不应无依据地对任意 `T` 调用某个具体领域的方法。先写出输入与输出之间必须维持的关系，再选择约束，而不是把类型变量当成万能占位符。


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

**Protocol 用结构描述“调用者需要什么”，而不强制实现者继承某个基类。** 一个对象具有兼容的方法和属性，就可能满足静态协议。这样文件存储与内存存储可以各自实现接口，业务层只依赖所需能力。

签名兼容还不等于行为兼容：同样的 `read` 方法可能返回部分数据、改变游标或在关闭后报不同错误。协议可表达的类型范围之外，还需文档与共同样本说明空结果、异常和资源生命周期。

`runtime_checkable` 提供的运行时检查也不等于全面验证参数、返回类型与语义。不能因为 `isinstance(obj, SomeProtocol)` 为真，就把外部插件当成已通过全部契约。结构检查适合发现缺失能力，真实交互仍需受控验证。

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

**TypedDict 给字典键建立静态形状，不创建自动校验的运行时记录类。** 运行时对象仍是 `dict`，通过其他路径创建的字典可能缺键或含错误类型。需要从外部 JSON 建立可信对象时，应逐字段检查或使用适当校验模型。

必填与可空是独立条件：键必须存在且值允许 `None`，不同于键可以不存在但存在时必须是字符串。部分更新接口还需进一步规定缺键表示“不修改”，`None` 表示“清空”还是非法值，这会直接影响业务状态。

读取可能缺失的键时做存在性检查，不能用无条件索引隐藏约束。使用 `get` 又要考虑缺键与真实空值都可能得到 `None`；若两者必须区分，需要先看成员关系或使用独立标记。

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

**类型别名是复用类型表达式的名称，不自动建立新的业务身份。** 给两个整数类型分别起名为订单号和金额，并不必然阻止它们互换；需要更强区分时，还要使用适当的类型工具及运行时边界，而非仅改名称。

Python 3.12 的 `type` 语句与旧式赋值别名在对象形式和求值时机上有所不同；更高版本的注解求值也有变化。工具读取注解时，应按实际解释器与声明方式判断何时求值、如何解析前向引用，不能把某次打印出的注解形式当作跨版本承诺。

求值注解还可能执行其中的表达式，因此不能把来自不可信插件的注解当作纯数据无条件求值。别名解决表达复用，校验解决数据可信，版本适配解决工具读取方式，三层职责分别确认。[新版注解读取](https://docs.python.org/3.15/library/annotationlib.html)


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

**mypy 对指定范围内的代码和类型声明做静态分析。** 它依据函数签名、控制流和依赖 stub 推断值可以是什么类型，再检查操作是否适用。它不会为了检查类型而执行真实网络请求，也不能看到某个线上 JSON 的实际内容。

未注解函数、缺失类型的依赖和 `Any` 可能让检查变宽；随意忽略错误还会遮蔽真实回归。报告通过时，应同时知道检查了哪些目录、用了什么严格度、哪些地方被排除，才能解释这个通过的意义。

类型错误修复应优先改善真实契约与收窄，而不是用断言或强制转换让工具闭嘴。静态 `cast` 通常只改变检查器视角，不会修改或验证对象。边界处理正确后，内部类型分析才能发挥持续发现不兼容修改的价值。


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

**Ruff 的核心职责是 lint 与格式化，不能替代完整静态类型检查。** 它能发现未使用导入、部分危险写法和风格问题；格式器统一源码呈现。泛型赋值是否兼容、某个分支后的联合类型如何收窄，仍应交给合适的类型检查器分析。[Ruff 官方定位](https://docs.astral.sh/ruff/)

自动修复也有边界：删除未使用导入通常很直接，但某些修改可能影响执行顺序或公开导出，应按具体规则与修复提示判断。不能因为工具标为可修复，就假定整个仓库的业务行为不受影响。

把格式、lint、类型检查和行为测试设成不同检查步骤，使每个失败都能解释覆盖范围。四个绿灯的组合比一个笼统的“代码检查通过”更清楚，也便于定位问题发生在表达、契约还是运行结果。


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

**Pydantic 在运行时按模型规则解析并验证输入，输出符合所定义约束的数据。** 它不同于仅供静态分析的注解；但默认模式可能做允许的类型转换，例如在某些字段中把数字文本转成数值。接受范围由字段、配置、验证入口及严格模式共同决定。

严格模式能减少部分自动转换，却不等于所有业务规则已经成立。非负金额、日期区间、租户关系和两个字段之间的不变量仍需明确约束。某些类型在 JSON 输入与 Python 对象输入下的可接受形式也有差别，应使用项目实际入口验证样本。

额外字段允许、忽略还是拒绝，也会影响配置拼写错误与接口演进。模型创建后是否允许直接赋值、嵌套可变对象是否仍能修改，需要另行约定。边界验证建立起点，不会永久冻结之后所有修改。[严格模式边界](https://docs.pydantic.dev/latest/concepts/strict_mode/)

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

**用模型重构 CLI，应让校验集中在进入业务的边界。** 命令行文本先按参数规则读入，再建立任务模型；业务函数接收已明确的标题、状态和时间字段，而不在每一层重复猜测原始字符串含义。持久化读回的数据也属于一个需要校验的边界。

区分新建任务、修改任务和完整任务记录：新建时尚无系统生成字段，部分更新中缺字段表示保留旧值，完整记录则必须足够重建状态。用一个模型兼任所有场景，容易把“允许缺省”扩散到不该缺省的位置。

重构后比较合法输入、缺字段、未知状态、坏日期和旧数据迁移的行为。错误提示应能指出具体字段并保留合适的退出码，不能把模型异常全部打印成无法理解的堆栈，或者静默退回默认值。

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
