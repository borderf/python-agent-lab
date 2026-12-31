# 05　SQL、B+ 树索引、事务隔离与 MVCC

> 先修位置：主线第 1–2 阶段，**必须在写 FastAPI CRUD 之前学**。支撑原课 06 W01、W02、W04，以及工单幂等提交、审批恢复回执唯一性和多租户 RAG 元数据过滤。

原课把数据库放在后端 CRUD 之后，导致初学者只会用 ORM 调函数，不懂数据为什么丢、为什么并发重复、为什么查询突然慢 100 倍。这篇把关系数据库最核心的五件事串起来：**关系模型、B+ 树索引、事务 ACID、MVCC 与锁、持久化 WAL**。

## 1. 关系模型的第一性原理：约束在数据库里才是真的

应用层校验可以被绕过（另一个脚本直连库、消息消费者重放、并发请求同时通过校验），数据库约束不会。

一张生产表必须问清四类约束：
1. **主键**：行的唯一身份标识（如 `ticket_id`）。
2. **外键**：引用完整性（`tenant_id` 必须存在于租户表），避免孤儿数据。
3. **唯一约束（UNIQUE）**：业务不变量的最后防线。例如“一张审批请求只能有一张正式回执”——写成 `receipt(request_id PRIMARY KEY, ...)` 比代码里先 `SELECT` 再 `INSERT` 可靠一万倍。
4. **NOT NULL / CHECK**：必填字段与取值范围（如状态枚举、数量非负）。

多租户设计的核心不变量：**租户内的业务唯一性要用联合唯一约束 `(tenant_id, idempotency_key)`，而不是全局 `idempotency_key` 唯一**（否则两个互不相干的租户恰好用了相同单号会互相冲突），同时所有查询都必须带 `tenant_id` 条件。

## 2. B+ 树索引原理：为什么快，为什么有时候失效

**先让四行数据自己排一次队**

设索引键依次是组织、状态、创建时间。下面每行是一个索引条目，先按第一列排，同组再按第二列，最后才比较时间。

```text
A   closed   09:20
A   open     08:10
A   open     10:30
B   open     08:00
```

问“A 的待办里，九点后创建的有哪些”，前两列已确定，能在这一小段里从九点开始读。换成“所有组织九点后创建的有哪些”，09:20 和 10:30 之间夹着 08:10，时间没有全局有序。数据库仍可能选择扫描索引，但无法靠同一个连续时间范围完成定位。

### 页与树高

InnoDB / PostgreSQL 堆表索引以固定大小的页（Page，PG 默认 8KB）为读写单位。B+ 树特点：
- 非叶子节点只存“键 + 子页指针”，一个 8KB 页能放几百个指针，扇出极高；
- **数据/行指针集中在叶子节点**，叶子节点之间通过双向链表相连，方便范围扫描（`BETWEEN`、`ORDER BY`）；
- 千万级行的表树高通常只有 3–4 层。查一行只需 3–4 次页定位（配合缓冲池，热点页在内存里，几乎零磁盘随机 I/O），全表扫描却要顺序读成千上万页。

