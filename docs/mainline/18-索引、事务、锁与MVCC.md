# 18 索引、事务、锁与 MVCC

> 后端、数据库与部署　·　主课　·　本课焦点：看懂索引和并发冲突　·　含验收约 5 小时

## 引子 · 加了索引，查询从 8 秒变成 5 毫秒，系统为什么还是出乱子了？

你的工单系统跑在小表上时一切完美：`SELECT * FROM tickets WHERE status = 'open'` 只要 5 毫秒。半年后表里有了 2000 万行，查询涨到 8 秒；你加了索引，查询降回 5 毫秒——正高兴呢，线上却接连冒出三个怪事：

1. 写入接口变慢了，每插一条工单比原来贵了不少；
2. 两个客服同时点击“领取同一工单”，两个人页面都显示“领取成功”，最后工单只归其中一人，另一个人的操作凭空消失；
3. 两个请求同时检查“这个外部请求号建过单吗？”，都查到“没有”，于是各建了一张工单——同一个用户的问题生成了两张单。

这三个现象分别对应数据库里三件紧密咬合的事：**索引**（怎么快速找到数据、为什么它不是白捡的）、**锁与事务**（并发写怎么不互相踩、崩在半路怎么不烂尾）、**MVCC**（为什么查数据不必把别人写数据挡在门外，以及快照为什么解决不了“查无此行再插入”）。这节课我们就被这三个事故一步步推着走，把这三层机制串成一条因果链。

**学到什么程度**　能用两条并发时间线判断约束是否成立。存储引擎实现细节留到排障。

## 第 1 步 · 查询为什么慢——全表扫描与 B+ 树目录

把同一张工单查两遍。第一次只关心数据库翻过多少条记录，第二次让两个人同时读到“待领取”，再各写一次。即使把第一次的耗时降到零，第二次的冲突仍会发生。前两步用查询计划回答“读了多少”，从第 3 步起用两个会话回答“谁改成功了”。

没有索引时，数据库找你 `WHERE status = 'open'` 的工单，只能像在一本没有目录的词典里找单词一样，从第 1 页翻到最后一页（**全表扫描 Seq Scan**）。表在磁盘上是一个接一个的“页（page）”存起来的（PostgreSQL 默认每页 8KB），翻 2000 万行意味着把成千上万页从磁盘读进内存逐行比对——慢在磁盘 IO 和页扫描量。

加索引就是给表配一本**目录**。但为什么数据库几乎都选 **B+ 树**当目录，而不用课堂上听起来更熟悉的二叉平衡树（AVL/红黑树）？

**因为磁盘和内存是按“页”为单位读写的，不是按一个字节读的。** 你从磁盘读一个页（8KB 或 16KB），成本大头在寻道和传输这一次 IO 上。二叉树一个节点只分叉成 2 个孩子，1000 万个键树高接近 24 层，最坏要读 20 多个不同的节点页；B+ 树是“多叉矮胖树”，一个内部页能塞下几百上千个指向子页的键指针：

- 第 1 层（根页）：1 个页，比如 1000 个分叉；
- 第 2 层：约 1000 个页；
- 第 3 层（叶子页层）：约 100 万个叶子页，叶子之间再用双向链表串起来，方便范围查询顺着链表扫。

这样 1000 万到 10 亿级别的数据，树高通常只有 **3–4 层**！查一条记录最多读 3–4 个页就能定位，而且根页和上面几层早就被数据库缓存在内存（PostgreSQL 的 shared buffers）里了，实际磁盘 IO 往往只有 1 次。**范围查询 `WHERE created_at BETWEEN a AND b`** 也好使：先在 B+ 树里定位到 `a` 所在的叶子槽位，然后顺着叶子节点的链表一路扫到 `b` 即可，不用重新从根搜一遍。

接下来分清两种索引叶子页里装的东西（以 InnoDB 的叫法最形象，PostgreSQL 原理相通）：

- **主键索引（聚簇索引）**：叶子页里直接存整行数据本身。按主键查 `WHERE id = 123` 找到叶子就拿到了完整一行，一步到位。
- **二级索引（普通索引）**：叶子页里只存“索引列的值 + 行的定位信息”。InnoDB 存的是主键 id，要再回主键索引（聚簇索引）捞整行；PostgreSQL 存的是行物理位置指针 TID，直接按 TID 去堆表（heap）取那一行。这一步额外取行的开销都叫**回表**。

回表是个非常重要的隐藏成本：如果 `SELECT owner, title, content, created_at ... WHERE status='open'` 回表要随机捞 5000 行，代价可能比全表顺序扫还高，优化器就会干脆不用你的索引！反过来，如果查询要的列刚好全在索引里（比如建联合索引 `(tenant_id, status, created_at)`，查询只取这几列加主键），连回表都省了——这叫**覆盖索引**。

## 第 2 步 · 为什么有了索引，优化器有时偏偏不用？——EXPLAIN 的眼睛

别猜索引为什么没生效，让数据库自己交代。任何关系型数据库都有执行计划命令（PostgreSQL 用 `EXPLAIN (ANALYZE, BUFFERS)`）：

