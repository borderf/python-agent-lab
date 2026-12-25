# 18 索引、事务、锁与 MVCC

> 后端、数据库与部署　·　主课　·　本课焦点：看懂索引和并发冲突　·　含验收约 3 小时

**两个人同时点“接单”，都看见待领取，谁赢？** 把读状态和写状态拆开，A 读到空，B 也读到空。即使这两次查询都有索引，最后一次写入仍可能覆盖前一次。

**学到什么程度**　能用两条并发时间线判断约束是否成立。存储引擎实现细节留到排障。

**验证方法**　准备两个连接 A、B。A 修改一张工单后暂不提交，B 先试更新另一行，再试同一行。比较等待情况，最后回滚测试改动。查询计划说明怎么找行，两个连接的行为说明谁在等锁。只使用独立测试库。

## 一、为什么这一主题决定你的"数据库段位"

会写 SQL 是入门，**写得快、并发不出乱、不死锁**才是工程师。这部分内容是面试常考、线上事故常源，吃透了你就比 80% 的同行强。

## 二、索引到底是什么

**类比**：一本 1000 页的书，你想找"PostgreSQL"出现在第几页。
- 没目录 → 翻 1000 页（**Seq Scan / 全表扫描**）
- 有目录 → 看目录 5 秒定位（**Index Scan**）

**代价**：目录占纸（占空间）、改页码要更新目录（写慢）。

### B-tree 索引图解

```
                     [50]
                    /    \
              [20,40]    [70,90]
              / | \      / | \
            ... 叶子节点（双向链表，方便范围扫描） ...
```

- 自平衡，所有叶子深度一样
- 等值、范围、排序、前缀模糊（`a%`）都能用
- **后缀模糊（`%a`）走不了 B-tree**

### 索引类型一览

| 类型 | 适合场景 |
|---|---|
| **B-tree**（默认） | 等值、范围、排序、`a%` 前缀 |
| **Hash** | 仅等值，速度略快，但功能弱很少用 |
| **GIN** | 数组、jsonb、全文搜索 tsvector |
| **GiST** | 几何、范围类型、全文搜索 |
| **SP-GiST** | 非平衡数据（IP、电话） |
| **BRIN** | 超大表 + 物理顺序写入（日志、时序） |

```sql
-- 普通
CREATE INDEX idx_user_email ON users(email);

-- 复合
CREATE INDEX idx_post_author_created ON posts(author_id, created_at DESC);

-- 唯一
CREATE UNIQUE INDEX uq_users_email ON users(lower(email));

-- 部分索引（只索引一部分行，瘦身）
CREATE INDEX idx_active_users ON users(created_at) WHERE is_active;

-- 表达式索引
CREATE INDEX idx_lower_email ON users(lower(email));

-- jsonb GIN
CREATE INDEX idx_meta ON users USING gin (metadata);
```

### 复合索引"最左匹配"

`(a, b, c)` 索引能加速：
- `WHERE a = ?`
- `WHERE a = ? AND b = ?`
- `WHERE a = ? AND b = ? AND c = ?`
- `WHERE a = ? ORDER BY b`

**不行**：`WHERE b = ?` 单独查（跳过 a），`WHERE c = ?`。

### 覆盖索引（Index-Only Scan）

```sql
CREATE INDEX idx_cover ON posts(author_id) INCLUDE (title, created_at);
```

`INCLUDE` 把数据"塞进"索引，查询不用回表。

### 该不该加索引？

加：高频查询条件、外键、JOIN 列、ORDER BY 列。
**别加**：
- 低基数列（性别、布尔）单独加意义不大
- 频繁更新的列
- 小表（<1 万行）
- 索引超过 5 个的表（写性能严重下降）

### 原理 · B+ 树索引原理：为什么快，为什么有时候失效

**先让四行数据自己排一次队**

设索引键依次是组织、状态、创建时间。下面每行是一个索引条目，先按第一列排，同组再按第二列，最后才比较时间。

