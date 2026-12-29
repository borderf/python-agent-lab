# 17 SQL与PostgreSQL

> 后端、数据库与部署　·　主课　·　本课焦点：用 SQL 保存工单　·　含验收约 3 小时

## 引子 · 为什么报表说建了三张单，列表里却只有两张？

T1 有两条处理记录，T2 还没人接手。要显示每张单的进展，先想清楚结果里一行代表什么。

**学到什么程度**　能手算查询行数、NULL 和分组结果。数据库内部执行算法等慢查询出现再看。

## 第 1 步 · 先决定一行代表一件什么事

如果 T1 的两次处理都写回工单的同一列，第二次会覆盖第一次。拆成两张表，工单号在工单表只出现一次，在处理表可以多次出现。

### 数据库到底是什么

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

练习可使用独立的 PostgreSQL 测试库。若暂时没有数据库，先用纸笔推演。第 2 步和第 3 步的查询还可以用 Python 自带的 SQLite 验证，在 `sqlite3.connect(":memory:")` 返回的连接上用 `execute(sql).fetchall()` 运行完整查询。后面的 PostgreSQL 专有语法仍需对应环境。

<details>
<summary>按需展开 · 安装 PostgreSQL（Docker 方式）</summary>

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

</details>

### DDL：建表改表

`DEFAULT` 只在插入时省略该列才生效，显式传 `NULL` 给 `NOT NULL` 列照样报错；`'{}'::jsonb` 里的 `::` 是 PG 类型转换。`ON DELETE CASCADE` 删一个 user 会连带删光他的 posts，省代码但误删代价大；末尾 `DROP TABLE ... CASCADE` 还会连带删掉引用它的视图等对象，生产环境执行前先确认依赖。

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

### 原理精讲 · 关系模型的第一性原理：约束在数据库里才是真的

应用层校验可以被绕过（另一个脚本直连库、消息消费者重放、并发请求同时通过校验），数据库约束不会。

一张生产表必须问清四类约束：
1. **主键**：行的唯一身份标识（如 `ticket_id`）。
2. **外键**：引用完整性（`tenant_id` 必须存在于租户表），避免孤儿数据。
3. **唯一约束（UNIQUE）**：业务不变量的最后防线。例如“一张审批请求只能有一张正式回执”——写成 `receipt(request_id PRIMARY KEY, ...)` 比代码里先 `SELECT` 再 `INSERT` 可靠一万倍。
4. **NOT NULL / CHECK**：必填字段与取值范围（如状态枚举、数量非负）。

多租户设计的核心不变量：**租户内的业务唯一性要用联合唯一约束 `(tenant_id, idempotency_key)`，而不是全局 `idempotency_key` 唯一**（否则两个互不相干的租户恰好用了相同单号会互相冲突），同时所有查询都必须带 `tenant_id` 条件。

### DML：增删改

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

<details>
<summary>按需展开 · 为什么这一部分很重要</summary>

前 5 章你写的接口，所有数据都存在内存里或者 JSON 文件里，重启就没。**真实项目离不开数据库**：用户、订单、文章、评论，都得有个稳的地方放。这一周把 SQL 这门"40 多年没过时的语言"学透，后面 5 周才有根基。

</details>

## 第 2 步 · 两张单如何变成三行

先读最后三行。`t` 和 `e` 分别是工单表和动作表的简称。沿着每张工单往右找，动作表里每找到一条匹配记录就抄一行。`LEFT JOIN` 还要求没有匹配的工单也留一行，右侧填 `NULL`，表示这里没有对应值。

再读开头。WITH 给两组临时数据命名，VALUES 直接列出每一行，无需提前建表。先把结果写在纸上再执行。
```sql
WITH tickets(id) AS (VALUES ('T1'), ('T2')),
     events(ticket, action) AS (VALUES ('T1','接收'), ('T1','处理'))
SELECT t.id, e.action FROM tickets t
LEFT JOIN events e ON e.ticket = t.id
ORDER BY t.id, e.action;
```
用 Python 验证时，可以把上面的整段 SQL 放到下面的三引号之间，替换示例查询。第 3 步沿用相同的方式，记得保留 WITH 开头的两行。
```python
import sqlite3

db = sqlite3.connect(":memory:")
sql = """SELECT 'T1', '接收';"""
print(db.execute(sql).fetchall())
db.close()
```

### 案例推演 · 先预测结果，再看演示

从工单出发做左连接，纸上会出现 `(T1,记录甲)`、`(T1,记录乙)` 和 `(T2,NULL)`。`COUNT(*)` 得到 3，按工单主键去重得到 2。若要统计各单的处理次数，按工单分组后数非空的记录主键，才会得到 2 和 0。

### DQL：查询

SQL 实际执行顺序是 `FROM → WHERE → SELECT → ORDER BY → LIMIT`，不是从上到下：`WHERE` 先逐行筛（`ILIKE 'a%'` 是 PG 不区分大小写前缀匹配），`LIMIT 20 OFFSET 40` 跳过 40 条再取 20 条即第 3 页。注意 OFFSET 很大时（比如翻到第 2 万页、OFFSET 40 万）数据库仍要扫过并丢掉前面所有行，深翻页改成按上一页最后一条 ID 继续查（keyset 分页）。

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

