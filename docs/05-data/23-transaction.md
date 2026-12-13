# 23　最后一个名额只能给一个人

蓝晒只剩一席。小安点报名后，电脑还没写入数据库，小林也点了报名。两个人都读到 0 条报名，各插入一行。虽然两个人的组合主键不同，容量还是超了。

## 在纸上重放时间顺序

| 时刻 | 小安 | 小林 |
| --- | --- | --- |
| 1 | 读到已报 0 人 | |
| 2 | | 读到已报 0 人 |
| 3 | 写入 A | |
| 4 | | 写入 B |

检查和写入必须放进同一段受保护的操作。事务可以让一组修改一起提交或一起回滚。这里还要控制谁能先开始写。在 SQLite 里，[BEGIN IMMEDIATE](https://www.sqlite.org/lang_transaction.html) 会尝试立即启动写事务。已有写事务时，另一个连接可能等待或在超时后报忙。

## 逐段读真实的报名函数

```python
def reserve(path, event_id, visitor, *, cancel=False):
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        event = db.execute("SELECT capacity FROM events WHERE id = ?", (event_id,)).fetchone()
        if event is None:
            return "missing"
        pair = (event_id, visitor)
        condition = "WHERE event_id = ? AND visitor = ?"
        if cancel:
            db.execute("DELETE FROM bookings " + condition, pair)
            return "cancelled"
        if db.execute("SELECT 1 FROM bookings " + condition, pair).fetchone():
            return "reserved"
        count = db.execute("SELECT COUNT(*) FROM bookings WHERE event_id = ?",
                           (event_id,)).fetchone()[0]
        if count >= event["capacity"]:
            return "full"
        db.execute("INSERT INTO bookings(event_id, visitor) VALUES (?, ?)", pair)
        return "reserved"
```

第一层 closing 保证退出后关闭连接。第二层 db 管理提交或回滚。即使函数中途 return，with 也会先完成退出动作。每次调用使用自己的连接，等待上限在 connect 中设置为 5 秒。

读代码时沿着以下顺序跟踪。活动不存在就返回 missing。取消时只删这个人的记录，哪怕没有记录，最终也达成了“未报名”。新增前先查有没有同一条记录，已存在就返回 reserved。只有一个全新的报名才需要比较人数和容量。

特别注意，已经报上的人再次点报名时，即使活动已满，也应返回成功。假如第一次提交成功、网络却没把结果带回来，第二次请求就能帮他确认最终状态。

## 把数据库结果翻译给人

函数返回的是业务结果。main.py 把 missing 变成 404、full 变成 409。数据库暂时不可用时接口返回 503。耗时的模型调用、等人确认的操作都留在事务外面，否则其他报名也会跟着排队。SQLite 同时只能有一个写事务，高并发系统需要另行设计并测试。

## 练习

沿用上一课的临时数据库，把 for 循环替换为下面一组动作。A 报名两次，B 报名，B 取消，B 再报名，A 取消，最后 B 报名。在每一步后写下余位和实际占座人。

<details>
<summary>做完再看参考解法</summary>

```python
    for who, cancel in [("A", False), ("A", False), ("B", False),
                        ("B", True), ("B", False), ("A", True), ("B", False)]:
        status = store.reserve(path, "blue", who, cancel=cancel)
        blue = next(r for r in store.events(path, "A") if r["id"] == "blue")
        print(status, blue["seats"], blue["mine"])
```

占座人依次为 A、A、A、A、A、无人、B。B 第一次取消虽然返回 cancelled，但不会释放 A 的位置。去掉 DELETE 条件里的 visitor 就会破坏这条规则，值得写成自动化测试。

</details>