```text
A   closed   09:20
A   open     08:10
A   open     10:30
B   open     08:00
```

问“A 的待办里，九点后创建的有哪些”，前两列已确定，能在这一小段里从九点开始读。换成“所有组织九点后创建的有哪些”，09:20 和 10:30 之间夹着 08:10，时间没有全局有序。数据库仍可能选择扫描索引，但无法靠同一个连续时间范围完成定位。

#### 页与树高

InnoDB / PostgreSQL 堆表索引以固定大小的页（Page，PG 默认 8KB）为读写单位。B+ 树特点：
- 非叶子节点只存“键 + 子页指针”，一个 8KB 页能放几百个指针，扇出极高；
- **数据/行指针集中在叶子节点**，叶子节点之间通过双向链表相连，方便范围扫描（`BETWEEN`、`ORDER BY`）；
- 千万级行的表树高通常只有 3–4 层。查一行只需 3–4 次页定位（配合缓冲池，热点页在内存里，几乎零磁盘随机 I/O），全表扫描却要顺序读成千上万页。

PostgreSQL 的表数据存在堆表（Heap），索引叶子存指向堆行元组的 TID（页号+行号）指针；**回表（Heap Fetch）**就是先查索引拿到 TID，再回堆表读整行的过程。若查询所需列都在索引里（覆盖索引 / `INCLUDE` 列），就可以避免回表（Index-Only Scan，视可见性映射表判断而定）。

#### 复合索引最左前缀

索引 `(tenant_id, status, created_at)` 按字典序排序：先比 `tenant_id`，再比 `status`，最后比 `created_at`。

- `WHERE tenant_id = 't1' AND status = 'open' ORDER BY created_at DESC`：**完美命中**，排序顺序都天然吻合，甚至不用额外排序。
- `WHERE tenant_id = 't1' AND created_at > now() - interval '1 day'`：能用上 `tenant_id` 缩小范围，但 `created_at` 在跳过 `status` 后不能作为全局连续有序区间（在 `status` 有多个值时，`created_at` 在各 status 段内部局部有序），可能需过滤或 Index Scan 后排序。
- `WHERE status = 'open'`（不带 `tenant_id`）：普通 B+ 树无法把前缀定位到连续区间，可能退化扫描大量索引项。

#### 索引不是越多越好

每个索引都要在 `INSERT/UPDATE/DELETE` 时维护，写放大随之而来；表太小时优化器直接顺序扫描更便宜；查询条件对列做了函数计算（如 `WHERE lower(email) = 'a@b.com'` 而普通索引建在 `email` 上）通常用不上普通索引，需要表达式索引。索引失效与否**不要猜，用 `EXPLAIN (ANALYZE, BUFFERS)` 看真实执行计划与统计偏差**。

#### EXPLAIN 要看什么

- 节点类型：`Seq Scan`（顺序扫描）vs `Index Scan` / `Bitmap Heap Scan`。
- 估算行数 vs 实际行数差距巨大（如估 10 行实际 50 万行）：说明统计信息过期或数据倾斜，跑 `ANALYZE` 并检查直方图/扩展统计。
- `Buffers: shared hit=... read=...`：命中缓存还是真读了磁盘。
- 排序节点 `Sort Method: external merge Disk`：排序溢出到磁盘临时文件，内存或索引顺序有问题。
- `Rows Removed by Filter`：索引先捞出大量不符合条件的行再过滤，典型说明缺少合适的复合索引或选择性不佳。

## 三、EXPLAIN ANALYZE：透视引擎的眼睛

```sql
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT * FROM posts WHERE author_id = 'xxx' ORDER BY created_at DESC LIMIT 10;
```

输出关键字段：

