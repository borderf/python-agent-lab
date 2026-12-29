"""数据库、JS 异步与检索机制课的“问题驱动长讲”正文。"""

MID_NARRATIVES = {
    "06.02": r"""## 引子：加了索引，查询从 8 秒变成 5 毫秒，系统为什么还是出乱子了？

你的工单系统跑在小表上时一切完美：`SELECT * FROM tickets WHERE status = 'open'` 只要 5 毫秒。半年后表里有了 2000 万行，查询涨到 8 秒；你加了索引，查询降回 5 毫秒——正高兴呢，线上却接连冒出三个怪事：

1. 写入接口变慢了，每插一条工单比原来贵了不少；
2. 两个客服同时点击“领取同一工单”，两个人页面都显示“领取成功”，最后工单只归其中一人，另一个人的操作凭空消失；
3. 两个请求同时检查“这个外部请求号建过单吗？”，都查到“没有”，于是各建了一张工单——同一个用户的问题生成了两张单。

这三个现象分别对应数据库里三件紧密咬合的事：**索引**（怎么快速找到数据、为什么它不是白捡的）、**锁与事务**（并发写怎么不互相踩、崩在半路怎么不烂尾）、**MVCC**（为什么查数据不必把别人写数据挡在门外，以及快照为什么解决不了“查无此行再插入”）。这节课我们就被这三个事故一步步推着走，把这三层机制串成一条因果链。

## 第一层：查询为什么慢——全表扫描与 B+ 树目录

把同一张工单查两遍。第一次只关心数据库翻过多少条记录，第二次让两个人同时读到“待领取”，再各写一次。即使把第一次的耗时降到零，第二次的冲突仍会发生。前两层用查询计划回答“读了多少”，从第三层起用两个会话回答“谁改成功了”。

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

## 第二层：为什么有了索引，优化器有时偏偏不用？——EXPLAIN 的眼睛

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

@@PRINCIPLE:5.2@@

## 第三层：快的问题解决了，两个人同时写同一行怎么办？——事务 ACID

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

@@PRINCIPLE:5.3@@

@@PRINCIPLE:5.5@@

## 第四层：隔离性靠锁——谁挡谁、死锁怎么来、乐观锁怎么省锁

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

@@CASE@@

## 第五层：MVCC——读为什么不能总被写挡住？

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

@@PRINCIPLE:5.4@@

## 第六层：快照都防不了的问题——“先查有没有，没有再插入”

现在回到引子第 3 个事故：两个请求同时给请求号 `R7` 建工单。它们执行的是：

1. `SELECT id FROM tickets WHERE request_no = 'R7'` —— 各自在自己的快照里查，都查到 **0 行**（对方还没插入呢）；
2. `INSERT INTO tickets (request_no, ...) VALUES ('R7', ...)` —— 两行不同的新物理行，没有现有行被修改，**行锁根本插不上手**！

你看明白为什么“给已有行加锁”没用吗？因为 **`R7` 这一行压根还不存在，没有一行可供你锁住！** 数据库普通行锁只能锁“已经在那里的东西”，锁不住“未来的空缺”（要锁空缺得靠间隙锁/谓词锁，那又重又容易误伤）。这就是典型的 **TOCTOU（检查时刻与使用时刻不一致）** 问题，在第 21、23 课讲幂等和分布式锁时还会反复遇到。

正确的解法分三层，一层比一层可靠：

- **终极防线：数据库唯一约束。** `CREATE UNIQUE INDEX ux_tickets_req ON tickets(tenant_id, request_no)`。索引的唯一性检查由数据库在底层加专门的唯一性保护，**无论并发多少、应用层怎么查，同一个 `(tenant_id, request_no)` 物理上只允许存在一行**。第二个 `INSERT` 会等待第一个提交，然后报唯一冲突（PG 错误码 `23505`），或者用 `INSERT ... ON CONFLICT DO NOTHING` 优雅跳过。
- **应用层接住冲突，而不是报错就完事**：捕获唯一冲突后，回查已有记录，核对它的**参数摘要/内容**是否和本次请求一致——一致就返回“复用已有工单 id”（这就是幂等成功），不一致才报“同一请求号参数不匹配”的业务冲突。
- **不要把分布式锁当唯一防线**：用 Redis 锁包一下“先查再插”确实能降低冲突概率，但锁会过期、时钟会漂移、主从切换可能丢锁，只有数据库自身的唯一约束是最后绝对可靠的墙。

@@DEPTH@@

## 收尾：遇到慢或乱，按这条排查链走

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
""",

    "02.05": r"""## 引子：用户在搜索框输入“vpn”，为什么最后显示的却是旧结果？

你在前端写了一个联想搜索框：用户每敲一个字就发一次请求。用户快速敲下 `v`、`p`、`n`，前端接连发出多个请求；这里只看最早的两个，就足以暴露问题：

```text
时间轴（毫秒）：
0ms     发出请求 A（关键词 "v"）—— 服务端这次偏偏查询慢，900ms 后才回
120ms   发出请求 B（关键词 "vp"）
150ms   请求 B 返回了！界面显示 "vp" 的结果
900ms   请求 A 终于返回了！回调直接覆盖界面 —— 结果框里全变成了旧的 "v" 的结果！
```

用户看到的是“vpn”，屏幕上显示的却是第一次敲 `v` 时的结果。这个问题不是请求库坏了，而是**异步任务的完成顺序不等于它们的发出顺序**。

而要理解怎么治这个病（以及为什么 JS 明明只有一个主线程却能一边发请求一边响应点击），就得把 JavaScript 的异步模型从底到顶捋一遍：为什么单线程不能阻塞 → 回调为什么变成地狱 → Promise 状态机怎么救场 → 事件循环里宏任务和微任务谁先跑 → `async/await` 到底隐藏了什么 → 并发组合与取消怎么做。这节课我们沿着这条链走一遍，最后用一段能跑的代码亲手解决开头的乱序覆盖。

## 第一层：JS 只有一个主线程，为什么页面没被卡死？

先给请求写两列序号。一列在发出时填，另一列等收到结果再填。如果第一个发出的请求最后一个完成，哪列能代表用户最后一次输入？先保留这张表，等学到回调时再加第三列“允许写入页面吗”。

先建立一个核心事实：**在浏览器页面里，渲染页面、执行你的 JS、响应点击事件，共用同一个主线程（Node.js 里执行你 JS 代码的主线程也只有一条）**。

主线程执行代码靠一个**调用栈（Call Stack）**：函数 A 调函数 B，B 的栈帧压到 A 上面，B 跑完弹栈回到 A。后进先出，清清楚楚。

既然只有一条主线程，如果代码全是同步死等会怎样？你写一个同步循环等服务器回包 3 秒，主线程就被卡住 3 秒——页面按钮点不动、滚动条拖不动、动画直接定格。浏览器遇到死循环脚本弹“页面无响应”就是这么来的。

那 JS 怎么做到单线程还不卡？答案是**把“等”这件事外包给宿主环境**：

- 浏览器里，发 HTTP 请求（`fetch` / XHR）、定时器（`setTimeout`）、DOM 点击监听，真正去计时、去收发网络数据的是**浏览器底层（Web APIs，底层多为 C++）**或操作系统的网络栈。
- Node.js 里，这些活由 **libuv** 线程池或操作系统的事件通知机制（epoll/IOCP 等）去做。

你的 JS 主线程只做一件事：**把任务交代出去，顺便登记一句“等做完了请调用这个回调函数”，然后立刻转身继续干别的。** 等宿主那边做完了，再把你的回调函数放进队列，等主线程空了拿出来执行。

这就是“异步”的全部直觉：**主线程不等，别人替它等；等的结果通过“稍后调用你给的函数”送回来。**

## 第二层：回调地狱——外包多了以后，代码和错误都开始失控

用回调本身很简单，难的是多个步骤有先后依赖：先拿用户 token，再用 token 查工单列表，再用第一个工单 id 查工单详情。每步都是异步回调，写出来就是这样：

```javascript
// 典型的回调金字塔：先用三个模拟异步函数（setTimeout 代表网络延迟）让它能直接运行
const getToken = cb => setTimeout(() => cb(null, "tok-123"), 10);
const getTickets = (t, cb) => setTimeout(() => cb(null, [{id: "T-1"}]), 10);
const getDetail = (id, cb) => setTimeout(() => cb(null, `工单 ${id} 的详情`), 10);

getToken((err, token) => {
  if (err) { console.error(err); return; }
  getTickets(token, (err, list) => {
    if (err) { console.error(err); return; }
    getDetail(list[0].id, (err, detail) => {
      if (err) { console.error(err); return; }
      console.log(detail);
    });
  });
});
```

光看着乱还只是表面，真正要命的三个深层问题：

1. **错误处理割裂**：同步代码一个 `try/catch` 就能罩住一整段调用，异步回调嵌套后，外层 `try/catch` 根本抓不住回调函数内部稍后抛出的异常（回调执行时外层的 `try` 早就弹栈了！）。每一层都得手写一遍 `if (err)`，漏一层 bug 就悄悄漏到全局。
2. **信任与重复调用问题**：第三方库承诺“完成后调用你的回调”，它到底会不会调两次？会不会同步调、马上又异步调？会不会压根不调、参数顺序还变了？你把后续流程的控制权交给了别人，自己却没法约束它。
3. **组合困难**：想等三个互不依赖的请求都回来再汇总，你得手动写一个计数器 `let done = 0`，每次回调 `if (++done === 3)`；其中一个失败了，另外两个要不要取消？全靠手工维护状态。

**Promise 就是为了把“未来会有一个结果”封装成一个有标准行为的对象。** 它把模型定死成一台简单的状态机：

```text
             成功 resolve(value)              失败 reject(reason)
  pending ──────────────────────▶ fulfilled   pending ──────────────────────▶ rejected
 (等待中)                        (已成功，不可逆) (等待中)                        (已拒绝，不可逆)
```

**Promise 的三条铁律（理解这三条比背 API 重要）：**

1. **状态只能前进一次**：一旦从 `pending` 变成 `fulfilled` 或 `rejected`，就永远定格。之后再调用 `resolve` / `reject` 或重复调用回调都不会改变结果——这一条直接消灭了“第三方回调被调两次”的信任危机。
2. **结果不丢**：如果你在 Promise 已经成功之后**才**调用 `.then(fn)`，注册的 `fn` 依然会被安排执行（在未来某个异步时机），不会因为“错过时机”而丢失回调。
3. **`.then()` 返回的是一个新的 Promise**：不是返回原来的那个，而是一个“装着 `fn` 执行结果”的新 Promise。如果 `fn` 返回普通值，新 Promise 直接 fulfilled 这个值；如果 `fn` 返回另一个 Promise，新 Promise 会“跟随/等待”那个内部 Promise 落定（这叫 Promise 解析吸收过程）——于是不用层层嵌套，可以一路扁平 `.then().then().then()`，中间任何一步抛错或 reject，都会自动跳过后面正常的 `.then`，一路冒泡到链尾的 `.catch()`。

用一小段 Node 代码体会链式扁平化和错误冒泡：

```javascript
function step(name, ok = true, value) {
  return new Promise((resolve, reject) => {
    setTimeout(() => ok ? resolve(value ?? name) : reject(new Error(`失败于 ${name}`)), 20);
  });
}

// 扁平链：没有缩进金字塔，值一路往下传
step("登录")
  .then(v => step("查工单", true, `基于[${v}]的列表`))
  .then(v => {
    console.log("中间结果：", v);
    return step("查详情", false);      // 故意让这一步失败
  })
  .then(v => console.log("这一步不会执行，因为上一步已 rejected：", v))
  .catch(err => {
    console.log("统一在 catch 接住：", err.message);   // 捕获的是"失败于 查详情"，中间链自动跳过
    return "降级结果";                  // catch 里返回普通值，后面的链会恢复成 fulfilled 继续走！
  })
  .then(v => console.log("恢复后接着走：", v));
```

注意最后一行注释：**`.catch` 处理完返回一个普通值后，后续的 `.then` 会恢复执行**——这很像同步代码里 `try { ... } catch { return 默认值 }` 的逻辑。很多人以为 `.catch` 一执行整条链就停了，不知道它其实是在“把 rejected 状态修复回 fulfilled”。

## 第三层：事件循环的精确顺序——宏任务与微任务谁先谁后？

现在知道回调和 Promise 的 `.then` 都是“等主线程空了再跑”，可如果主线程队列里同时躺着一个 `setTimeout(fn, 0)` 的回调、一个 Promise 的 `.then`、还有用户的一次点击事件，**到底谁先执行？** 浏览器事件循环凭什么不会漏掉高优先级的小任务？

规则用一句话概括：**调用栈一旦清空，引擎先把当前“微任务队列”清空（一个都不剩全跑完），然后再从“任务队列（俗称宏任务队列）”里取一个任务来跑，如此往复。**

- **宏任务（Task / Macrotask）**：`setTimeout`、`setInterval` 回调、`setImmediate`（Node 特有）、一次 DOM 事件回调、`MessageChannel` 消息等。每次循环回合取**一个**。
- **微任务（Microtask）**：`Promise.then` / `.catch` / `.finally` 回调、`queueMicrotask()`、`await` 后面挂起的 continuation（第 4 层细讲）。每跑完一个宏任务（或者每次主线程脚本执行栈清空）就把微任务队列**全部清空**。

```text
主线程一个回合的节奏：
┌─────────────────────────────┐
│ 执行当前脚本 / 一个宏任务       │
└──────────────┬──────────────┘
               ▼ 调用栈清空
      ┌───────────────────┐
      │ 清空微任务队列全部项 │ ◀──┐ 微任务执行中若又产生新微任务，
      └─────────┬─────────┘    │ 新微任务插到队尾，本轮一并跑完！
                │ 微任务清空    │
                ▼               │
      渲染帧更新（浏览器如需要）
                │
                ▼
      取下一个宏任务执行 ────────┘
```

直接用 Node 跑下面这段，先猜结果再看输出（这段代码值得闭着眼睛预测三遍）：

```javascript
console.log("1 同步开始");

setTimeout(() => {
  console.log("5 宏任务 setTimeout");
  Promise.resolve().then(() => console.log("6 宏任务里的微任务"));
}, 0);

Promise.resolve().then(() => {
  console.log("3 同步代码后的第一个微任务");
  queueMicrotask(() => console.log("4 微任务里再产生的微任务（本轮就执行）"));
});

queueMicrotask(() => console.log("额外微任务，排在第一个微任务之后"));
console.log("2 同步结束");
```

输出顺序是 `1 → 2 → 3 → 额外微任务 → 4 → 5 → 6`。注意第 4 行为什么排在 `setTimeout`（第 5）前面：**因为微任务里新产生的微任务，会被追加到当前微任务队列的末尾，本轮一起清完才轮到下一个宏任务。** 这也引出一个工程隐患：如果某个微任务回调里无限地再 `queueMicrotask` 生产新微任务，微任务队列永远清不空，`setTimeout` 和用户点击事件就会被饿死（一直轮不到执行）——微任务递归太深是有害的。

顺带说清“浏览器 vs Node.js 事件循环”这个面试高频题，不背过时的死答案：在早期的 Node（libuv 老版本）里，微任务只在每个事件循环大阶段切换时才统一清空，所以 `setImmediate` 和 `process.nextTick` 的行为很绕；但从 **Node 11 以后**，Node 对齐了浏览器行为——**每执行完一个宏任务（如一个 timer 或一个 I/O 回调），就会立即清空 Promise/queueMicrotask 微任务队列**，`process.nextTick` 队列又在普通微任务之前执行。`setImmediate` 与 `setTimeout(0)` 的先后只在“主模块顶层直接调用（检查 loop 初始化阶段）”时才存在不确定的竞态；在 I/O 回调内部 `setImmediate` 稳定先于 `setTimeout`（因为 I/O 回调跑完后紧接着是 check 阶段执行 setImmediate，而 timers 要等下一轮）。日常业务不用纠结这点，记住**同步 > 微任务 > 下一个宏任务**这条主干就不会错。

@@PRINCIPLE:3.3@@

## 第四层：`async/await` 是 Promise 的糖，不是新线程

Promise 链写多了 `.then` 还是有点“函数套函数”的弯绕感。`async/await` 让你能用**同步代码的直线书写方式**写异步流程。先记死四条等价规则：

1. `async function f() {}` 返回的永远是一个 Promise（哪怕你在里面 `return 123`，外面拿到的也是 `Promise<123>`；你 `return promiseB`，外层 Promise 会跟随 `promiseB` 的状态）。
2. 调用 `f()` 时，函数体**从第一行同步开始执行**，一直跑到第一个 `await expr`：先计算 `expr` 的值（把它包成 Promise 看待），然后**立即挂起函数、把控制权交还给主线程调用者**，函数剩下的部分打包成一个微任务，等 `expr` 的 Promise 完成后调度执行。
3. `await` 等待期间，JS 主线程没有闲着！它在处理别的点击事件、别的请求——所以单线程照样高并发。
4. `async` 函数里 `throw err` 不会让程序崩溃（同步 `try` 包不住异步 reject），而是让返回的 Promise 变成 rejected；反过来，你 `await` 一个会 reject 的 Promise 时，**可以用普通的 `try { await ... } catch (err) { ... }` 同步语法把它抓住**——这正是大家爱 `async/await` 的最大原因：错误处理回归统一的 `try/catch`。

亲手跑一下 `await 0` 这个最著名的反直觉例子（在 Node 或浏览器控制台输出完全一样）：

```javascript
async function f() {
  console.log(1);              // 同步执行到第一个 await 之前
  await 0;                     // 0 不是 Promise，也会被包成 Promise.resolve(0)，挂起并让出控制权
  console.log(2);              // 以微任务方式恢复
}
f();
console.log(3);                // 在 f 挂起后立即同步执行
```

输出是 `1 → 3 → 2`。**为什么 `await 0` 明明值已经现成，也不立刻执行 `console.log(2)`？** 因为事件循环要保持规则一致性：如果有时 `await` 同步执行、有时异步执行，你就无法预测回调顺序了。所以规范强制规定：**所有 `await` 后面的代码一律推迟到微任务里执行，哪怕 Promise 已经完成，至少也会让出一次微任务。**

@@DEPTH@@

这里还有两个日常天天踩的坑：

**坑一：在 `forEach` 里写 `await`。** 看代码：

```javascript
const ids = [1, 2, 3];

// 错误直觉版：forEach 根本不会 await 你的回调函数返回的 Promise！
async function run(ids) {
  const results = [];
  ids.forEach(async (id) => {
    await new Promise(r => setTimeout(r, 30));
    results.push(`done ${id}`);
  });
  console.log("forEach 刚结束立刻打印 results：", results);  // [] 空数组！回调还都在睡呢
}

// 正确姿势 1：要按顺序一个一个执行 → for...of
async function sequential(ids) {
  const out = [];
  for (const id of ids) {
    await new Promise(r => setTimeout(r, 30));
    out.push(`done ${id}`);
  }
  return out;
}

// 正确姿势 2：互不依赖、要一起并发执行 → 先 map 成 Promise 数组，再 Promise.all
async function parallel(ids) {
  return Promise.all(ids.map(async (id) => {
    await new Promise(r => setTimeout(r, 30));
    return `done ${id}`;              // Promise.all 会按输入顺序收集每个 Promise 的结果
  }));
}

(async () => {
  await run(ids);
  setTimeout(async () => {
    console.log("顺序执行结果：", await sequential(ids));
    console.log("并发执行结果：", await parallel(ids));
  }, 120);
})();
```

看清楚 `sequential` 和 `parallel` 的差别：`sequential` 每次循环都 `await` 完当前这个才开始下一个，总耗时约 `3 × 30 = 90ms`；`parallel` 先 `map` 把所有异步任务都启动起来（返回三个 Promise），再 `Promise.all` 一起等它们，总耗时约 `30ms`。**这跟 Python 里“顺序 await”和“create_task 并发”是同一个道理。**

顺便回答一个自然产生的问题：既然 `await` 后面至少挂微任务，那一串 `await` 很多时性能会不会差？在 Node 现代版本（Node 14+ V8 优化后）连续 `await` 一个已 fulfilled 的原生 Promise 开销已经很低；但 `await` 普通非 Promise 值仍会产生微任务开销，循环百万次 `await 0` 就没必要。

## 第五层：Promise 四兄弟与手写并发限制器

把多个 Promise 组合起来，有四个静态方法，差别只在“什么情况下算整体成功、什么情况下算整体失败”，以及**败者不取消**这个共同盲区：

| 方法 | 什么时候算成功 | 什么时候失败 | 典型场景 | 坑点提醒 |
|---|---|---|---|---|
| `Promise.all(list)` | 全部 fulfilled，按输入顺序给数组 | **任何一个** reject 就立刻整体 reject | 页面初始化必须同时拿到用户和权限两份数据 | 一个失败就报错，但**其他请求仍在后台跑**，不会自动取消 |
| `Promise.allSettled(list)` | **永远成功**（只要全部落定），每项给 `{status:'fulfilled', value}` 或 `{status:'rejected', reason}` | 自身不 reject（输入不是 Promise 也会包成 fulfilled） | 批量独立任务，成败都要汇总报告（如批量发通知） | 结果里要逐个判断 `status` 字段，别直接当 value 用 |
| `Promise.race(list)` | **第一个**落定的结果（不管成败！） | 第一个落定的是 reject 就整体 reject | 给请求加“谁先超时谁生效”的兜底 | 落败的请求不会取消，还会占带宽 |
| `Promise.any(list)` | **第一个 fulfilled**（成功）的结果 | 只有**全部**都 reject 了才 reject（抛 `AggregateError`） | 同时问多个镜像节点，谁最快给出有效结果就用谁 | 全败时要读 `err.errors` 拿全部失败原因 |

写一个小实验把它们的性格一次看全：

```javascript
const pOk = (label, ms) => new Promise(r => setTimeout(() => r(label), ms));
const pErr = (label, ms) => new Promise((_, rej) => setTimeout(() => rej(new Error(label)), ms));

(async () => {
  console.log("allSettled：", await Promise.allSettled([pOk("A", 20), pErr("B挂了", 10)]));
  console.log("race（快但失败也赢）：", await Promise.race([pErr("谁先失败谁赢", 15), pOk("慢成功", 50)]).catch(e => "race 输了：" + e.message));
  console.log("any（挑第一个成功）：", await Promise.any([pErr("坏源", 10), pOk("好源", 30), pOk("更快好源", 15)]));
})();
```

再写一个后端/爬虫都常用的**并发限制器**（控制最多同时跑 3 个异步任务）——思路跟 Python 协程里的有界队列 worker 一模一样：开固定数量的 worker 循环从共享下标取任务，不一次性把所有 Promise 塞进 `Promise.all`：

```javascript
async function mapLimit(items, limit, worker) {
  const results = new Array(items.length);
  let nextIndex = 0;                        // 共享游标（JS 单线程同步读改这一段无竞态）

  async function runOne() {
    while (nextIndex < items.length) {
      const i = nextIndex++;                // 在同步代码里取号并自增，不会被别的 worker 抢走同一个号
      results[i] = await worker(items[i], i); // 挂起等待当前任务完成，期间其他 worker 继续跑
    }
  }

  const workers = Array.from({ length: Math.min(limit, items.length) }, () => runOne());
  await Promise.all(workers);               // 等所有 worker 把手头队列干完
  return results;                           // 按输入顺序写回 results[i]，顺序不乱
}

(async () => {
  const out = await mapLimit([10, 20, 30, 40, 50], 2, async (n) => {
    await new Promise(r => setTimeout(r, 30));
    return n * 2;
  });
  console.log("并发上限为 2 的结果：", out);
})();
```

注意里面那句 `const i = nextIndex++` 为什么没有加锁也安全：**JS 主线程执行这段同步代码时没有任何 `await`，没有任何东西能插进来打断它**；只有到了 `await worker(...)` 才让出主线程。这就是单线程事件循环在并发安全上最大的红利：只要你的状态修改包在两个 `await` 之间，它就是原子的、不怕穿插！

## 第六层：收尾两个真实工程难题——手写 Promise 直觉、乱序覆盖与取消

**先花两分钟看懂 Promise 内部是怎么运作的（手写极简版）。** 不用背 A+ 规范全套术语，一个 Promise 核心就三样东西：一个状态字段、一个保存当前结果的盒子、一个存放 `.then` 回调的数组。状态变了一次就把数组里的回调依次触发（放到微任务里）。看懂下面 30 行，Promise 就彻底不是黑盒了：

```javascript
class MiniPromise {
  constructor(executor) {
    this.state = "pending";
    this.value = undefined;
    this.callbacks = [];                   // 缓存 pending 期间注册的 then 回调
    const resolve = (val) => {
      if (this.state !== "pending") return; // 铁律 1：不可逆
      this.state = "fulfilled";
      this.value = val;
      queueMicrotask(() => this.callbacks.forEach(cb => cb())); // 清空回调队列
    };
    const reject = (err) => {
      if (this.state !== "pending") return;
      this.state = "rejected";
      this.value = err;
      queueMicrotask(() => this.callbacks.forEach(cb => cb()));
    };
    try { executor(resolve, reject); } catch (e) { reject(e); }
  }
  then(onFulfilled, onRejected) {
    return new MiniPromise((resolve, reject) => {
      const run = () => {
        try {
          const fn = this.state === "fulfilled" ? onFulfilled : onRejected;
          const out = fn(this.value);        // 把值交给回调，拿回新 Promise 并“跟随”它
          if (out instanceof MiniPromise) {
            out.then(resolve, reject);       // 链式展开：内部 Promise 结果决定外部结果
          } else {
            resolve(out);
          }
        } catch (e) { reject(e); }
      };
      if (this.state === "pending") this.callbacks.push(run);
      else queueMicrotask(run);              // 已落定后新加的 then，也异步调度
    });
  }
}

new MiniPromise(resolve => setTimeout(() => resolve(10), 20))
  .then(v => v + 5)
  .then(v => console.log("手写 MiniPromise 链式计算结果：", v)); // 15
```

这就是 Promise A+ 的心脏：**状态机 + 回调队列 + 返回新 Promise 递归吸收结果**。真实的 `Promise.resolve` 还要处理 thenable（任何带 `.then` 方法的对象），工业库会再处理未捕获拒绝通知等细节，但骨架就是这三块。

### 解决引子的乱序覆盖：序号守卫与请求取消

回到“`v` 的慢响应 900ms 回来覆盖了 `vpn` 的新结果”。先给你第一个可靠武器——**递增序号守卫（stale response guard）**。每次发起新搜索时把全局最新序号加 1，记在自己手里；等响应回来时先检查“我的序号还等于最新序号吗”，不等就直接丢弃：

```javascript
let latest = 0;
let screen = "初始为空";

function fakeSearch(keyword, delayMs) {
  return new Promise(resolve => setTimeout(() => resolve(`[${keyword}] 的结果`), delayMs));
}

async function search(keyword, delayMs) {
  const mine = ++latest;                    // 1. 每次新请求抢占“最新编号”
  const result = await fakeSearch(keyword, delayMs);  // 2. 挂起等待
  if (mine === latest) {                    // 3. 回来核对：我还是最新一次请求吗？
    screen = result;
    console.log(`${keyword} 返回有效，屏幕更新为：`, screen);
  } else {
    console.log(`${keyword} 已过期（我的编号 ${mine} < 当前最新 ${latest}），直接丢弃`);
  }
}

// A 先发起但故意慢（900ms），B 稍后发起但快（150ms）
search("v", 900);
setTimeout(() => search("vp", 150), 50);
```

在这个例子里，B 在 200ms 左右更新屏幕，此时 `latest` 已经等于 2，900ms 才回来的 A 发现自己的编号 1 小于最新编号 2，直接丢弃。

@@CASE@@

序号守卫适合普通 JS 状态更新，不依赖请求库是否支持取消，永远该写。

但如果请求本身又大又贵（比如下载几 MB 数据、或者持续推送），光“回来丢弃”还不够省资源——我们想要**真正通知底层把 HTTP 请求掐掉**。浏览器和 Node 18+ 标准方案是 **`AbortController`**：

- `const ctrl = new AbortController()` 造一个开关；
- 发 `fetch(url, { signal: ctrl.signal })` 把 `ctrl.signal`（信号对象）交给 fetch；
- 下一次发请求前调 `ctrl.abort()` 拉下开关：正在进行的 `fetch` 会立刻中止并抛出一个 `name === "AbortError"` 的拒绝错误——记得在 `catch` 里单独判断 `if (err.name === "AbortError") return;`，别把“用户正常取消”当成红色报错弹给用户。

**但取消有个极其重要的边界，很多前端会在这里吃亏：** `AbortController` 取消的是**你这边对响应的等待和底层连接的读取**，它**不代表服务端的事务已经被撤销**！如果你的请求是 `POST /create-ticket`（建工单），浏览器发出取消信号时，请求包可能早就被服务器收到了、工单已经建好——只是响应在路上被掐断了，你的前端以为“取消成功了没建单”，用户点重试于是又建了一张。

所以工程上的黄金法则是：

- 纯查询（GET 搜索、拉列表）：大胆用 `AbortController` + 序号守卫，两全其美；
- 有副作用的写操作（建单、扣款、发邮件）：前端取消只能当作“停止等结果”，**写操作本身必须靠服务端幂等键（Idempotency-Key）防重**（第 21、23 课的主题），不能靠前端掐请求来保证“没发生”。

@@PRINCIPLE:3.4@@

## 收尾：一张决策树带走 JS 异步

```text
手里有一个异步任务？
├── 写单个流程：按步骤先后执行 → async/await + try/catch/finally
├── 手里有同步回调老 API（fs.readFile 回调版等）→ 用 util.promisify（Node）或 new Promise 包一层
├── 多个任务组合：
│   ├── 都要成功才继续 → Promise.all（配 AbortController 防后台孤儿浪费带宽）
│   ├── 全都要结果汇总 → Promise.allSettled
│   ├── 多个镜像谁先成功用谁 → Promise.any；谁快用谁（含超时兜底）→ Promise.race
│   ├── 批量任务怕打爆下游 → 手写 mapLimit 并发限制器（固定 worker 拉取共享游标）
│   └── 要按顺序执行 → for...of 循环里 await（绝不用 forEach(async ...)）
└── 用户连续触发同一动作（搜索框、分页切换）：
    ├── 序号守卫 mine === latest 防旧响应覆盖新状态
    └── GET 请求再叠 AbortController 省流量；POST 写请求必须配服务端幂等键
```

**三条必须记住：**

1. **JS 主线程靠调用栈同步跑代码，靠宿主环境去等外部 IO**；事件循环每轮先清空**所有微任务**（Promise.then / await 恢复 / queueMicrotask），再取**一个宏任务**（setTimeout / 事件回调）。
2. **Promise 是只能落定一次的“结果盒子”**；`async/await` 只是把 Promise 链写成直线代码的语法糖，`await` 一定会让出控制权（哪怕 `await 0`）；`forEach` 不会等你的异步回调。
3. **异步完成顺序不等于发出顺序**：旧响应覆盖新界面用递增序号守卫解决；`AbortController` 只能停掉前端等待，不能撤销已经在服务端发生的写操作。
""",

    "06.05": r"""## 引子：两种查询都翻车——搜编号漏原文，搜意思又对不上号

假设你给公司的 IT 服务台做了一个知识库检索，里面有几百篇制度文档。上线第一天就收到两拨投诉：

- 运维同学输入错误码 **`ERR-4091`** 搜解决方案，系统返回的前三名全是标题带“常见报错排查指南”“网络异常怎么办”的文章——语义看着挺像报错，但**正文里根本没写 ERR-4091**，真正写着 `ERR-4091` 的那篇制度排到了第 20 名开外。
- 新员工换了个口语说法问：**“VPN 报销额度上限是多少”**，而制度原文写的是“远程办公网络访问津贴标准”。这次你上了向量检索，语义对上了；可用户紧接着问“**第 3.2.4 条**怎么规定的”，向量又把相似段落全混在一起，没把写着“3.2.4”那一条排在最前。

这个引子浓缩了检索系统最核心的矛盾：**人类表达同一个意思有无数种说法（同义、口语、上下文省略），而系统标识（错误码、条款号、型号、数字）又必须一字不差地精确命中。** 没有任何一种单一的检索算法能同时把这两件事做到最好。

这节课沿着“发现问题 → 补一块短板 → 新短板又冒出来”的路线走：先把原始文档切成能检索的小块（解析与切片），再用 BM25 解决“字面精确匹配”，用 Embedding 向量解决“语义相近匹配”，解决亿级规模查得动的问题（ANN），然后把两路结果融合（混合检索 RRF），最后用更精细的重排模型精排（Reranker），并在最后回答工程落地选 pgvector 还是专用向量库。

## 第一层：先看正确答案有没有被完整保留下来

先把一条制度拆成两句，“可申请 VPN。外包人员除外。”如果只搜到第一句，询问外包人员能否申请时就可能答反。若两句都保留，却根本没排进候选，才轮到比较检索算法。后面每次改排序都固定同一组片段，这样才能分清收益来自切分还是检索。

在比较 BM25 和向量之前，先看一个更上游的问题：**文档是怎么进库的？** 如果入库时把文档切得稀碎或切错了边界，后面再强的模型也救不回来。

新手最常见的做法叫“固定字符数硬切”：每 500 字切一刀。这就像不看段落、不看表格地把一本书用菜刀每 3 页砍一刀：

- 一条制度条款写着“报销上限为每月 800 元，前提是需要提供……”，第 499 字恰好停在“每月 8”，后半句“00 元”掉进了下一个块——**两个块单独看语义都不完整**。
- 一张报销表格被从中间横切，上半截有表头“项目 / 标准”，下半截只剩一堆数字没有表头——向量和 BM25 都不知道这些数字对应什么项目。
- 更隐蔽的安全问题：**权限信息（ACL）丢了**。这份文档原本是“仅限 HR 部门可见”，切片后每个块没带上部门权限标签，检索时把 HR 的工资制度块直接返回给了普通员工！后面重排排得再准，越权数据也已经泄露出去了。

正确的切片策略按三个原则走：

1. **先按结构切，再按长度合**：优先识别标题层级（Markdown 的 `#`、`##`、`###`，或 PDF 解析后的章节树）、段落、表格、代码块作为天然边界。表格尽量整块保留（或每行转成“字段名=值”的自包含文本），不要把表头和数据拆开。
2. **控制目标块大小并留少量重叠（overlap）**：经验起点是每个块大约 **200–500 个 token**（中文大约对应 300–800 字，按你的 Embedding 模型最佳区间调），相邻块之间保留 **10%–15% 重叠**，避免一句话刚好横跨刀口。每个块入库时**把它的标题路径拼在正文前面**一起算向量（例如 `"IT制度 > 差旅报销 > 3.2 标准\n报销上限为每月800元"`）——这个小动作对“片段缺少主语”的问题改善巨大，实测往往比换模型还明显。
3. **元数据与正文一起入库**：每个块（chunk）除了文本本身，还必须存：`doc_id`（父文档）、`chunk_index`（第几块，便于命中后把前后相邻块一起取回来——这叫“上下文窗口扩展/父子检索”）、标题路径、版本号、以及 **ACL 权限字段**。检索时权限过滤（`WHERE acl_dept = 'IT'`）要在**召回候选阶段**就做（前置过滤），不能等重排后——否则把不该看的结果挤进前 K 名再删掉，真正该给你的正确文档早被挤出候选池了。

## 第二层：BM25——不靠 AI，纯靠统计凭什么几十年不倒？

先正面回答“为什么有了向量数据库还要学 BM25”。BM25（Best Matching 25，1990 年代成熟的全文检索排序公式）到现在依然是 Elasticsearch、Lucene 的默认排序算法。PostgreSQL 内置全文检索默认用的是 `ts_rank`（按词频、位置、权重的另一套公式），并不是 BM25，要在 PG 里用 BM25 需借助专门扩展。BM25 的全部智慧来自**三个特别符合直觉的观察**：

- **直觉一：一个词在这篇文档里出现得越多，这篇文档越相关——但不能无限加分。** 一篇文章里“报销”出现 1 次和出现 10 次，明显后者更专讲报销；但出现 10 次和出现 100 次，相关程度不会差 10 倍（词频收益饱和，这叫 TF 饱和曲线）。BM25 里用参数 `k1`（典型值 1.2–1.5）控制饱和速度：曲线先陡升、后变平。
- **直觉二：稀罕词比大路货词值钱得多（IDF 逆文档频率）。** 如果一篇文档同时包含“的”和“ERR-4091”，你能用它搜到目标文档吗？不能靠“的”，因为 100% 的文档都有“的”；“ERR-4091”只在 0.1% 的文档里出现，一搜一个准。IDF 的计算就是：一个词出现在越少的文档里，它的权重越高（公式形状是 `log(1 + (N - n + 0.5)/(n + 0.5))`，N 是文档总数，n 是包含该词的文档数——你看 `ERR-4091` 时 `n` 很小，分数很高；“VPN”如果有一半文档都写，权重就低很多）。
- **直觉三：长文档不能因为“话多”占便宜（长度归一化）。** 一篇 2 万字的汇总手册几乎包含所有关键词，一篇 500 字的专题制度只讲报销。如果只看词频，手册永远排第一。BM25 用参数 `b`（典型值 0.75）惩罚长度：文档比平均长度越长，每个词的有效权重被压得越低。

把这三条合起来，BM25 对“查询 Q 和文档 D”的打分就是：**对查询里每个词累加 `IDF(词) × 饱和后的词频权重 × 长度归一化因子`**。词不在文档里贡献就是 0。

我们手写一个 25 行的纯 Python 迷你 BM25（不依赖任何外部库），用 6 篇微型制度片段亲眼看看分数怎么算出来：

```python
import math
from collections import Counter

# 每篇文档是 (id, 文本) —— 中文演示用空格预分好词，工业界用 jieba 或 ES 中文分词器（IK 等）自动分
docs = [
    ("D1", "ERR-4091 网络 连接 超时 解决 方法 检查 代理 配置"),
    ("D2", "网络 异常 报错 通用 排查 指南 重启 路由 器"),
    ("D3", "VPN 报销 标准 每月 上限 800 元 远程 办公 津贴"),
    ("D4", "差旅 住宿 报销 上限 500 元 发票 要求"),
    ("D5", "ERR-4092 认证 失败 密码 过期 重置 流程"),
    ("D6", "常见 报错 汇总 网络 超时 认证 失败 等 处理 办法"),
]

# 演示用按空格分词（查询也按同样空格分词，或者按关键词列表）
tokenized = [text.split() for _, text in docs]
N = len(docs)
avgdl = sum(len(t) for t in tokenized) / N
df = Counter(tok for t in tokenized for tok in set(t))   # 每个词出现在多少篇文档里

def bm25_scores(query_tokens, k1=1.5, b=0.75):
    scores = []
    for doc_id, tokens in zip([d[0] for d in docs], tokenized):
        tf = Counter(tokens)
        s = 0.0
        for q in query_tokens:
            n = df.get(q, 0)
            idf = math.log(1 + (N - n + 0.5) / (n + 0.5))       # 逆文档频率：越稀有越高
            freq = tf.get(q, 0)
            # TF 饱和 + 长度归一化（b=0 不做长度归一化；b=1 完全按平均长度归一化）
            weight = (freq * (k1 + 1)) / (freq + k1 * (1 - b + b * len(tokens) / avgdl)) if freq else 0
            s += idf * weight
        scores.append((round(s, 3), doc_id))
    return sorted(scores, reverse=True)

print("搜 ERR-4091 网络 的结果（精确错误码 D1 大幅领先）：", bm25_scores(["ERR-4091", "网络"]))
print("搜 报销 上限 的结果：", bm25_scores(["报销", "上限"]))
```

看第一行输出：同时含 `ERR-4091` 和 `网络` 的 D1 拿到 2.215 分大幅领先，只含 `网络` 的 D2、D6 分别只有 0.687、0.654，而既无 4091 也无 `网络` 的 D5 得 0 分。原因是 `ERR-4091` 只在 1 篇出现、IDF 极高，`网络` 出现在 3 篇（D1/D2/D6）、IDF 低得多。**这就是为什么关键词检索对型号、错误码、专有名词如此可靠：它根本不在乎“意思像不像”，只认这个词在不在这、稀罕不稀罕。**

**但 BM25 的死穴也写在它的定义里：词不在文档里，得分就是 0，它完全不懂同义词。** 用户搜“报销额度”，原文写的是“津贴标准”，四个字里“报销”能对上、“额度”对不上（津贴分也高，但换个完全同义的说法比如“补助金额”就可能全军覆没）。BM25 就像一个记忆力极好、一字不落的图书管理员，你报书名错了一个字，它都可能把你带到别的架子上去。

@@PRINCIPLE:9.2@@

## 第三层：Embedding 向量——把“意思相近”变成“方向相近”

为了解决“同义词、口语说法搜不到”的问题，人们让神经网络（Embedding 模型）把一段文本压缩成一串固定长度的浮点数，比如 768 个或 1024 个数字——这就是**嵌入向量（Embedding）**。你可以把它理解成给每段文本在一个“意义空间”里发了一个**坐标点**。

训练这个模型的目标很简单：意思相近的文本，它们的坐标点在空间里**方向要接近**；意思无关的文本，方向离得远。于是：

- “VPN 报销额度上限” 和 “远程办公网络访问津贴标准” 用词几乎不重合，但在向量空间里两个箭头方向很接近；
- “苹果手机怎么截图” 和 “苹果树怎么剪枝” 都有“苹果”两个字，BM25 会觉得它们很像，向量模型靠上下文知道一个是手机一个是果树，坐标方向反而离得远。

衡量两个向量“方向接近程度”的标准指标叫**余弦相似度（Cosine Similarity）**：把两个向量先归一化成单位长度（去掉“长度/篇幅”影响，只看方向），点积越接近 1 越相似，接近 0 表示无关，负数表示相反。用 Python 手算一遍（不装 numpy）：

```python
import math

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0

# 玩具 4 维向量，仅用于手算直觉（真实模型是几百上千维由训练自动学到，不能手赋维度含义）
q = [1.0, 0.9, 0.1, 0.0]
doc_synonym = [0.95, 1.0, 0.05, 0.0]     # 同义改写：方向很接近
doc_exactish = [0.8, 0.8, 0.3, 0.1]      # 部分相关
doc_unrelated = [0.0, 0.1, 0.9, 0.8]     # 方向差很远

for name, v in [("同义改写", doc_synonym), ("部分相关", doc_exactish), ("无关文本", doc_unrelated)]:
    print(f"{name} 余弦相似度：{cosine(q, v):.3f}")
```

听起来向量检索终于天下无敌了？**别急，它有三个非常要命的盲区，正好解释引子里搜 `ERR-4091` 为什么翻车：**

1. **精确标识符在向量里被“磨平”了**：Embedding 模型训练时学的是“句子大意”。`ERR-4091` 和 `ERR-4092` 只差最后一位数字，在语义空间里坐标挨得特别近（余弦相似度可能高达 0.92）！向量模型觉得它们“意思差不多”，可对运维来说一个是数据库连接池满、一个是证书过期，**根本不是一回事**。同理，型号 `XR-100` vs `XR-200`、版本号 `3.2.4` vs `3.2.5`、负数与正数、年份，都是向量模型的重灾区。
2. **否定词与细粒度条件弱**：制度写“差旅住宿**不可**报销”，用户问“差旅住宿可以报销吗”——两句话向量非常像，因为词都差不多，只有“不”字不同！向量相似度高不等于回答就是肯定的（这也是为什么后面 LLM 还要看原文推理，检索只负责把原文找出来）。
3. **领域外术语**：模型没见过的内部黑话、刚出的缩写，向量落点可能跑偏。

所以规律非常清晰：**BM25 是“抠字眼的高手，不懂弦外之音”；向量是“懂大意的直觉派，粗心记错细节”。两者是互补，不是替代。**

@@PRINCIPLE:9.1@@

## 第四层：亿级向量不能一个一个算——ANN 近似最近邻

就算向量好用，真把全公司（或全互联网）**1 亿条**向量存进来，每次查询都和库里 1 亿条向量算一遍余弦相似度再取前 10 名（这叫暴力精确检索 KNN / Exact Scan），会发生什么？

假设每条向量 768 维（float32，约 3KB 内存）：1 亿条光原始向量就占 **300 GB 内存**；一次查询要算 1 亿次 768 维点积，耗时几百毫秒到几秒，QPS 高一点点 CPU 就烧穿了。**精确但慢到不可用。**

工程上的答案是 **ANN（Approximate Nearest Neighbor，近似最近邻）**：**我允许偶尔漏掉最精确的那 1 篇，换来快 100 倍的速度。** 只要“我想要的文档排进前 10 的概率（这叫 Recall@10 召回率）”能从 100% 做到 95%–99%，用户体验几乎无损，延迟却从秒级降到毫秒级。

最主流的 ANN 算法叫 **HNSW（分层可导航小世界图，Hierarchical Navigable Small World）**，pgvector 和 Qdrant 默认主推的都是它。别被名字吓到，它的原理用“在一座陌生大城市找某栋楼”来类比一下子就懂了：

- **构建图索引**：把每条向量当成图上的一个点，每个点只和自己最相近的十几到几十个邻居连边（参数 `m` 控制每个点最多连多少条边，典型值 16 或 32）。
- **分层高速路**：再把这些点叠成好几层“地图”——最底层包含全部点（街道小路）；往上一层只抽一部分点，边拉得比较长（城市干道）；最顶层只有几个点，边横跨全城（高速公路）。
- **查询怎么走**：先从最顶层随机入口出发，贪心地问当前点的邻居们：“谁离目标向量更近？”跳到更近的邻居，一直跳到这一层没有更近的邻居为止（到了局部最优）→ **坐电梯下一层**，接着从刚才的位置往四周精细找 → 一路下到最底层，在候选集里精排取出前 K 个。

HNSW 的妙处在于**每次查询不需要遍历 1 亿个点，只需要沿着“高速→干道→小路”访问几百到几千个节点**就能摸到目标附近，复杂度大约是 O(log N) 级别。常用参数就两个：

- `m`（建索引时）：每个节点连几条边。越大图越密、召回率越高，但**索引体积越大、建索引越慢**（每个向量除了存自身 3KB，还要存一堆邻居指针）。
- `ef_search`（查询时）：搜索时保持考察的候选队列宽度。调大 `ef_search` 相当于问路时多看几条街再下结论——**Recall@K 更高、查询稍慢一点**，是可以在线随时调的“准确率旋钮”（不像 `m` 改了得重建索引）。

顺便知道另外两个名字以免文档里见到发懵：**IVF**（倒排文件索引）的思路是“先把 1 亿个点用聚类分成 1000 堆（簇），查询时只去离查询最近的 20 堆桶里找”，快在只扫一小部分桶，参数 `nprobe` 控制查几个桶；**PQ（乘积量化）**则是把长长的 float 向量切成小块压缩编码成紧凑数字，目的是**省内存**（常和 IVF 组合成 IVF-PQ）。pgvector 早期用 IVFFlat，现在生产上大多首选 **HNSW**，因为查询性能和召回稳定性更好，代价是索引占内存/磁盘较多。

@@PRINCIPLE:9.4@@

## 第五层：混合检索与 RRF——两路结果的分数量纲不同，不能直接相加！

现在手里有两路检索结果：

- BM25 排出来：`[字面榜单]`，比如 `F2` 排第 1、`F7` 排第 2……
- 向量检索排出来：`[语义榜单]`，比如 `F1` 排第 1、`F2` 排第 2……

直觉想法：把两份结果合并起来排个总榜不就又懂字面又懂语义了？**怎么合并分数呢？** 你会立刻撞上一个数学坑：

假设 `F2` 的 BM25 原始得分是 **18.5**，它的向量余弦相似度是 **0.78**。如果把 `18.5 + 0.78` 加起来，向量那点分完全被 BM25 淹没了——这不叫融合，这叫 BM25 独唱！反过来你按最大最小值归一化（Min-Max Normalization）把两者都压到 0–1 区间，也不稳定：BM25 的分数没有上界（稀有词多时可能 30 分），不同查询、不同语料库的分数分布天天变，今天查询最高 30 分、明天最高 8 分，归一化权重就飘了。

**RRF（Reciprocal Rank Fusion，倒数排名融合）**给出了一个异常优雅、几乎不用调参的解法：**完全不看原始分数，只看每条文档在各榜单里的“名次”！**

公式只有一行：对文档 `d`，它在每个检索榜单 `r` 里的名次是 `rank_r(d)`（第 1 名记为 1），融合得分就是：

`RRF_score(d) = Σ [ 1 / (k + rank_r(d)) ]` （所有包含它的榜单加起来；`k` 是平滑常数，业界标准默认取 **60**）

为什么 `k=60` 这么妙？我们来算笔账：

- 如果 `k=1`，第 1 名得 `1/(1+1)=0.5`，第 2 名得 `1/3≈0.33`，第 10 名得 `0.09`——第 1 名把后面的人压得死死的，单路第一名几乎垄断结果。
- 如果 `k=60`：**第 1 名得 `1/61 ≈ 0.0164`，第 2 名得 `1/62 ≈ 0.0161`**，差距只有 2% 左右；而第 60 名也有 `1/120 ≈ 0.0083`。这说明它非常“温和”——**单一路子把它排第 1 远不如两路都把它排进前几名来得稳**。这正好符合我们的直觉：一条文档如果既被字面匹配认（包含 `ERR-4091`），又被向量语义认（确实是讲这个错误的解决方案），它才是真正的赢家！

用 Python 写一段 RRF 看看融合后的榜单长什么样：

```python
def rrf_merge(rank_lists, k=60):
    scores = {}
    for ranks in rank_lists:              # ranks 是按名次排好的 doc_id 列表
        for idx, doc_id in enumerate(ranks, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + idx)
    return sorted(((doc_id, round(s, 5)) for doc_id, s in scores.items()), key=lambda x: -x[1])

bm25_rank = ["F2", "F7", "F1"]       # 字面检索榜：F2 第 1
vec_rank  = ["F1", "F2", "F9"]       # 向量检索榜：F2 第 2

merged = rrf_merge([bm25_rank, vec_rank])
print("RRF 融合榜：", merged)
for doc_id, s in merged:
    parts = []
    for name, ranks in [("BM25", bm25_rank), ("向量", vec_rank)]:
        if doc_id in ranks:
            r = ranks.index(doc_id) + 1
            parts.append(f"{name}第{r}名 1/(60+{r})={1/(60+r):.5f}")
    print(f"  {doc_id}: RRF 分 {s:.5f} = " + " + ".join(parts))
```

看结果：`F2` 在两路分别第 1 和第 2，融合后毫无悬念排第 1；而只在一路上排第 1 的 `F1`（向量第 1、BM25 第 3，其实它也加了两路分，你可以换成只在 BM25 第 1 的 `F8` 试）都不如两路靠前的文档稳。工程里召回时常用“**BM25 取前 30 + 向量取前 30 → RRF 融合取前 20**”这样的扩召回策略：先把候选池捞宽，保证正确文档别在第一阶段被漏掉。

@@CASE@@

@@PRINCIPLE:9.3@@

## 第六层：Reranker 重排——粗排广撒网，精排细挑人

走到这一步，RRF 把候选池从几百个缩到了前 20 名。这 20 名够好了吗？还不够。原因是：**无论是 BM25 还是向量双塔模型，它们在给文档打分时，都没有真正把“查询”和“文档”放在一起细读。**

这里要分清检索界最重要的一对架构差异——**双塔（Bi-encoder）vs 交叉编码（Cross-encoder）**：

- **双塔（Embedding 向量检索用的就是它）**：查询和文档**各算各的**向量，最后只用一个余弦点积“握个手”。好处是**文档向量可以提前离线算好存进向量库**，在线来一个查询只需算 1 次向量，毫秒级出结果——这是它能扛百万 QPS 的原因。代价是文档向量和查询向量之间只交换了一个压缩后的向量，没法逐词比对细节。
- **交叉编码器（Cross-encoder Reranker）**：把 `[用户查询]` 和 `[某篇候选文档]` **拼在一起喂进模型**，让模型内部的注意力机制逐词对比“查询里的每个词/意思”和“文档里的每个词/意思”，直接输出一个“这篇文档到底能不能回答这个问题”的相关性分数（通常 0–1）。

交叉编码器因为“逐对拼起来细读”，判得比双塔准得多；但它**慢**：100 万篇文档逐对跑 Cross-encoder 要算 100 万次完整模型前向，完全不可接受。所以工业界标准架构永远是**漏斗型两阶段（甚至三阶段）检索**：

```text
全部文档（10万 ~ 1亿篇）
   │  第一阶段：粗召回（BM25 前 N + 向量前 N，ANN 毫秒级，广撒网）
   ▼
候选池（40 ~ 100 篇，经过 RRF 融合）
   │  权限过滤前置已做；RRF 再筛一次
   ▼
候选短名单（通常取前 20 ~ 50 篇）
   │  第二阶段：精排（Cross-encoder Reranker 逐对细读打分，几十到几百毫秒）
   ▼
最终 Top K（3 ~ 5 篇）—— 塞进 LLM 的上下文里生成回答
```

注意这个漏斗有两个参数决定成败：**召回阶段给重排器送多少个候选（candidate pool size）**，以及**重排之后给 LLM 留多少个（Top K）**。送太少（比如召回只取前 3 给重排器），正确文档排在第 6 名就永远进不了漏斗下游；送太多（比如送 500 个去跑 Cross-encoder），延迟和 GPU 账单直接翻倍。一般企业知识库从“召回 40–60 条 → 重排取前 5–8 条给 LLM”起步调参最划算。

再强调一次开头说过的权限边界：**ACL 权限过滤放在召回前，而不是重排后。** 如果索引里有一条文档当前用户无权查看，你在向量检索 SQL 里就加上 `WHERE tenant_id = 当前租户 AND acl_department = ANY(用户部门列表)`，让无权文档**从一开始就不进入候选集**——这既防泄密，又不会浪费宝贵的候选名额。

下面用一个小脚本模拟“目标文档明明存在，却因为候选截断被重排器救不回来”的过程：

```python
# 模拟 10 篇候选在粗排（BM25+RRF）中的名次与 reranker 给出的真实相关性分
# G9 才是真正包含 ERR-4091 完整解决方案的文档，但粗排只把它排到了第 6 名
candidates = [
    ("D1", "ERR 报错通用指南", 1, 0.55),
    ("D2", "网络超时怎么办", 2, 0.50),
    ("D3", "常见错误汇总", 3, 0.45),
    ("D4", "连接超时排查", 4, 0.52),
    ("D5", "ERR-4092 认证失败", 5, 0.40),
    ("G9", "ERR-4091 配置修复步骤（正确答案）", 6, 0.99),  # 真正的答案！粗排第 6
    ("G8", "ERR-4091 背景说明（提到编号但没解法）", 7, 0.75),
]

def retrieve_then_rerank(pool_size, top_k=3):
    # 粗排只把名次前 pool_size 的候选交给重排器
    pool = sorted(candidates, key=lambda x: x[2])[:pool_size]
    print(f"\n候选池大小 = {pool_size}，进入重排器的文档：", [c[0] for c in pool])
    # 重排器再厉害，也只能给池子里的文档打分
    reranked = sorted(pool, key=lambda x: -x[3])[:top_k]
    return [f"{d} (相关分{s})" for d, _, _, s in reranked]

print("Top 3 结果（pool_size=5）：", retrieve_then_rerank(pool_size=5))
print("Top 3 结果（pool_size=10）：", retrieve_then_rerank(pool_size=10))
```

输出一目了然：`pool_size=5` 时，哪怕 G9 的重排相关分高达 **0.99** 全场第一，它连进重排器的门票都没拿到，最终 Top 3 里根本没有正确答案！把 `pool_size` 扩大到 10，G9 立刻被重排器从第 6 名捞到第 1 名。**所以遇到“搜不到”的问题，第一件事是把各阶段名单打印出来看正确文档掉在哪一棒，而不是一上来就怪模型不行。**

@@DEPTH@@

@@PRINCIPLE:9.5@@

## 第七层：工程落地——pgvector 还是专用向量库？切片与部署怎么选？

最后落回代码和基础设施。你学这套东西大概率要真正建表存向量，这里给你两条最主流路线的直观对照。

**路线 A：pgvector（PostgreSQL 向量扩展）**——如果系统已经在用 PostgreSQL（本路线课程的主数据库），数据量在几十万到几百万 chunk 级别，且希望向量、业务表、权限过滤、事务在同一个数据库里搞定，**优先选 pgvector**。它的好处是运维零新增组件：文档更新时向量字段和同事务一起 `COMMIT`/`ROLLBACK`，权限过滤直接写 SQL 的 `WHERE` 条件，不用做两套数据库之间的数据同步（双写一致性是独立向量库最大的运维痛点之一）。

建表和查询的核心 SQL 长这样（`<=>` 是 pgvector 里的**余弦距离**运算符，距离越小越相似；用距离 1 - 相似度换算）：

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE doc_chunks (
    id          bigserial PRIMARY KEY,
    doc_id      text NOT NULL,
    chunk_idx   int  NOT NULL,
    title_path  text NOT NULL,
    content     text NOT NULL,
    tenant_id   int  NOT NULL,
    acl_scope   text NOT NULL,              -- 权限标签，例如 'public' / 'it-only'
    embedding   vector(1024)                -- 维度必须和你选的 Embedding 模型输出维度严格一致！
);

-- HNSW 索引（vector_cosine_ops 对应余弦距离 <=>）
CREATE INDEX ON doc_chunks USING hnsw (embedding vector_cosine_ops);

-- 带前置权限过滤 + 租户隔离的向量检索：
-- 注意：把查询向量作为参数传入（如 $1 = pgvector 格式的 '[0.012,...]'），不要拼字符串防 SQL 注入
SELECT id, content, title_path,
       1 - (embedding <=> $1::vector) AS cosine_similarity
FROM doc_chunks
WHERE tenant_id = $2
  AND (acl_scope = 'public' OR acl_scope = ANY($3::text[]))
ORDER BY embedding <=> $1::vector
LIMIT 20;
```

顺便说一句关键词那一路：PG 自带的 `tsvector` / `ts_rank` 英文分词好用、中文需要配 `zhparser` 或 `pg_jieba` 扩展；如果你已经在用 **Elasticsearch / OpenSearch** 做关键词检索，很多团队是“ES 做 BM25 + ES 的 dense_vector 做向量（ES 也内置了 RRF 和 kNN）”，一套系统全包。选哪套看你团队现有基础设施，少养一个组件往往比理论极限性能更值钱。

**路线 B：专用向量数据库（Qdrant、Milvus 等）**——当你面对**千万到十亿级向量**、超高 QPS、复杂的向量过滤+向量检索混合负载，或者需要独立的索引分片/副本扩缩容时，专用向量库（如 Qdrant，提供 Rust 实现的高性能 HNSW、payload 元数据过滤、内置量化压缩省内存）更合适。Qdrant 里数据单元叫 **Point**：`id`（点 ID，可用 UUID 或 uint）+ `vector`（向量）+ `payload`（就是上面说的 JSON 元数据：doc_id、标题、ACL 标签）。检索时把向量查询和 payload filter 一起传给 `query_points` / 客户端 search 接口，服务端在图索引搜索的同时完成元数据过滤（前置过滤）。代价是你得维护**业务主库 → 向量库**的数据同步（通常用消息队列异步写入 + 定期对账补偿），保证文档删除/改权限后向量库也同步失效。

还有三个新手极易忽略的细节：

1. **Embedding 模型一旦上线，换模型或换维度必须重建全量向量索引。** 不同模型（甚至同一模型的不同维度版本）算出的向量坐标系完全不一样，绝不能拿新模型算的查询向量去搜旧模型存的库——结果会全是随机近邻。升级模型时用双写灰度或重建新索引再切流。
2. **距离度量要和索引类型一致**：余弦相似度（cosine，用 `<=>`）和 L2 欧氏距离（`<->`）建的 HNSW 索引算子类不同（`vector_cosine_ops` vs `vector_l2_ops`），SQL 里 ORDER BY 用了 `<=>` 但索引建的是 `vector_l2_ops`，索引就不会生效！如果你的向量在建库前已经做过 **L2 归一化**（长度缩放为 1），数学上可以证明欧氏距离排序与余弦相似度排序完全等价（因为 `||a-b||² = 2 - 2cosθ`），两种距离给出同样的 Top K。
3. **父子检索与上下文拼接**：命中了某个小块（500 字），别只把孤立的 500 字塞给 LLM——用块里存的 `doc_id` 和 `chunk_idx` 顺手把前后相邻的块（或者它所属的小节全文）一起取出来拼给模型，模型回答“上面说的那个条件”时才接得上。这就是为什么元数据里存 `chunk_idx` 很值。

@@PRINCIPLE:9.6@@

## 收尾：混合检索全流程图与三条铁律

```text
离线入库：
原始文档 → 结构化解析（保表格/标题）→ 按块大小切分（10%重叠+标题路径）→ 带元数据+ACL 打标
         → BM25 分词入库（倒排索引）   ┐
         → Embedding 模型 → 向量 + HNSW ┘ （同一 chunk_id 关联两路索引）

在线查询（例如 "ERR-4091 怎么解"）：
用户查询
   ├── BM25 字面召回（前 30）  ──┐
   └── 向量语义召回（前 30）   ──┤ 两路都在查询前/中完成 ACL 权限过滤
                                ▼
                          RRF 按名次倒数融合（k=60）
                                ▼
                    取前 20–50 名候选交给 Reranker 精排
                                ▼
                    选最终 Top 5 块 + 相邻上下文拼接 → 交给 LLM 生成
```

**只记这三句话：**

1. **BM25 和向量各有所短**：BM25 靠 TF 饱和、IDF 稀有度与长度归一化精抠字眼（编号、型号、术语最稳）；向量靠余弦相似度懂同义口语（但会混淆 `ERR-4091` 和 `ERR-4092`）——**两路召回用 RRF（只融合名次、不混原始分）合并**。
2. **粗召回用 ANN（如 HNSW）换速度，精排用 Cross-encoder 换准度**：漏斗每一层的候选池宽度决定上限，重排器再强也救不回没进候选池的文档。
3. **权限过滤前置、标题路径与上下文随行、元数据存全**：检索不到时逐阶段打印名单定位丢在 BM25、向量、截断还是重排；换 Embedding 模型必须全量重算向量。
"""
}