```sql
-- PostgreSQL 示例（在独立测试库执行，ANALYZE 会真正运行这条 SELECT）
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title FROM tickets
WHERE tenant_id = 42 AND status = 'open'
ORDER BY created_at DESC
LIMIT 20;
```

看执行计划重点盯四处：

1. **扫描方式**：`Seq Scan`（全表顺序扫）还是 `Index Scan` / `Index Only Scan`（走索引 / 覆盖索引不回表）。注意：如果 `status='open'` 的行占全表 40%，全表扫反而比回表 40% 的行更快，优化器选 Seq Scan 是对的，不是索引坏了。
2. **过滤掉多少行**：`Filter: ...` 后面看 `Rows Removed by Filter`。如果扫了 50 万行最后只剩 20 行，说明过滤条件选择性极差或没走索引。
3. **估算行数 vs 实际行数**：计划里的 `rows=100` 和 `actual time=... rows=500000` 差了好几个数量级，说明表统计信息过时了——跑一句 `ANALYZE tickets;` 更新统计信息再看（优化器是按统计直方图估算成本的，瞎估就会选错索引甚至选错 JOIN 顺序）。
4. **排序**：有没有昂贵的 `Sort Method: external merge Disk`（内存放不下、溢出到磁盘排序）。

为什么明明建了索引，它却不用？最常见的四种“**索引失效**”写法，全部可以用一句话解释：**索引目录是按索引列的原始值排好序的；如果你把索引列拿去加工、变形或只给尾巴，目录的有序性就利用不上了。**

- **在索引列上套函数或做运算**：`WHERE lower(email) = 'a@b.com'`（如果索引建在原始 `email` 上）或 `WHERE amount + 1 = 100`。数据库没法预知 `lower(email)` 的结果顺序；要么改成 `WHERE email = lower('a@b.com')`（常量允许在库外算好），要么专门建**表达式索引** `CREATE INDEX ON users (lower(email))`。
- **类型隐式转换**：字符串列 `phone` 建了索引，查询写 `WHERE phone = 13812345678`（数字不带引号）。MySQL 会把列转成数字再比较，相当于对列做函数运算、索引失效；PostgreSQL 没有 text=integer 的隐式转换，会直接报 `operator does not exist`，逼你写成 `phone = '13812345678'`。
- **前导通配 LIKE**：`WHERE code LIKE '%4091'`。目录按从左到右的字符顺序排，你只知道末尾是 `4091`，等于在字典里找“最后一个字是‘好’的字”——只能从头翻。要用索引，要么把字符串反转后建索引、改查前缀（`reverse(code) LIKE '1904%'`），要么建 `pg_trgm` GIN 索引让前导通配也能走索引。
- **联合索引违反最左前缀**：联合索引 `(tenant_id, status, created_at)` 像按“省—市—区”排的通讯录。只查 `tenant_id`（省）能走目录；查 `tenant_id + status`（省市）能走；只查 `status`（跳过省直接找市）就用不上有序前缀了。

最后一个代价要放在明面上：**索引不是越多越好。** 每建一个二级索引，每次 `INSERT` 都要额外插一个叶子项，每次更新索引列都要改索引页，还要占用磁盘和缓冲池内存、写 WAL 日志。所以“写入变慢了”往往就是索引建太多的账单——索引是给查询交的预付税，只给真正高频、高选择性的查询路径建。

### 原理精讲 · B+ 树索引原理：为什么快，为什么有时候失效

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