### JOIN：多表的灵魂

#### 先按条件配对，再处理没有匹配的行

把上面的工单换成用户和文章。用户 1 没有文章，用户 2 有文章 P 和 Q。按作者编号做 INNER JOIN，得到 `(2,P)` 与 `(2,Q)` 两行。相同的用户编号可以出现多次，因为每一对满足条件的行都会产生一行结果。

以用户为左表做 LEFT JOIN，保留这两行，再为用户 1 补出 `(1,NULL)`。此时若把 `p.status = 'published'` 写在 WHERE 中，补出来的行也会被过滤掉。要保留没有已发布文章的用户，把发布条件放进 ON，先限定哪些文章可以匹配，再由左连接补空行。

RIGHT JOIN 反过来保留右表，FULL JOIN 保留两侧未匹配的行。CROSS JOIN 不要求匹配条件，2 位用户和 2 篇文章就会产生 4 对。SELF JOIN 说明同一张表以两个别名参与查询，例如员工与直属上级，它也可以使用左连接。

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

## 第 3 步 · 让每张单重新只占一行

保留前两行数据定义，把 SELECT 及其后面的内容换成下面三行。先不要删掉两个计数中的任何一个。
```sql
SELECT t.id, COUNT(*), COUNT(e.action) FROM tickets t
LEFT JOIN events e ON e.ticket = t.id
GROUP BY t.id ORDER BY t.id;
```
T1 得到 2 和 2，T2 得到 1 和 0。左连接保留了 T2 那一行，但没有对应动作。若动作本身也允许为空，应改数处理记录中保证非空的主键。

### 聚合与分组

`date_trunc('day', created_at)` 把时间戳截断到天，按它 `GROUP BY` 把同一天帖子压成一行，所以 `SELECT` 里非分组列必须包进聚合函数（`count(DISTINCT author_id)` 是去重后的发帖人数）。下面那句对比是核心考点：`WHERE` 在分组前筛原始行（所以先用它砍掉 30 天外的数据），`HAVING` 在分组算完后筛组——`count(*) > 10` 写进 `WHERE` 会直接报语法错误。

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

### 原理推演 · 没人处理和处理耗时为零，平均值里有什么差别？

三张单的处理分钟数是 0、10、NULL。`COUNT(*)` 是 3，`COUNT(minutes)` 是 2，`AVG(minutes)` 是 5。先用 COALESCE 把空值补成 0 再求平均就变成约 3.33。若 NULL 表示尚未办结，补零会让等待越久的积压单看起来处理越快。把已完成单的平均耗时和待处理数量分开报告。

## 第 4 步 · 当报表还要筛选动作

只统计“处理”时，把 `AND e.action = '处理'` 接到 ON 后，再试把条件放到 WHERE。第二版连 T2 那一行也删了。先决定报表要不要保留零记录工单，再选择过滤位置。

### 子查询、CTE、窗口函数

**子查询 + EXISTS**：

`EXISTS` 找到第一条满足条件的记录就短路返回，比 `COUNT` 快且不会让 username 重复。`WITH`（CTE）把复杂查询拆成命名小块再 JOIN，比多层嵌套子查询好读。重点看 `LEFT JOIN` 配计数：没发帖的用户也要算 0，必须写 `count(p.id)`；写 `count(*)` 会把 LEFT JOIN 补出的空行当一行数成 1。窗口函数算完排名保留每一行，不像 `GROUP BY` 合并成一行。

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

### jsonb 与数组

三组符号别混：`@>` 判 jsonb 是否包含子集（可走 GIN 索引）；`->` 取出仍是 jsonb，`->>` 取出是纯文本，所以链式取字符串写 `metadata->'addr'->>'city'`（数字要比大小还得 `::int`）。数组里 `'admin' = ANY(tags)` 判单元素是否存在，`&&` 判两个数组是否有交集（不是逻辑与），想走索引可查对应 GIN 支持。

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

### 视图与物化视图

普通 `VIEW` 只存查询定义，每次查都现场算，永远最新但不加速；`MATERIALIZED VIEW` 把结果存盘所以读得快，但源表更新后不会自动刷新，要手动 `REFRESH`。加 `CONCURRENTLY` 可在刷新时允许别人照常读旧数据，硬前提是视图上已建好 `UNIQUE` 索引，否则直接报错。`GROUP BY 1` 的 `1` 指 SELECT 第 1 列。

```sql
-- 视图：每次查实时计算
CREATE VIEW v_active_user_post AS
SELECT u.id, u.username, count(p.id) AS posts
FROM users u LEFT JOIN posts p ON p.author_id = u.id
WHERE u.is_active GROUP BY u.id;

-- 物化视图：结果存盘，要手动 REFRESH，适合慢报表
CREATE MATERIALIZED VIEW mv_daily_stats AS
SELECT date_trunc('day', created_at) AS d, count(*) FROM posts GROUP BY 1;

-- CONCURRENTLY 的前提：视图已填充数据，且有一个覆盖所有行、不带 WHERE 的唯一索引，否则 PG 直接报错
CREATE UNIQUE INDEX mv_daily_stats_d_idx ON mv_daily_stats (d);

REFRESH MATERIALIZED VIEW CONCURRENTLY mv_daily_stats;
```

