---
courseOwned: true
---

# SQL 连接查询

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 怎样保留还没有成绩的学生？

班里有 A、B、C 三名学生。A 考了 80 分，B 考了 0 分，C 还没有成绩。只看成绩单，谁会消失？

以名册为起点，每人找一条对应的成绩。找不到也保留这个人，这种连接方式叫 `LEFT JOIN`。把下面的代码存成 `scores.py` 运行，Python 自带的 SQLite 就能做这个实验。

```python
import sqlite3

db = sqlite3.connect(":memory:")
sql = """
WITH students(name) AS (VALUES ('A'), ('B'), ('C')),
     scores(name, points) AS (VALUES ('A', 80), ('B', 0))
SELECT students.name, scores.points
FROM students
LEFT JOIN scores ON students.name = scores.name
ORDER BY students.name
"""
print(db.execute(sql).fetchall())
db.close()
```

`WITH` 给两张临时表起名，`FROM` 选名册，`ON` 说明按姓名配对，`SELECT` 选出姓名和分数。结果是 `[('A', 80), ('B', 0), ('C', None)]`。B 的 0 是真实分数，C 的 `None` 表示没有匹配的值。

### 为什么有三名学生，平均分却是 40

保留上面 `WITH` 后定义的两张表，把从 `SELECT` 到 `ORDER BY` 的查询替换为下面三行，重新运行脚本。

```sql
SELECT COUNT(*), COUNT(scores.points), AVG(scores.points)
FROM students
LEFT JOIN scores ON students.name = scores.name
```

结果是 `[(3, 2, 40.0)]`。第一项统计连接后的行数，第二项只统计有分数的行。平均值用 80 加上 0，再除以 2。C 的缺失值在 SQL 里叫 `NULL`，读到 Python 里才显示为 `None`。

### 只找还没有成绩的人

```sql
SELECT students.name
FROM students
LEFT JOIN scores ON students.name = scores.name
WHERE scores.name IS NULL
```

`WHERE` 从连接结果中筛选行。这里用右表的姓名判断有没有匹配项，只有 C 被选中。为什么不检查 `points = 0`？那样选出来的是 B。假如将来允许“已经登记但分数待填”，右表有姓名、分数仍为空，这时“没登记”和“没分数”又成了两个问题。

**试一试**　把 `LEFT JOIN` 改为 `INNER JOIN`，哪一行会消失？

<details class="course-answer">
<summary>核对思路</summary>

只有 C 会消失。内连接只保留两边能配对的记录。

</details>

<details class="course-practice">
<summary>独立练习</summary>

再添加一条 A 的成绩，看看为什么结果有四行。真实名册应使用不会重名的学号。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 原理与实验</summary>

<!-- course-material -->

<a id="原理深挖-1--类型系统postgresql-强类型与-sqlite-类型亲和性"></a>

## 原理深挖 1 · 列写着整数就只能放整数吗

<!-- course-supplement: 原理深挖 1 · 列写着整数就只能放整数吗 -->
PostgreSQL 按列类型和允许的转换规则处理输入。SQLite 的普通表会尽量按列偏好的类型转换，转换不了时仍可能保留其他类型。需要严格限制时，结合严格表、约束和应用校验验证实际写入。

用标准库 sqlite3 建内存库，看"INTEGER 列"里到底存了什么。

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE t (n INTEGER, price NUMERIC)")
con.execute("INSERT INTO t VALUES ('abc', 19.99)")
row = con.execute("SELECT n, typeof(n), typeof(price) FROM t").fetchone()
print(row)
assert row == ("abc", "text", "real")  # 声明 INTEGER 却存进了 TEXT

