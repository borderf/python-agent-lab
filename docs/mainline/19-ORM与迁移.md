# 19 ORM与迁移

> 后端、数据库与部署　·　主课　·　本课焦点：识别隐藏的查询成本　·　含验收约 3.5 小时

## 引子 · 工单页只打开一次，数据库为什么忙了十一回？

列表先取十张单，模板逐行读申请人姓名。假定十位申请人不同，当前会话一个都没加载。

**学到什么程度**　能解释查询次数和迁移期间的新旧代码兼容性。多套 ORM 的 API 可按需查。

## 第 1 步 · 找出页面里哪一次读取会发 SQL

### ORM 是什么

沿用下一节的 User 模型。假设用户已经存在，主键是 UUID，username 是映射到表里的列。在一个新会话内，观察修改对象后数据库何时收到更新。

```python
async def rename_user(session, user_id):
    async with session.begin():
        user = await session.get(User, user_id)
        if user is None:
            raise LookupError("用户不存在")
        user.username = "alice"
        await session.flush()
```

假设旧名字不同、用户名未冲突，数据库收到的语句可以简化成下面两条。这里用命名参数标明输入，实际占位符取决于驱动。

```sql
SELECT * FROM users WHERE id = :user_id;
UPDATE users SET username = :name WHERE id = :user_id;
```

赋值时 ORM 先跟踪对象变化。flush 把尚未发送的修改同步到当前事务。正常退出 begin 才提交，发生异常则回滚。若本次操作还要写审计记录，把它放到同一个事务里。若外层服务已经开启事务，就把事务管理交给外层，避免重复 begin 或在内层提前提交。

换数据库时，检查方言特有类型、默认值、索引和查询行为。迁移工具能生成候选脚本，能否保留旧数据还要人工检查。

### SQLAlchemy 2.0 新风格

SQLAlchemy 2.0 推荐用 `select()` 构造查询，用 `Mapped[T]` 表达属性类型。旧项目里的 `Query` 仍作为兼容接口保留。下面使用异步驱动，含 await 的独立语句都放在异步函数内执行。

#### 安装

安装行里三个包分工明确：`"sqlalchemy[asyncio]>=2.0"` 的方括号是额外依赖组，顺带装上异步必需的 greenlet 库；`asyncpg` 是异步 PostgreSQL 驱动（对应连接串 `postgresql+asyncpg://` 里 `+` 后的名字）；`alembic` 管表结构版本迁移。注意最外层的英文双引号千万别删：里面有 `>` 和 `[`，裸敲会被 shell 当成“输出重定向到 =2.0 文件”和通配符处理。

```bash
pip install "sqlalchemy[asyncio]>=2.0" asyncpg alembic
```

#### Engine + Session

`engine` 是连接池而非单条连接：常备 20 条、最多再溢出 10 条（多 worker 进程要乘以进程数算总连接数）。`pool_pre_ping=True` 借连接前先探活，防拿到被数据库超时断开的死连接；异步 Session 建议加 `expire_on_commit=False`，否则 commit 后读属性触发隐式重查，在 async 里常报懒加载错误。应用退出时记得 `await engine.dispose()`。

```python
# db.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

DATABASE_URL = "postgresql+asyncpg://dev:devpass@localhost:5432/playground"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,            # 调试改 True 看 SQL
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,    # 防"已断开"连接
    pool_recycle=1800,
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def get_session():
    async with SessionLocal() as s:
        yield s
```

#### 模型定义

`Mapped[int | None]` 左侧 Python 类型让 SQLAlchemy 推断可空性，右侧 `mapped_column` 配数据库约束；`default=uuid.uuid4` 传函数本身不加括号，每次插新行才调一次。两套级联别混：`cascade="all, delete-orphan"` 管 ORM 删对象，`ondelete="CASCADE"` 管数据库层删除，两边要对齐；联合主键 `(post_id, tag_id)` 天然防重复打同一标签。