| 关键字 | 含义 |
|---|---|
| **Seq Scan** | 全表扫描，红灯 |
| **Index Scan** | 走索引，绿灯 |
| **Index Only Scan** | 覆盖索引，蓝灯（最快） |
| **Bitmap Index Scan + Bitmap Heap Scan** | 命中很多行时的两步法 |
| **Nested Loop** | 一边小另一边有索引 |
| **Hash Join** | 一边构建哈希表 |
| **Merge Join** | 双方有序时合并 |
| **Sort** | 排序，注意是否走 disk |
| `cost=` | 估算代价 |
| `actual time=` | 实际耗时 |
| `rows=` | 实际行数 |
| `Buffers: shared hit=` | 缓存命中 |

**读法**：先看最里层的 Scan、再看 Join、最后看 Sort/Limit。注意 estimate 和 actual 偏差大说明统计信息过时，跑 `ANALYZE 表名`。

## 四、慢查询抓凶手

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

`postgresql.conf` 加 `shared_preload_libraries = 'pg_stat_statements'` 重启。

```sql
SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;
```

### 真实案例：5s → 50ms

**场景**：博客后台首页，"我所有文章 + 每篇评论数"。

```sql
SELECT p.id, p.title,
  (SELECT count(*) FROM comments c WHERE c.post_id = p.id) AS cnt
FROM posts p
WHERE p.author_id = $1
ORDER BY p.created_at DESC
LIMIT 20;
```

**问题**：相关子查询每行执行一次，5000 篇文章 → 5000 次 count，5 秒。

**EXPLAIN 看到**：comments 表 Seq Scan 5000 次。

**优化 1**：comments 表 `post_id` 加索引 → 1 秒（仍慢，count 5000 次）。

**优化 2**：改 LEFT JOIN + GROUP BY，**只对 LIMIT 后的 20 篇 count**：

```sql
WITH my_posts AS (
  SELECT id, title, created_at FROM posts
  WHERE author_id = $1 ORDER BY created_at DESC LIMIT 20
)
SELECT p.*, coalesce(c.cnt, 0) AS cnt
FROM my_posts p
LEFT JOIN (
  SELECT post_id, count(*) AS cnt FROM comments
  WHERE post_id IN (SELECT id FROM my_posts)
  GROUP BY post_id
) c ON c.post_id = p.id;
```

→ **50ms**。

## 五、事务 ACID