# PG 里 INSERT 'abc' 到 integer 列会直接报错；SQLite 不会
print(0.1 + 0.2 == 0.3)
assert 0.1 + 0.2 != 0.3  # 二进制浮点无法精确表示 0.1
print(0.1 + 0.2)
```

```text
('abc', 'text', 'real')
False
0.30000000000000004
```

第一行证明 SQLite 把字符串存进了"INTEGER 列"；同样的插入在 PG 会抛出 `invalid input syntax for type integer`。后两行展示二进制浮点的经典误差。

不要把"SQLite 能跑通"当成"PG 也能跑通"。SQLite 的 `varchar(20)` 不检查长度，PG 超长会报错。SQLite 没有真正的布尔类型，`TRUE`/`FALSE` 只是 1/0 的别名（后面实验里布尔结果都显示为整数），PG 的 boolean 是独立类型。反过来，PG 的 `uuid`、`jsonb`、数组是 PG 扩展类型，标准 SQL 没有，SQLite 更没有——第十一节的 jsonb 查询全部属于 PG 特有行为。选型时的判断是：约束越靠近数据层，脏数据越难进门。
<!-- /course-supplement -->

<a id="原理深挖-2--select-的逻辑执行顺序where-为什么看不见别名"></a>

## 原理深挖 2 · WHERE 里为什么用不了刚起的别名

<!-- course-supplement: 原理深挖 2 · WHERE 里为什么用不了刚起的别名 -->
从查询含义看，先从表中取行并用 WHERE 筛选，再由 SELECT 计算输出列。输出别名此时才出现。想用别名筛选，可以把计算放进子查询，外层再筛。数据库实际执行时仍可能调整顺序。

[SELECT 处理规则](https://www.postgresql.org/docs/current/sql-select.html)

先验证 SQLite 的别名简写与聚合底线，再对比 NULL 的默认排序位置。

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE posts (id INTEGER, body TEXT)")
con.executemany("INSERT INTO posts VALUES (?, ?)",
                [(1, "hi"), (2, "x" * 120), (3, None)])

# SQLite 扩展：WHERE 允许输出别名；同一句在 PG 报 column "len" does not exist
rows = con.execute("SELECT length(body) AS len FROM posts WHERE len > 100").fetchall()
print("SQLite 允许 WHERE 用别名:", rows)
assert rows == [(120,)]

# 但聚合进不了 WHERE：过滤时分组尚未发生，这是逻辑顺序的共同底线
try:
    con.execute("SELECT count(*) AS n FROM posts WHERE n > 0")
except sqlite3.OperationalError as e:
    print("聚合进不了 WHERE:", e)

rows = con.execute(
    "SELECT id, length(body) AS len FROM posts ORDER BY len").fetchall()
print("SQLite ASC 默认:", rows)
assert rows == [(3, None), (1, 2), (2, 120)]  # NULL 被当成最小值排最前

rows = con.execute(
    "SELECT id, length(body) AS len FROM posts ORDER BY len NULLS LAST").fetchall()
print("显式 NULLS LAST:", rows)
assert rows == [(1, 2), (2, 120), (3, None)]  # 这才与 PG 的 ASC 默认一致
```

```text
SQLite 允许 WHERE 用别名: [(120,)]
聚合进不了 WHERE: misuse of aggregate: count()
SQLite ASC 默认: [(3, None), (1, 2), (2, 120)]
显式 NULLS LAST: [(1, 2), (2, 120), (3, None)]
```

前两段展示方言差异与共同底线；后两段对比 NULL 的排序位置：`length(NULL)` 得 NULL，SQLite 把 NULL 当最小值，ASC 时排最前；PG 的 ASC 默认却是 NULLS LAST。显式写 `NULLS LAST` 两边行为一致。

别名规则有方言差异，跨库需核对。LIMIT 是否减少扫描或排序成本，要看执行计划，不能只凭返回行数判断。
<!-- /course-supplement -->

<a id="原理深挖-3--聚合是行的折叠count-的两种口径与-wherehaving-两道闸"></a>

## 原理深挖 3 · 统计行数和统计金额有何不同

<!-- course-supplement: 原理深挖 3 · 统计行数和统计金额有何不同 -->
三行金额分别为 10、0、NULL。`COUNT(*)` 得到 3，`COUNT(amount)` 得到 2。前者数行，后者跳过空值。分组前筛单笔金额用 WHERE，分组后筛总金额用 HAVING。

一张含 NULL 的小表，依次验证 count 口径、两道闸的顺序、空表的两种形态。

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE posts (id INTEGER, author_id INTEGER, score INTEGER)")
con.executemany("INSERT INTO posts VALUES (?, ?, ?)",
                [(1, 10, 80), (2, 10, None), (3, 20, 60), (4, None, 90)])

