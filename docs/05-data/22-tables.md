# 22　用两张表回答还剩几席

把每个人的名字拼成逗号分隔的字符串塞在活动行里，看似少建一张表，取消和去重却都会变复杂。今天用两张表表示“一场可以有多人，一个人也能报多场”。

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
<summary>做完再看参考解法</summary>

B 的三行 mine 分别是 True、False、False，余位都不变。在 GROUP BY 之后、ORDER BY 之前加入 `HAVING COUNT(b.visitor) < e.capacity` 就只剩 draw。WHERE 在分组前过滤原始行，HAVING 在分组后才有整组的计数可用。

</details>