### 本课练习

1. **LeetCode SQL 50 题**全做（Easy → Medium）
2. **SQLZoo** 全部 9 关
3. 设计博客系统 schema：`users / posts / comments / tags / post_tags`，写出建表 SQL，造 100 条假数据，写 10 条业务 SQL（最热文章、近 7 天活跃作者…）
4. 用 jsonb 设计一个"动态表单提交"表，写 5 条查询

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 数据类型速查（用到再查）</summary>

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

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么 NULL = NULL 不成立**

解释 `WHERE status != 'closed'` 为什么漏掉 status 为 NULL 的行。

**自测 2 · LEFT JOIN 后加 WHERE 为什么变成了 INNER JOIN**

要保留所有用户并只统计已支付订单，过滤条件应放 ON 还是 WHERE？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么 NULL = NULL 不成立**

- 直觉：NULL 表示未知，任何与未知的比较结果还是未知，只能用 IS NULL 判断。
- 卡点：`NOT IN (子查询)` 里只要有一行 NULL，整个条件就可能永不成立；用 NOT EXISTS 更稳。

**2. LEFT JOIN 后加 WHERE 为什么变成了 INNER JOIN**

- 直觉：LEFT JOIN 保留左表所有行，右表没匹配的列补 NULL；随后 WHERE 对右表列要求非空，就把这些行滤掉了。
- 卡点：把右表的过滤条件写在 WHERE 而不是 ON 里。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 关系模型与约束：主键唯一标识行、外键保证引用完整、`UNIQUE` 约束是幂等与防重最后防线、`NOT NULL`/`CHECK` 把不变量下沉到数据库；应用校验可被绕过，数据库约束不会。
- JOIN 语义：INNER JOIN 只保留匹配行，LEFT JOIN 保留左表全部行（右表无匹配为 NULL），WHERE 过滤右表条件写在 ON 还是 WHERE 结果不同；聚合后过滤用 HAVING，分组前过滤用 WHERE。
- NULL 三值逻辑：`NULL = NULL` 结果是 UNKNOWN，判断用 `IS NULL`；`NOT IN (子查询含 NULL)` 会返回空结果，改用 `NOT EXISTS`。分页用 `LIMIT/OFFSET` 在深分页时性能差，改用基于游标（keyset）分页。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**Checklist**

- [ ] 能在 5 分钟内用 Docker 起一个 PG，并用 psql 连上
- [ ] 默写 8 种数据类型适用场景
- [ ] 写得出 4 种 JOIN 并讲清差异
- [ ] CTE 替换嵌套子查询无压力
- [ ] 窗口函数能解决"组内 Top N"
- [ ] jsonb 至少会 3 种查询写法
- [ ] LeetCode SQL 通过 ≥ 30 道

</details>

## 本课验收

建测试表，插入两名用户的三张工单。按用户聚合，结果应为 2 和 1。补一名没有工单的用户，用 LEFT JOIN 和 COUNT(工单主键) 保留计数 0。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

本机没装 PostgreSQL 时可用 Python 自带 SQLite 跑同一组关系语义（标准 SQL 聚合行为一致）：

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript('''
CREATE TABLE users (id TEXT PRIMARY KEY);
CREATE TABLE ticket (id INTEGER PRIMARY KEY, user_id TEXT NOT NULL);
INSERT INTO users VALUES ('u1'), ('u2'), ('u3');
INSERT INTO ticket(user_id) VALUES ('u1'), ('u1'), ('u2');
''')
rows = db.execute('''
    SELECT u.id, COUNT(t.id) AS n
    FROM users u LEFT JOIN ticket t ON t.user_id = u.id
    GROUP BY u.id ORDER BY u.id''').fetchall()
wrong = db.execute('''
    SELECT u.id, COUNT(*)
    FROM users u LEFT JOIN ticket t ON t.user_id = u.id
    GROUP BY u.id ORDER BY u.id''').fetchall()

assert rows == [("u1", 2), ("u2", 1), ("u3", 0)]
assert wrong[-1] == ("u3", 1)
```

常见错误是写 `COUNT(*)`：`LEFT JOIN` 为没有工单的用户保留一行，只是 `t.*` 全是 `NULL`，`COUNT(*)` 数行数得 1，而 `COUNT(t.id)` 忽略 `NULL` 才得到 0。若把条件写到 `WHERE t.user_id IS NOT NULL` 又会把 u3 过滤掉，变回 INNER JOIN。

</details>

---

原作者 Karovia · [W01-SQL与PostgreSQL](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W01-SQL%E4%B8%8EPostgreSQL.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./16-HTTP与REST.md)　·　[主线目录](./index.md)　·　[下一课 · 18 索引、事务、锁与 MVCC →](./18-索引、事务、锁与MVCC.md)
