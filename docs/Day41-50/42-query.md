# 第 42 课　条件查询、聚合与子查询

查询的基本形式是 `SELECT 列 FROM 表 WHERE 条件`。书写时先写需要的列，理解时先看数据从哪来、筛选了哪些行。

## 示例数据

本课使用下面的内存数据库。把后续 SQL 放进 `query("""这里替换成查询语句""")` 即可运行。所有查询共用这一份数据。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE score(id INTEGER PRIMARY KEY, team TEXT, points INTEGER)")
db.executemany("INSERT INTO score VALUES(?, ?, ?)",
               [(1, "A", 90), (2, "A", 70), (3, "B", 100), (4, "B", None)])

def query(sql):
    print(db.execute(sql).fetchall())

query("SELECT * FROM score ORDER BY id")
```

## 条件与排序

```sql
SELECT id, points FROM score
WHERE team IN ('A', 'B') AND points BETWEEN 70 AND 90
ORDER BY points DESC, id ASC LIMIT 2
```

结果为 `[(1, 90), (2, 70)]`。BETWEEN 包含两端。IN 表示属于给定集合。LIKE 用于字符串模式，百分号表示任意长度，下划线表示单个字符。多行分数相同时追加唯一编号排序，才能稳定翻页。

SQL 中的 NULL 表示缺失或未知。`points = NULL` 得不到真值，要用 `points IS NULL`，第四行会被选中。将该行排除和当成零分计算，含义不同。

## 分组与分组后过滤

```sql
SELECT team, COUNT(*) AS total, COUNT(points) AS valid, AVG(points) AS mean_score
FROM score
GROUP BY team
HAVING COUNT(points) >= 1
ORDER BY team
```

结果 A 为 2、2、80.0，B 为 2、1、100.0。COUNT(*) 数行，COUNT(points) 只数非空值。WHERE 先筛记录，HAVING 在分组后筛选组。若业务规定缺考算零分，可用 `AVG(COALESCE(points, 0))`，B 就变成 50.0。

## 子查询

```sql
SELECT id FROM score
WHERE points > (SELECT AVG(points) FROM score)
ORDER BY id
```

括号里先算出三个有效分数的均值，约 86.67。外层返回 1 和 3。若想得到所有不同的组名，使用 `SELECT DISTINCT team FROM score`。

## 练习

找出至少有两名成员且有效成绩均值不低于 85 的组。再改成至少两人有成绩，比较结果。

<details>
<summary>参考解答</summary>

第一次写 `SELECT team FROM score GROUP BY team HAVING COUNT(*) >= 2 AND AVG(points) >= 85`，得到 B。将 COUNT(*) 改成 COUNT(points)，没有任何一组符合要求。

</details>
