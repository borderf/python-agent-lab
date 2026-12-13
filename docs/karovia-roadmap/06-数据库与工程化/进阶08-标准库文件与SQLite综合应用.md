---
courseOwned: true
---

# SQLite 读写

<!-- course-reading -->

### 关掉 Python 以后，怎样再读到上次的成绩？

上节关掉连接，临时数据也跟着消失了。要让程序重新打开后还能查到成绩，把数据库保存在文件里试试。

在空目录新建 `save.py`，运行一次。

```python
import sqlite3

db = sqlite3.connect("scores.db")
with db:
    db.execute("CREATE TABLE scores(name TEXT PRIMARY KEY, points INTEGER)")
    db.execute("INSERT INTO scores VALUES (?, ?)", ("B", 0))
db.close()
```

`CREATE TABLE` 建表，`INSERT` 写入一行。问号给参数留位置。`with db` 正常结束时提交修改，`close` 再关闭连接。

在同一目录新建 `read.py`，只运行下面的代码。

```python
import sqlite3

db = sqlite3.connect("scores.db")
row = db.execute("SELECT points FROM scores WHERE name = ?", ("B",)).fetchone()
print(row)
db.close()
```

结果是 `(0,)`，表示查到一行，里面有一个值。可以多次运行读取脚本。建表脚本只需运行一次。

### 两次修改能不能一起撤销

假设正在录入一批分数。第一步成功，第二步却违反了主键约束。如果规定整批必须一起保存，就把两步放进同一个事务。下面的实验使用内存数据库，不会改变刚才的文件。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE scores(name TEXT PRIMARY KEY, points INTEGER)")
try:
    with db:
        db.execute("INSERT INTO scores VALUES ('A', 80)")
        db.execute("INSERT INTO scores VALUES ('A', 90)")
except sqlite3.IntegrityError:
    print("同一个学号出现了两次")
print(db.execute("SELECT * FROM scores").fetchall())
db.close()
```

最后看到 `[]`。第二条写入出错，异常离开 `with db` 时，第一次插入也被撤销了。把第二个 A 改成 B，再运行就能查到两行。

注意 `except` 的位置。如果在 `with` 内部捕获第二次插入的错误，又什么也不做就离开，数据库上下文看到的是正常结束，第一条记录可能被提交。决定在哪一层处理错误，也是在决定哪些工作要一起撤销。

**试一试**　把查询参数换成 C，输出也是 `(0,)` 吗？

<details class="course-answer">
<summary>核对思路</summary>

这次输出 `None`，因为表里根本没有 C 这一行。

</details>

<details class="course-practice">
<summary>独立练习</summary>

单独写个脚本增加一名学生。退出后修改读取脚本，核对新成绩。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 完整讲解与更多例子</summary>

<!-- course-material -->

先完成 Python 的函数、模块、文件和上下文管理，再完成本阶段 SQL 入门。下面沿同一批订单，解释日期、金额、序列化和数据库事务如何接起来。这里才开始完整走查持久化，避免在数据结构入门中提前遇到数据库与资源管理。


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

### 深入精讲：订单运行中的标准库与持久化

<!-- lesson-begin: python-book-08 -->

#### PY08 · 1. 学习目标与前置知识

| 任务卡 | 内容 |
| --- | --- |
| 接收前置案例产物 | 第7章的订单 JSONL、`load_orders`、`report`、`save_report` 和 CLI |
| 本章只新增 | 标准库统计、带时区的日期区间、SQLite 建表与事务；不改文件输入格式 |
| 交付 | 可独立运行的 B08：状态计数、按区间汇总、订单落库并重开查询 |
| 怎样验收 | A 计入11月已支付金额，B 不计；右端点被排除；重复主键回滚；关闭重开数据仍在 |

**本章从这里开始：** 第7章已经得到两笔订单。现在给已支付订单 A 补上发生时刻 `2026-11-04T10:00:00+08:00`，统计状态、计算11月已支付金额，再把两笔订单保存到 SQLite。B 仍待支付，没有发生时刻。

前置是第3、5、7章。日期、计数和数据库都只回答“这次订单报告要保留什么信息”。


**先验证这个问题。** 一笔订单恰好落在区间右端点，或写入时遇到重复主键，会留下什么结果？把日期筛选、计数和事务写入分别观察，再合并核对。


#### PY08 · 2. 基础知识讲解

##### PY08 · 2.1 按要保留的信息选择标准库工具

[对应原理 3.1 统计工具各自保留哪些事实](#py08--31-统计工具各自保留哪些事实)


先看报告契约需要保留的是状态频次、同一用户的记录，还是最近事件。下面的顺序故意让两个 `paid` 不相邻，用它对照 `Counter` 与 `groupby`，验证更换工具会不会改变统计语义。

```python
from collections import Counter, defaultdict, deque
from itertools import groupby
statuses = ["paid", "pending", "paid"]
by_user = defaultdict(list)
by_user["Alice"].append("A")
by_user["Alice"].append("C")
print(Counter(statuses), dict(by_user), list(deque(statuses, maxlen=2)))
print([(status, len(list(rows))) for status, rows in groupby(statuses)])
```

```text
Counter({'paid': 2, 'pending': 1}) {'Alice': ['A', 'C']} ['pending', 'paid']
[('paid', 1), ('pending', 1), ('paid', 1)]
```

`Counter`把相同状态合并计数；`defaultdict`在访问缺失键时创建空列表；`deque(maxlen=2)`只保留最后两项。`groupby`看到paid、pending、paid三段相邻键，所以输出两个paid组；若要全局合成一个paid组，先用`Counter`或先排序。选择工具前先回答“要次数、完整记录还是最近序列”。

正则用于检查文本形状。`fullmatch` 要求整段匹配，`search` 从长文本中查找；匹配成功只说明格式符合，不证明日期真实或订单号存在。输入规模和不匹配分支也要检查。

###### PY08 · 案例推进：格式正确不等于业务有效

```python
# study-example: S08M
import re
match = re.fullmatch(r"ORD-([0-9]{3})", "ORD-204")
assert match is not None and match.group(1) == "204"
assert re.search(r"ORD-([0-9]{3})", "申请号ORD-204").group(1) == "204"
assert re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "2026-99-99") is not None
print(match.group(1), re.search(r"ORD-([0-9]{3})", "申请号ORD-204").group(1),
      re.fullmatch(r"ORD-([0-9]{3})", "ORD-204前后"))
