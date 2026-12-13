---
courseOwned: true
---

# Day52 · SQL 单表查询

<!-- course-reading -->

### 怎样从三行成绩中挑出及格的人？

字典和列表能表示一张成绩单。换成数据库以后，可以直接告诉它要哪些记录、需要哪些列、怎样排序。表达这些要求的语言叫 SQL。我们先用 Python 自带的 SQLite，整个例子只需要一个文件。

### 创建一张表

把下面的代码保存成 `grades.py`，后面的几段依次写在同一个文件里。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE grades (id INTEGER PRIMARY KEY, name TEXT, points INTEGER)")
rows = [(1, "小林", 82), (2, "小周", 56), (3, "小陈", 90)]
db.executemany("INSERT INTO grades VALUES (?, ?, ?)", rows)
print(db.execute("SELECT * FROM grades ORDER BY id").fetchall())
```

`:memory:` 表示只在内存中建库。`grades` 是表名，每名同学占一行，每一列有自己的名字。`PRIMARY KEY` 表示主键，两名同学不能使用同一个编号。`executemany` 依次把元组里的值填到三个问号的位置。

`SELECT` 后的星号表示取所有列。`fetchall()` 把查询结果读成一份列表。最后的 `ORDER BY id` 指定按编号排列，若省略它，不要依赖返回顺序。

### 只取需要的列和行

```python
sql = "SELECT name, points FROM grades WHERE points >= ? ORDER BY points DESC, id"
print(db.execute(sql, (60,)).fetchall())
```

先从 `grades` 取记录，`WHERE` 留下至少 60 分的人，`SELECT` 只显示姓名和分数。`DESC` 指定分数从高到低，遇到同分按编号排。结果是 `[('小陈', 90), ('小林', 82)]`。参数只有一个，也要写成单元素元组 `(60,)`。

### 一组只要一行结果

```python
sql = "SELECT points >= 60, COUNT(*), AVG(points) FROM grades GROUP BY points >= 60 ORDER BY 1"
print(db.execute(sql).fetchall())
```

在 SQLite 里，第一个表达式不成立时得到 0，成立时得到 1。`GROUP BY` 用这个结果分成两组。`COUNT(*)` 统计每组行数，`AVG` 计算平均分。`ORDER BY 1` 按结果的第一列排序。结果为 `[(0, 1, 56.0), (1, 2, 86.0)]`。

### 分组以后再筛选

继续给 `grades.py` 加入下面几行。

```python
sql = """
SELECT points >= 60 AS passed, COUNT(*), SUM(points)
FROM grades
GROUP BY points >= 60
HAVING COUNT(*) >= 2
"""
print(db.execute(sql).fetchall())
```

结果是 `[(1, 2, 172)]`。先按是否及格分组，未及格组只有一人，于是被 `HAVING` 排除。`WHERE` 在分组前决定哪些原始记录参与计算，`HAVING` 在分组后筛选整组。假如把需求改成“只看 80 分以上同学的平均分”，应该把针对个人的条件写进 `WHERE`。

### 修改一行，再查一次

```python
db.execute("UPDATE grades SET points = ? WHERE id = ?", (60, 2))
print(db.execute("SELECT COUNT(*) FROM grades WHERE points >= 60").fetchone())
db.close()
```

输出 `(3,)`。更新前先用同样的 `WHERE` 做查询，确认选中的正是想改的行。省略条件会影响全表。下一课加入没有参加考试的学生，再看为什么需要把名册和成绩分开保存。

### 为什么使用参数

把值交给数据库驱动单独绑定，文字里的引号就不会被误解成 SQL 语句的一部分。参数适合传分数和姓名。列名、排序方式这样的结构应由程序从预先允许的选项中挑选。

### 课后练习

**试一试**　如果要找最高分的两名同学，应该先取两条记录再排序吗？

<details class="course-answer">
<summary>核对思路</summary>

先在全表按成绩降序排列，再用 `LIMIT 2` 取两条。若先挑两人，可能一开始就跳过了最高分。

</details>

**独立练习**

在关闭连接前，新增一名得 90 分的同学，用分数降序、编号升序排出前两名。再把及格线改成 85，核对姓名、人数和平均分。

<!-- /course-reading -->