| 字母 | 含义 | 例子 |
|---|---|---|
| **A** Atomicity | 要么全成要么全败 | 转账两条 UPDATE 必须一起 |
| **C** Consistency | 不破坏约束 | 外键、CHECK 始终成立 |
| **I** Isolation | 并发互不影响 | 你看不到我未提交的修改 |
| **D** Durability | 提交后不丢 | 断电也在 |

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;        -- 全部生效
-- 或 ROLLBACK; 全部撤销
```

### 隔离级别 4 种 + 三类异常

| 级别 | 脏读 | 不可重复读 | 幻读 |
|---|---|---|---|
| Read Uncommitted | ✗ 可能 | ✗ | ✗ |
| **Read Committed**（PG 默认） | ✓ 不会 | ✗ | ✗ |
| **Repeatable Read**（PG 实际是 SI） | ✓ | ✓ | ✓（PG 实现挡掉了） |
| Serializable | ✓ | ✓ | ✓ |

- **脏读**：读到别人未提交的修改
- **不可重复读**：同事务两次读同一行结果不同（被别人 UPDATE）
- **幻读**：同事务两次按条件查数量不同（被别人 INSERT/DELETE）

切换：`SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;`

### 原理 · ACID 与隔离级别：并发到底会出什么错

事务四大特性：
- **A 原子性**：要么全做，要么全不做（靠 Undo/WAL 保证回滚）。
- **C 一致性**：事务前后满足所有约束和业务不变量（一部分由数据库约束保证，一部分由正确的业务逻辑保证）。
- **I 隔离性**：并发事务互不干扰到破坏约定的程度（隔离级别由具体数据库实现，标准 SQL 隔离级别按异常现象定义，各数据库实现细节不同）。
- **D 持久性**：提交后即使机器断电也不能丢（靠 WAL fsync 保证，前提是磁盘/配置诚实执行 fsync）。

三种经典并发异常与隔离级别（按 SQL 标准定义理解）：

| 隔离级别 | 脏读（读到别人未提交的修改） | 不可重复读（同一事务两次读同一行值不同） | 幻读（同一事务两次范围查询多出符合条件的行） |
| --- | --- | --- | --- |
| READ UNCOMMITTED | 可能 | 可能 | 可能 |
| READ COMMITTED（PostgreSQL 默认） | 不会 | **可能** | 可能 |
| REPEATABLE READ（PostgreSQL 用 MVCC 快照实现） | 不会 | 不会 | 快照层面不发生，但需防序列化异常（写偏斜） |
| SERIALIZABLE | 不会 | 不会 | 不会（PG 用 SSI 检测危险结构并回滚其中一个事务） |

**PostgreSQL 特别重要的一点**：PG 在 `READ COMMITTED` 下，每条 SQL 语句看到的是语句开始时的快照；执行 `UPDATE` 遇到其他事务已锁定的行会等待对方提交，然后**重新检查更新后的行版本是否仍满足 WHERE 条件**（必要时在新版本上重估）。这就是为什么本站 `practice/backend` 讲“`ON CONFLICT DO NOTHING` 后用新语句查回记录”是安全的，而“事务开头先 SELECT 一次，业务代码里隔了 5 行再 INSERT”在并发下会同时查到“不存在”。

**写偏斜（Write Skew）经典反例**（值班医生保证至少一人在岗）：两名医生各看到自己和对方都在岗（各自读快照满足条件），然后各自把自己状态改为休假并提交——两个单独事务读到的快照都没问题，合在一起却破坏了“至少一人值班”的全局约束。唯一约束、行级锁（`SELECT ... FOR UPDATE` 锁同一个聚合根行）或 SERIALIZABLE 才能防住它。

## 六、锁

把条件放回写语句 `UPDATE tickets SET owner = 'A' WHERE id = 7 AND owner IS NULL`。在 PostgreSQL 默认读已提交隔离下，B 修改同一行会等待。A 提交后，B 再核对条件，更新零行。换成 A 回滚，B 就有机会成功。

### 行锁

```sql
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;   -- 行锁
-- 其他事务对这行的 UPDATE/SELECT FOR UPDATE 阻塞
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
COMMIT;
```

`FOR SHARE` 是共享锁（多个事务可同时持有，互不阻塞读，阻塞写）。

`FOR UPDATE SKIP LOCKED`：跳过别人锁住的行，常用于队列消费者。

`FOR UPDATE NOWAIT`：拿不到立刻报错。

### 表锁

`LOCK TABLE x IN ACCESS EXCLUSIVE MODE;` —— 一般别手动用，DDL 会自动加。

### 死锁

A 事务先锁 row1 再锁 row2；B 事务先锁 row2 再锁 row1 —— 互等。

PostgreSQL **自动检测死锁**（默认 1 秒），杀掉其中一个事务并报错 `deadlock detected`。

**避免**：所有事务按**统一顺序**加锁（如按 id 升序）。

## 七、MVCC：PG 不阻塞读的秘密

每行有 `xmin`（创建它的事务 id）和 `xmax`（删除它的事务 id）。

UPDATE 不是原地改，而是**写一个新版本**，旧版本留着供其他事务读，等没人引用了 VACUUM 回收。

**好处**：读不加锁、读不阻塞写、写不阻塞读。
**代价**：表会膨胀（dead tuples），需要 `VACUUM`、`VACUUM FULL`、`autovacuum`。

```sql
-- 观察膨胀
SELECT relname, n_live_tup, n_dead_tup
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC;

