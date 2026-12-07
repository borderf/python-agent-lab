# 第 06 章 · 第 01 周 · SQL 与 PostgreSQL

<!-- course-reading -->
<a id="原理主线先读这里"></a>

::: info 本章怎么读
**前置**：已理解 HTTP 接口、文件与资源管理。

**本章问题**：表、键和 SQL 怎样表达数据关系？

:::
<!-- /course-reading -->

本章若使用 Docker 命令启动 PostgreSQL，先把容器理解为一个隔离的数据库运行环境，确认 Docker 已安装并启动即可；也可连接已有的 PostgreSQL 实例。这里学习的是表、查询与关系，镜像、网络和持久卷在部署章完整解释。



> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W01-SQL%E4%B8%8EPostgreSQL.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

## 一、为什么这周很重要

前 5 章你写的接口，所有数据都存在内存里或者 JSON 文件里，重启就没。**真实项目离不开数据库**：用户、订单、文章、评论，都得有个稳的地方放。这一周把 SQL 这门"40 多年没过时的语言"学透，后面 5 周才有根基。

---

## 二、数据库到底是什么

**类比**：把数据库想成"加了安全员的超大版 Excel"。

| 普通 Excel | 数据库 |
|---|---|
| 双击打开，谁都能改 | 必须用账号密码连 |
| 改坏了 Ctrl+Z | 事务 + 备份 + 日志 |
| 几万行就卡 | 几亿行还能毫秒查 |
| 不能多人同时改 | 锁机制保证并发安全 |
| 没有"关系" | 表与表之间用外键关联 |

**关系型 vs NoSQL**：

| 维度 | 关系型 (PostgreSQL/MySQL) | NoSQL (MongoDB/Redis) |
|---|---|---|
| 数据模型 | 表 + 行 + 列，有 schema | 文档 / 键值 / 列族 / 图 |
| 一致性 | 强一致，事务 ACID | 大多最终一致 |
| 扩展 | 垂直为主，分库分表麻烦 | 天然横向扩展 |
| 查询 | SQL，表达力极强 | 各家自定，复杂查询难 |
| 适合 | 业务系统、报表、金融 | 日志、缓存、海量 KV |

**结论**：90% 的项目首选 PostgreSQL，必要时再加 Redis 缓存、Elasticsearch 搜索、MongoDB 存 schemaless 数据。

---

## 三、安装 PostgreSQL（Docker 方式）

```bash
docker run -d --name pg \
  -e POSTGRES_PASSWORD=devpass \
  -e POSTGRES_USER=dev \
  -e POSTGRES_DB=playground \
  -p 5432:5432 \
  -v pgdata:/var/lib/postgresql/data \
  postgres:16
```

进容器执行 psql：

```bash
docker exec -it pg psql -U dev -d playground
```

**psql 必会命令**：

| 命令 | 作用 |
|---|---|
| `\l` | 列出所有库 |
| `\c playground` | 切到某库 |
| `\dt` | 列出表 |
| `\d users` | 看表结构 |
| `\df` | 列函数 |
| `\du` | 列用户 |
| `\timing on` | 显示耗时 |
| `\x` | 切换横竖显示 |
| `\q` | 退出 |

**图形客户端**：DBeaver（免费，全能）、TablePlus（颜值高，付费）、pgAdmin（官方）。

---

## 四、数据类型速查

| 类型 | 说明 | 示例 |
|---|---|---|
| `integer` / `int` | 32 位整数 | `42` |
| `bigint` | 64 位 | 大流水号 |
| `numeric(10,2)` | 精确小数（钱必须用） | `199.99` |
| `real` / `double precision` | 浮点（有精度问题） | 科学计算 |
| `text` | 不限长度字符串 | 文章正文 |
| `varchar(n)` | 限长字符串 | 用户名 |
| `boolean` | true / false | 是否激活 |
| `date` | 年月日 | `2026-06-19` |
| `timestamp` / `timestamptz` | 时间戳，**带时区版本**优先 | `now()` |
| `uuid` | 全局唯一 ID | `gen_random_uuid()` |
| `jsonb` | 二进制 JSON，可索引 | `{"a":1}` |
| `text[]` | 数组 | `ARRAY['a','b']` |