row = con.execute(
    "SELECT count(*), count(author_id), sum(score), round(avg(score), 2) FROM posts"
).fetchone()
print(row)
assert row == (4, 3, 230, 76.67)  # count(*) 数行，count(列) 跳过 NULL

q = ("SELECT author_id, count(*) FROM posts {where} "
     "GROUP BY author_id HAVING count(*) > 1 ORDER BY author_id")
print(con.execute(q.format(where="")).fetchall())
assert con.execute(q.format(where="")).fetchall() == [(10, 2)]
print(con.execute(q.format(where="WHERE score >= 70")).fetchall())
assert con.execute(q.format(where="WHERE score >= 70")).fetchall() == []

con.execute("DELETE FROM posts")
print(con.execute("SELECT count(*), avg(score) FROM posts").fetchone())
assert con.execute("SELECT count(*), avg(score) FROM posts").fetchone() == (0, None)
print(con.execute("SELECT author_id, count(*) FROM posts GROUP BY author_id").fetchall())
assert con.execute(
    "SELECT author_id, count(*) FROM posts GROUP BY author_id").fetchall() == []
```

```text
(4, 3, 230, 76.67)
[(10, 2)]
[]
(0, None)
[]
```

第一行：4 行里 author_id 只有 3 个非 NULL；avg 只对 3 个非 NULL 分数求均值。第二、三行：同一个 HAVING，加上 WHERE 后作者 10 的组从 2 行缩到 1 行，被门槛淘汰。最后两行对比空表的两种输出形态。

avg 的分母通常是非 NULL 输入数。若业务要求把 NULL 当零，需明确使用如 avg(coalesce(score, 0)) 的规则。
<!-- /course-supplement -->

<a id="原理深挖-4--join-的匹配语义行的乘法null-填充与-left-join-退化"></a>

## 原理深挖 4 · 关联后行数为什么变多

<!-- course-supplement: 原理深挖 4 · 关联后行数为什么变多 -->
一张订单有两笔付款，连接后订单会出现两次。此时把订单金额直接求和就会重复。先把付款按订单号汇总，再与订单连接。若还要保留没有付款的订单，用左连接并留意右表的筛选条件。

三个用户、三篇文章（carol 没发文），对比两种 count 口径与条件放 WHERE/ON 的差异。

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE users (id INTEGER, name TEXT)")
con.execute("CREATE TABLE posts (id INTEGER, author_id INTEGER, score INTEGER)")
con.executemany("INSERT INTO users VALUES (?, ?)",
                [(1, "alice"), (2, "bob"), (3, "carol")])
con.executemany("INSERT INTO posts VALUES (?, ?, ?)",
                [(101, 1, 80), (102, 1, 90), (103, 2, 70)])

rows = con.execute("""SELECT u.name, count(p.id), count(*)
                      FROM users u LEFT JOIN posts p ON p.author_id = u.id
                      GROUP BY u.id ORDER BY u.id""").fetchall()
print(rows)
assert rows == [("alice", 2, 2), ("bob", 1, 1), ("carol", 0, 1)]

q = """SELECT u.name, count(p.id) FROM users u
       LEFT JOIN posts p ON p.author_id = u.id {extra}
       GROUP BY u.id ORDER BY u.id"""
print("条件放 WHERE:", con.execute(q.format(extra="WHERE p.score >= 80")).fetchall())
assert con.execute(q.format(extra="WHERE p.score >= 80")).fetchall() == [("alice", 2)]
print("条件放 ON   :", con.execute(q.format(extra="AND p.score >= 80")).fetchall())
assert con.execute(q.format(extra="AND p.score >= 80")).fetchall() == [
    ("alice", 2), ("bob", 0), ("carol", 0)]
```

```text
[('alice', 2, 2), ('bob', 1, 1), ('carol', 0, 1)]
条件放 WHERE: [('alice', 2)]
条件放 ON   : [('alice', 2), ('bob', 0), ('carol', 0)]
```

第一行是 LEFT JOIN + 两种 count 的口径差；后两行同一条件放 WHERE 与放 ON 的结果对比：前者只剩 alice，后者三个用户都在。