VACUUM ANALYZE posts;   -- 回收 + 更新统计
```

### 两个事务都查到零行，为什么仍会重复建单？

A 和 B 在各自查询时都没找到 R7。对已有行加锁无法锁住一条尚不存在的普通记录。若两者各插一行且没有唯一约束，最终就可能有两张单。让数据库约束同一组织内请求号唯一，第二个写入者要处理冲突，再校验已提交记录的参数摘要。从“先查一次”走到“并发下也成立”，关键在数据库最终允许什么状态。

### 原理 · MVCC 与锁：为什么读不阻塞写、写不阻塞读

MVCC（多版本并发控制）核心：同一逻辑行的每次修改生成一个新元组版本（PG 里靠 `xmin`/`xmax` 事务 ID 与快照判断可见性），旧版本在被所有仍可能读它的快照不再需要后，由 autovacuum 清理。

- 普通 `SELECT` 读可见快照版本，不等写锁；写 `UPDATE` 修改新版本，不等读锁。
- 写与写冲突时，后到的 `UPDATE` 会阻塞等锁。如果事务里先 `UPDATE` 表 A 再锁表 B，另一个事务先锁 B 再锁 A，就形成**死锁**：数据库死锁检测器会发现环并中止其中一个事务（报 deadlock detected），业务侧捕获后应**重试整个事务**而不是只重试最后一条 SQL。
- **区分扫描范围与加锁范围**。PostgreSQL 可以通过顺序扫描找到待更新行。普通 `UPDATE` 对实际更新的行加行级锁，不会仅因扫描了整张表就把每一行都加上行锁。缺索引可能增加查找时间并延长事务。用执行计划看扫描量，用两个会话分别更新同一行和不同行来观察等待。参见 [PostgreSQL 行级锁](https://www.postgresql.org/docs/16/explicit-locking.html#LOCKING-ROWS)。
- **乐观锁（CAS）**：更新时带版本号 `UPDATE docs SET version = version + 1, body = :body WHERE id = :id AND version = :expected_version`，影响行数为 0 说明别人已改过，返回 409 让前端提示用户重新核对（`examples/principles_lab.py` 的 `OptimisticRecord` 演示了这个机制）。

### 原理 · WAL：为什么先写日志就能扛断电

WAL（预写日志，Write-Ahead Logging）原则：**任何脏数据页刷回磁盘数据文件之前，描述这次修改的日志记录必须先持久化到日志文件**。

提交事务时只需把顺序追加的 WAL 日志刷盘（顺序写很快），脏数据页留在内存缓冲池里稍后异步刷（随机写延后合并）。数据库崩溃重启时：
- 已提交事务的 WAL 记录用于把崩溃前没来得及写回数据文件页的修改**重放（Redo）**恢复出来；
- 未提交事务通过事务状态/WAL 信息保持未提交不可见，不会污染正式数据。

这也是为什么 `fsync`、checkpoint、WAL 归档与基础备份（PG Base Backup + WAL 归档实现 PITR 时间点恢复）是 DBA 核心概念：**数据库副本只能恢复到最近的备份点，而归档的 WAL 能把备份之后提交的事务一笔笔重放到任意时间点。**

## 八、本课实战

### 实战 1：慢 SQL 调优报告

1. 造 100 万条 `posts`、500 万条 `comments`
2. 用上面"博客后台首页"那条 SQL 跑 EXPLAIN
3. 加索引、改 SQL、再 EXPLAIN
4. 写一份 markdown 报告：原 SQL → 问题 → 优化方案 → 前后耗时对比 → 教训

### 实战 2：并发更新库存防止超卖

```python
# 错误写法：先 SELECT 再 UPDATE，并发下会超卖
async def buy_wrong(item_id):
    stock = await db.fetchval("SELECT stock FROM items WHERE id=$1", item_id)
    if stock > 0:
        await db.execute("UPDATE items SET stock = stock - 1 WHERE id=$1", item_id)

# 正确写法 1：原子 UPDATE
async def buy_atomic(item_id):
    rows = await db.execute(
        "UPDATE items SET stock = stock - 1 WHERE id=$1 AND stock > 0",
        item_id,
    )
    return rows == 1   # 是否抢到

