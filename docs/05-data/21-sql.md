# 21　在一次性数据库里学会增删改查

活动清单可以放 JSON 里。多人报名要查重、按活动统计、删除某个人的记录，整个文件读出来再重写就难以管理。关系数据库把数据组织为表，每行代表一条记录，每列代表一个属性。我们先在内存里试，不碰项目里的报名。

## 建表和插入

在自己的练习目录新建 `sql_lab.py`。SQLite 已经可以通过 Python 标准库 sqlite3 使用。把本课代码按顺序放在同一个文件里。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("""
    CREATE TABLE events (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        price INTEGER NOT NULL CHECK(price >= 0)
    )
""")
db.executemany("INSERT INTO events VALUES (?, ?, ?)", [
    ("bird", "河岸观鸟", 0),
    ("blue", "蓝晒工作坊", 39),
    ("draw", "室内速写", 0),
])
db.commit()
```

CREATE TABLE 描述表结构。PRIMARY KEY 使不同活动的 id 不能重复。NOT NULL 拒绝缺失值，CHECK 要求价格非负。executemany 把一组参数逐行交给相同的 SQL。commit 确认这一批修改。内存库关闭后内容消失，因此可以放心反复从头运行。

## 提问、筛选、排序

```python
limit = 39
cursor = db.execute("""
    SELECT title, price FROM events
    WHERE price <= ?
    ORDER BY price ASC, id ASC
""", (limit,))
print(cursor.fetchall())
```

把它读作“从 events 里，挑价格不超过预算的行，按价格从低到高排，同价再按 id 排，给我标题和价格”。fetchall 取回所有结果。预期先观鸟、再速写、最后蓝晒。把 limit 调成 0 只会返回前两条。

问号留给数据，参数和 SQL 分开传入，名字里即使含引号也能按普通文字处理。`(limit,)` 是只有一个元素的元组，漏掉逗号就成了普通整数。参数不能用来替换表名和列名。

## 修改之前先对照范围

```python
print(db.execute("SELECT * FROM events WHERE id = ?", ("blue",)).fetchone())
with db:
    changed = db.execute("UPDATE events SET price = ? WHERE id = ?", (29, "blue"))
    print("修改行数", changed.rowcount)
    db.execute("DELETE FROM events WHERE id = ?", ("bird",))
print(db.execute("SELECT COUNT(*), SUM(price) FROM events").fetchone())
db.close()
```

应看到修改 1 行，最终统计为 `(2, 29)`。UPDATE 和 DELETE 漏掉 WHERE 会作用于整张表。先用同样条件 SELECT，确认只选中了目标，再执行修改。with db 正常结束会提交已经开启的事务，异常退出时回滚。它不会自动关闭连接，最后仍调用 close。

## 练习

在 db.close 之前查询不同价格各有几场活动。分别放到修改前、修改后执行，写下两次结果。再尝试把价格设为 -1，记录异常类型。

<details>
<summary>做完再看参考解法</summary>

```python
sql = "SELECT price, COUNT(*) FROM events GROUP BY price ORDER BY price"
print(db.execute(sql).fetchall())
```

修改前是 `[(0, 2), (39, 1)]`，修改后是 `[(0, 1), (29, 1)]`。GROUP BY 把同价的记录聚成一组，COUNT 对每组计数。写入负价格会触发 sqlite3.IntegrityError。接口检查可以及时提示，表约束还能防止其他脚本误写。

</details>
