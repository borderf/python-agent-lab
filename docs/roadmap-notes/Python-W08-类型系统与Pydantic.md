---
companionSource: docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md
---

# Python W08 原理伴读

[基础课](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md) · [伴读目录](index.md) · [Python 进阶目录](../python-book/教材目录.md)

小节编号与基础课相同。每节先沿用法推导内部过程，再改变一个条件检查结论。示例按仓库 Python 3.12 验证；提到 3.14 的部分单独给出对应官方说明。

## 1. 为什么需要类型注解？📜

**注解怎样让错误在调用前可见**

函数 n: int 仍可能在运行时收到字符串，静态检查基于调用点与签名提前发现不一致。网络输入需要实际验证。

给函数传 "3"，若函数做 n*2 会得到 "33"，这说明检查与执行分别在哪发生。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#1-为什么需要类型注解) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#31-注解与运行值在哪一次调用相遇)

## 2. 基础类型注解 🧱

**容器注解为何不能替你检查每项**

list[int] 描述列表元素应为整数，实际对象仍是普通 list。外部值可能含字符串，入口要遍历验证或交给校验模型。

可变 list 的类型关系也要考虑写入，不能任意把 list[子类] 当作可写 list[父类]。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#2-基础类型注解-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#31-注解与运行值在哪一次调用相遇)

## 3. typing 模块进阶 🛠️

**联合、可选与 Any 怎样影响证明能力**

T | None 要求分支处理缺值，Optional[T] 表达相同联合，不表示参数一定可以省略。Any 会放宽检查并传播不确定性；object 允许接收不同值，但使用前需收窄。

按 isinstance 或判别字段走到特定分支后，工具才知道可调用哪些能力。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#3-typing-模块进阶-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#35-结果标签为什么比几个可空字段稳)

## 4. 泛型 TypeVar：给容器一个"占位符" 📦

**泛型保存输入输出的哪种关系**

first(items: list[T]) -> T 把输入元素类型连到返回，传订单列表就能推断订单。若返回 object，这层关系丢失。

还要处理空输入：抛明确错误或返回 T | None。类型参数不会自动检查数据、复制对象或生成运行时代码。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#4-泛型-typevar给容器一个占位符-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#32-协议与泛型分别保留协作者能力和类型关系)

## 5. Protocol：结构化类型 = 鸭子类型 + 检查 🦆

**Protocol 在哪里验证结构**

使用者声明所需方法签名，符合结构的实现可参与静态检查。返回值与异常语义仍需契约测试。

runtime_checkable 的运行时检查主要查看成员存在，不能证明完整类型签名或业务正确。用两个同名 get、不同未找到行为的实现做对照。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#5-protocol结构化类型--鸭子类型--检查-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#32-协议与泛型分别保留协作者能力和类型关系)

## 6. TypedDict：给字典加结构 📋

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

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#6-typeddict给字典加结构-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#31-注解与运行值在哪一次调用相遇)

## 7. 类型别名：给复杂类型起小名 🏷️

**类型别名何时求值有版本差异**

旧式 Name = ... 复用一个类型表达式，Python 3.12 的 type 语句定义类型别名对象并支持延迟求值。Python 3.14 默认注解延迟求值，引入 annotationlib 供工具读取，和仓库 3.12 的普通求值行为不同。

读取不可信注解可能执行表达式，应明确工具边界。[annotationlib 文档](https://docs.python.org/3.14/library/annotationlib.html)

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#7-类型别名给复杂类型起小名-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#31-注解与运行值在哪一次调用相遇)

## 8. mypy：静态类型检查 🔍

**mypy 怎样使用可见契约**

它分析源文件和 stub 描述的类型，依赖信息缺失或出现 Any 会削弱检查。返回注解与实际返回不一致能被查出，是否真的超时和数据库约束仍需执行测试。

记录检查范围与配置，避免只检查一小块就推断整个服务类型安全。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#8-mypy静态类型检查-) · [进阶推导与实验](../python-book/10-测试、调试、日志与项目工具.md#34-工具观察的是不同层面的证据)

## 9. ruff：超快的代码风格 + 类型检查工具 ⚡

**Ruff 的检查边界**

Ruff 做 lint 与格式处理，可发现未使用导入等问题，完整的类型关系分析仍需 mypy 或其他类型检查器。格式化调整源码排版，不能判断金额是否应包含退款。

让格式、lint、类型和行为测试各给出可复现反馈，知道一个绿灯具体覆盖了什么。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#9-ruff超快的代码风格--类型检查工具-) · [进阶推导与实验](../python-book/10-测试、调试、日志与项目工具.md#34-工具观察的是不同层面的证据)

## 10. Pydantic v2：数据校验之王 🛡️

**Pydantic 如何产生经过验证的模型**

输入先按字段规则解析和验证，再形成模型实例。宽松模式可能把 "3" 转成整数，严格约束则可拒绝。

单字段合法还可能违反开始日期不得晚于结束日期的跨字段条件。extra 策略决定未知字段保留、忽略或拒绝，序列化时也要控制公开字段。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#10-pydantic-v2数据校验之王-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#34-pydantic-在什么时候改变输入)

## 11. 实战：用 Pydantic 重构 W3 的 cli-todo 🎯

**重构入口时怎样保持原规则**

保留同一组正常、缺字段、未知字段、字符串金额和 bool 金额样本。模型创建成功后再调用原业务函数，避免把规则复制到两个入口。

校验器改变自动转换策略时，旧输入行为可能变化，要在接口契约里明示。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md#11-实战用-pydantic-重构-w3-的-cli-todo-) · [进阶推导与实验](../python-book/09-类型系统、校验模型与接口契约.md#33-边界如何区别缺失空值零和布尔)