```

```text
204 204 None
```

最后的“日期”月份是99，正则仍通过；真实日期必须交给日期解析和业务规则。

##### PY08 · 2.2 日期比较先统一时刻，再划定区间

[对应原理 3.2 时刻归一化与半开区间怎样切月报](#py08--32-时刻归一化与半开区间怎样切月报)


`date` 只有日期，`datetime` 包含日期和时间。没有时区的 naive 值不能与 aware 值直接比较；带偏移的 aware 值表示绝对时刻，同一时刻可以有不同墙上时间。固定偏移不等于地区时区，地区规则还可能涉及夏令时。

订单区间采用左闭右开 `start <= paid_at < end`：起点计入，终点不计入，相邻区间不重叠。缺少时区的外部时间必须先明确转换约定，不能猜测它属于哪个地区。

###### PY08 · 案例推进：同一个终点，旧区间排除、新区间包含

```python
# study-example: S08B
from datetime import datetime
start = datetime.fromisoformat("2026-11-01T00:00:00+00:00")
end = datetime.fromisoformat("2026-12-01T00:00:00+00:00")
paid_at = datetime.fromisoformat("2026-11-04T10:00:00+08:00")
assert start <= paid_at < end
assert not (start <= end < end)
assert datetime.fromisoformat("2026-11-04T02:00:00+00:00") == paid_at
print(start <= paid_at < end, start <= end < end,
      datetime.fromisoformat("2026-11-04T02:00:00+00:00") == paid_at)
```

```text
True False True
```

这三个布尔值分别验证“A在本月区间”“end不在以自己为终点的区间”“两种偏移表示同一时刻”。只有前两个依赖左右边界规则，第三个由时间线归一化决定。

计时长短与发生在何时是两类需求：持续时间用单调计时，跨系统事件用带时区时刻，制度生效日期按业务日期规则比较。

把 UTC+08:00 的 `11-01 00:00` 和 UTC 的 `10-31 16:00` 放进同一测试，它们是同一时刻。如果报表按上海自然月计，先在上海时区算出月初与下月初，再把两条边界转为 UTC 查询。整个过程中保留时区信息，可以避免 UTC 日期字符串把这笔订单排回十月。

##### PY08 · 2.3 SQLite 用参数传值，用事务划定批次

[对应原理 3.3 参数绑定和事务分别防哪种错误](#py08--33-参数绑定和事务分别防哪种错误)


`sqlite3.connect` 建立连接，SQL 定义表和查询，`?` 占位符把值与语句结构分开。表名、列名等结构选择不能用值占位符，应来自受控代码或白名单。用户 `O'Reilly` 作为参数传入时，引号不会改变 SQL 含义。

