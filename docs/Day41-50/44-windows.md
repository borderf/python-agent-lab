# 第 44 课　窗口函数、视图与索引

普通聚合把每组压成一行。若要在每一行上同时显示个人分数和全组平均分，可以使用窗口函数。窗口提供计算范围，保留原始行的粒度。

## 三种排名

使用第 42 课的初始化代码，再追加一条 A 组 90 分的数据。

```python
db.execute("INSERT INTO score VALUES (5, 'A', 90)")
query("""
SELECT id, points,
       ROW_NUMBER() OVER (ORDER BY points DESC, id),
       RANK() OVER (ORDER BY points DESC),
       DENSE_RANK() OVER (ORDER BY points DESC)
FROM score WHERE points IS NOT NULL ORDER BY points DESC, id
""")
```

| 编号 | 分数 | 行号 | 有空位的排名 | 连续排名 |
| --- | ---: | ---: | ---: | ---: |
| 3 | 100 | 1 | 1 | 1 |
| 1 | 90 | 2 | 2 | 2 |
| 5 | 90 | 3 | 2 | 2 |
| 2 | 70 | 4 | 4 | 3 |

ROW_NUMBER 每行一个序号。RANK 让相同分数并列，下一名跳过已占位置。DENSE_RANK 只计算有多少种更高分数。若把 id 也放入排名函数的排序项，就会打破同分关系。

## 分区与视图

```python
db.execute("CREATE VIEW valid AS SELECT * FROM score WHERE points IS NOT NULL")
query("SELECT id, points, AVG(points) OVER (PARTITION BY team) FROM valid ORDER BY id")
```

视图为一段查询命名。这种普通视图查询时读取基础表。PARTITION BY 把计算限制在同一组内，A 组的三行都能看到约 83.33 的组均值。

## 查询计划与索引

```python
plan = "EXPLAIN QUERY PLAN SELECT points FROM score WHERE team='A' ORDER BY points"
query(plan)
db.execute("CREATE INDEX idx_score ON score(team, points)")
query(plan)
```

复合索引先按 team 排列，同一组内再按 points 排列。比较输出中是否由 SCAN 变为 SEARCH、是否还要额外排序。实际计划可能随表规模与统计信息变化。建索引要占用存储空间，写入时也要更新，不能只为每个字段机械地建一份。

## 练习

查各组最高分的全部记录。若两人并列，必须都保留。

<details>
<summary>参考解答</summary>

```sql
SELECT id, team, points FROM (
  SELECT id, team, points,
         RANK() OVER (PARTITION BY team ORDER BY points DESC) AS pos
  FROM valid
) WHERE pos = 1 ORDER BY id
```

得到编号 1、3、5。先在内部查询计算名次，再在外层按名次过滤。

</details>
