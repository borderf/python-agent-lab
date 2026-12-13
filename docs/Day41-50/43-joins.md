# 第 43 课　主键、外键与多表连接

主键用来唯一标识一行，外键表示记录之间的引用。把一个人的多次报名拼在一个单元格里，删除一条或核对重复都会很麻烦。关系模型通常用关联表表示多对多关系。以下实验在仓库根目录运行。

## 从两条业务规则画图

```text
events                         bookings
id    title       capacity     event_id    visitor
blue  蓝晒工作坊       1         blue        A
bird  河岸观鸟         2         bird        A
draw  室内速写         3         bird        B
```

A、B 只是纸上代号。报名表的一行代表一人和一场活动的关系。event_id 引用活动的主键，称为外键。把 event_id 和 visitor 组合成主键，就允许 A 报两场，同时拒绝两条完全相同的 blue、A。

打开 `weekend/store.py` 的 prepare。它先解析 `catalog.json`，再建两张表。关联部分如下。

```sql
CREATE TABLE IF NOT EXISTS bookings (
    event_id TEXT NOT NULL REFERENCES events(id),
    visitor TEXT NOT NULL,
    PRIMARY KEY(event_id, visitor)
);
```

每次 connect 都执行 `PRAGMA foreign_keys = ON`。启动时插入清单用 `ON CONFLICT(id) DO NOTHING`，已有记录会被跳过，避免重启覆盖编辑过的内容。已有表也不会因为改了 CREATE 语句自动增加列，正式项目变更结构需要专门的迁移脚本。

## 从一场活动到多条报名，再回到一行结果

先把 **JOIN（连接）** 和 **GROUP BY（分组）** 两步分开看。连接按相同的活动编号把两张表的信息拼到一起。下面是按本课纸上数据做左连接、还没分组时的样子。

| 活动编号 | 容量 | 对应报名人 |
| --- | ---: | --- |
| bird | 2 | A |
| bird | 2 | B |
| blue | 1 | A |
| draw | 3 | 空缺 |

第一行和第二行说的是同一场观鸟。**一行代表什么**已经从“一场活动”变成“这场活动和一条匹配的报名”。左连接还为没有报名的活动保留一行。按编号分组后，再对每组数报名人，才能恢复到每场活动一行。

**把上表容量一列相加得到 8，为什么实际只有 6 个名额？**

观鸟的容量 2 跟着两条报名出现了两次。它是活动的属性，算总容量时每场只能取一次。直接从活动表相加得到 `2 + 1 + 3 = 6`。计算前先说清楚每一行代表什么，能避免重复统计。

## 先把行拼起来，再数

```sql
SELECT e.id, e.capacity - COUNT(b.visitor) AS seats,
       COALESCE(MAX(b.visitor = ?), 0) AS mine
FROM events AS e LEFT JOIN bookings AS b ON b.event_id = e.id
GROUP BY e.id ORDER BY e.id
```

e 和 b 是两个短名。LEFT JOIN 保留左边每场活动。bird 找到两条报名，就被展开为两行。draw 一条都没有，右侧补 NULL 表示空缺。COUNT(b.visitor) 忽略空缺，因此 draw 仍有三席。COUNT(*) 却会把占位的那一行也算进去。

把当前访客 A 作为参数。SQLite 中每次相等比较得到 1、0 或 NULL。MAX 只要遇到一次 1 就返回 1。整组都为空时，COALESCE 用 0 代替。最后 Python 把 mine 转成布尔值。

## 亲手造出纸上的数据

在仓库根目录创建 `table_lab.py`。临时目录退出后自动清理。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from weekend import store

with TemporaryDirectory() as folder:
    path = Path(folder) / "demo.db"
    store.prepare(path)
    for event_id, who in [("blue", "A"), ("bird", "A"), ("bird", "B")]:
        store.reserve(path, event_id, who)
    for row in store.events(path, "A"):
        print(row["id"], row["seats"], row["mine"])
```

运行后依次是 bird 0 True、blue 0 True、draw 3 False。活动的容量没有被改过，余位是从报名实时推导的，省去了同步维护两份数字的麻烦。

## 练习

把最后查询里的 A 改为 B。若希望展示所有尚有空位的活动，保留左连接后还能加什么条件？

<details>
<summary>参考解答</summary>

B 的三行 mine 分别是 True、False、False，余位都不变。在 GROUP BY 之后、ORDER BY 之前加入 `HAVING COUNT(b.visitor) < e.capacity` 就只剩 draw。WHERE 在分组前过滤原始行，HAVING 在分组后才有整组的计数可用。

</details>