```python
# models.py
from datetime import datetime
import uuid
from sqlalchemy import String, Integer, ForeignKey, Boolean, Text, UniqueConstraint, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id:         Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email:      Mapped[str]       = mapped_column(String(255), unique=True, index=True, nullable=False)
    username:   Mapped[str]       = mapped_column(String(50),  unique=True, nullable=False)
    password:   Mapped[str]       = mapped_column(String(200), nullable=False)
    is_active:  Mapped[bool]      = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime]  = mapped_column(default=datetime.utcnow, nullable=False)

    posts: Mapped[list["Post"]] = relationship(back_populates="author", cascade="all, delete-orphan")

class Post(Base):
    __tablename__ = "posts"

    id:         Mapped[int]  = mapped_column(primary_key=True)
    author_id:  Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title:      Mapped[str]  = mapped_column(String(200), nullable=False)
    body:       Mapped[str]  = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, index=True)

    author: Mapped["User"] = relationship(back_populates="posts")
    tags:   Mapped[list["Tag"]] = relationship(secondary="post_tags", back_populates="posts")

    __table_args__ = (
        Index("ix_post_author_created", "author_id", "created_at"),
        UniqueConstraint("author_id", "title", name="uq_author_title"),
    )

class Tag(Base):
    __tablename__ = "tags"
    id:   Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    posts: Mapped[list["Post"]] = relationship(secondary="post_tags", back_populates="tags")

class PostTag(Base):
    __tablename__ = "post_tags"
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True)
    tag_id:  Mapped[int] = mapped_column(ForeignKey("tags.id",  ondelete="CASCADE"), primary_key=True)
```

#### 关系类型

| 关系 | 模型写法 |
|---|---|
| **one-to-many** | parent: `relationship(...)`；child: `ForeignKey + back_populates` |
| **many-to-one** | 上面的反面 |
| **many-to-many** | 中间表 + `secondary=` |
| **one-to-one** | ORM 侧用标量关系，数据库侧给外键加 UNIQUE 防止并发写入多行 |

上一课看一次查询要扫多少行。这里先固定每次查询都很快，换一个问题，打开一页究竟会发出多少次查询？ORM 把数据库记录映射成对象，读一个属性时可能顺便触发一条新查询。

让列表先只显示单号，记录查询条数。再在每行加上申请人的姓名。代码只改了一个模板字段，数据库实际多做了什么？

### 查询

```python
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload, joinedload

# 1. 主键拿对象
user = await session.get(User, user_id)

# 2. select where order limit
stmt = (select(Post)
        .where(Post.author_id == author_id)
        .order_by(Post.created_at.desc())
        .limit(20))
posts = (await session.execute(stmt)).scalars().all()

# 3. JOIN
stmt = (select(Post, User)
        .join(User, Post.author_id == User.id)
        .where(User.is_active == True))
rows = (await session.execute(stmt)).all()
for post, user in rows: ...

# 4. 聚合
stmt = select(func.count()).select_from(Post).where(Post.author_id == author_id)
total = (await session.execute(stmt)).scalar_one()

# 5. group by
stmt = (select(User.id, func.count(Post.id))
        .join(Post, isouter=True)
        .group_by(User.id))

# 6. 原生 SQL
from sqlalchemy import text
rows = await session.execute(text("SELECT * FROM users WHERE email = :e"), {"e": "a@x.com"})
```

<details>
<summary>按需展开 · Drizzle ORM（Node 现代选择）</summary>

```ts
import { drizzle } from "drizzle-orm/node-postgres";
import { pgTable, text, integer, timestamp } from "drizzle-orm/pg-core";

export const users = pgTable("users", {
  id: text("id").primaryKey(),
  email: text("email").notNull().unique(),
  createdAt: timestamp("created_at").defaultNow(),
});

const db = drizzle(pool);
const list = await db.select().from(users).where(eq(users.email, "a@x.com")).limit(10);
```

特点：TypeScript 一等公民、SQL-like API、零运行时反射、支持 edge runtime。

</details>

## 第 2 步 · 给延迟加载算一笔账

### 案例推演 · 先预测结果，再看演示

在循环外画一条列表查询，循环里每次访问懒加载关系再画一条。把十个申请人 ID 收集起来，一次用 IN 查询，第二排十条就合成了一条。

### N+1 问题诊断与解决

N+1 是查 20 个用户 1 次、循环里取 `u.posts` 各查 1 次共 21 条 SQL。`selectinload` 改用一条 `WHERE user_id IN (...)` 批量拉取，总共只发 2 条 SQL，最稳。`joinedload` 一条 JOIN 搞定但一对多会重复用户行，用集合时必须写 `session.scalars(stmt).unique()` 去重。排查时开 `echo=True` 直接数打印出的 SQL 条数最直观。

#### 从日志区分逐条查询和隐式加载

在同步 Session 中，若用默认的延迟加载查询 20 位用户，再逐人读取尚未加载的 posts 集合，可能出现 1 次列表查询加 20 次关系查询。在前文的 AsyncSession 中，直接读取尚未加载的 u.posts 可能因为隐式 I/O 抛出 MissingGreenlet。此时根本没有成功执行 21 次查询。

要在异步环境中稳定复现这个开销，先显式逐人查文章。下列函数都在同一轮事件循环内调用，分别使用新会话，预先导入 User、Post、select、selectinload 和 joinedload。

