# 进阶33 · Python 数据清洗与 pandas 基础

> **本站原创增补**：本章不属于任何原版教材，是课程缺口审计后新增的选修补充——现有课程中 pandas 与数据清洗完全空白（仅 08/W10 顺带使用），而数据预处理是 AI 应用开发的日常工作。
>
> **前置知识**：[W02 数据结构](W02-数据结构.md)（dict/list/set 与哈希去重）、[W03 函数与模块](W03-函数与模块.md)（契约与异常）、[W06 迭代器与生成器](W06-迭代器与生成器.md)（流式处理）。
>
> **服务目标**：为 AI 数据预处理打底——[07/进阶19 文档解析、字段抽取与证据定位](../07-AI基础-Prompt与LLM/进阶19-文档解析、字段抽取与证据定位.md)抽出来的字段是"脏"的，进 RAG、进评测集、进训练数据之前都要过本章这条清洗流水线。
>
> **实验环境（诚实声明）**：本章全部可运行代码已在 **Python 3.12.1 + pandas 3.0.3（系统环境）** 逐段执行并通过断言；本仓库 `uv run --frozen` 锁定环境**不含 pandas**（已实测 `ModuleNotFoundError`），读者需在自己的环境中 `pip install pandas` 后运行。pandas 3.x 默认启用写时复制（Copy-on-Write）与 `str` 文本类型，2.x 行为差异在正文相应位置标注。所有实验使用内存 DataFrame，不读写外部文件。

## 1. 学习目标与前置知识

学完本章，你应该能回答四个问题：缺失值到底有几种、类型该信推断还是信声明、去重丢掉了什么信息、异常值凭什么判定。这四个问题对应第 3 节的五个原理深挖块，每一块都用可运行断言钉住结论。

**任务卡**

- 接收：一份固定的"脏订单"内存数据（本章自带，无需下载）；已掌握 W02 的 dict 去重与 W03 的异常契约。
- 只新增：一条可复用的清洗流水线 `clean_orders`，以及五个机制实验的预测—运行—核对记录。
- 交付：能独立写出"加载→类型规范→缺失处理→去重→异常值→导出"六步流水线，并说清每一步丢弃或改写了什么。
- 验收：第 4 节操作—验收表全绿；第 5 节自检脚本通过；能解释 `NaN != NaN` 为什么成立、空串为什么不是缺失。

**本章从这里开始**：你已经会用 dict 给订单去重（W02 第 8 节、进阶12）。但当数据从"几十条手写记录"变成"几万行导出表格"，逐行循环开始吃力：整列转类型、整列填空、按列分组统计，这些操作用纯 Python 写既慢又容易错。pandas 就是为"整列操作"而生的工具——但它的每一个便利背后都有一条需要你显式拍板的契约。

## 原理主线（先读这里）

本章 5 个原理深挖按"认识数据 → 清洗决策 → 操作语义"递进。