参数占位符还负责处理文本中的引号，不能改写成手工拼值：

```python
import sqlite3
from contextlib import closing
with closing(sqlite3.connect(":memory:")) as connection:
    connection.execute("CREATE TABLE users (name TEXT)")
    connection.execute("INSERT INTO users VALUES (?)", ("O'Reilly",))
    print(connection.execute("SELECT name FROM users").fetchone()[0])
```

```text
O'Reilly
```

数据库驱动把整个字符串作为一个参数传递，SQL里仍只有 `VALUES (?)` 这个结构；若手工插入引号，语法就可能被破坏。

`with connection:` 按事务配置处理提交或回滚，不负责关闭连接；`closing` 或显式 `close()` 才释放连接。批次第二条失败时，要让整个批次回滚，必须检查实际持久结果，不能只看是否抛异常。

###### PY08 · 案例推进：重复主键让整个批次回滚

```python
# experiment: E20
import sqlite3
from contextlib import closing
with closing(sqlite3.connect(":memory:")) as connection:
    connection.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, cents INTEGER)")
    connection.commit()
    try:
        with connection:
            connection.execute("INSERT INTO orders VALUES (?, ?)", ("A", 10))
            connection.execute("INSERT INTO orders VALUES (?, ?)", ("A", 20))
    except sqlite3.IntegrityError:
        print("批次遇到重复主键")
    else:
        raise AssertionError("重复主键应失败")
    count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    print(count)
    assert count == 0
    assert connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
try:
    connection.execute("SELECT 1")
except sqlite3.ProgrammingError as error:
    print(type(error).__name__)
else:
    raise AssertionError("关闭后不能查询")
```

```text
批次遇到重复主键
0
ProgrammingError
```

内层 `with connection:` 在第二条插入失败时回滚整个批次，所以第一条A也被撤销，计数为0。外层 `closing` 随后关闭连接；再次查询得到 `ProgrammingError`。这只证明事务边界，不保证外部HTTP服务也回滚。

##### PY08 · 2.4 Top-K 与缓存：算法和复用都要说明边界