**踩坑**：
- 钱**永远不用 float**，用 `numeric`
- 时间统一存 `timestamptz`，应用层显示再转时区
- 字符串别写死 `varchar(20)`，业务一改就崩，用 `text` 配 CHECK 约束

---

<!-- course-supplement: 四、数据类型速查 -->
### 原理深挖 1 · 类型系统：PostgreSQL 强类型与 SQLite 类型亲和性

**问题**：本节表格列了十几种类型，但同一句 `CREATE TABLE` 在 PostgreSQL 和 SQLite 里建出来的表真的相同吗？为什么往声明为 `integer` 的列里塞字符串，一个报错、一个照单全收？"钱不能用 float"背后的机制又是什么？

**机制推导**：

PostgreSQL 的列有明确类型，输入转换和运算受类型规则约束。SQLite 采用不同的类型系统，普通表的列亲和性会影响转换，但不总能阻止其他存储类型；STRICT 表又有额外限制。

因此，同一字段声明与同一 SQL 在两种数据库中未必接受相同输入。金额单位、日期表示、空值和约束要显式设计，并在目标数据库上验证，不能把 SQLite 本地演示的成功直接当作 PostgreSQL 的行为保证。

**对照实验**：用标准库 sqlite3 建内存库，看"INTEGER 列"里到底存了什么。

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

**边界与常见误解**：不要把"SQLite 能跑通"当成"PG 也能跑通"。SQLite 的 `varchar(20)` 不检查长度，PG 超长会报错；SQLite 没有真正的布尔类型，`TRUE`/`FALSE` 只是 1/0 的别名（后面实验里布尔结果都显示为整数），PG 的 boolean 是独立类型。反过来，PG 的 `uuid`、`jsonb`、数组是 PG 扩展类型，标准 SQL 没有，SQLite 更没有——第十一节的 jsonb 查询全部属于 PG 特有行为。选型时的判断是：约束越靠近数据层，脏数据越难进门。


<!-- /course-supplement -->

## 五、DDL：建表改表

```sql
-- 建表
CREATE TABLE users (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email       text NOT NULL UNIQUE,
  username    text NOT NULL UNIQUE,
  password    text NOT NULL,
  age         integer CHECK (age >= 0 AND age < 150),
  is_active   boolean NOT NULL DEFAULT true,
  metadata    jsonb NOT NULL DEFAULT '{}'::jsonb,
  tags        text[] NOT NULL DEFAULT '{}',
  created_at  timestamptz NOT NULL DEFAULT now()
);

-- 加列
ALTER TABLE users ADD COLUMN bio text;

-- 改列类型
ALTER TABLE users ALTER COLUMN bio TYPE varchar(500);

-- 加约束
ALTER TABLE users ADD CONSTRAINT email_lower CHECK (email = lower(email));

-- 删表
DROP TABLE IF EXISTS users CASCADE;
```

**主外键示例**：

```sql
CREATE TABLE posts (
  id         bigserial PRIMARY KEY,
  author_id  uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title      text NOT NULL,
  body       text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

`ON DELETE CASCADE` 表示父记录删除时，子记录跟着删；可改为 `RESTRICT`（禁止删）或 `SET NULL`。

---

## 六、DML：增删改

```sql
-- 插入
INSERT INTO users (email, username, password)
VALUES ('a@x.com', 'alice', 'hashed');

-- 一次插多行
INSERT INTO users (email, username, password) VALUES
  ('b@x.com', 'bob',   'h'),
  ('c@x.com', 'carol', 'h')
RETURNING id, username;   -- 返回插入后的字段

-- 更新
UPDATE users SET is_active = false WHERE email = 'a@x.com';