```python
async def per_user(session):
    users = (await session.scalars(select(User).order_by(User.id).limit(20))).all()
    counts = {}
    for u in users:
        rows = await session.scalars(select(Post).where(Post.author_id == u.id))
        counts[u.id] = len(rows.all())
    return counts

async def batch(session):
    stmt = select(User).order_by(User.id).limit(20).options(selectinload(User.posts))
    users = (await session.scalars(stmt)).all()
    return {u.id: len(u.posts) for u in users}

async def joined(session):
    stmt = select(User).order_by(User.id).limit(20).options(joinedload(User.posts))
    users = (await session.scalars(stmt)).unique().all()
    return {u.id: len(u.posts) for u in users}
```

准备 20 个测试账号，其中一位有三篇文章，一位没有文章。打开本地 SQL 日志，只统计 SELECT。固定数据时三个函数应给出相同结果。逐条查会发出 21 条，批量加载通常是 2 条，关联加载为 1 条。关联查询中三篇文章会让同一用户出现在三行，加载集合时需要 unique 合并同一主键的对象。用户很多时，批量加载可能把 IN 分成多批。

若页面只显示文章数，回到上一节第 5 个查询，用外连接加 COUNT(Post.id) 直接在数据库聚合，没必要传输全部文章。迁移到“工单和申请人”练习时，注意多张工单可能指向同一人，会话的身份映射可能减少实际查询次数。