PostgreSQL 的普通 B-tree 索引叶子记录包含元组位置 TID。仅从索引能取到全部目标列，是采用 Index Only Scan 的先决条件之一。执行时若堆页的可见性映射还没有标记为“对所有事务可见”，仍要检查堆表。试着在 EXPLAIN ANALYZE 输出中同时找节点名和 Heap Fetches。即使节点叫 Index Only Scan，后者也可能大于零。详见 [PostgreSQL 覆盖索引说明](https://www.postgresql.org/docs/current/indexes-index-only-scans.html)。

### 复合索引最左前缀

索引 `(tenant_id, status, created_at)` 按字典序排序：先比 `tenant_id`，再比 `status`，最后比 `created_at`。

- `WHERE tenant_id = 't1' AND status = 'open' ORDER BY created_at DESC`：**完美命中**，排序顺序都天然吻合，甚至不用额外排序。
- `WHERE tenant_id = 't1' AND created_at > now() - interval '1 day'`：能用上 `tenant_id` 缩小范围，但 `created_at` 在跳过 `status` 后不能作为全局连续有序区间（在 `status` 有多个值时，`created_at` 在各 status 段内部局部有序），可能需过滤或 Index Scan 后排序。
- `WHERE status = 'open'`（不带 `tenant_id`）：普通 B+ 树无法把前缀定位到连续区间，可能退化扫描大量索引项。

### 索引不是越多越好

每个索引都要在 `INSERT/UPDATE/DELETE` 时维护，写放大随之而来；表太小时优化器直接顺序扫描更便宜；查询条件对列做了函数计算（如 `WHERE lower(email) = 'a@b.com'` 而普通索引建在 `email` 上）通常用不上普通索引，需要表达式索引。索引失效与否**不要猜，用 `EXPLAIN (ANALYZE, BUFFERS)` 看真实执行计划与统计偏差**。

### EXPLAIN 要看什么

- 节点类型：`Seq Scan`（顺序扫描）vs `Index Scan` / `Bitmap Heap Scan`。
- 估算行数 vs 实际行数差距巨大（如估 10 行实际 50 万行）：说明统计信息过期或数据倾斜，跑 `ANALYZE` 并检查直方图/扩展统计。
- `Buffers: shared hit=... read=...`：命中缓存还是真读了磁盘。
- 排序节点 `Sort Method: external merge Disk`：排序溢出到磁盘临时文件，内存或索引顺序有问题。
- `Rows Removed by Filter`：索引先捞出大量不符合条件的行再过滤，典型说明缺少合适的复合索引或选择性不佳。

## 3. ACID 与隔离级别：并发到底会出什么错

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

## 4. MVCC 与锁：为什么读不阻塞写、写不阻塞读

MVCC（多版本并发控制）核心：同一逻辑行的每次修改生成一个新元组版本（PG 里靠 `xmin`/`xmax` 事务 ID 与快照判断可见性），旧版本在被所有仍可能读它的快照不再需要后，由 autovacuum 清理。

- 普通 SELECT 读快照，通常不会与修改同一行的 UPDATE 因行锁互相等待。SELECT FOR UPDATE 会主动锁行，申请强表锁的 DDL 也可能阻塞普通查询。
- 写与写冲突时，后到的 `UPDATE` 会阻塞等锁。如果事务里先 `UPDATE` 表 A 再锁表 B，另一个事务先锁 B 再锁 A，就形成**死锁**：数据库死锁检测器会发现环并中止其中一个事务（报 deadlock detected），业务侧捕获后应**重试整个事务**而不是只重试最后一条 SQL。
- **区分扫描范围与加锁范围**。PostgreSQL 可以通过顺序扫描找到待更新行。普通 `UPDATE` 对实际更新的行加行级锁，不会仅因扫描了整张表就把每一行都加上行锁。缺索引可能增加查找时间并延长事务。用执行计划看扫描量，用两个会话分别更新同一行和不同行来观察等待。参见 [PostgreSQL 行级锁](https://www.postgresql.org/docs/16/explicit-locking.html#LOCKING-ROWS)。
- **乐观锁（CAS）**：更新时带版本号 `UPDATE docs SET version = version + 1, body = :body WHERE id = :id AND version = :expected_version`，影响行数为 0 说明别人已改过，返回 409 让前端提示用户重新核对（`examples/principles_lab.py` 的 `OptimisticRecord` 演示了这个机制）。

## 5. WAL：为什么先写日志就能扛断电

WAL（预写日志，Write-Ahead Logging）原则：**任何脏数据页刷回磁盘数据文件之前，描述这次修改的日志记录必须先持久化到日志文件**。

提交事务时只需把顺序追加的 WAL 日志刷盘（顺序写很快），脏数据页留在内存缓冲池里稍后异步刷（随机写延后合并）。数据库崩溃重启时：
- 已提交事务的 WAL 记录用于把崩溃前没来得及写回数据文件页的修改**重放（Redo）**恢复出来；
- 未提交事务通过事务状态/WAL 信息保持未提交不可见，不会污染正式数据。

崩溃恢复与误操作恢复要分开考虑。副本也会同步误删操作。若想恢复到误删之前，需要可用的基础备份，以及从该备份开始持续覆盖目标时刻的 WAL 归档。先在隔离环境恢复并核对数据，再决定如何修复线上记录。参见 [PostgreSQL 连续归档和时间点恢复](https://www.postgresql.org/docs/current/continuous-archiving.html)。

## 6. ORM 与 N+1、事务 Outbox

- **N+1 问题**：查 1 次工单列表（100 条），循环里对每条工单单独查一次创建人姓名，总共 101 条 SQL。网络往返延迟 × 101 比 SQL 本身还贵。解法：SQLAlchemy 的 `selectinload`/`joinedload` 或手写 `JOIN`/`IN (...)` 批量预加载，并用 SQL 日志或测试断言查询次数。
- **事务内不做慢外部调用**：在数据库事务里同步调用大模型 20 秒，连接池连接会被占满，锁也一直不释放。把外部调用放在事务外，事务内只做校验与状态变更。
- **连接池大小与 Little's Law 联动**：连接池不是越大越好（超过数据库 CPU/IO 承载反而上下文切换更多），估算公式见第 16 篇 `L = λW`。

## 7. 动手实验

`examples/principles_lab.py` 提供了不依赖数据库的 `IdempotentStore`（原子“按键查重 + 冲突检测 + 原子写结果”）和 `OptimisticRecord`（版本号 CAS），并有 50 个线程用 `threading.Barrier(50)` 对齐后并发提交同一 key 的测试 `tests/test_principles_lab.py`（`test_idempotent_store_50_threads_once`）。学完它们后，把同样思路改写成 PostgreSQL SQL：

```sql
-- 幂等落库模式：先插入唯一键，冲突时查回原结果并核对参数哈希
INSERT INTO idempotency_keys (tenant_id, request_id, payload_hash, response_json)
VALUES ($1, $2, $3, $4)
ON CONFLICT (tenant_id, request_id) DO NOTHING;
```

注意：在同一事务里 `INSERT ... ON CONFLICT DO NOTHING` 后紧接着同一条语句内读取不到刚冲突的已有行吗？在 PG 的 READ COMMITTED 下用**后续新的 SQL 语句**查回冲突行，并比对 `payload_hash`——相同返回首次结果，不同抛 409。

## 8. 闭卷自测

1. 为什么“先 `SELECT` 查幂等键是否存在，不存在再 `INSERT`”挡不住 20 个并发请求？正确方案是什么？
2. 联合索引 `(tenant_id, status, created_at)` 为什么对 `WHERE tenant_id=? AND created_at>?` 的 `created_at` 范围定位不如 `(tenant_id, created_at)`？
3. 两个医生并发请假为什么都能成功？这属于脏读吗？用哪种手段防最干净？
4. MVCC 下普通 `SELECT` 为什么通常不被写事务阻塞？旧版本元组谁来清理？
5. 为什么在数据库事务里调用耗时 20 秒的 LLM API 是反模式？

## 9. 自测参考

1. 检查和插入不是原子操作，两个事务会同时读到“不存在”。用数据库唯一约束 + `INSERT ... ON CONFLICT`（或插入唯一幂等表捕获冲突后查回），并用 payload 哈希识别“同键不同参”的误用。
2. B+ 树字典序排序下，`created_at` 只在每个固定 `status` 分段内有序；中间隔了未限定的 `status` 就无法形成一个全局连续区间，扫描跨度变大。若查询模式主要是“某租户最近 N 天工单”，`(tenant_id, created_at)` 更贴合。
3. 写偏斜。不是脏读（读的都是已提交快照），各自局部条件成立但合并破坏全局约束。用同一聚合根行加锁（`SELECT ... FOR UPDATE` 锁值班表行）或 SERIALIZABLE，或显式设计唯一约束。
4. 读事务读自己的快照可见版本，写事务修改生成新版本并持行锁到提交；互不覆盖旧版本。旧版本由 autovacuum 在没有活跃快照引用后回收（长事务会拖住回收造成表膨胀）。
5. 长事务长期占用连接池连接（连接耗尽），持有未提交锁阻塞其他请求，且外部 API 失败与 DB 回滚无法天然统一成原子操作。外部调用应在事务外完成，DB 事务只包住原子状态变更。