-- 删除
DELETE FROM users WHERE created_at < now() - interval '1 year';

-- UPSERT（关键技能）
INSERT INTO users (email, username, password)
VALUES ('a@x.com', 'alice', 'h')
ON CONFLICT (email) DO UPDATE
  SET username = EXCLUDED.username,
      password = EXCLUDED.password;
```

`ON CONFLICT DO NOTHING` 是另一个常用变体，适合"有就跳过"。

---

## 七、DQL：查询

```sql
SELECT id, username, created_at
FROM users
WHERE is_active = true
  AND created_at > now() - interval '7 days'
  AND username ILIKE 'a%'
ORDER BY created_at DESC
LIMIT 20 OFFSET 40;
```

| 关键字 | 作用 |
|---|---|
| `WHERE` | 过滤 |
| `ILIKE` | 不区分大小写模糊匹配 |
| `IN (...)` | 列表 |
| `BETWEEN a AND b` | 范围（含两端） |
| `IS NULL` | 空判断（`= NULL` 是错的） |
| `ORDER BY x DESC NULLS LAST` | 排序 |
| `LIMIT / OFFSET` | 分页 |

---

<!-- course-supplement: 七、DQL：查询 -->
### 原理深挖 2 · SELECT 的逻辑执行顺序：WHERE 为什么看不见别名

**问题**：`SELECT length(body) AS len FROM posts WHERE len > 100` 在 PostgreSQL 里报"列不存在"，在 SQLite 里却能跑通；把 `len` 放进 `ORDER BY` 则两边都允许。SELECT 明明写在最前面，为什么 WHERE 能否使用它起的别名，还要看数据库？

**机制推导**：

SELECT 的逻辑处理可按 `FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY → LIMIT/OFFSET` 理解。WHERE 先过滤行，SELECT 后计算输出，因此 PostgreSQL 的 WHERE 不能直接使用输出别名；ORDER BY 可按其规则使用别名。

这是语义模型，不是优化器必须逐步执行的物理计划。SQLite 对别名有扩展，不能据此推广到其他数据库。分页需要明确排序；大 OFFSET 通常仍要跳过前面的行，实际成本取决于执行计划。[SELECT 处理规则](https://www.postgresql.org/docs/current/sql-select.html)

**对照实验**：先验证 SQLite 的别名简写与聚合底线，再对比 NULL 的默认排序位置。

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

**边界与常见误解**：别名规则有方言差异，跨库需核对。LIMIT 是否减少扫描或排序成本，要看执行计划，不能只凭返回行数判断。

<!-- /course-supplement -->

## 八、聚合与分组

```sql
SELECT
  date_trunc('day', created_at) AS day,
  count(*)            AS total,
  count(DISTINCT author_id) AS authors,
  avg(length(body))   AS avg_len
FROM posts
WHERE created_at > now() - interval '30 days'
GROUP BY day
HAVING count(*) > 10
ORDER BY day;
```

**WHERE vs HAVING**：WHERE 在分组前过滤行，HAVING 在分组后过滤组。

---

<!-- course-supplement: 八、聚合与分组 -->
### 原理深挖 3 · 聚合是行的折叠：count 的两种口径与 WHERE/HAVING 两道闸

**问题**：`count(*)` 和 `count(author_id)` 为什么数出来不一样？WHERE 和 HAVING 都是过滤，为什么要两个关键字？空表做 `avg` 返回的是 0 还是 NULL？

**机制推导**：

分组聚合把每组多行变成一行。`count(*)` 数行数，`count(col)` 数非 NULL 值；sum、avg 等也有各自的 NULL 规则，不能把一种规则推广给全部聚合函数。

WHERE 先过滤输入行，HAVING 再过滤聚合后的组，位置改变会影响计数。空输入且没有 GROUP BY 时，聚合仍返回一行：count 为 0，sum、avg 通常为 NULL；有分组时则没有可输出的组。空数据与零值应分别处理。

**对照实验**：一张含 NULL 的小表，依次验证 count 口径、两道闸的顺序、空表的两种形态。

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

**边界与常见误解**：avg 的分母通常是非 NULL 输入数；若业务要求把 NULL 当零，需明确使用如 avg(coalesce(score, 0)) 的规则。

<!-- /course-supplement -->

## 九、JOIN：多表的灵魂

```
A = {1,2,3}     B = {2,3,4}

