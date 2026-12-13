# 第 41 课　关系数据库与 SQL 基本操作

关系数据库用表组织数据。行表示一条记录，列表示一个属性。表的结构规定列名、数据类型和约束。SQL 是操作关系数据库的语言。本单元用 Python 自带的 SQLite，示例中的占位符和自增写法要按数据库方言区分。

| 类别 | 常用语句 | 用途 |
| --- | --- | --- |
| 结构定义 | CREATE、ALTER、DROP | 定义和调整表 |
| 数据修改 | INSERT、UPDATE、DELETE | 增加、修改或删除行 |
| 数据查询 | SELECT | 选择、连接和汇总记录 |
| 事务控制 | BEGIN、COMMIT、ROLLBACK | 确定一组变更的边界 |

## Python、SQL 和 SQLite 怎么配合

把这三个名字放到同一次操作里读。你在 **Python** 中组织步骤，把一段用 **SQL** 写成的要求交给 **SQLite** 这个数据库引擎执行。SQLite 找出结果，再由 Python 打印。SQL 是描述数据操作的语言，SQLite 是能理解这种语言的软件。

**连接**是程序和数据库打交道的通道。下面代码里的 `db` 保存连接，`db.execute(...)` 把一条语句交给它。读到双引号时留意一下，`"SELECT title FROM events"` 对 Python 来说只是一段文字，交给数据库执行后才会变成一次查询。

**为什么 Python 变量叫 db，查询里写的却是 events？**

db 指向连接，events 是数据库里一张表的名字。一个连接能操作多张表。把 Python 变量一致地改名为 connection，不需要跟着把 SQL 里的表名改掉。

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
<summary>参考解答</summary>

```python
sql = "SELECT price, COUNT(*) FROM events GROUP BY price ORDER BY price"
print(db.execute(sql).fetchall())
```

修改前是 `[(0, 2), (39, 1)]`，修改后是 `[(0, 1), (29, 1)]`。GROUP BY 把同价的记录聚成一组，COUNT 对每组计数。写入负价格会触发 sqlite3.IntegrityError。接口检查可以及时提示，表约束还能防止其他脚本误写。

</details>
