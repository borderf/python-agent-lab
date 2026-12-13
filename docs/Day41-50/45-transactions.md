# 第 45 课　事务与数据一致性

一个事务包含一组需要共同完成的数据库操作。提交表示接受这一组修改，回滚表示撤销本事务尚未提交的修改。一次调拨同时减少甲库库存并增加乙库库存，只完成其中一步就会使总数不正确。

## 回滚实验

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE stock(id TEXT PRIMARY KEY, qty INTEGER NOT NULL CHECK(qty >= 0))")
db.executemany("INSERT INTO stock VALUES(?, ?)", [("A", 10), ("B", 2)])
db.commit()

def transfer(n, target):
    if n <= 0:
        raise ValueError("调拨数量必须为正")
    with db:
        changed = db.execute("UPDATE stock SET qty=qty-? WHERE id='A' AND qty>=?", (n, n))
        if changed.rowcount != 1:
            raise ValueError("库存不足")
        added = db.execute("UPDATE stock SET qty=qty+? WHERE id=?", (n, target))
        if added.rowcount != 1:
            raise ValueError("目标不存在")

transfer(3, "B")
try:
    transfer(2, "C")
except ValueError as error:
    print(error)
print(db.execute("SELECT * FROM stock ORDER BY id").fetchall())
db.close()
```

第一次结束后 A 为 7、B 为 5。第二次先扣 2，但 C 不存在，异常离开 with 时撤销了刚才的扣减。最终仍为 7 和 5。若在事务内部提前吞掉异常，退出时可能反而提交部分修改。

## 事务的四个性质

- 原子性要求一组变更整体成功或整体撤销。
- 一致性要求从一个满足约束的状态转到另一个满足约束的状态。业务约束也需要程序正确表达。
- 隔离性涉及并发事务怎样看到彼此的变更。
- 持久性涉及提交结果在故障后的保留，数据库日志和存储配置都会影响实际保障。

`CHECK(qty >= 0)` 可以阻止负库存，却无法确保所有仓库的库存总和不变。把两次修改放进事务，也不代表任意写法都能正确处理并发。第 51 课会比较两次同时报名的执行次序。

## 练习

当调出数量为 8 时，第二条 UPDATE 会执行吗？把跨库总量不变写成一个断言。

<details>
<summary>参考解答</summary>

第一次操作后只剩 7，带条件的 UPDATE 一行也改不到，先抛出异常。捕获异常后、关闭数据库前执行 `assert db.execute("SELECT SUM(qty) FROM stock").fetchone()[0] == 12`。

</details>