INNER JOIN  ：交集 → {2,3}
LEFT  JOIN  ：A 全留，B 没的填 NULL → {1,2,3} + B 填空
RIGHT JOIN  ：B 全留 → {2,3,4} + A 填空
FULL  JOIN  ：并集 → {1,2,3,4}
CROSS JOIN  ：笛卡儿积 → 9 行
SELF  JOIN  ：自己 join 自己（树形结构、上下级）
```

```sql
-- INNER：只要双方都有
SELECT u.username, p.title
FROM users u
JOIN posts p ON p.author_id = u.id;

-- LEFT：用户即便没文章也保留
SELECT u.username, count(p.id) AS post_count
FROM users u
LEFT JOIN posts p ON p.author_id = u.id
GROUP BY u.id;

-- SELF JOIN：员工 + 上级
SELECT e.name, m.name AS manager
FROM employees e
LEFT JOIN employees m ON m.id = e.manager_id;
```

---

<!-- course-supplement: 九、JOIN：多表的灵魂 -->
### 原理深挖 4 · JOIN 的匹配语义：行的乘法、NULL 填充与 LEFT JOIN 退化

**问题**：LEFT JOIN 号称"左表全保留"，为什么加一个 WHERE 条件后，没发过文章的用户就消失了？为什么 JOIN 之后 count/sum 会莫名变大？

**机制推导**：

JOIN 按匹配条件组合行。同一键左边有 m 行、右边有 n 行且全部匹配，就会产生 m×n 行；连接前后的重复会放大后续汇总，不能默认“一行订单对应一行结果”。

LEFT JOIN 保留没有匹配的左行，并把右侧补成 NULL。随后在 WHERE 要求右侧字段满足普通条件，可能又排除这些行；需要限制匹配范围时，判断条件应放在正确的 ON 或过滤位置。

**对照实验**：三个用户、三篇文章（carol 没发文），对比两种 count 口径与条件放 WHERE/ON 的差异。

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

**边界与常见误解**：ON 里的等值比较对 NULL 永不成立（NULL = NULL 是 UNKNOWN），所以 author_id 为 NULL 的文章不会匹配任何用户，LEFT JOIN 时它们也不出现在结果里——"右表全保留"是 RIGHT/FULL JOIN 的事。FULL OUTER JOIN 是标准语法，PG 原生支持，SQLite 直到 3.39 才支持，旧版要用 LEFT JOIN UNION 模拟。误区一是"LEFT JOIN 行数不变"（扇出会增多）；误区二是"条件放哪都一样"（对 INNER 等价，对 OUTER 不等价）。


<!-- /course-supplement -->

## 十、子查询、CTE、窗口函数

**子查询 + EXISTS**：

```sql
SELECT username FROM users u
WHERE EXISTS (
  SELECT 1 FROM posts p
  WHERE p.author_id = u.id AND p.created_at > now() - interval '1 day'
);
```

**CTE（推荐替代多层子查询，可读性飞起）**：

```sql
WITH active_users AS (
  SELECT id FROM users WHERE is_active
),
recent_posts AS (
  SELECT * FROM posts WHERE created_at > now() - interval '7 days'
)
SELECT u.id, count(p.id)
FROM active_users u
LEFT JOIN recent_posts p ON p.author_id = u.id
GROUP BY u.id;
```

**递归 CTE**（树/图结构）：

```sql
WITH RECURSIVE tree AS (
  SELECT id, parent_id, name, 1 AS depth FROM categories WHERE parent_id IS NULL
  UNION ALL
  SELECT c.id, c.parent_id, c.name, t.depth + 1
  FROM categories c JOIN tree t ON c.parent_id = t.id
)
SELECT * FROM tree ORDER BY depth, name;
```

**窗口函数**（"分组但不合并行"）：

```sql
SELECT
  username,
  score,
  ROW_NUMBER()  OVER (PARTITION BY class ORDER BY score DESC) AS rn,
  RANK()        OVER (PARTITION BY class ORDER BY score DESC) AS rk,
  DENSE_RANK()  OVER (PARTITION BY class ORDER BY score DESC) AS drk,
  LAG(score, 1) OVER (PARTITION BY class ORDER BY date)       AS prev,
  LEAD(score,1) OVER (PARTITION BY class ORDER BY date)       AS next,
  SUM(score)    OVER (PARTITION BY class)                     AS class_total
