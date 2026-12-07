# 第 06 章 · 第 01 周 · SQL 与 PostgreSQL

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W01-SQL%E4%B8%8EPostgreSQL.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

## 原理主线（先读这里）

本章 6 个原理深挖按 3 个阶段递进：先看类型与存储，再走一遍查询管道（筛选 → 折叠 → 连接），最后处理 NULL 与窗口这两类"反直觉"。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 类型与存储 | 强类型与类型亲和性差在哪？ | [类型系统：PostgreSQL 强类型与 SQLite 类型亲和性](#原理深挖-1--类型系统postgresql-强类型与-sqlite-类型亲和性) |
| 2 查询管道 | 一条 SELECT 按什么顺序执行，行怎样折叠与拼接？ | [SELECT 的逻辑执行顺序：WHERE 为什么看不见别名](#原理深挖-2--select-的逻辑执行顺序where-为什么看不见别名) → [聚合是行的折叠：count 的两种口径与 WHERE/HAVING 两道闸](#原理深挖-3--聚合是行的折叠count-的两种口径与-wherehaving-两道闸) → [JOIN 的匹配语义：行的乘法、NULL 填充与 LEFT JOIN 退化](#原理深挖-4--join-的匹配语义行的乘法null-填充与-left-join-退化) |
| 3 NULL 与窗口 | 三值逻辑怎样改变结果集，窗口怎样分组不折叠？ | [三值逻辑与半连接：NOT IN 为什么一碰 NULL 就全军覆没](#原理深挖-5--三值逻辑与半连接not-in-为什么一碰-null-就全军覆没) → [窗口函数：分组但不折叠行](#原理深挖-6--窗口函数分组但不折叠行) |

深挖 2 的执行顺序是理解 3–4 的框架：WHERE 在 GROUP BY 之前、JOIN 在折叠之后展开；深挖 5 的 NULL 语义作用于前四块的每一步过滤与匹配；深挖 6 则在折叠与不折叠之间给出第三种答案。

---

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

**机制推导**：先分清两件事：**SQL 标准**规定了类型名称与大致语义，但"类型检查有多严格"留给各实现决定。PostgreSQL 是强类型数据库：每列的类型在建表时固定，写入时值必须能转换成该类型，否则整条语句报错；类型还决定可用的运算符与比较规则。所以 PG 的类型是**契约**，数据库替你把关。

SQLite 走的是另一条路，叫**类型亲和性**（type affinity）：列声明的类型只是"建议"，实际存储类型由值本身决定，分为 NULL、INTEGER、REAL、TEXT、BLOB 五种存储类。声明 `INTEGER` 的列收到 `'abc'` 时，转换不成功就原样按 TEXT 存下。因此本系列实验用 SQLite 验证 NULL、JOIN、聚合这些**标准语义**是可靠的，但验证不了 PG 的类型约束——那部分只能文字说明。

浮点问题与数据库无关，是表示层的问题：`real`/`double precision` 对应 IEEE 754 二进制浮点，0.1 在二进制里是无限循环小数，存进去就有误差，运算后误差可见；`numeric` 是十进制定点数，按位精确存储与计算，`0.1 + 0.2` 恰好等于 `0.3`。PG 的 `numeric` 行为此处无法用 SQLite 验证（SQLite 的 NUMERIC 亲和性会尽量转成 INTEGER/REAL），但 Python 的 float 与 PG 的 double precision 同为 IEEE 754，下面的实验足以展示误差来源。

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

**对应基础知识**：本节类型速查表与"踩坑"清单是结论层，本块给出"为什么钱用 numeric、为什么方言会漂移"的机制；第五节 DDL 的 CHECK 约束是在弱类型引擎上补约束的手段；第七节实验里 `IS NULL` 的必要性见原理深挖 5 的三值逻辑。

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

**机制推导**：SQL 是**声明式**语言：你描述"要什么结果"，书写顺序不等于求值顺序。标准规定的逻辑顺序是：FROM（含 JOIN，先确定数据来源）→ WHERE（逐行过滤）→ GROUP BY（分组）→ HAVING（过滤组）→ SELECT（计算输出列，**别名在这一步才诞生**）→ DISTINCT → ORDER BY → LIMIT/OFFSET。DISTINCT 排在 SELECT 之后也有含义：它作用于计算后的输出列去重，而不是对原始行去重。

由此推出可见性规则：WHERE 在 SELECT 之前求值，那时别名还不存在。PostgreSQL 严格执行这条可见性，引用别名直接报错；ORDER BY 在 SELECT 之后，两边都能用别名。但逻辑顺序是语义模型，不是语法禁令——SQLite 作为扩展允许 WHERE 引用输出别名，内部把别名替换成对应表达式再求值（3.43 与 3.53 实测均如此），MySQL 则与 PG 一样禁止。标准承诺的是求值顺序，"是否允许别名简写"留给各实现。不过有一条共同底线：聚合函数进不了 WHERE，因为逐行过滤时分组尚未发生——SQLite 即便替换了别名，也会报 misuse of aggregate。

注意"逻辑顺序"不等于物理执行：优化器可以重排步骤（比如用索引提前过滤），但必须保证结果与逻辑顺序一致——第八节的 WHERE/HAVING 分工、第九节 JOIN 后 WHERE 的"坑"都由这条流水线决定。LIMIT/OFFSET 排在最后也有实际后果：分页是"对已排序结果截取窗口"，`LIMIT 20 OFFSET 40` 意味着先产生前 60 行再丢掉 40 行，页码越深越慢；而不写 ORDER BY 时行的顺序本就未定义，两次分页查询可能返回重叠或遗漏的行。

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

**边界与常见误解**：在 PG 里 WHERE 想用别名，只能重复表达式或包一层子查询/CTE（第十节）；别把"SQLite 能跑"当成"PG 也能跑"。"GROUP BY 能用别名"是 PG 与 SQLite 的扩展而非标准承诺，换数据库时要复查。NULL 排序默认值属于"标准留给实现"的部分，跨库迁移时显式写 NULLS FIRST/LAST 才稳。另一个误区是"LIMIT 让查询变快"——它只减少返回行数，不减少扫描与排序的工作量，深分页优化（键集分页）在 W02 索引章展开。

**对应基础知识**：本节关键字对照表里 `IS NULL` 一行"`= NULL` 是错的"的完整推导见原理深挖 5；WHERE 与 HAVING 的先后关系在原理深挖 3 用实验对比；LEFT JOIN 加 WHERE 后退化的现象（原理深挖 4）正是"WHERE 在 JOIN 之后"的直接推论。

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

**机制推导**：聚合的本质是**把多行折叠成一行**。GROUP BY 先按 key 把行划分成组，每组输出一行；聚合函数在组内的"值集合"上计算。不写 GROUP BY 时整张表视为一组。理解折叠的关键是 NULL 规则：除 `count(*)` 外，所有聚合函数**忽略 NULL 输入**——`count(col)` 数的是非 NULL 值的个数，`avg`/`sum` 跳过 NULL 再算。所以 `count(*)` 是"行数"，`count(col)` 是"该列有值的行数"，两者之差就是 NULL 的个数，这是刻意设计而非缺陷。

WHERE 与 HAVING 的分工由原理深挖 2 的逻辑顺序决定：WHERE 在分组**前**逐行过滤，此时组还不存在，所以 WHERE 里不能写聚合函数；HAVING 在分组聚合**后**过滤组，所以能写 `count(*) > 10`。先 WHERE 再 HAVING 意味着：被 WHERE 删掉的行根本不参与计数，可能让原本达标的组跌出 HAVING 门槛——两道闸的顺序直接影响结果。另外，SELECT 里的非聚合列必须来自分组键，否则无法确定该取组内哪一行的值；PG 对此直接报错，SQLite 却允许"裸列"并任取组内一行，这是又一处方言差异。

空输入是最容易踩的边界：没有 GROUP BY 时，空表仍然输出**一行**（`count` 为 0、`avg`/`sum` 为 NULL，因为"没有任何值"不是 0）；有 GROUP BY 时空表产生零个组，输出**零行**。写报表代码时若假设"总有一行"，遇到空数据就会崩。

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

**边界与常见误解**：`count(DISTINCT col)` 同样忽略 NULL。本节示例的 `date_trunc` 是 PG 函数，SQLite 要用 `strftime` 替代；`GROUP BY day` 引用输出别名是 PG/SQLite 的扩展（见原理深挖 2）。常见误区是把 `avg` 当"总和/总行数"——它除以的是非 NULL 个数；想让 NULL 按 0 参与，要显式 `avg(coalesce(score, 0))`，`coalesce` 返回参数中第一个非 NULL 值。

**对应基础知识**：本节"WHERE vs HAVING"一句话结论的机制展开即本块；count 忽略 NULL 的规则与原理深挖 4 的 `count(p.id)` 计 0 技巧、原理深挖 5 的三值逻辑同源；逻辑顺序的完整流水线见原理深挖 2。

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

**机制推导**：JOIN 不是"查表补字段"，而是**行的配对**。概念上先做笛卡儿积（左表每行 × 右表每行），再用 ON 条件筛选配对。一对多关系下，左表 1 行匹配右表 n 行就输出 n 行——这叫**扇出**（fan-out），JOIN 后的行数可能比左表多，聚合前必须意识到"行被乘过"。CROSS JOIN 是显式的笛卡儿积（行数直接相乘），SELF JOIN 只是表与自己配对，机制完全相同，靠别名区分两个角色。

LEFT JOIN 的定义是：INNER JOIN 的结果，**加上**左表中未匹配成功的每一行配一个"右表列全为 NULL"的虚拟行。注意 NULL 填充发生在 JOIN 阶段，而 WHERE 在 JOIN 之后求值（原理深挖 2）。于是 `LEFT JOIN ... WHERE p.score >= 80` 里，填充行的 `p.score` 是 NULL，比较得 UNKNOWN（原理深挖 5），被 WHERE 丢弃——LEFT JOIN 事实上退化成 INNER JOIN。想保留左表，条件要放进 ON：ON 决定"什么算匹配"，不匹配照样填充 NULL 行。

这条语义链还解释了本节 `count(p.id)` 的写法：填充行的 `p.id` 为 NULL，`count(p.id)` 忽略 NULL（原理深挖 3），所以"没发过文章的用户"得到 0 而不是 1；若写 `count(*)` 会数到填充行，人人至少 1。可见"左表全保留"保留的是每一行至少出现一次，而不是行数不变。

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

**对应基础知识**：本节集合示意图与三段示例是入口，本块给出"配对—填充—过滤"的机制链；count 口径见原理深挖 3，UNKNOWN 的来历见原理深挖 5；ON 与 WHERE 的先后由原理深挖 2 的逻辑顺序保证。第十二节视图里的 LEFT JOIN + count 组合正是本块实验的复用。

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

**机制推导**：SQL 的布尔世界不是二值而是**三值**：TRUE、FALSE、UNKNOWN。NULL 的语义是"未知的值"，任何与 NULL 的普通比较（=、<>、>）结果都是 UNKNOWN 而非 FALSE——"未知和 1 相等吗"的答案是"不知道"。WHERE 只保留条件为 TRUE 的行，UNKNOWN 与 FALSE 一样被丢弃。这是 SQL 标准承诺，PG、SQLite、MySQL 一致。

把 `x NOT IN (a, b, NULL)` 展开就是 `x <> a AND x <> b AND x <> NULL`。最后一项恒为 UNKNOWN，而 AND 的规则是：只要没有 FALSE，UNKNOWN 就传染整个表达式（TRUE AND UNKNOWN = UNKNOWN）。于是无论 x 是什么，条件永远到不了 TRUE，一行都选不出来。IN 却幸免：`x IN (a, b, NULL)` 展开为 OR，只要有一项 TRUE 整体就是 TRUE；全不匹配时得 UNKNOWN，行为与 FALSE 相同。所以 NULL 只"毒害"NOT IN，不毒害 IN。

EXISTS 走的是另一条路，叫**半连接**（semi-join）：它只问"子查询是否至少返回一行"，不比较任何值，NULL 无从传染。相关子查询里的 `p.author_id = u.id` 引用外层行，逻辑上对外层每行求值一次；优化器常能去相关化，但语义不变。子查询写 SELECT 1 还是 SELECT * 无所谓——存在性只看行数，找到第一行即可短路。NOT EXISTS 因此常被当作"反连接"（anti-join）的标准写法：语义清晰且对 NULL 免疫。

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

**对应基础知识**：第七节关键字表 `IS NULL` 一行的完整推导即本块；原理深挖 4 中 LEFT JOIN 填充行被 WHERE 丢弃、ON 里 NULL 永不匹配，用的都是这套三值规则；原理深挖 3 的聚合忽略 NULL 是同一语义在聚合层的体现。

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

**对应基础知识**：本节函数对照表是结论层，本块给出"分区—排序—框架"三层机制；"组内 Top N"正是第十四节 Checklist 的窗口函数要求；执行时机与别名限制复用原理深挖 2 的逻辑顺序；折叠与不折叠的对照见原理深挖 3。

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