ON 里的等值比较对 NULL 永不成立（NULL = NULL 是 UNKNOWN），所以 author_id 为 NULL 的文章不会匹配任何用户，LEFT JOIN 时它们也不出现在结果里——"右表全保留"是 RIGHT/FULL JOIN 的事。FULL OUTER JOIN 是标准语法，PG 原生支持，SQLite 直到 3.39 才支持，旧版要用 LEFT JOIN UNION 模拟。误区一是"LEFT JOIN 行数不变"（扇出会增多）。误区二是"条件放哪都一样"（对 INNER 等价，对 OUTER 不等价）。
<!-- /course-supplement -->

<a id="原理深挖-5--三值逻辑与半连接not-in-为什么一碰-null-就全军覆没"></a>

## 原理深挖 5 · NOT IN 遇到空值会怎样

<!-- course-supplement: 原理深挖 5 · NOT IN 遇到空值会怎样 -->
判断 3 是否不在 `(1, NULL)` 中，需要确认它不等于每一项。和 NULL 比较只能得到未知，WHERE 又只保留真，于是这一行消失。要表达“找不到匹配行”，可用相关的 `NOT EXISTS`。

用户 1、2、3，文章的 author_id 为 1 和 NULL，对比三种写法。

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE users (id INTEGER)")
con.execute("CREATE TABLE posts (author_id INTEGER)")
con.executemany("INSERT INTO users VALUES (?)", [(1,), (2,), (3,)])
con.executemany("INSERT INTO posts VALUES (?)", [(1,), (None,)])

print(con.execute("SELECT 1 = NULL, 1 <> NULL, NULL = NULL").fetchone())
assert con.execute("SELECT 1 = NULL, 1 <> NULL, NULL = NULL").fetchone() == (None, None, None)
print(con.execute("SELECT TRUE AND NULL, FALSE AND NULL, TRUE OR NULL, FALSE OR NULL").fetchone())
assert con.execute(
    "SELECT TRUE AND NULL, FALSE AND NULL, TRUE OR NULL, FALSE OR NULL"
).fetchone() == (None, 0, 1, None)

print(con.execute("SELECT id FROM users WHERE id NOT IN (SELECT author_id FROM posts)").fetchall())
assert con.execute(
    "SELECT id FROM users WHERE id NOT IN (SELECT author_id FROM posts)").fetchall() == []
print(con.execute("""SELECT id FROM users WHERE NOT EXISTS
                     (SELECT 1 FROM posts p WHERE p.author_id = users.id)""").fetchall())
assert con.execute("""SELECT id FROM users WHERE NOT EXISTS
                      (SELECT 1 FROM posts p WHERE p.author_id = users.id)""").fetchall() == [(2,), (3,)]
print(con.execute("""SELECT id FROM users WHERE id NOT IN
                     (SELECT author_id FROM posts WHERE author_id IS NOT NULL)""").fetchall())
assert con.execute("""SELECT id FROM users WHERE id NOT IN
                      (SELECT author_id FROM posts WHERE author_id IS NOT NULL)""").fetchall() == [(2,), (3,)]
```

```text
(None, None, None)
(None, 0, 1, None)
[]
[(2,), (3,)]
[(2,), (3,)]
```

第一行：三种 NULL 比较都得 UNKNOWN（Python 里显示为 None）。第二行是 AND/OR 真值表（SQLite 用 1/0 表示布尔，PG 显示 t/f）。第三行 NOT IN 返回空；NOT EXISTS 与"先过滤 NULL 再 NOT IN"都正确返回 2、3。

判断 NULL 要用 `IS NULL`/`IS NOT NULL`——它们是专门的谓词，不是比较运算，所以第七节表格说"`= NULL` 是错的"。NOT IN 后面跟字面量列表含 NULL 同样中毒。方言边界：Oracle 把空字符串当 NULL，PG 与 SQLite 把 `''` 当普通字符串，跨库迁移时这是隐蔽的语义差。误区是把 NULL 理解成"一个特殊的值"——它是"没有值"的标记，参与算术与比较时按 UNKNOWN 传播，而不是按某个默认值计算。实践准则：子查询列可能为 NULL 时，优先 NOT EXISTS，或显式过滤 NULL。


<a id="原理深挖-6--窗口函数分组但不折叠行"></a>

### 原理深挖 6 · 怎样显示每笔交易和累计金额

普通分组求和把一组记录合并为一行。窗口函数保留每笔记录，同时在指定范围内计算合计。按用户分区，按时间和流水号排序，再指定从第一行到当前行，就能逐笔看到累计金额。

A 班三人（b、c 同分）、B 班一人，验证排名、两种框架与"组内 Top N"。

```python
import sqlite3

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE exam (name TEXT, class TEXT, score INTEGER)")
con.executemany("INSERT INTO exam VALUES (?, ?, ?)",
                [("a", "A", 90), ("b", "A", 80), ("c", "A", 80), ("d", "B", 70)])

