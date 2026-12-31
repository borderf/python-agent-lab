# 第 06 章 · 第 04 周 · ORM 与迁移

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W04-ORM%E4%B8%8E%E8%BF%81%E7%A7%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[后端　从 FastAPI 到可重试的工单事务](../../practice/backend.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 45 分钟 · 先修：[05　SQL、B+ 树索引、事务隔离与 MVCC](../../foundations/05-sql-index-mvcc.md) · [原课 06 W02](W02-%E7%B4%A2%E5%BC%95%E4%BA%8B%E5%8A%A1%E9%94%81.md)

**核心原理（先懂再写）**
- ORM 把表映射为对象，但**不能替代理解 SQL**：懒加载会导致 N+1 查询（循环里逐条查关联），用预加载/`selectinload` 或手写 JOIN 解决；复杂报表与批量更新用原生 SQL/查询构建器更清晰。
- 迁移是 schema 的版本控制：每次变更一个迁移文件、可前滚可回滚、先在开发/测试库验证；生产大表加索引用并发建索引（`CREATE INDEX CONCURRENTLY`），加非空列先给默认值或分步迁移，避免长锁表。
- 事务边界放在服务层用例上而不是每个 Repository 方法上：一个业务操作（建工单 + 写 outbox + 扣配额）在同一事务内提交；事务里绝不调用慢的模型/外部 HTTP。

**最小动手验收**
- 给工单表写一个迁移（新增 `idempotency_key` 列 + 唯一约束），并写迁移回滚验证。
- 写一个会触发 N+1 的查询并用预加载/JOIN 改写，用 SQL 日志确认查询次数从 N+1 降到 2。

**主线下一步**：[原课 06 W05](W05-%E5%90%91%E9%87%8F%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%85%A8%E6%96%87%E6%90%9C%E7%B4%A2.md) · [09　向量检索、BM25、ANN/HNSW 与重排](../../foundations/09-embedding-bm25-ann-rerank.md) —— 进入向量数据库与全文搜索（配合原理 09）
:::

## 一、ORM 是什么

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

---

## 二、SQLAlchemy 2.0 新风格

SQLAlchemy 2.0 推荐用 `select()` 构造查询，用 `Mapped[T]` 表达属性类型。旧项目里的 `Query` 仍作为兼容接口保留。下面使用异步驱动，含 await 的独立语句都放在异步函数内执行。

### 安装

```bash
pip install "sqlalchemy[asyncio]>=2.0" asyncpg alembic
```

### Engine + Session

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

### 模型定义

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

### 关系类型

| 关系 | 模型写法 |
|---|---|
| **one-to-many** | parent: `relationship(...)`；child: `ForeignKey + back_populates` |
| **many-to-one** | 上面的反面 |
| **many-to-many** | 中间表 + `secondary=` |
| **one-to-one** | ORM 侧用标量关系，数据库侧给外键加 UNIQUE 防止并发写入多行 |

---

## 三、查询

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

---

## 四、N+1 问题诊断与解决

### 从日志区分逐条查询和隐式加载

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

---

## 五、Alembic 迁移

```bash
alembic init -t async alembic
```

以上使用 [Alembic 异步模板](https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic)。只在新的练习项目初始化一次。配置测试库的 `sqlalchemy.url`，在 env.py 中导入模型及 Base，设置 `target_metadata = Base.metadata`。先审阅生成的 upgrade 和 downgrade，再在可重置的练习库演练。

### 自动生成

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

### 数据迁移

```python
def upgrade():
    op.add_column("users", sa.Column("display_name", sa.String(50)))
    # 数据迁移
    op.execute("UPDATE users SET display_name = username")
    op.alter_column("users", "display_name", nullable=False)
```

---

## 六、连接池与读写分离

### 先判断哪种读取允许稍旧的数据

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

---

## 七、Drizzle ORM（Node 现代选择）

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

---

## 八、ORM 对比表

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

---

## 九、本周实战：用 SQLAlchemy 2.0 + Alembic 重写 Conduit 模型层

W3 的 Conduit（你已经用裸 SQL 或 Tortoise 写过）改造成 SQLAlchemy 2.0：

1. 模型：`User / Article / Comment / Tag / Follow / Favorite`
2. Alembic 初始迁移 + 一次"加列"迁移演示
3. 接口实现注意 N+1：列表接口加 `selectinload(Article.author).selectinload(...)`
4. 用 pytest + httpx 跑通现有测试套件
5. 用 `echo=True` 抓出每个接口实际 SQL，写一份"SQL 审计报告"附在 README

---

## 十、Checklist

- [ ] 用 `Mapped[]` 写得出 4 种关系
- [ ] 知道 selectinload vs joinedload 何时选哪个
- [ ] N+1 问题能现场演示并修复
- [ ] Alembic 自动迁移用过、改名场景手动改过
- [ ] 连接池 4 个参数知道怎么调
- [ ] Conduit 模型层用 ORM 重写跑通

下一周走出关系型，进入**向量与全文搜索**——AI 时代的检索基础。
