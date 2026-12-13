# 第 54 课　资源接口、分页与数据访问

一个 Web 接口需要约定资源标识、方法、输入、成功结果和失败结果。REST 风格接口通常以名词表示资源，用 HTTP 方法表达操作。

| 请求 | 对象 | 一种成功结果 |
| --- | --- | --- |
| GET /books | 集合 | 返回列表 |
| POST /books | 新资源 | 201 与新编号 |
| GET /books/7 | 单个资源 | 编号 7 的详情 |
| PUT /books/7 | 指定资源 | 按给定表示完整更新 |
| PATCH /books/7 | 指定资源 | 更新指定字段 |
| DELETE /books/7 | 指定资源 | 204，无正文 |

## 分页实现

在仓库根目录新建 `books_api.py`。接口按最高价过滤，按编号排序，再取指定页。

```python
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

app = FastAPI()
books = [{"id": i, "price": i * 5} for i in range(1, 8)]

@app.get("/books")
def listing(page: int = Query(1, ge=1), size: int = Query(3, ge=1, le=50),
            ceiling: int | None = Query(None, ge=0)):
    matched = [b for b in books if ceiling is None or b["price"] <= ceiling]
    matched.sort(key=lambda b: b["id"])
    start = (page - 1) * size
    return {"total": len(matched), "items": matched[start:start + size]}

with TestClient(app) as client:
    print(client.get("/books?page=2&ceiling=25").json())
```

有五本满足条件，第二页返回编号 4 和 5。total 表示过滤后的全部数量。先切片再过滤就会漏掉符合条件的记录。若数据在翻页间变化，前面插入一条记录会改变后页偏移。连续读取按递增编号排列的记录时，可以把最后一个 id 交给下一页。

## 数据访问与 ORM

实际业务可把上面的筛选转为 `SELECT id, price FROM books WHERE price <= ? ORDER BY id LIMIT ? OFFSET ?`，避免先加载全表。对象关系映射（ORM）用类、对象和属性来表达表、记录与字段，最终仍需数据库执行查询。

假设先取 20 本书，再为每本各查作者，可能产生 21 次查询，这类问题称为 N+1。用一次连接查询取得作者，或者一次性批量读取有关作者，再观察实际查询次数。

## 在终端数一数 SQL 语句

下面直接使用 SQLite 观察访问次数。数据只有三本书，其中两本属于同一位作者。准备好表之后再开始记录语句，避免把建表也算入查询次数。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE author(id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE book(id INTEGER PRIMARY KEY, author_id INTEGER);
INSERT INTO author VALUES (1,'林'), (2,'唐');
INSERT INTO book VALUES (10,1), (11,2), (12,1);
""")
calls = []
db.set_trace_callback(calls.append)
rows = db.execute("SELECT id, author_id FROM book ORDER BY id").fetchall()
names = []
for book_id, author_id in rows:
    sql = "SELECT name FROM author WHERE id = ?"
    names.append((book_id, db.execute(sql, (author_id,)).fetchone()[0]))
print(len(calls), names)
calls.clear()
joined = db.execute("""
    SELECT b.id, a.name FROM book b
    JOIN author a ON a.id = b.author_id ORDER BY b.id
""").fetchall()
print(len(calls), joined)
assert names == joined
db.close()
```

同样得到 10、11、12 三个编号以及林、唐、林，第一次执行四条语句，第二次只执行一条。如果作者不存在，内连接会丢掉对应的书。要保留全部书，改用 LEFT JOIN 并规定作者为空时如何展示。比较性能前要先保证两种写法返回同样的业务结果。

## 练习

为本例加三条测试，检查页码 0、超出末页、价格上限 0。哪些响应应该拒绝，哪些应该返回空列表？

<details>
<summary>参考解答</summary>

页码 0 违反参数范围，返回 422。`page=8` 合法但超出末页，items 为空，total 为 7。`ceiling=0` 合法但没有免费书，items 为空，total 为 0。

</details>