PostgreSQL 的普通 B-tree 索引叶子记录包含元组位置 TID。仅从索引能取到全部目标列，是采用 Index Only Scan 的先决条件之一。执行时若堆页的可见性映射还没有标记为“对所有事务可见”，仍要检查堆表。试着在 EXPLAIN ANALYZE 输出中同时找节点名和 Heap Fetches。即使节点叫 Index Only Scan，后者也可能大于零。详见 [PostgreSQL 覆盖索引说明](https://www.postgresql.org/docs/current/indexes-index-only-scans.html)。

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

## 第 3 步 · 快的问题解决了，两个人同时写同一行怎么办？——事务 ACID

场景换成银行转账：账户 A 转 100 元给账户 B。代码分两句：

```sql
UPDATE accounts SET balance = balance - 100 WHERE id = 'A';
-- 如果程序在这里崩溃断电，会怎样？A 少了 100，B 没收到 100！
UPDATE accounts SET balance = balance + 100 WHERE id = 'B';
```

如果这两句各自为政，任何中间故障都会让钱凭空消失。**事务（Transaction）**就是把一组操作捆成一个“要么全做，要么全不做”的原子包：以 `BEGIN` 开始，以 `COMMIT` 提交或 `ROLLBACK` 回滚结束。

事务的四个经典性质 **ACID**，用大白话串起来就是：

- **原子性（Atomicity）**：上面两句要么都生效，要么像没发生过。底层靠 undo/redo 日志与 WAL（预写日志）——先把“打算怎么改、改之前什么样”记到追加写的日志里，再改数据页，崩溃重启时按日志把没提交的回滚掉。
- **持久性（Durability）**：一旦 `COMMIT` 返回成功，哪怕下一秒机器掉电，结果也不会丢。这就是为什么数据库提交事务前必须把 WAL 日志刷到磁盘（fsync）——内存里的脏数据页可以晚点再刷，因为真崩了能用磁盘上的 WAL 重做。
- **一致性（Consistency）**：事务前后数据库满足所有约束（余额不能为负的 check 约束、外键引用必须存在、唯一约束不重复）。应用层的业务一致性也要靠约束兜底，不能只靠程序员自觉。
- **隔离性（Isolation）**：并发执行的多个事务，看起来像是按某种互不干扰的顺序跑，不互相看到乱七八糟的中间状态。隔离性是最难也最贵的一条，下面整层都在讲它。

先用本机就能跑的 `sqlite3` 直观感受一下 `COMMIT` / `ROLLBACK` 的原子效果（不用装数据库）：

```python
import sqlite3

# 用内存数据库演示，零文件锁问题，退出进程即销毁
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE accounts (id TEXT PRIMARY KEY, balance INTEGER CHECK (balance >= 0))")
conn.executemany("INSERT INTO accounts VALUES (?, ?)", [("A", 200), ("B", 50)])
conn.commit()

# 事务 1：正常转账并提交
with conn:                              # with sqlite3 连接在退出时自动 commit（异常则 rollback）
    conn.execute("UPDATE accounts SET balance = balance - 100 WHERE id='A'")
    conn.execute("UPDATE accounts SET balance = balance + 100 WHERE id='B'")

# 事务 2：先从 A 扣 500（触发余额不能为负的约束），后面那句加钱根本不会提交，整笔回滚
try:
    with conn:
        conn.execute("UPDATE accounts SET balance = balance - 500 WHERE id='A'")
        conn.execute("UPDATE accounts SET balance = balance + 500 WHERE id='B'")
except sqlite3.IntegrityError as e:
    print("转账 2 触发约束失败并回滚：", e)

print("最终余额（期望 A=100, B=150，第二次转账像没发生过）：",
      dict(conn.execute("SELECT id, balance FROM accounts")))
conn.close()
```

### 原理精讲 · ACID 与隔离级别：并发到底会出什么错

事务四大特性：
- **A 原子性**。事务内的数据库写入作为整体提交或撤销。已发送的邮件、外部 HTTP 请求和序列号分配等不能靠数据库回滚撤销。
- **C 一致性**：事务前后满足所有约束和业务不变量（一部分由数据库约束保证，一部分由正确的业务逻辑保证）。
- **I 隔离性**：并发事务互不干扰到破坏约定的程度（隔离级别由具体数据库实现，标准 SQL 隔离级别按异常现象定义，各数据库实现细节不同）。
- **D 持久性**：提交后即使机器断电也不能丢（靠 WAL fsync 保证，前提是磁盘/配置诚实执行 fsync）。

下面按 PostgreSQL 的实际行为对比三类并发异常。SQL 标准规定的是最低保障，数据库可以提供更强的隔离。

| 隔离级别 | 脏读（读到别人未提交的修改） | 不可重复读（同一事务两次读同一行值不同） | 幻读（同一事务两次范围查询多出符合条件的行） |
| --- | --- | --- | --- |
| READ UNCOMMITTED（PG 实际按 READ COMMITTED 执行） | 不会 | 可能 | 可能 |
| READ COMMITTED（PostgreSQL 默认） | 不会 | **可能** | 可能 |
| REPEATABLE READ（PostgreSQL 用 MVCC 快照实现） | 不会 | 不会 | 快照层面不发生，但需防序列化异常（写偏斜） |
| SERIALIZABLE | 不会 | 不会 | 不会（PG 用 SSI 检测危险结构并回滚其中一个事务） |

**PostgreSQL 特别重要的一点**：PG 在 `READ COMMITTED` 下，每条 SQL 语句看到的是语句开始时的快照；执行 `UPDATE` 遇到其他事务已锁定的行会等待对方提交，然后**重新检查更新后的行版本是否仍满足 WHERE 条件**（必要时在新版本上重估）。这就是为什么本站后端练习（`docs/practice/backend.md`）讲“`ON CONFLICT DO NOTHING` 后用新语句查回记录”是安全的，而“事务开头先 SELECT 一次，业务代码里隔了 5 行再 INSERT”在并发下会同时查到“不存在”。

**写偏斜怎样破坏跨行条件？** 在同一班次，甲乙都看见有两人值班，各自更新自己的记录离岗。两人修改的是不同行，单行的唯一约束无法保证“至少一人值班”。一种办法是在 READ COMMITTED 下，让所有修改者先锁住同一条班次记录，再用下一条查询重新计数，确认仍有其他人值班后才允许离岗。另一种办法是用 SERIALIZABLE 保护相关事务，遇到 SQLSTATE 40001 时回滚，带着新快照从头重试整个事务。参见 [PostgreSQL 事务隔离](https://www.postgresql.org/docs/current/transaction-iso.html)。

### 原理精讲 · WAL：为什么先写日志就能扛断电

WAL（预写日志，Write-Ahead Logging）原则：**任何脏数据页刷回磁盘数据文件之前，描述这次修改的日志记录必须先持久化到日志文件**。

提交事务时只需把顺序追加的 WAL 日志刷盘（顺序写很快），脏数据页留在内存缓冲池里稍后异步刷（随机写延后合并）。数据库崩溃重启时：
- 已提交事务的 WAL 记录用于把崩溃前没来得及写回数据文件页的修改**重放（Redo）**恢复出来；
- 未提交事务通过事务状态/WAL 信息保持未提交不可见，不会污染正式数据。

崩溃恢复与误操作恢复要分开考虑。副本也会同步误删操作。若想恢复到误删之前，需要可用的基础备份，以及从该备份开始持续覆盖目标时刻的 WAL 归档。先在隔离环境恢复并核对数据，再决定如何修复线上记录。参见 [PostgreSQL 连续归档和时间点恢复](https://www.postgresql.org/docs/current/continuous-archiving.html)。

## 第 4 步 · 隔离性靠锁——谁挡谁、死锁怎么来、乐观锁怎么省锁

两个事务同时改同一行会发生什么？数据库最原始的武器是**锁（Lock）**。锁的本质就一句话：**你在改的东西，别人要么等着（互斥），要么只能看旧样子（下面 MVCC 再讲）。**

- **共享锁（读锁 / S 锁）**：读时加，别人可以一起读，但不能写。普通 `SELECT` 在 MVCC 数据库里通常根本不加行级读锁；显式加用 `SELECT ... FOR SHARE`。
- **排他锁（写锁 / X 锁）**：改时加，`UPDATE` / `DELETE` 自动对修改的行加行锁，**直到事务 COMMIT 或 ROLLBACK 才释放**（不是这条 SQL 执行完就释放！因为事务还没结束，万一后面还要回滚呢）。别人想改这一行就得阻塞等锁。
- **行锁 vs 表锁**：PG/MySQL InnoDB 默认把锁加在**行**上——A 事务锁住第 1 行，B 事务照样能改第 2 行。注意 PG 和 InnoDB 都**不会把行锁“升级”成表锁**（那是 SQL Server 的做法）；但 `UPDATE` 不带索引条件时会扫描并锁住沿途每一行，几乎等于锁住大半张表，这才是“锁半张表”式阻塞的真正来源。涉及表结构变更（DDL）则会直接拿表级锁。

加锁就有了一个伴生怪物：**死锁**。看时间线：

```text
时刻   事务 A（处理工单 1 再处理 2）        事务 B（处理工单 2 再处理 1）
t1     锁住工单 1，拿到行锁
t2                                    锁住工单 2，拿到行锁
t3     申请锁工单 2 ──▶ 被占，阻塞等待
t4                                    申请锁工单 1 ──▶ 被占，阻塞等待
结果：A 等 B 放手，B 等 A 放手，谁也动不了（死循环等待）
```

好消息是 PostgreSQL 和 InnoDB 有**死锁检测**：每秒或在死锁检测间隔检查一次等待图，发现成环就挑一个“牺牲者”事务回滚（报错 `deadlock detected`），让另一个活过去。预防死锁最管用的工程手段是**固定加锁顺序**：如果所有业务都按 `工单 id 从小到大` 的顺序加锁，上面的图里 B 就会先去申请工单 1，变成普通的排队等锁而不是互相抱死。另外，事务尽量短：不要在事务中途发起 HTTP 调用或等用户输入，否则一个慢接口会把行锁攥在手里几十秒。

有时候你嫌悲观锁（先 `SELECT ... FOR UPDATE` 锁住行，再改）太重——两个人同时改同一行，排队太久，但冲突概率其实很低。这时用**乐观锁**：不加锁先读，更新时把“我以为的当前版本/条件”写进 `WHERE`，靠数据库原子执行这一条语句：

```sql
-- 不先 SELECT 查一遍有没有人被领走，而是把判断直接合并进写语句的原子条件里：
UPDATE tickets
SET owner = 'A', version = version + 1
WHERE id = 7 AND owner IS NULL;      -- 或者用版本号：WHERE id = 7 AND version = 3
-- 检查返回的影响行数：1 表示我抢到了；0 表示别人已经抢先改了，应用决定重读还是提示用户
```

注意为什么“先 `SELECT` 看 `owner` 是不是空，再发 `UPDATE`”不行，而把 `owner IS NULL` 写进 `UPDATE` 的 `WHERE` 就行：因为数据库执行**单条** `UPDATE` 时，定位到行、加行锁、检查 `WHERE` 条件、修改是一体的原子动作。如果 A 和 B 同时发出这条语句，PostgreSQL 会让后到者等锁，等 A 提交后 B 会重新评估最新行版本是否还满足 `owner IS NULL`——不再满足，影响行数就是 0。

### 案例推演 · 先自己预测结果，再看演示

把条件放回写语句 `UPDATE tickets SET owner = 'A' WHERE id = 7 AND owner IS NULL`。在 PostgreSQL 默认读已提交隔离下，B 修改同一行会等待。A 提交后，B 再核对条件，更新零行。换成 A 回滚，B 就有机会成功。

## 第 5 步 · MVCC——读为什么不能总被写挡住？

锁解决了写不互相踩，但问题来了：如果所有读都要等写锁释放，一个报表慢查询跑了 10 分钟，全公司往这张表写数据的人全卡死 10 分钟，这谁受得了？

**MVCC（多版本并发控制）**就是为了解开“读写互斥”而发明的。它的核心思想朴素得像借书：

> 你改一本账簿上的数字时，**不是拿橡皮擦掉旧数字再写新数字**，而是另起一行写新数字并贴上“这是第 10 号事务写的”；别人来读时，每个人发一副“只能看到某个时间点之前已提交的版本”的眼镜。

在 PostgreSQL 里，每一行物理存储的版本（tuple）头部会记录两个关键事务号（简化理解）：

- `xmin`：哪个事务创建了（插入/更新产生了）这个版本；
- `xmax`：哪个事务删除或失效了这个版本（未删除则为 0）。

于是一行数据在物理上可以是一条**版本链**。下面用纯 Python 写一个带**事务提交状态表**的 MVCC 玩具模型（只用标准库，能直接跑出结果），亲手看看“为什么 A 没提交时 B 读不到新值，而 A 提交后已开始的 B 在同一事务里还读旧值”：

```python
class TinyMVCC:
    def __init__(self):
        self.committed = {1: True}            # 事务号 -> 是否已提交（启动时已提交的初始化事务为 1）
        self.next_id = 1
        # 每个版本：(xmin, xmax, value)，xmin=创建者事务号，xmax=删除/更新它的事务号（0 表示未失效）
        self.versions = [(1, 0, "v1-初始")]

    def begin(self):
        self.next_id += 1
        tid = self.next_id
        # 事务开始时拍一张快照：记下当前所有“活跃未提交”的事务号，以及下一个将分配的事务号
        active = {t for t, ok in self.committed.items() if not ok}
        self.committed[tid] = False
        return {"id": tid, "active": active, "xnext": self.next_id + 1}

    def _visible(self, version, txn):
        xmin, xmax, _ = version
        # 我创建的新版本可见；或者 xmin 在我快照前已提交且当时不活跃，才可见
        xmin_ok = (xmin == txn["id"]) or (xmin < txn["xnext"] and xmin not in txn["active"] and self.committed.get(xmin, True))
        if not xmin_ok:
            return False
        # 如果失效者是我（我自己改了它），则对我不可见；如果失效者在快照前已提交，对我也已不可见
        xmax_visible = (xmax == txn["id"]) or (xmax != 0 and xmax < txn["xnext"] and xmax not in txn["active"] and self.committed.get(xmax, True))
        return not xmax_visible

    def read(self, txn):
        for v in reversed(self.versions):
            if self._visible(v, txn):
                return v[2]
        return None

    def write(self, txn, value):
        # 生产级数据库写同一行时，若发现该行最新版本已被另一个未提交事务修改，会阻塞等它提交/回滚
        for i in range(len(self.versions) - 1, -1, -1):
            xmin, xmax, val = self.versions[i]
            if self._visible(self.versions[i], txn) and xmax == 0:
                self.versions[i] = (xmin, txn["id"], val)
                break
        self.versions.append((txn["id"], 0, value))

    def commit(self, txn):
        self.committed[txn["id"]] = True

db = TinyMVCC()
t1 = db.begin()                # 事务 1 开始并持有快照
t2 = db.begin()                # 事务 2 开始
db.write(t2, "v2-事务2写入")    # 事务 2 写入但还没 commit！

print("1. 事务2 未提交时，事务1 快照读到的值：", db.read(t1))       # v1-初始（读不到未提交脏数据！）
db.commit(t2)
print("2. 事务2 提交后，事务1 在同一事务里再读到的值：", db.read(t1)) # v1-初始（重复读/快照读：同一快照内不变）

t3 = db.begin()                # 新事务 3 在提交后开启，拿到新快照
print("3. 新事务 3 读到的值：", db.read(t3))                        # v2-事务2写入
```

刚才打印出的第 2 行和第 3 行差异，正好引出**隔离级别**这个概念。SQL 标准定义了四种隔离级别，按从弱到强排列，每一种都是在“性能/并发度”和“防哪种异常”之间做取舍：

| 隔离级别 | 脏读（读到别人未提交的修改） | 不可重复读（同一事务两次读同一行结果不同） | 幻读（同一事务两次范围查询多出幻影行） | 怎么实现的（以 PostgreSQL 为例） |
|---|---|---|---|---|
| 读未提交 Read Uncommitted | 可能发生（PG 直接提升为 RC 处理） | 可能 | 可能 | 基本没人用 |
| **读已提交 Read Committed** | 不会 | **可能** | 可能 | **每条 SQL 语句**开始时拍一个新快照（默认级别） |
| **可重复读 Repeatable Read** | 不会 | 不会 | PG 快照隔离下普通读已防住 | **整个事务第一次查询时**拍一个固定快照，之后所有读都用它 |
| 串行化 Serializable | 不会 | 不会 | 不会（连写偏斜都能防） | 快照 + 读写依赖冲突追踪，必要时中止其中一个事务 |

注意上面表格里 PostgreSQL 和教科书/MySQL InnoDB 的一个小区别：PG 的 Repeatable Read 实际上就是**快照隔离（Snapshot Isolation）**，普通 `SELECT` 已经看不到幻读行，但**“基于旧快照去写数据”**仍可能出现写偏斜（write skew），需要 `SERIALIZABLE` 级别或显式锁/约束兜底。

### 原理精讲 · MVCC 与锁：为什么读不阻塞写、写不阻塞读

MVCC（多版本并发控制）核心：同一逻辑行的每次修改生成一个新元组版本（PG 里靠 `xmin`/`xmax` 事务 ID 与快照判断可见性），旧版本在被所有仍可能读它的快照不再需要后，由 autovacuum 清理。

- 普通 SELECT 读快照，通常不会与修改同一行的 UPDATE 因行锁互相等待。SELECT FOR UPDATE 会主动锁行，申请强表锁的 DDL 也可能阻塞普通查询。
- 写与写冲突时，后到的 `UPDATE` 会阻塞等锁。如果事务里先 `UPDATE` 表 A 再锁表 B，另一个事务先锁 B 再锁 A，就形成**死锁**：数据库死锁检测器会发现环并中止其中一个事务（报 deadlock detected），业务侧捕获后应**重试整个事务**而不是只重试最后一条 SQL。
- **区分扫描范围与加锁范围**。PostgreSQL 可以通过顺序扫描找到待更新行。普通 `UPDATE` 对实际更新的行加行级锁，不会仅因扫描了整张表就把每一行都加上行锁。缺索引可能增加查找时间并延长事务。用执行计划看扫描量，用两个会话分别更新同一行和不同行来观察等待。参见 [PostgreSQL 行级锁](https://www.postgresql.org/docs/16/explicit-locking.html#LOCKING-ROWS)。
- **乐观锁（CAS）**：更新时带版本号 `UPDATE docs SET version = version + 1, body = :body WHERE id = :id AND version = :expected_version`，影响行数为 0 说明别人已改过，返回 409 让前端提示用户重新核对（`examples/principles_lab.py` 的 `OptimisticRecord` 演示了这个机制）。

## 第 6 步 · 快照都防不了的问题——“先查有没有，没有再插入”

现在回到引子第 3 个事故：两个请求同时给请求号 `R7` 建工单。它们执行的是：

1. `SELECT id FROM tickets WHERE request_no = 'R7'` —— 各自在自己的快照里查，都查到 **0 行**（对方还没插入呢）；
2. `INSERT INTO tickets (request_no, ...) VALUES ('R7', ...)` —— 两行不同的新物理行，没有现有行被修改，**行锁根本插不上手**！

你看明白为什么“给已有行加锁”没用吗？因为 **`R7` 这一行压根还不存在，没有一行可供你锁住！** 数据库普通行锁只能锁“已经在那里的东西”，锁不住“未来的空缺”（要锁空缺得靠间隙锁/谓词锁，那又重又容易误伤）。这就是典型的 **TOCTOU（检查时刻与使用时刻不一致）** 问题，在第 21、23 课讲幂等和分布式锁时还会反复遇到。

正确的解法分三层，一层比一层可靠：

- **终极防线：数据库唯一约束。** `CREATE UNIQUE INDEX ux_tickets_req ON tickets(tenant_id, request_no)`。索引的唯一性检查由数据库在底层加专门的唯一性保护，**无论并发多少、应用层怎么查，同一个 `(tenant_id, request_no)` 物理上只允许存在一行**。第二个 `INSERT` 会等待第一个提交，然后报唯一冲突（PG 错误码 `23505`），或者用 `INSERT ... ON CONFLICT DO NOTHING` 优雅跳过。
- **应用层接住冲突，而不是报错就完事**：捕获唯一冲突后，回查已有记录，核对它的**参数摘要/内容**是否和本次请求一致——一致就返回“复用已有工单 id”（这就是幂等成功），不一致才报“同一请求号参数不匹配”的业务冲突。
- **不要把分布式锁当唯一防线**：用 Redis 锁包一下“先查再插”确实能降低冲突概率，但锁会过期、时钟会漂移、主从切换可能丢锁，只有数据库自身的唯一约束是最后绝对可靠的墙。

### 原理推演 · 两个事务都查到零行，为什么仍会重复建单？

A 和 B 在各自查询时都没找到 R7。对已有行加锁无法锁住一条尚不存在的普通记录。若两者各插一行且没有唯一约束，最终就可能有两张单。让数据库约束同一组织内请求号唯一，第二个写入者要处理冲突，再校验已提交记录的参数摘要。从“先查一次”走到“并发下也成立”，关键在数据库最终允许什么状态。

## 主线小结 · 遇到慢或乱，按这条排查链走

```text
查询慢？
├── 先 EXPLAIN (ANALYZE, BUFFERS) 看计划，不凭感觉加索引
│   ├── Seq Scan 且 rows 占全表比例很小 → 该建索引没建，或列被函数包裹 / 类型转换 / 最左前缀断了
│   ├── 估算 rows 与实际差几个数量级 → ANALYZE 更新统计信息
│   ├── 回表太多 → 考虑联合索引列顺序（等值列在前、范围列在后）或覆盖索引
│   └── 索引明明不少 → 检查是否写入放大，删掉从未使用的低价值索引

并发数据不对（重复单 / 覆盖写 / 超额扣减）？
├── 同一行竞争 → 把判断合进单条原子 UPDATE 的 WHERE 里（或 SELECT ... FOR UPDATE），检查影响行数
├── 不存在的行重复插入 → 唯一约束 + 捕获唯一冲突后回查核对（幂等）
├── 同一事务两次读到不同值 → 检查隔离级别是否只有 Read Committed（需稳定快照则升级 RR）
└── 莫名超时或卡顿 → 查 pg_stat_activity 找长事务和锁等待，杜绝事务里调外部 HTTP 接口
```

**三条必须记住：**

1. **索引是排好序的 B+ 树目录，快在少读页、省在覆盖索引，代价是写入维护与不能乱套函数**：不懂就看 `EXPLAIN ANALYZE`，别盲猜。
2. **MVCC 用“行多版本 + 快照”让普通读不阻塞写**，读快照只能保证你看到一致的历史；写冲突仍然要靠行锁和约束解决。
3. **防并发重复的最终防线是数据库约束（尤其是唯一索引），不是“先 SELECT 查一下”**；乐观条件更新看 `WHERE` 影响行数，事务里别夹带外部慢调用。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 补充讲义与独立加练（每张卡只补一个正文没展开的点）

主线步骤已经用新的例子把核心概念讲过一遍，这里不再整课重复。下面每张卡上方都写了“这张卡比正文多讲了什么”，需要哪个主题再展开哪张，不必按顺序通读。

**补充讲义 · 索引到底是什么**

索引选型速查：B-tree 之外还有 Hash、GIN、GiST、SP-GiST、BRIN 各自适合什么数据，以及复合索引最左匹配、覆盖索引 `INCLUDE` 和不建议建索引的四种情况。

<details>
<summary>展开原课对照小节 · 索引到底是什么</summary>

**类比**：一本 1000 页的书，你想找"PostgreSQL"出现在第几页。
- 没目录 → 翻 1000 页（**Seq Scan / 全表扫描**）
- 有目录 → 看目录 5 秒定位（**Index Scan**）

**代价**：目录占纸（占空间）、改页码要更新目录（写慢）。


**B-tree 索引图解**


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


**索引类型一览**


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


**复合索引"最左匹配"**


`(a, b, c)` 索引能加速：
- `WHERE a = ?`
- `WHERE a = ? AND b = ?`
- `WHERE a = ? AND b = ? AND c = ?`
- `WHERE a = ? ORDER BY b`

**不行**：`WHERE b = ?` 单独查（跳过 a），`WHERE c = ?`。


**覆盖索引（Index-Only Scan）**


```sql
CREATE INDEX idx_cover ON posts(author_id) INCLUDE (title, created_at);
```

`INCLUDE` 把数据"塞进"索引，查询不用回表。


**该不该加索引？**


加：高频查询条件、外键、JOIN 列、ORDER BY 列。
**别加**：
- 低基数列（性别、布尔）单独加意义不大
- 频繁更新的列
- 小表（<1 万行）
- 索引超过 5 个的表（写性能严重下降）

</details>

**补充讲义 · EXPLAIN ANALYZE：透视引擎的眼睛**

正文带你看了一次 EXPLAIN，这张卡把执行计划里常见的扫描方式（Seq/Index/Index Only/Bitmap Scan）、三种 Join、cost 与 actual 偏差、`Buffers` 命中率做成一张完整对照表。

<details>
<summary>展开原课对照小节 · EXPLAIN ANALYZE：透视引擎的眼睛</summary>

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

</details>

**补充讲义 · 慢查询抓凶手**

除了 `EXPLAIN`，线上排查慢查询还要靠 `pg_stat_statements` 找高频慢 SQL；这里给出开启与查询它的 SQL，以及一个“相关子查询改 CTE 先 LIMIT 再聚合，从 5s 降到 50ms”的完整调优案例。

<details>
<summary>展开原课对照小节 · 慢查询抓凶手</summary>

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


**真实案例：5s → 50ms**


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

</details>

**补充讲义 · 事务 ACID**

ACID 四个字母的含义与转账示例、四种隔离级别与三类读异常的完整对照表。隔离级别切换 SQL 和“PostgreSQL 的 Repeatable Read 实际是快照隔离”的说明都在这里。

<details>
<summary>展开原课对照小节 · 事务 ACID</summary>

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


**隔离级别 4 种 + 三类异常**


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

</details>

**补充讲义 · 锁**

补充行锁的两种高级用法 `FOR UPDATE SKIP LOCKED`（队列抢任务）和 `NOWAIT`、手动表锁写法，以及 PostgreSQL 自动检测死锁与“按固定 id 顺序加锁”的预防原则。

<details>
<summary>展开原课对照小节 · 锁</summary>

**行锁**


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


**表锁**


`LOCK TABLE x IN ACCESS EXCLUSIVE MODE;` —— 一般别手动用，DDL 会自动加。


**死锁**


A 事务先锁 row1 再锁 row2；B 事务先锁 row2 再锁 row1 —— 互等。

PostgreSQL **自动检测死锁**（默认 1 秒），杀掉其中一个事务并报错 `deadlock detected`。

**避免**：所有事务按**统一顺序**加锁（如按 id 升序）。

</details>

**补充讲义 · MVCC：PG 不阻塞读的秘密**

用 `xmin`/`xmax` 字段解释 MVCC 为什么能让读不阻塞写，以及代价 `dead tuples` 表膨胀和 `VACUUM` 回收机制，附一条观察表膨胀的 SQL。

<details>
<summary>展开原课对照小节 · MVCC：PG 不阻塞读的秘密</summary>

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

</details>

**补充加练 · 本课实战**

两道数据库综合实战任务：写一份慢 SQL 调优报告，以及用“原子 UPDATE”和“行锁”两种写法对比防超卖、并用 `asyncio.gather` 并发压测验证。

<details>
<summary>展开原课对照小节 · 本课实战</summary>

**实战 1：慢 SQL 调优报告**


1. 造 100 万条 `posts`、500 万条 `comments`
2. 用上面"博客后台首页"那条 SQL 跑 EXPLAIN
3. 加索引、改 SQL、再 EXPLAIN
4. 写一份 markdown 报告：原 SQL → 问题 → 优化方案 → 前后耗时对比 → 教训


**实战 2：并发更新库存防止超卖**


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

</details>

<details>
<summary>原课分节练习指引（配合补充卡按需使用）</summary>

**验证方法**　准备两个连接 A、B。A 修改一张工单后暂不提交，B 先试更新另一行，再试同一行。比较等待情况，最后回滚测试改动。查询计划说明怎么找行，两个连接的行为说明谁在等锁。只使用独立测试库。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · MVCC 为什么读不阻塞写、写不阻塞读**

用两个会话描述：A 改了未提交，B 读同一行会看到什么（读已提交 vs 可重复读）？

**自测 2 · 为什么索引会"突然失效"**

`WHERE lower(email) = 'a@x.com'` 与 `WHERE email = 'A@X.com'` 哪个更容易走普通索引？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. MVCC 为什么读不阻塞写、写不阻塞读**

- 直觉：每行有多个版本，事务按自己的快照决定能看到哪个版本；UPDATE 写新版本，旧版本留给老快照读。
- 卡点：读不阻塞写不等于写写不阻塞；两个事务改同一行仍会等锁；旧版本要靠 VACUUM 回收。

**2. 为什么索引会"突然失效"**

- 直觉：B+ 树按列值有序，能二分定位；对列做函数、隐式类型转换、前导模糊匹配都会让条件无法按索引定位。
- 卡点：以为建了索引就一定走；用 EXPLAIN ANALYZE 看实际计划和扫描行数。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- B+ 树索引：非叶子节点存键与指针、叶子节点存键与行指针（或整行形成覆盖索引）且叶子间有序相连；复合索引遵循**最左前缀**，范围查询之后的列无法继续用于索引定位；索引加速读但增加写维护成本与存储。
- 事务隔离：READ COMMITTED 每条语句看到最新已提交快照（可能不可重复读/幻读）；REPEATABLE READ 事务内快照固定（PG 默认 RR 能避免大部分幻读但仍有**写偏斜**：两个事务各自读集合再写，单独看都合法但合起来破坏约束，如医生值班约束），需要 `SERIALIZABLE` 或显式锁/唯一约束/断言式约束。
- MVCC：UPDATE/DELETE 生成新版本并标记旧版本（`xmin/xmax`），读不阻塞写、写不阻塞读；旧版本由 VACUUM 清理，长事务会阻止清理导致表膨胀。
- `EXPLAIN (ANALYZE, BUFFERS)` 看真实执行：关注 Seq Scan vs Index Scan、估算行数 vs 实际行数（偏差大常是统计信息过期）、Buffers shared hit/read、Nested Loop 在大数据量下的放大；不要只凭 `EXPLAIN` 猜。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**Checklist**

- [ ] 能讲清 B-tree 为什么只支持前缀模糊
- [ ] 知道复合索引最左匹配规则
- [ ] EXPLAIN 输出至少能识别 6 种节点
- [ ] 4 种隔离级别和 3 类异常对应得上
- [ ] 写得出"防超卖"两种方案并能比较
- [ ] 知道 MVCC 是什么、VACUUM 干嘛
- [ ] pg_stat_statements 装过、用过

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