FROM exam;
```

| 函数 | 区别 |
|---|---|
| ROW_NUMBER | 1,2,3,4 永不重 |
| RANK | 1,2,2,4 同分跳号 |
| DENSE_RANK | 1,2,2,3 同分不跳号 |
| LAG/LEAD | 取前/后 N 行 |
| SUM/AVG OVER | 累计/分组聚合保留行 |

---

<!-- course-supplement: 十、子查询、CTE、窗口函数 -->
### 原理深挖 5 · 三值逻辑与半连接：NOT IN 为什么一碰 NULL 就全军覆没

**问题**：`WHERE id NOT IN (SELECT author_id FROM posts)` 在子查询含一个 NULL 时返回空集，哪怕明明有用户没发过文章；换成 NOT EXISTS 就正常。NULL 到底对比较做了什么？

**机制推导**：

窗口函数在关联的一组行上计算，同时保留各行，不像 GROUP BY 那样将组折成一行。`PARTITION BY` 定义分区，窗口 ORDER BY 定义计算顺序，frame 决定当前行实际看到的范围。

累计和必须核对 frame；排序有并列时，还需区分 ROWS 与 RANGE 等规则。窗口 ORDER BY 不保证最终输出顺序，最终展示仍要显式排序。过滤窗口结果通常放到外层查询。

**对照实验**：用户 1、2、3，文章的 author_id 为 1 和 NULL，对比三种写法。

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

**边界与常见误解**：判断 NULL 要用 `IS NULL`/`IS NOT NULL`——它们是专门的谓词，不是比较运算，所以第七节表格说"`= NULL` 是错的"。NOT IN 后面跟字面量列表含 NULL 同样中毒。方言边界：Oracle 把空字符串当 NULL，PG 与 SQLite 把 `''` 当普通字符串，跨库迁移时这是隐蔽的语义差。误区是把 NULL 理解成"一个特殊的值"——它是"没有值"的标记，参与算术与比较时按 UNKNOWN 传播，而不是按某个默认值计算。实践准则：子查询列可能为 NULL 时，优先 NOT EXISTS，或显式过滤 NULL。


### 原理深挖 6 · 窗口函数：分组但不折叠行

**问题**：想给每行附上"班级总分"和"班内排名"，GROUP BY 会把行折叠掉，自连接或相关子查询又绕又慢。OVER 子句到底改变了什么？

**机制推导**：窗口函数与聚合的分界线是**折不折叠行**。聚合把一组行压成一行；窗口函数在逻辑顺序上位于 WHERE/GROUP BY/HAVING 之后、ORDER BY/LIMIT 之前，对**每一行**计算一个值，计算时能看到"与当前行相关的一个窗口"里的其他行，行数保持不变。`OVER (PARTITION BY ... ORDER BY ...)` 定义窗口：PARTITION BY 把行划成分区（类似分组但不折叠），ORDER BY 定义分区内的排序。

排名三兄弟的差异只在**如何处理平局**：ORDER BY 值相同的行互为"同位行"（peers）。ROW_NUMBER 不管平局强行编 1,2,3,4，同分行谁 2 谁 3 是任意的，想要确定结果必须加唯一排序键；RANK 同分同名次、之后跳号（1,2,2,4）；DENSE_RANK 同分不跳号（1,2,2,3）。LAG/LEAD 则按分区内排序取前/后第 N 行，越界默认补 NULL。

最隐蔽的机制是**窗口框架**（frame）：聚合加 OVER 且带 ORDER BY 时，默认框架是 RANGE UNBOUNDED PRECEDING TO CURRENT ROW——"从分区开头到当前行，且包含所有同位行"，所以 SUM 变成累计和，同分的两行累计值相同；不带 ORDER BY 时框架是整个分区，SUM 才是分区总和。显式写 ROWS BETWEEN ... 则按物理行计数，不含同位行。一字之差，结果完全不同。

**对照实验**：A 班三人（b、c 同分）、B 班一人，验证排名、两种框架与"组内 Top N"。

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

**边界与常见误解**：窗口函数在 SELECT 列表里书写，但逻辑上晚于 WHERE/GROUP BY 执行，因此 WHERE 里引用 rn 会报错（PG 报列不存在，SQLite 报 misuse of aliased window function）——与原理深挖 2 的可见性问题同根。误区一是"SUM OVER 加了 ORDER BY 还是总和"（变累计）；误区二是"ROW_NUMBER 结果稳定"（平局时不稳定）；误区三是把窗口函数当聚合用在不带 OVER 的场合。SQLite 3.28 起、PG 8.4 起支持窗口函数，框架语义两边都遵循标准。


<!-- /course-supplement -->

## 十一、jsonb 与数组

```sql
-- 包含
SELECT * FROM users WHERE metadata @> '{"vip": true}';