| 阶段 | 回答的问题 | 深挖 |
| --- | --- | --- |
| 1 认识数据 | "缺了"与"是什么类型"各指什么？ | [缺失值三义：None、NaN、空串不是一回事](#原理深挖-1--缺失值三义nonenan空串不是一回事) → [类型推断：推断是猜测，契约要显式声明](#原理深挖-2--类型推断推断是猜测契约要显式声明) |
| 2 清洗决策 | 去重丢掉了什么，异常值按谁的标准判？ | [去重：键选择决定丢掉什么信息](#原理深挖-3--去重键选择决定丢掉什么信息) → [异常值：业务规则判对错，统计规则判罕见](#原理深挖-4--异常值业务规则判对错统计规则判罕见) |
| 3 操作语义 | 链式操作后拿到的是视图还是副本？ | [链式操作：写时复制下，派生对象不再是窗口](#原理深挖-5--链式操作写时复制下派生对象不再是窗口) |

前四块是"清洗判据"：缺失、类型、重复、异常分别决定一行数据留不留、改成什么。第五块提醒操作语义：判据再对，若把副本当视图改，结果也不会落回原表。

---

## 2. 用法与机制：表格数据的心智模型

### 2.1 DataFrame：列式存储 + 行标签

**DataFrame**（数据框）是 pandas 的核心容器，心智模型是"一张带行标签的表"：每一列是一个 **Series**（带索引的一维数组），同一列共享一个 **dtype**（数据类型，如 `int64`、`float64`、`str`）；行标签叫 **index**（索引），默认是 0 开始的整数，但可以是任意标签。与 W02 的"列表套字典"（每行一个 dict）相比，关键差异是：**纯 Python 按行组织数据，pandas 按列组织数据**——所以"把 amount 列全部转成数字"在 pandas 里是一次调用，在纯 Python 里是一个循环。

先看一张脏表长什么样，注意 dtypes：所有列都被推断成了 `str`，因为 CSV 风格的数据进来时全是文本。

```python
import pandas as pd

raw = pd.DataFrame({
    "order_id": ["A001", "A002", "A002", "A003", "A004"],
    "user": [" 李雷 ", "韩梅梅", "韩梅梅", "李雷", None],
    "amount": ["100", "250.5", "250.5", "abc", "80"],
    "channel": ["web", "app", "app", "web", ""],
})
print(raw.shape)
print(raw.dtypes.to_string())
print(raw.index.tolist())

a = pd.Series([1, 2], index=["x", "y"])
b = pd.Series([10, 20], index=["y", "z"])
print((a + b).to_dict())
```

```text
(5, 4)
order_id    str
user        str
amount      str
channel     str
[0, 1, 2, 3, 4]
{'x': nan, 'y': 12.0, 'z': nan}
```

最后三行是索引语义的关键实验：两个 Series 相加时，pandas **按索引标签对齐**而不是按位置——`y` 对 `y` 得 12，`x` 和 `z` 在对方那里找不到伙伴，结果是缺失值 `nan`。这与纯 Python `zip` 按位置配对完全不同，是新手第一大坑：**对齐发生在标签上，缺配即缺失**。

### 2.2 清洗流水线：六步，每步都有丢弃

清洗（data cleaning）不是"把数据变好看"，而是**按显式契约把原始记录变成可分析记录**，每一步都要说清丢弃或改写了什么。标准流水线：加载 → 类型规范 → 缺失处理 → 去重 → 异常值 → 导出。下面对 2.1 的脏表（加一行负金额）完整走一遍，每步断言形状：

```python
import io
import pandas as pd

raw = pd.DataFrame({
    "order_id": ["A001", "A002", "A002", "A003", "A004", "A005"],
    "user": [" 李雷 ", "韩梅梅", "韩梅梅", "李雷", None, "赵敏"],
    "amount": ["100", "250.5", "250.5", "abc", "80", "-5"],
    "channel": ["web", "app", "app", "web", "", "app"],
})
assert raw.shape == (6, 4)

df = raw.copy()
df["order_id"] = df["order_id"].str.strip()
df["user"] = df["user"].str.strip()
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

df = df.dropna(subset=["order_id", "user", "amount"])
assert df.shape == (4, 4)
df["channel"] = df["channel"].replace("", "unknown").fillna("unknown")

df = df.drop_duplicates()
assert df.shape == (3, 4)

df["suspect"] = df["amount"] < 0
clean = df[~df["suspect"]].drop(columns="suspect")
assert clean.shape == (2, 4)

buf = io.StringIO()
clean.to_csv(buf, index=False)
back = pd.read_csv(io.StringIO(buf.getvalue()))
assert back.shape == clean.shape
print(clean.to_string(index=False))
print("shape:", raw.shape, "->", clean.shape)
```

```text
order_id user  amount channel
    A001   李雷   100.0     web
    A002  韩梅梅   250.5     app
shape: (6, 4) -> (2, 4)
```

逐步读这份"丢弃清单"：类型规范把 `"abc"` 变成缺失（`errors="coerce"` 意为"转不动就 coerce 成 NaN"）；缺失处理删掉 A003（金额缺失）和 A004（用户缺失）两行，把空串渠道填成 `"unknown"`；去重删掉一条完全重复的 A002；异常值步骤把负金额的 A005 **标记后排除**。6 行进、2 行出，每一行消失都有明确理由——这就是清洗的可审计性。导出用 `io.StringIO`（内存中的文本文件）演示往返：写出去再读回来形状不变。真实项目里这一步换成 `to_csv`/`to_parquet` 落盘，契约相同。

### 2.3 pandas 与纯 Python 的分工边界

不是所有数据工作都值得上 pandas。分工判据只有一条：**操作是按行还是按列**。

| 场景 | 首选工具 | 理由 |
| --- | --- | --- |
| 几十条记录的校验、规范化、按键去重 | 纯 Python dict/list（W02） | 逻辑透明，契约用 `raise` 表达，无依赖 |
| 流式逐行处理大文件 | 生成器 + csv（W06） | 常数内存，pandas 默认整表加载 |
| 整列类型转换、填空、向量化计算 | pandas | 一次调用作用于整列，底层连续内存 |
| 分组聚合、多表连接、透视 | pandas | `groupby`/`merge` 是纯 Python 的几十行循环 |
| 字段级契约校验（类型、范围、必填） | Pydantic（W08） | pandas 的 dtype 只管列，不管业务规则 |

经验法则：能用一个 dict 加一层循环写清楚的，不要引入 pandas；一旦你发现自己在写"对每一行的同一个字段做同一件事"的循环，就是 pandas 的信号。AI 应用里两者常串联：生成器流式读原始文档 → 纯 Python 做字段抽取与契约校验 → pandas 做批量统计与评测聚合。

## 3. 原理深挖

### 原理深挖 1 · 缺失值三义：None、NaN、空串不是一回事

**问题**：2.2 里 `dropna` 删掉了缺失行，`fillna` 填了渠道。可"缺失"到底指什么？`None`、`NaN`、空串 `""` 看起来都表示"没有值"，为什么 `dropna` 只认前两个？为什么 `NaN != NaN` 这种违反直觉的等式成立？

**机制推导**：三者来源不同，语义必须分开。**`None`** 是 Python 层的"空对象"，表示"这里没有放任何东西"；**`NaN`**（Not a Number）是 IEEE 754 浮点标准里的特殊值，表示"这不是一个有效数字"，标准规定它与任何值（包括自己）比较都不相等，所以 `nan != nan` 为真，判断只能用 `math.isnan` 或 `pd.isna`；**空串 `""`** 是一个长度为 0 的合法字符串——"用户填了空白"和"用户没填"在业务上可能是两回事，pandas 不替你猜，`isna()` 对空串返回 False。

pandas 用 `isna()` 统一判定缺失，但存储随列类型而变：数值列（`float64`）里 `None` 会被转成 `NaN`，因为 float 数组只能存浮点；文本列（3.x 默认 `str`）里 `None` 存为缺失标记，打印时也显示 `nan`；`object` 列（可存任意 Python 对象的兜底类型）则原样保留 `None`。传播规则分两套：算术运算中 NaN 遇任何数都得 NaN（"坏值传染"）；聚合函数 `sum`/`mean` 默认 `skipna=True` 跳过缺失，`skipna=False` 则让结果也变 NaN。另有第三套标记 `pd.NA`（可空类型专用），它走**三值逻辑**：`pd.NA == pd.NA` 的结果不是 True 而是 NA——"未知与未知是否相等"本身未知。标准之所以规定 NaN 自不等，是因为它代表"未定义的计算结果"，任何涉及未定义结果的比较都不能给出确定的真假，只能继续传播"未知"。纯 Python 没有统一缺失标记：`None + 1` 直接抛 `TypeError`，失败得早反而是优点。[pandas 缺失数据官方文档](https://pandas.pydata.org/docs/user_guide/missing_data.html)

**对照实验**：先预测每列的 `isna()` 结果，再运行。重点对照"空串不是缺失"与"NaN 进列后仍不等于自己"。

```python
import math
import pandas as pd

nan = float("nan")
assert nan != nan
assert math.isnan(nan)
empty = ""
assert empty is not None

num = pd.Series([1.0, None, nan])
print(num.dtype, num.isna().tolist())
assert num.tolist()[1] != num.tolist()[1]

txt = pd.Series(["a", "", None])
print(txt.dtype, txt.isna().tolist())
assert (txt == "").sum() == 1

obj = pd.Series([1, None], dtype="object")
print(obj.dtype, obj.tolist())

assert math.isnan(nan + 1)
assert num.sum() == 1.0 and num.mean() == 1.0
assert num.sum(skipna=False) != num.sum(skipna=False)

assert pd.isna(pd.NA + 1)
assert pd.isna(pd.NA == pd.NA)

try:
    None + 1
except TypeError:
    print("None + 1 -> TypeError")
```

```text
float64 [False, True, True]
str [False, False, True]
object [1, None]
None + 1 -> TypeError
```

`txt` 列的 `isna()` 是 `[False, False, True]`：空串活着，`None` 才算缺失；`num.sum(skipna=False) != 自身` 用 NaN 的自不等性钉住了"结果确实是 NaN"。

**边界与常见误解**：第一，`==` 永远筛不出 NaN 行（`s[s == nan]` 为空），必须用 `isna()`；第二，`fillna(0)` 不是无害操作——把"未知金额"填成 0 会污染均值，缺失处理策略（删、填、标记）是业务决策不是技术细节；第三，`None` 进数值列变 `NaN`、进 `object` 列保持 `None`，跨列比较缺失时统一用 `pd.isna`；第四，`pd.NA` 参与 `if` 判断会抛 `TypeError`（三值逻辑无法坍缩成布尔），别把它当普通值写分支。

**对应基础知识**：[W02 · 3. 字典 dict：键值对档案柜](W02-数据结构.md#3-字典-dict键值对档案柜-)（`get` 返回 None 的二义性）· [W02 · 9. 实战 2：学生成绩管理](W02-数据结构.md#9-实战-2学生成绩管理-)（缺失值先定契约）

### 原理深挖 2 · 类型推断：推断是猜测，契约要显式声明

**问题**：2.1 里 `amount` 列明明装着 `"100"`、`"250.5"`，dtype 却是 `str`；而 `pd.Series([1, 2, None])` 明明放了两个整数，dtype 却成了 `float64`。pandas 的类型到底谁说了算？为什么订单号 `"007"` 转成数字是事故？

**机制推导**：pandas 构造列时做**类型推断**：扫描全部值，找一个能容纳所有值的最窄类型。全字符串 → `str`；全整数 → `int64`；整数里混进 `None`/`NaN` → 麻烦来了：经典 `int64` 是连续内存的定长整数数组，**没有缺失值的槽位**，于是整列提升（upcast）为 `float64`，用 NaN 表示缺失——整数悄悄变浮点，`1` 变 `1.0`。这正是"推断是猜测"的含义：它只保证装得下，不保证符合你的业务契约。

解法有两条。一是**可空类型**：`dtype="Int64"`（大写 I）是 pandas 的扩展整数类型，内部用独立的布尔掩码记录缺失——掩码是与数据等长的数组，逐槽位记录"这里是否缺失"，缺失不再需要借用特殊浮点值，整数保持整数、缺失显示 `<NA>`；`"boolean"`、`"string"` 同理。二是**显式转换并声明失败策略**：`pd.to_numeric(s, errors="coerce")` 把转不动的值变 NaN（宽松契约），`errors="raise"`（默认）则直接抛错（严格契约）——选哪个取决于"坏值是该隔离还是该让整批失败"，与进阶12 的订单契约同一思路。注意转换是有损的：`"007"` → `7` 丢掉前导零，所以**标识符（订单号、邮编、身份证号）永远按文本处理**，只有要做算术的量才转数值。`astype("int64")` 遇到 NaN 会抛 `IntCastingNaNError`（`ValueError` 子类），这是"显式契约失败要响"的体现。另有一个 Python 层陷阱：`bool` 是 `int` 的子类，`isinstance(True, int)` 为真，金额校验必须显式排除 bool。[pandas 数据类型官方文档](https://pandas.pydata.org/docs/user_guide/basics.html#dtypes)

**对照实验**：预测每个 dtype 与转换结果，特别注意 `"007"` 与 `Int64` 两行。

```python
import pandas as pd

s = pd.Series(["1", "2", "3"])
print(s.dtype)
assert pd.to_numeric(s).dtype == "int64"

bad = pd.to_numeric(pd.Series(["1", "2", "oops"]), errors="coerce")
print(bad.tolist())
assert bad.isna().sum() == 1

ids = pd.Series(["007", "008"])
assert pd.to_numeric(ids).tolist() == [7, 8]

up = pd.Series([1, 2, None])
print(up.dtype)
nullable = pd.Series([1, 2, None], dtype="Int64")
print(nullable.dtype, nullable.tolist())

assert isinstance(True, int)
try:
    pd.Series([1.0, float("nan")]).astype("int64")
except (ValueError, TypeError) as e:
    print("astype int64 failed:", type(e).__name__)
```

```text
str
[1.0, 2.0, nan]
float64
Int64 [1, 2, <NA>]
astype int64 failed: IntCastingNaNError
```

`"1","2","3"` 推断为 `str` 而非数字——推断只看"装得下"，不看"像什么"；`Int64` 列的 `[1, 2, <NA>]` 证明可空类型让整数与缺失共存。

**边界与常见误解**：第一，dtype 是**列级**承诺，不是值级校验——`float64` 列照样能装 `-5` 和 `1e308`，业务范围要靠第 4 块的规则；第二，`errors="coerce"` 把错误静默转缺失，用完必须 `isna().sum()` 清点，否则坏值消失得无声无息；第三，pandas 2.x 文本列默认 `object` 而非 `str`，`isna` 行为一致但 `dtype` 打印不同，跨版本断言 dtype 字符串时要留意；第四，浮点金额有精度问题，财务计算用整数分（进阶12 的 `amount_cents`）或 `decimal`，不要依赖 `float64`。

**对应基础知识**：[W03 · 1. 函数：可复用的微波炉](W03-函数与模块.md#1-函数可复用的微波炉-)（参数契约）· [W08 类型系统与 Pydantic](W08-类型系统与Pydantic.md)（值级校验）

### 原理深挖 3 · 去重：键选择决定丢掉什么信息

**问题**：W02 用 `set` 去重、进阶12 用 dict 按 `id` 去重。pandas 的 `drop_duplicates()` 一行搞定，但它和 `drop_duplicates(subset=["order_id"])` 丢的东西一样吗？同 ID 两条记录金额不同，`keep="first"` 留下的凭什么是对的？

**机制推导**：去重的本质是**定义"同一"的等价键，然后在每个等价类里只留一个代表**。不指定 `subset` 时键是"整行所有列"，只有完全相同的行才算重复——这是信息无损的（重复行不携带新信息）。指定 `subset=["order_id"]` 时键缩窄为 ID，**键外列的差异被判定为无关**：A1 的 100 元和 999 元被视为"同一笔"，留谁由 `keep` 参数决定（`"first"`/`"last"` 按出现顺序，`False` 全删）。问题在于"键外差异无关"是一个**业务假设**：同 ID 不同金额往往不是重复录入，而是数据冲突或版本更新，静默保留首条等于把事故吞掉。

所以工程上的正确顺序是**先检测冲突，再选择策略**：`duplicated(subset=..., keep=False)` 标出所有参与重复的行，按键分组后对关键列做 `nunique()`（不同值的个数），大于 1 即冲突，应报错或走"取最新时间戳"等显式规则，而不是默认 `keep="first"`。稳定性方面：`drop_duplicates` 保留行的**原始相对顺序**，`keep="first"` 留每个键首次出现的行——这与 W02 用 `dict.setdefault` 去重的语义完全同构（dict 保序是 3.7+ 的语言保证）。还有一个反直觉点：`NaN != NaN`，但去重与 `groupby` 内部把缺失键**视为相等**（否则每个 NaN 都自成一类，缺失行永远去不掉），这是哈希表实现层面的特殊处理，与 `==` 语义并不矛盾。[pandas 去重官方文档](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html)

**对照实验**：对照"整行键"与"ID 键"的丢弃差异，再用纯 Python dict 复现同构语义。

```python
import pandas as pd

df = pd.DataFrame({
    "order_id": ["A1", "A1", "A2", "A2"],
    "amount": [100, 999, 200, 200],
})
assert df.drop_duplicates().shape == (3, 2)
first = df.drop_duplicates(subset=["order_id"], keep="first")
last = df.drop_duplicates(subset=["order_id"], keep="last")
assert first["amount"].tolist() == [100, 200]
assert last["amount"].tolist() == [999, 200]

dup = df[df.duplicated(subset=["order_id"], keep=False)]
nuniq = dup.groupby("order_id")["amount"].nunique()
assert nuniq["A1"] == 2 and nuniq["A2"] == 1

nan_df = pd.DataFrame({"k": [float("nan"), float("nan"), 1.0]})
assert nan_df.drop_duplicates().shape == (2, 1)

rows = [{"id": "A1", "v": 100}, {"id": "A1", "v": 999}, {"id": "A2", "v": 200}]
seen = {}
for r in rows:
    seen.setdefault(r["id"], r)
assert [r["v"] for r in seen.values()] == [100, 200]
print(first.to_string(index=False))
print(last.to_string(index=False))
```

```text
order_id  amount
      A1     100
      A2     200
order_id  amount
      A1     999
      A2     200
```

整行键留 3 行（A1 两行内容不同都保留）；ID 键只留 2 行，999 或 100 之一被静默丢弃；`nunique` 检测把 A1 标为冲突（2 种金额）、A2 标为真重复（1 种金额）。

**边界与常见误解**：第一，去重是**有损操作**，`keep="first"` 的"first"依赖输入顺序——上游排序变了，留下的记录就变了，可复现的流水线要先固定排序；第二，键的选择就是"同一性"的定义，规范化（strip、大小写、单位）必须在去重**之前**做，否则 `"A1 "` 和 `"A1"` 算两个键；第三，`drop_duplicates` 不看索引，两行索引不同但内容相同照样算重复；第四，纯 Python 里两个不同的 `float('nan')` 对象作 dict 键会因自不等而成为两个键，与 pandas 的缺失键归并行为相反——跨实现迁移去重逻辑时要显式处理缺失键。

**对应基础知识**：[W02 · 4. 集合 set：天生去重](W02-数据结构.md#4-集合-set天生去重-) · [W02 · 3. 字典 dict](W02-数据结构.md#3-字典-dict键值对档案柜-)（哈希定位 + 相等确认）

### 原理深挖 4 · 异常值：业务规则判对错，统计规则判罕见

**问题**：金额列里出现 `-5` 和 `1000`，哪个是异常？统计方法（如 3σ、IQR）能把它们都抓出来吗？抓出来之后应该删掉吗？

**机制推导**：异常值判定有两套独立的逻辑。**业务规则**回答"这个值合法吗"：金额必须非负、年龄必须在 0–150、状态必须在枚举内——违反即错误，与数据分布无关，判定依据是领域契约。**统计规则**回答"这个值罕见吗"：IQR（四分位距）法取第 25/75 百分位数 Q1/Q3，把落在 `[Q1−1.5×IQR, Q3+1.5×IQR]` 之外的值标为离群；z-score 法把偏离均值超过 3 个标准差的值标为离群。罕见不等于错误：真实的大客户订单就是统计离群但业务合法。

两套规则各有盲区，实验会钉住两个方向。方向一：**业务非法但统计正常**——`-5` 混在跨度很大的数据里，IQR 区间宽到罩住它，统计规则漏检，业务规则 `(s < 0)` 一击命中。方向二：**掩蔽效应（masking）**——z-score 用的均值和标准差本身由全部数据算出，两个 1000 把标准差撑大，它们自己的 z 值反而缩到 3 以下，"异常值污染了检测异常值的尺子"；IQR 基于分位数，分位数对极端值不敏感（稳健统计量），同样数据下两个 1000 都被标出。处置上，统计离群应**标记而非删除**（加 `suspect` 列交人工复核或下游决策），业务非法才按契约拒绝或隔离——直接删离群点会系统性抹掉真实的重尾分布，让后续模型低估极端情况。[pandas 分位数文档](https://pandas.pydata.org/docs/reference/api/pandas.Series.quantile.html)

**对照实验**：三个数据集分别验证"IQR 抓极端值""统计漏检业务非法""掩蔽效应"。

```python
import pandas as pd

s = pd.Series([10, 12, 11, 13, 12, 1000])
q1, q3 = s.quantile(0.25), s.quantile(0.75)
iqr = q3 - q1
mask = (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
assert s[mask].tolist() == [1000]

t = pd.Series([-5, 10, 50, 90, 130, 170])
tq1, tq3 = t.quantile(0.25), t.quantile(0.75)
tiqr = tq3 - tq1
stat_mask = (t < tq1 - 1.5 * tiqr) | (t > tq3 + 1.5 * tiqr)
assert not stat_mask.any()
assert (t < 0).sum() == 1

s2 = pd.Series([10, 11, 12, 13, 12, 11, 10, 12, 1000, 1000])
z = (s2 - s2.mean()) / s2.std()
assert (z.abs() > 3).sum() == 0
q1b, q3b = s2.quantile(0.25), s2.quantile(0.75)
iqrb = q3b - q1b
mask2 = (s2 < q1b - 1.5 * iqrb) | (s2 > q3b + 1.5 * iqrb)
assert s2[mask2].tolist() == [1000, 1000]

marked = s2.to_frame("amount")
marked["suspect"] = mask2
assert marked.shape == (10, 2) and marked["suspect"].sum() == 2
print(marked.to_string(index=False))
```

```text
 amount  suspect
     10    False
     11    False
     12    False
     13    False
     12    False
     11    False
     10    False
     12    False
   1000     True
   1000     True
```

`not stat_mask.any()` 证明 `-5` 在宽分布里统计上"不罕见"；`(z.abs() > 3).sum() == 0` 证明两个 1000 互相掩蔽骗过了 z-score，而 IQR 把它们全部标出。

**边界与常见误解**：第一，1.5×IQR 与 3σ 都是**经验阈值**不是定理，偏态分布（如收入）下大量合法值会被标出，阈值要按分布调整；第二，z-score 假设近似正态且样本量足够，小样本下均值标准差极不稳定；第三，`std()` 默认 `ddof=1`（样本标准差，除以 n−1），与总体标准差差一个因子，跨工具对比阈值时注意；第四，"标记—复核—处置"三步不要合并成"检测即删除"，清洗报告里应记录每条被排除记录的理由，这与 2.2 的丢弃清单是同一原则。

**对应基础知识**：[W02 · 9. 实战 2：学生成绩管理](W02-数据结构.md#9-实战-2学生成绩管理-)（平均值与缺失契约）· [W03 · 1. 函数](W03-函数与模块.md#1-函数可复用的微波炉-)（规则即契约）

### 原理深挖 5 · 链式操作：写时复制下，派生对象不再是窗口

**问题**：W02 里 `b = a` 是别名，改 `b` 就是改 `a`。pandas 里 `col = df["a"]` 之后改 `col`，`df` 变不变？`sub = df[df["a"] > 1]` 之后给 `sub` 赋值，为什么有时生效有时不生效，老教程里的 `SettingWithCopyWarning` 又是什么？

**机制推导**：这个问题的答案随版本翻转，必须讲清机制。pandas 2.x 默认模式下，`df["a"]` 返回的 Series 与原表**共享底层数据块**，是"窗口"（视图）；但布尔过滤 `df[mask]` 必然新建内存（选中的行不连续），返回独立副本。于是链式写法 `df[mask]["b"] = 0` 改的是临时副本，原表纹丝不动——pandas 无法区分你是有意还是失误，只能发 `SettingWithCopyWarning` 警告，行为"有时生效有时不生效"正是视图/副本判定依赖内部内存布局的后果。

pandas 3.0 起默认启用**写时复制（Copy-on-Write，CoW）**，把规则统一成一句话：**任何从 DataFrame 派生的对象（取列、过滤、切片），在被修改时都先复制，绝不写回原表**。读时仍可共享内存（省拷贝），写时才复制（保隔离）——"视图"语义被彻底废除，链式赋值不再报错也不再偶然生效，而是**确定性地无效**。想改原表只有一条正路：`df.loc[行条件, 列名] = 值`，把写入目标显式指向原表。这与纯 Python 的对照恰好相反：纯 Python 赋值默认别名（共享），要隔离得显式 `a[:]`/`copy()`；CoW 的 pandas 默认隔离，要写回得显式 `.loc`。两边共同的原则是：**共享与隔离必须是显式决策，不能靠猜**。[pandas CoW 官方文档](https://pandas.pydata.org/docs/user_guide/copy_on_write.html)

**对照实验**：在 3.0.3 上验证"派生对象写入不影响原表"，并与纯 Python 别名/切片对照。

```python
import pandas as pd

df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
col = df["a"]
col.iloc[0] = 99
assert df["a"].tolist() == [1, 2, 3]

sub = df[df["a"] > 1]
sub["b"] = 0
assert df["b"].tolist() == [4, 5, 6]

df.loc[df["a"] > 1, "b"] = 0
assert df["b"].tolist() == [4, 0, 0]

a = [1, 2, 3]
b = a
b[0] = 99
assert a[0] == 99
c = a[:]
c[0] = -1
assert a[0] == 99
print(df.to_string(index=False))
```

```text
 a  b
 1  4
 2  0
 3  0
```

`col.iloc[0] = 99` 与 `sub["b"] = 0` 都没碰原表（CoW 隔离）；`.loc` 写回成功；纯 Python 段则相反——`b = a` 别名共享，`a[:]` 切片隔离。

**边界与常见误解**：第一，本章断言在 pandas 3.0.3 验证；2.x 默认模式下 `col.iloc[0] = 99` **可能**改掉原表，跨版本代码不要依赖任一方向，写回一律用 `.loc`；第二，CoW 下 `inplace=True` 不再省内存（内部照样复制），官方已不推荐，统一用 `df = df.dropna(...)` 的重绑定风格；第三，`df.copy()` 在 CoW 下是惰性复制——读时仍共享，写时才真正拷贝，所以"copy 了就独立"的结论对写成立、对内存占用不成立；第四，2.2 流水线里 `df = raw.copy()` 后整列赋值 `df["amount"] = ...` 安全，因为写入目标是 `df` 本身而非派生对象。

**对应基础知识**：[W02 · 1. 列表：引用数组与原地修改](W02-数据结构.md#1-列表-list会变长的购物车-) · [W02 · 7. 内存视角：可变 vs 不可变](W02-数据结构.md#7-内存视角可变-vs-不可变-)

## 4. 动手练习

**任务**：实现 `clean_orders(raw)`，把下面的固定脏数据清洗成可信订单表。契约：`order_id`/`user`/`amount` 为必填；金额转数值，坏值转缺失后删行；同 ID 金额冲突抛 `ValueError`（消息含冲突 ID）；同 ID 同金额保留首条；负金额按业务规则排除；不得修改输入；输出重置索引。

```python
import pandas as pd

RAW = pd.DataFrame({
    "order_id": [" A1 ", "A1", "A2", "A3", "A3", None, "A4"],
    "user": ["李雷", "李雷", "韩梅梅", "李雷", "李雷", "王五", "赵敏"],
    "amount": ["100", "100", "abc", "200", "200", "60", "-5"],
})
```

**操作 → 验收表**

| # | 操作 | 验收（断言或观察） |
| --- | --- | --- |
| 1 | 构造 RAW，观察 dtypes | `RAW.shape == (7, 3)`；三列均为 `str` |
| 2 | 实现并调用 `clean_orders(RAW)` | 输出 `(2, 3)`；`order_id == ["A1", "A3"]`；`amount == [100.0, 200.0]` |
| 3 | 检查输入不被修改 | 调用后 `RAW.shape == (7, 3)` 且首行 `order_id` 仍为 `" A1 "` |
| 4 | 把第 5 行（索引 4）金额改成 `"999"` 再调用 | 抛 `ValueError`，消息含 `A3`（同 ID 冲突检测） |
| 5 | 幂等性：`clean_orders(clean_orders(RAW))` | 与一次清洗结果 `equals` 相等 |
| 6 | 说清丢弃清单 | 口述：A2 坏金额、None 键行、A4 负金额、一条 A1/A3 重复，各被哪一步排除 |

<details>
<summary>参考实现（已在本章环境运行通过）</summary>

```python
import pandas as pd

RAW = pd.DataFrame({
    "order_id": [" A1 ", "A1", "A2", "A3", "A3", None, "A4"],
    "user": ["李雷", "李雷", "韩梅梅", "李雷", "李雷", "王五", "赵敏"],
    "amount": ["100", "100", "abc", "200", "200", "60", "-5"],
})

def clean_orders(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["order_id"] = df["order_id"].str.strip()
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["order_id", "user", "amount"])
    dup = df[df.duplicated(subset=["order_id"], keep=False)]
    conflict = dup.groupby("order_id")["amount"].nunique()
    if (conflict > 1).any():
        raise ValueError("同 ID 金额冲突: " + ", ".join(conflict[conflict > 1].index))
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    df = df[df["amount"] >= 0]
    return df.reset_index(drop=True)

out = clean_orders(RAW)
assert out.shape == (2, 3)
assert out["order_id"].tolist() == ["A1", "A3"]
assert out["amount"].tolist() == [100.0, 200.0]
assert RAW.shape == (7, 3)
print(out.to_string(index=False))

bad = RAW.copy()
bad.loc[4, "amount"] = "999"
try:
    clean_orders(bad)
except ValueError as e:
    print("conflict:", e)

again = clean_orders(out)
assert again.equals(out)
print("idempotent: True")
```

```text
order_id user  amount
      A1   李雷   100.0
      A3   李雷   200.0
conflict: 同 ID 金额冲突: A3
idempotent: True
```

顺序要点：规范化（strip）在去重前，冲突检测在 `keep="first"` 前，业务规则过滤在最后——每一步都在为下一步缩小"同一性"的歧义。

</details>

## 5. 验收与自测

**简答自测**（先合上正文回答，再回读对应块）：

1. `pd.Series(["a", "", None]).isna()` 的结果是什么？为什么空串不算缺失？（块 1）
2. `pd.Series([1, 2, None])` 的 dtype 为什么是 `float64`？如何让整数与缺失共存？（块 2）
3. `drop_duplicates()` 与 `drop_duplicates(subset=["order_id"])` 各丢什么信息？同 ID 不同金额应该怎么处理？（块 3）
4. 为什么两个极端值会让 z-score 漏检？IQR 为什么不受影响？统计离群该删还是该标记？（块 4）
5. pandas 3.x 里 `sub = df[mask]; sub["b"] = 0` 为什么确定无效？正确写法是什么？（块 5）

**综合自检脚本**：对一份新输入独立走流水线，断言全部不变量（键唯一、无缺失、非负、dtype 正确）：

```python
import pandas as pd

raw = pd.DataFrame({
    "order_id": ["B1", "B1", "B2", "B3"],
    "amount": ["3.5", "3.5", "x", "7"],
})
df = raw.copy()
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
df = df.dropna(subset=["order_id", "amount"])
df = df.drop_duplicates(subset=["order_id"], keep="first")
df = df[df["amount"] >= 0].reset_index(drop=True)

assert df.shape == (2, 2)
assert df["order_id"].is_unique
assert not df.isna().any().any()
assert (df["amount"] >= 0).all()
assert str(df["amount"].dtype) == "float64"
print("自检通过:", df.shape)
```

```text
自检通过: (2, 2)
```

**验收标准**：五个简答能脱稿说清机制（不是背 API）；第 4 节六项操作全绿；自检脚本在自己的环境跑通。若你的环境是 pandas 2.x，块 5 的断言方向可能不同——按该块"边界与常见误解"改写实验并记录差异，这本身就是合格的验收产出。

## 6. 小结与参考

**一句话小结**：pandas 把"整列操作"变成一次调用，但每个便利背后都是一条要显式拍板的契约——缺失有三义、类型要声明、去重先定键、异常分对错与罕见、写入只认 `.loc`。清洗的可审计性体现在丢弃清单：6 行进 2 行出，每行消失都有理由。

**知识衔接**：

- 上游：[W02 数据结构](W02-数据结构.md)（dict 去重与哈希相等）、[W03 函数与模块](W03-函数与模块.md)（契约与异常）、[W06 迭代器与生成器](W06-迭代器与生成器.md)（流式分工）、[W08 类型系统与 Pydantic](W08-类型系统与Pydantic.md)（值级校验）。
- 下游：[07/进阶19 文档解析、字段抽取与证据定位](../07-AI基础-Prompt与LLM/进阶19-文档解析、字段抽取与证据定位.md)——抽取出的字段先过本章流水线，再进 RAG 与评测；[进阶12 Python 综合项目](进阶12-Python综合项目与独立验收.md)的订单契约是本章练习的纯 Python 原型。

**参考**：

- [pandas 官方文档](https://pandas.pydata.org/docs/)
- [缺失数据处理](https://pandas.pydata.org/docs/user_guide/missing_data.html)
- [Copy-on-Write 机制](https://pandas.pydata.org/docs/user_guide/copy_on_write.html)
- [dtype 与类型推断](https://pandas.pydata.org/docs/user_guide/basics.html#dtypes)
- [drop_duplicates API](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html)

**执行记录**：本章 10 个 python 代码段（含练习参考实现）全部在 Python 3.12.1 + pandas 3.0.3 下以子进程逐段运行，断言通过，输出与文中 text 块一致；仓库 `uv --frozen` 环境无 pandas，未在其中执行。