延伸核对可看 [异步会话的隐式 I/O](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#preventing-implicit-io-when-using-asyncsession) 和 [关系预加载策略](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#joined-eager-loading)。

### 原理精讲 · ORM 与 N+1、事务 Outbox

- **N+1 问题**：查 1 次工单列表（100 条），循环里对每条工单单独查一次创建人姓名，总共 101 条 SQL。网络往返延迟 × 101 比 SQL 本身还贵。解法：SQLAlchemy 的 `selectinload`/`joinedload` 或手写 `JOIN`/`IN (...)` 批量预加载，并用 SQL 日志或测试断言查询次数。
- **事务内不做慢外部调用**：在数据库事务里同步调用大模型 20 秒，连接池连接会被占满，锁也一直不释放。把外部调用放在事务外，事务内只做校验与状态变更。
- **连接池大小与 Little's Law 联动**：连接池不是越大越好（超过数据库 CPU/IO 承载反而上下文切换更多），稳态下平均占用连接数约为每秒借用次数乘以平均持有秒数，即 `L = λW`。

把十张单改成同一位申请人，在新会话里重跑。若关系对应的对象已经在当前会话中，访问次数未必等于 SQL 次数。请以日志为准。

## 第 3 步 · 改成一次加载就结束了吗

申请人只有一个，处理记录却可能有一百条。直接连接会把工单字段重复传一百次。比较两种方案时，同时数往返次数、实际行数和返回的唯一单号。

### 连接池与读写分离

#### 先判断哪种读取允许稍旧的数据

用户提交后立刻跳转到详情页，此时只读副本可能还没收到最新提交。详情页优先走主库，允许短暂延迟的历史报表才走副本。先显式选择不同的会话工厂，读库账号也只授予必要的读取权限。

```python
write_engine = create_async_engine(DATABASE_URL_WRITE, pool_size=5, max_overflow=2)
read_engine = create_async_engine(DATABASE_URL_READ, pool_size=5, max_overflow=2)
WriteSession = async_sessionmaker(write_engine, expire_on_commit=False)
ReadSession = async_sessionmaker(read_engine, expire_on_commit=False)

async def profile(user_id, *, fresh=True):
    factory = WriteSession if fresh else ReadSession
    async with factory() as session:
        return await session.scalar(select(User.username).where(User.id == user_id))
```

一个引擎进程内的连接池在此配置下最多允许同时借出 7 个连接。四个进程各自创建这一对引擎，理论上最多向主库和只读库各借出 28 个连接。还要乘以副本数量，给运维和其他服务留出预算。连接池按需创建连接，不会在启动时自动建立所有连接。

`pool_pre_ping=True` 在借出时检查连接，无法保护已经进行到一半的事务。`pool_recycle=1800` 表示超过这个年龄的连接在下一次借出时更换。事务进行中断开，要先核对提交结果，再决定是否可以安全重试。

## 第 4 步 · 要把新字段加到这些工单上

### Alembic 迁移

```bash
alembic init -t async alembic
```

以上使用 [Alembic 异步模板](https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic)。只在新的练习项目初始化一次。配置测试库的 `sqlalchemy.url`，在 env.py 中导入模型及 Base，设置 `target_metadata = Base.metadata`。先审阅生成的 upgrade 和 downgrade，再在可重置的练习库演练。

#### 自动生成

```bash
alembic revision --autogenerate -m "create users and posts"
alembic upgrade head
alembic current
# 仅限可重置的练习库，验证回退后重新升级
alembic downgrade -1
alembic upgrade head
alembic history
```

**重要**：autogenerate **不是万能**：
- 改列类型：可能漏，要手工补
- 列改名：会被识别成 drop + add，**数据会丢**！手动改成 `op.alter_column(...)`
- 自定义类型 / 枚举：要手工处理

#### 数据迁移

给已有数据的表加“必填列”不能一步 `nullable=False`——因为老行的这一列全是 NULL，直接加非空约束立刻报 `NotNullViolation`。所以拆成标准三步：先加可空列（PG 只改元数据不动全表，极快）；再 `UPDATE` 用旧字段 `username` 回填；最后 `alter_column` 收紧为非空。提醒：几百万行大表的整表 UPDATE 会长时间锁行撑大事务日志，大表要分批回填（比如每批 1 万行）。

```python
def upgrade():
    op.add_column("users", sa.Column("display_name", sa.String(50)))
    # 数据迁移
    op.execute("UPDATE users SET display_name = username")
    op.alter_column("users", "display_name", nullable=False)
```

### 原理推演 · 为什么一次增加必填列会影响旧实例？

旧代码插入工单时不会写新列。若直接加一个没有默认值的非空列，旧数据或旧写入就可能失败。先允许列为空，让新版本开始写入，分批补齐旧行，再等旧写入者退出并验证没有空值，最后收紧约束。回滚应用前也要检查旧代码是否还写得进去。

在迁移测试里保留一条由旧程序写入的工单。新程序读得出它，旧程序在过渡期也写得进，才算完成双向验证。

### 本课实战：用 SQLAlchemy 2.0 + Alembic 重写 Conduit 模型层

W3 的 Conduit（你已经用裸 SQL 或 Tortoise 写过）改造成 SQLAlchemy 2.0：

1. 模型：`User / Article / Comment / Tag / Follow / Favorite`
2. Alembic 初始迁移 + 一次"加列"迁移演示
3. 接口实现注意 N+1：列表接口加 `selectinload(Article.author).selectinload(...)`
4. 用 pytest + httpx 跑通现有测试套件
5. 用 `echo=True` 抓出每个接口实际 SQL，写一份"SQL 审计报告"附在 README

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 原理配套实验 · 动手实验

`examples/principles_lab.py` 提供了不依赖数据库的 `IdempotentStore`（原子“按键查重 + 冲突检测 + 原子写结果”）和 `OptimisticRecord`（版本号 CAS），并有 50 个线程用 `threading.Barrier(50)` 对齐后并发提交同一 key 的测试 `tests/test_principles_lab.py`（`test_idempotent_store_50_threads_once`）。学完它们后，把同样思路改写成 PostgreSQL SQL：

```sql
-- 幂等落库模式：先插入唯一键，冲突时查回原结果并核对参数哈希
INSERT INTO idempotency_keys (tenant_id, request_id, payload_hash, response_json)
VALUES ($1, $2, $3, $4)
ON CONFLICT (tenant_id, request_id) DO NOTHING;
```

注意：在同一事务里 `INSERT ... ON CONFLICT DO NOTHING` 后紧接着同一条语句内读取不到刚冲突的已有行吗？在 PG 的 READ COMMITTED 下用**后续新的 SQL 语句**查回冲突行，并比对 `payload_hash`——相同返回首次结果，不同抛 409。

<details>
<summary>速查 · ORM 对比表（用到再查）</summary>

| 工具 | 语言 | 特点 |
|---|---|---|
| **SQLAlchemy 2.0** | Python | 业界天花板，复杂查询表达力强 |
| **Django ORM** | Python | 跟 Django 强绑定，写 web 极快 |
| **Tortoise / SQLModel** | Python | 轻量，async 友好，复杂查询弱 |
| **Prisma** | TS | schema → 自动生成类型 + client，DX 高 |
| **Drizzle** | TS | SQL-like，性能好，无运行时反射 |
| **TypeORM** | TS | 老牌，问题不少 |
| **GORM** | Go | 生态最全 |
| **sqlx / sqlc** | Go/Rust | 写 SQL + 生成类型，反 ORM 派 |

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · N+1 是怎么发生的**

说出至少两种预加载方式，以及怎么在测试里断言 SQL 次数不随行数增长。

**自测 2 · 改了模型为什么数据库没变**

新增一个非空列时，为什么需要默认值或分步迁移？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. N+1 是怎么发生的**

- 直觉：查列表 1 条 SQL，循环里访问每行的关联属性又各发 1 条，共 N+1 条；用预加载（selectinload、joinedload）合并。
- 卡点：功能正确但没人数 SQL 条数；异步 ORM 里懒加载还会直接报错。

**2. 改了模型为什么数据库没变**

- 直觉：Python 类只是映射描述，数据库 schema 不会自动跟着改；要生成并执行迁移脚本，且迁移要有回滚路径。
- 卡点：开发时用 create_all 建表，生产改字段却没迁移；迁移脚本进了版本库才可复现。

</details>

**原理闭卷自测 · SQL、B+ 树索引、事务隔离与 MVCC**

1. 为什么“先 `SELECT` 查幂等键是否存在，不存在再 `INSERT`”挡不住 20 个并发请求？正确方案是什么？
2. 联合索引 `(tenant_id, status, created_at)` 为什么对 `WHERE tenant_id=? AND created_at>?` 的 `created_at` 范围定位不如 `(tenant_id, created_at)`？
3. 两个医生并发请假为什么都能成功？这属于脏读吗？用哪种手段防最干净？
4. MVCC 下普通 `SELECT` 为什么通常不被写事务阻塞？旧版本元组谁来清理？
5. 为什么在数据库事务里调用耗时 20 秒的 LLM API 是反模式？

<details>
<summary>展开核对 · SQL、B+ 树索引、事务隔离与 MVCC 自测参考答案</summary>

1. 检查和插入不是原子操作，两个事务会同时读到“不存在”。用数据库唯一约束 + `INSERT ... ON CONFLICT`（或插入唯一幂等表捕获冲突后查回），并用 payload 哈希识别“同键不同参”的误用。
2. B+ 树字典序排序下，`created_at` 只在每个固定 `status` 分段内有序；中间隔了未限定的 `status` 就无法形成一个全局连续区间，扫描跨度变大。若查询模式主要是“某租户最近 N 天工单”，`(tenant_id, created_at)` 更贴合。
3. 写偏斜。不是脏读（读的都是已提交快照），各自局部条件成立但合并破坏全局约束。用同一聚合根行加锁（`SELECT ... FOR UPDATE` 锁值班表行）或 SERIALIZABLE，或显式设计唯一约束。
4. 读事务读自己的快照可见版本，写事务修改生成新版本并持行锁到提交；互不覆盖旧版本。旧版本由 autovacuum 在没有活跃快照引用后回收（长事务会拖住回收造成表膨胀）。
5. 长事务长期占用连接池连接（连接耗尽），持有未提交锁阻塞其他请求，且外部 API 失败与 DB 回滚无法天然统一成原子操作。外部调用应在事务外完成，DB 事务只包住原子状态变更。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- ORM 把表映射为对象，但**不能替代理解 SQL**：懒加载会导致 N+1 查询（循环里逐条查关联），用预加载/`selectinload` 或手写 JOIN 解决；复杂报表与批量更新用原生 SQL/查询构建器更清晰。
- 迁移是 schema 的版本控制：每次变更一个迁移文件、可前滚可回滚、先在开发/测试库验证；生产大表加索引用并发建索引（`CREATE INDEX CONCURRENTLY`），加非空列先给默认值或分步迁移，避免长锁表。
- 事务边界放在服务层用例上而不是每个 Repository 方法上：一个业务操作（建工单 + 写 outbox + 扣配额）在同一事务内提交；事务里绝不调用慢的模型/外部 HTTP。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**Checklist**

- [ ] 用 `Mapped[]` 写得出 4 种关系
- [ ] 知道 selectinload vs joinedload 何时选哪个
- [ ] N+1 问题能现场演示并修复
- [ ] Alembic 自动迁移用过、改名场景手动改过
- [ ] 连接池 4 个参数知道怎么调
- [ ] Conduit 模型层用 ORM 重写跑通

</details>

## 本课验收

先查十张工单，再逐张加载申请人，记录 SQL 数量。改为一次关联或一次批量加载，核对返回的工单编号集合不变。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

在新会话里比较 SQL 日志。这个例子中懒加载通常为 11 条，批量加载为 2 条，关联加载可为 1 条。再比较工单 ID 和申请人姓名。多人复用同一申请人时，缓存会让第一次的数量变少。

</details>

---

原作者 Karovia · [W04-ORM与迁移](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W04-ORM%E4%B8%8E%E8%BF%81%E7%A7%BB.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./18-索引、事务、锁与MVCC.md)　·　[主线目录](./index.md)　·　[下一课 · 20 FastAPI入门 →](./20-FastAPI入门.md)