# 正确写法 2：行锁
async def buy_lock(item_id):
    async with db.transaction():
        stock = await db.fetchval(
            "SELECT stock FROM items WHERE id=$1 FOR UPDATE", item_id
        )
        if stock <= 0:
            return False
        await db.execute("UPDATE items SET stock = stock - 1 WHERE id=$1", item_id)
        return True
```

用 `asyncio.gather` 起 1000 个并发请求验证库存不会出错。

<details>
<summary>原课自测清单（选做）</summary>

- [ ] 能讲清 B-tree 为什么只支持前缀模糊
- [ ] 知道复合索引最左匹配规则
- [ ] EXPLAIN 输出至少能识别 6 种节点
- [ ] 4 种隔离级别和 3 类异常对应得上
- [ ] 写得出"防超卖"两种方案并能比较
- [ ] 知道 MVCC 是什么、VACUUM 干嘛
- [ ] pg_stat_statements 装过、用过

</details>

<details>
<summary>难点复盘 · 试着解释案例中发生了什么</summary>

**难点 1 · MVCC 为什么读不阻塞写、写不阻塞读**

- 直觉：每行有多个版本，事务按自己的快照决定能看到哪个版本；UPDATE 写新版本，旧版本留给老快照读。
- 卡点：读不阻塞写不等于写写不阻塞；两个事务改同一行仍会等锁；旧版本要靠 VACUUM 回收。
- 自测：用两个会话描述：A 改了未提交，B 读同一行会看到什么（读已提交 vs 可重复读）？

**难点 2 · 为什么索引会"突然失效"**

- 直觉：B+ 树按列值有序，能二分定位；对列做函数、隐式类型转换、前导模糊匹配都会让条件无法按索引定位。
- 卡点：以为建了索引就一定走；用 EXPLAIN ANALYZE 看实际计划和扫描行数。
- 自测：`WHERE lower(email) = 'a@x.com'` 与 `WHERE email = 'A@X.com'` 哪个更容易走普通索引？

</details>

## 本课验收

给工单增加组织、用户和请求号的联合唯一约束。两次写同一个键只保留一行。保存一次查询计划，说明扫描了多少行、返回多少行。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

下面先用 Python 自带的 SQLite 验证唯一键。保存成 `replay.py`，运行 `python replay.py`。数据库只存在于这次连接里。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute('''CREATE TABLE ticket (
    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, actor TEXT NOT NULL,
    request_id TEXT NOT NULL, category TEXT NOT NULL,
    UNIQUE (tenant, actor, request_id))''')
insert = '''INSERT INTO ticket(tenant, actor, request_id, category)
            VALUES (?, ?, ?, ?) ON CONFLICT(tenant, actor, request_id) DO NOTHING'''
key = ("alpha", "u1", "r1")
with db:
    for kind in ["vpn", "vpn", "email"]:
        db.execute(insert, (*key, kind))
query = "SELECT id, category FROM ticket WHERE tenant=? AND actor=? AND request_id=?"
print(db.execute("EXPLAIN QUERY PLAN " + query, key).fetchall())
assert db.execute(query, key).fetchall() == [(1, "vpn")]
print("同一请求号只剩原来的一张 VPN 工单")
db.close()
```

第二次可以重放第一次的回执。第三次请求号相同、内容不同，接口需要查回旧类别并报告冲突。单靠 `DO NOTHING` 无法区分这两种情况。

SQLite 的查询计划告诉你访问路径。要量化实际行数，在 PostgreSQL 测试库对同样的只读查询运行 `EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM ticket WHERE tenant='alpha' AND actor='u1' AND request_id='r1';`。分别看扫描节点的 `actual rows`、`loops` 和被过滤的行数。表很小时走顺序扫描也合理。单连接实验没有覆盖两个事务相互等待的情况。

</details>

---

原作者 Karovia · [W02-索引事务锁](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W02-%E7%B4%A2%E5%BC%95%E4%BA%8B%E5%8A%A1%E9%94%81.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./17-SQL与PostgreSQL.md)　·　[主线目录](./index.md)　·　[下一课 · 19 ORM与迁移 →](./19-ORM与迁移.md)