[对应原理 3.4 Top-K 的资源节省来自只保存必要候选](#py08--34-top-k-的资源节省来自只保存必要候选)


`heapq.nsmallest(k, rows, key=...)` 只维护大小为 k 的候选堆，适合“只要前几名”且 k 远小于 n 的场景；需要完整有序结果时，直接排序更清楚。堆只减少比较和保存候选的成本，不改变相等键的业务并列规则。
```python
import heapq
rows = [{"id": "A", "cents": 1990}, {"id": "B", "cents": 1000}, {"id": "C", "cents": 500}]
assert [row["id"] for row in heapq.nsmallest(2, rows, key=lambda row: row["cents"])] == ["C", "B"]
assert [row["id"] for row in sorted(rows, key=lambda row: row["cents"])[:2]] == ["C", "B"]
print([row["id"] for row in heapq.nsmallest(2, rows, key=lambda row: row["cents"])],
      [row["id"] for row in sorted(rows, key=lambda row: row["cents"])[:2]])
```

```text
['C', 'B'] ['C', 'B']
```

两种写法在本例都得到C、B，但堆只保留两个候选；全排序生成完整列表后再切片。`k<=0`或空输入也要测试，相等金额的排序行为不能仅凭本表推断。

```python
from functools import lru_cache
calls = []
@lru_cache(maxsize=2)
def status(code):
    calls.append(code)
    return code.upper()
print(status("A"), status("A"), calls, status.cache_info().hits, status.cache_info().misses)
```

```text
A A ['A'] 1 1
```

第一次调用把A转为大写并记录；第二次参数相同，直接返回缓存，`calls`仍只有A。若缓存函数依赖的规则变了，就调用 `status.cache_clear()`；若返回列表，调用方修改后下一次也会拿到被修改的同一对象。

`lru_cache` 适合相同参数、相同结果的纯函数。参数必须可哈希，所有影响结果的版本都应进入键；返回可变对象时，调用方修改会污染后续命中，需要复制或不可变返回值。数据库内容、权限或时间变化时，不能只凭旧缓存回答新问题。

##### PY08 · 2.5 测量：先说明回答哪一层问题

[对应原理 3.5 一次测量究竟包含了哪段工作](#py08--35-一次测量究竟包含了哪段工作)


专题回顾：`sys.getsizeof` 只看对象自身的直接大小，不递归统计子对象；共享对象按每条引用相加会高估。`tracemalloc` 观察它跟踪的 Python 分配，不等于进程驻留内存；性能结论还要固定输入规模、硬件、解释器版本和计时边界。

```python
# study-example: S08R
import sys, tracemalloc
shared = {"id": "A"}
rows, copies = [shared, shared], [dict(shared), dict(shared)]
assert rows[0] is rows[1] and copies[0] is not copies[1]
assert sys.getsizeof(rows) == sys.getsizeof(copies)
assert sys.getsizeof(rows) + 2 * sys.getsizeof(shared) > sys.getsizeof(rows) + sys.getsizeof(shared)
tracemalloc.start()
data = [str(index) for index in range(1000)]
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
assert current > 0 and peak >= current
print(rows[0] is rows[1], copies[0] is not copies[1],
      sys.getsizeof(rows) == sys.getsizeof(copies), current > 0, peak >= current)
```

```text
True True True True True
```

两个列表都装两个引用，所以自身大小相同；差异在引用指向的对象。这里只输出身份与大小关系，不把随运行环境变化的字节数当作稳定答案。

这几个数字不能互相替代。Top-K、缓存和性能测量按需深入，本章交付不依赖它们。

#### PY08 · 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

##### PY08 · 3.1 统计工具各自保留哪些事实

完整原理与实验已合并到[统一课程的对应位置](../01-Python-从零到源码/W06-迭代器与生成器.md#深入推导-python-08-31)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#python-08-31 -->

[回看 2.1 按要保留的信息选择标准库工具](#py08--21-按要保留的信息选择标准库工具) · [继续 2.2 日期比较先统一时刻，再划定区间](#py08--22-日期比较先统一时刻再划定区间)

##### PY08 · 3.2 时刻归一化与半开区间怎样切月报

A 的 10:00+08:00 和 02:00+00:00 是同一时刻。先在业务时区确定当月第一天与下月第一天，再将边界和事件换到同一时间线上比较。跨夏令时两个本地午夜之间可能相差 23 或 25 小时，不能总用本地起点加固定 24 小时得到下一天。

开始包含、结束排除。恰在二月一日零点的订单不进一月，进入二月一次。若两边都包含，它就被重复计入。无时区的时间值缺少偏移信息，需要在入口明确解释。

用下方实验核对上述结果。

```python
# theory-example: P08B
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    local = ZoneInfo("America/New_York")
except ZoneInfoNotFoundError:
    # The host may lack IANA time-zone data.
    local = None
if local is not None:
    start = datetime(2025, 3, 9, tzinfo=local).astimezone(timezone.utc)
    end = datetime(2025, 3, 10, tzinfo=local).astimezone(timezone.utc)
    assert (end - start).total_seconds() == 23 * 3600

end = datetime.fromisoformat("2026-02-01T00:00:00+08:00")
event = datetime.fromisoformat("2026-01-31T16:00:00+00:00")
assert event == end and not event < end
```

[回看 2.2 日期比较先统一时刻，再划定区间](#py08--22-日期比较先统一时刻再划定区间) · [继续 2.3 SQLite 用参数传值，用事务划定批次](#py08--23-sqlite-用参数传值用事务划定批次)

##### PY08 · 3.3 参数绑定和事务分别防哪种错误

执行带占位符的 SQL 时，语句结构先固定，金额与 ID 由参数作为数据送入。字符串拼接会使引号等字符改变语句解释。动态排序列属于结构，应从程序允许的列中选择。

事务把多行更新当一组。第一条写入后第二条触发唯一约束，整个事务回滚才会撤销第一条。要在新的读取中查总行数与金额，验证是否整批取消。文件或远端动作不在本地数据库事务内，稍后要用独立动作记录处理。

[回看 2.3 SQLite 用参数传值，用事务划定批次](#py08--23-sqlite-用参数传值用事务划定批次) · [继续 2.4 Top-K 与缓存：算法和复用都要说明边界](#py08--24-top-k-与缓存算法和复用都要说明边界)

##### PY08 · 3.4 Top-K 的资源节省来自只保存必要候选

完整原理与实验已合并到[统一课程的对应位置](../01-Python-从零到源码/W05-装饰器与上下文.md#深入推导-python-08-34)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md#python-08-34 -->

[回看 2.4 Top-K 与缓存：算法和复用都要说明边界](#py08--24-top-k-与缓存算法和复用都要说明边界) · [继续 2.5 测量：先说明回答哪一层问题](#py08--25-测量先说明回答哪一层问题)

##### PY08 · 3.5 一次测量究竟包含了哪段工作

完整原理与实验已合并到[统一课程的对应位置](../01-Python-从零到源码/W10-CPython源码导读.md#深入推导-python-08-35)。

<!-- theory-source: docs/karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#python-08-35 -->

[回看 2.5 测量：先说明回答哪一层问题](#py08--25-测量先说明回答哪一层问题) · [第 4 节综合走查](#py08--4-示例与逐步走查)

#### PY08 · 4. 示例与逐步走查

输入仍来自第7章：A=Alice、1990 分、paid，增加 `paid_at=2026-11-04T10:00:00+08:00`；B=Bob、1000 分、pending，`paid_at=None`。本章输入契约为：已支付订单必须有可解析且带时区的 `paid_at`，待支付订单可以为 `None`。外部入口要先拒绝缺失、非法或 naive 的支付时刻，不能等比较时才暴露难以定位的 `TypeError`。

##### PY08 · 4.1 统计：先确认保留次数

###### PY08 · 案例推进：Counter 保留每种状态的次数

`Counter` 得到 paid 一次、pending 一次。这里不能用集合代替，集合会丢掉“各出现几次”。

##### PY08 · 4.2 日期：再确认金额属于哪个区间

###### PY08 · 案例推进：起点计入，终点排除

把 A 的文本解析为 aware datetime，与11月区间比较。A 在区间内，B 没有支付时刻，不进入已支付金额；右端点测试得到0。

##### PY08 · 4.3 持久化：最后核对重开结果

###### PY08 · 案例推进：关闭连接后重新查询

参数化插入两行并提交，关闭连接后重新打开同一数据库，查询到的 ID 和金额与原输入一致。临时目录退出时删除数据库，不污染工作区。

```python
# book-example: B08
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
orders = [
    {"id": "A", "user": "Alice", "amount_cents": 1990, "status": "paid",
     "paid_at": "2026-11-04T10:00:00+08:00"},
    {"id": "B", "user": "Bob", "amount_cents": 1000, "status": "pending",
     "paid_at": None},
]
def paid_time(order):
    if order["status"] != "paid": return None
    value = order["paid_at"]
    if not isinstance(value, str): raise ValueError("已支付订单缺少paid_at")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None: raise ValueError("paid_at必须带时区")
    return parsed
counts = Counter(order["status"] for order in orders)
assert counts == {"paid": 1, "pending": 1}
start = datetime.fromisoformat("2026-11-01T00:00:00+00:00")
end = datetime.fromisoformat("2026-12-01T00:00:00+00:00")
paid = [order for order in orders if order["status"] == "paid"
        and start <= paid_time(order) < end]
result = {"order_count": len(orders),
          "paid_amount_cents": sum(order["amount_cents"] for order in paid)}
assert result == {"order_count": 2, "paid_amount_cents": 1990}
try: paid_time({"status": "paid", "paid_at": "2026-11-04T10:00:00"})
except ValueError: pass
else: raise AssertionError("naive支付时刻不能进入区间比较")
at_end = datetime.fromisoformat("2026-12-01T00:00:00+00:00")
assert not (start <= at_end < end)
next_end = datetime.fromisoformat("2027-01-01T00:00:00+00:00")
assert end <= at_end < next_end
with TemporaryDirectory() as folder:
    database = Path(folder) / "orders.sqlite3"
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, user TEXT, "
                           "amount_cents INTEGER, status TEXT, paid_at TEXT)")
        connection.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                               [(o["id"], o["user"], o["amount_cents"], o["status"], o["paid_at"])
                                for o in orders])
        connection.commit()
    with closing(sqlite3.connect(database)) as connection:
        restored = connection.execute("SELECT id, amount_cents FROM orders ORDER BY id").fetchall()
    assert restored == [("A", 1990), ("B", 1000)]
print(dict(counts), result, restored)
```

```text
{'paid': 1, 'pending': 1} {'order_count': 2, 'paid_amount_cents': 1990} [('A', 1990), ('B', 1000)]
```

#### PY08 · 5. 动手练习

##### PY08 · 本章累计任务：保存可恢复的统计

复制 B08，增加两个边界输入：A 的 `paid_at` 恰好是 end，以及 A 恰好是 start。前者不计入11月，后者计入；把 end 改为12月后，前者应进入新区间。再插入一条重复 A，确认整个批次回滚，重开查询仍只有原两行。

第9章接收 `orders`、`result` 和 SQLite 表结构，只新增输入输出类型与运行时校验。

##### PY08 · L17：时区与有效区间（P32）

比较 `2026-11-04T10:00:00+08:00` 与 `2026-11-04T02:00:00+00:00`，确认是同一时刻。实现 `start <= t < end`，测试起点、终点前和终点；未约定时区时拒绝把 naive 时间当成某地区时间。

验收：UTC 比较与三个边界都有断言。地区时区需要 `zoneinfo` 数据，环境缺失时明确提供，不隐式安装。

##### PY08 · L18：SQLite 与事务（P35）

在临时数据库建订单表，金额用整数，参数化插入 `O'Reilly` 并完整查回。批次第二条失败时整个批次回滚。

验收：不拼 SQL 值，失败批次无半写入，连接明确关闭；说明连接 `with` 管理事务而非关闭。

#### PY08 · 6. 验收与自测

**验收命令：** 将 B08 保存为 `order_store.py`，在文件所在目录运行 `python order_store.py`；应正常退出。

| 操作 | 预期 | 证据 |
| --- | --- | --- |
| 运行原始B08 | 状态paid、pending各1；已支付金额1990分 | stdout中的状态、result和restored一行及全部断言 |
| 把A的支付时刻改为end | 11月金额为0；改到12月后为1990 | S08B的边界断言 |
| 在批次中重复插入A | 第二条失败，整个批次无残留 | E20输出计数0，随后关闭连接查询报错 |
| 关闭后重开临时数据库 | 仍查到A=1990、B=1000 | B08最后的restored列表 |

**验收产物：** 终端中的状态计数、区间金额和重开查询结果。数据库由 `TemporaryDirectory` 清理，不作为长期文件交付。

<details>
<summary>先预测，再查看自测答案</summary>

1. A 恰好等于 end 时不计入11月；把 end 改为12月后，它属于新区间。
2. `with connection:` 处理事务，`closing` 关闭连接，两者责任不同。
3. 本地 SQLite 回滚不会自动撤销另一个 HTTP 服务的写入；跨系统恢复另设幂等与补偿边界。

</details>

#### PY08 · 7. 面试问答与迁移

**问：groupby 与 SQL GROUP BY 有何不同？** `itertools.groupby` 只合并相邻同键项；SQL 在选定数据集内按键全局分组。需要全局归组时，用字典累积或先按同一键排序。

**问：连接 with 等于关闭吗？** 不等于。它管理事务提交或回滚，连接仍可能使用；关闭由 `closing` 或 `close()` 负责。具体进入行为还受事务配置影响。

**问：Top-K 何时不必全排序？** K 远小于 n 且需要反复取前 K 项时，可用大小为 K 的堆；K 接近 n 或需要完整顺序时，全排序更直接。并列规则必须一致，性能结论才有意义。

**迁移：** 订单时刻换成地区时区前，先确认业务按哪个地区解释 naive 输入；保存偏移后的统一表示，展示时再转换。

#### PY08 · 8. 本章小结与参考

- 先说明要保留次数、唯一成员还是完整记录，再选 Counter、set 或分组工具。
- aware datetime 按绝对时刻比较，naive 时间必须先明确时区约定。
- 左闭右开区间把边界分配给一个明确位置，相邻区间不重叠。
- SQL 值用参数传递，批次失败按事务回滚；连接上下文与关闭是两种责任。
- `getsizeof`、`tracemalloc` 与进程内存回答不同问题，不能互换。

后续相关课程把 `orders`、`result` 和表结构写成明确契约：静态工具检查调用关系，运行时验证拒绝坏输入，测试再验证行为。

官方参考：[collections](https://docs.python.org/zh-cn/3.12/library/collections.html)、[datetime](https://docs.python.org/zh-cn/3.12/library/datetime.html)、[sqlite3](https://docs.python.org/zh-cn/3.12/library/sqlite3.html)、[tracemalloc](https://docs.python.org/zh-cn/3.12/library/tracemalloc.html)。

<!-- lesson-end -->

<!-- /course-capstones -->

</details>