-- 取值
SELECT metadata->'addr'->>'city' FROM users;

-- 路径查询
SELECT jsonb_path_query(metadata, '$.tags[*]') FROM users;

-- 数组
SELECT * FROM users WHERE 'admin' = ANY(tags);
SELECT * FROM users WHERE tags && ARRAY['admin','vip'];   -- 交集非空
```

---

## 十二、视图与物化视图

```sql
-- 视图：每次查实时计算
CREATE VIEW v_active_user_post AS
SELECT u.id, u.username, count(p.id) AS posts
FROM users u LEFT JOIN posts p ON p.author_id = u.id
WHERE u.is_active GROUP BY u.id;

-- 物化视图：结果存盘，要手动 REFRESH，适合慢报表
CREATE MATERIALIZED VIEW mv_daily_stats AS
SELECT date_trunc('day', created_at) AS d, count(*) FROM posts GROUP BY 1;

REFRESH MATERIALIZED VIEW CONCURRENTLY mv_daily_stats;
```

---

## 十三、本周练习

1. **LeetCode SQL 50 题**全做（Easy → Medium）
2. **SQLZoo** 全部 9 关
3. 设计博客系统 schema：`users / posts / comments / tags / post_tags`，写出建表 SQL，造 100 条假数据，写 10 条业务 SQL（最热文章、近 7 天活跃作者…）
4. 用 jsonb 设计一个"动态表单提交"表，写 5 条查询

## 十四、Checklist

- [ ] 能在 5 分钟内用 Docker 起一个 PG，并用 psql 连上
- [ ] 默写 8 种数据类型适用场景
- [ ] 写得出 4 种 JOIN 并讲清差异
- [ ] CTE 替换嵌套子查询无压力
- [ ] 窗口函数能解决"组内 Top N"
- [ ] jsonb 至少会 3 种查询写法
- [ ] LeetCode SQL 通过 ≥ 30 道

下一周进入索引、事务、锁——把"会写 SQL"升级成"会写**快**的 SQL"。

<!-- course-recap -->

**本章带走**：能按明确条件查询、关联与汇总记录。

<!-- /course-recap -->