rows = con.execute("""
    SELECT name, score,
           RANK()       OVER w AS rk,
           DENSE_RANK() OVER w AS drk,
           SUM(score)   OVER (PARTITION BY class) AS total
    FROM exam WINDOW w AS (PARTITION BY class ORDER BY score DESC)
    ORDER BY class, name""").fetchall()
for r in rows:
    print(r)
assert rows == [("a", 90, 1, 1, 250), ("b", 80, 2, 2, 250),
                ("c", 80, 2, 2, 250), ("d", 70, 1, 1, 70)]

# ROW_NUMBER 对同分行的编号是任意的，只断言确定的性质
rn = dict(con.execute("""SELECT name, ROW_NUMBER() OVER
                         (PARTITION BY class ORDER BY score DESC) FROM exam""").fetchall())
assert rn["a"] == 1 and rn["d"] == 1
assert sorted([rn["b"], rn["c"]]) == [2, 3]

# 默认 RANGE 窗口把同分行一起算进累计；ROWS 逐行累计
print(con.execute("""SELECT name, SUM(score) OVER (PARTITION BY class ORDER BY score DESC)
                     FROM exam WHERE class = 'A' ORDER BY name""").fetchall())
assert con.execute("""SELECT name, SUM(score) OVER (PARTITION BY class ORDER BY score DESC)
                      FROM exam WHERE class = 'A' ORDER BY name""").fetchall() == [
    ("a", 90), ("b", 250), ("c", 250)]
print(con.execute("""SELECT name, SUM(score) OVER
                     (PARTITION BY class ORDER BY score DESC, name
                      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                     FROM exam WHERE class = 'A' ORDER BY name""").fetchall())
assert con.execute("""SELECT name, SUM(score) OVER
                      (PARTITION BY class ORDER BY score DESC, name
                       ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                      FROM exam WHERE class = 'A' ORDER BY name""").fetchall() == [
    ("a", 90), ("b", 170), ("c", 250)]

rows = con.execute("""SELECT name, score FROM (
        SELECT name, class, score,
               ROW_NUMBER() OVER (PARTITION BY class ORDER BY score DESC) AS rn
        FROM exam) WHERE rn = 1 ORDER BY class""").fetchall()
print(rows)
assert rows == [("a", 90), ("d", 70)]
```

```text
('a', 90, 1, 1, 250)
('b', 80, 2, 2, 250)
('c', 80, 2, 2, 250)
('d', 70, 1, 1, 70)
[('a', 90), ('b', 250), ('c', 250)]
[('a', 90), ('b', 170), ('c', 250)]
[('a', 90), ('d', 70)]
```

前四行：b、c 同分，RANK 与 DENSE_RANK 都给 2，不带 ORDER BY 的 SUM 给分区总分 250；ROW_NUMBER 的断言只验证确定性质（a、d 为 1，b、c 占 2、3）。中间两行对比默认 RANGE（同分一起累计，都是 250）与显式 ROWS（逐行 90、170、250）。最后一行是"组内 Top N"套路：窗口函数不能直接写在 WHERE 里（它在 WHERE 之后才计算），必须包一层子查询或 CTE 再过滤 rn。

窗口函数在 SELECT 列表里书写，但逻辑上晚于 WHERE/GROUP BY 执行，因此 WHERE 里引用 rn 会报错（PG 报列不存在，SQLite 报 misuse of aliased window function）——与原理深挖 2 的可见性问题同根。误区一是"SUM OVER 加了 ORDER BY 还是总和"（变累计）。误区二是"ROW_NUMBER 结果稳定"（平局时不稳定）。误区三是把窗口函数当聚合用在不带 OVER 的场合。SQLite 3.28 起、PG 8.4 起支持窗口函数，框架语义两边都遵循标准。
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W01-SQL%E4%B8%8EPostgreSQL.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
