# 39　做一次备份和恢复演练

“已经备份”需要证据。今天准备两份可区别的数据，把快照恢复到另一条路径，确认旧版和现版各自有多少报名。演练只在新的临时数据库上进行。

## 为实验准备一个独立文件

在仓库根目录建 `restore_lab.py`。把下面内容保存后运行 `python restore_lab.py`。

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from examples.backup import snapshot
from weekend import store

def occupied(path):
    return {row["id"]: row["capacity"] - row["seats"]
            for row in store.events(path, "")}

with TemporaryDirectory() as folder:
    base = Path(folder)
    live = base / "live.db"
    saved = base / "saved.db"
    restored = base / "restored.db"
    store.prepare(live)
    store.reserve(live, "blue", "A")
    print("快照行数", snapshot(live, saved))
    store.reserve(live, "bird", "B")
    snapshot(saved, restored)
    print("现在", occupied(live))
    print("恢复", occupied(restored))
```

快照行数为 1。现在 bird、blue 都占一席，恢复库只有 blue 有人。恢复到昨天的备份意味着会失去那之后的记录。能容忍丢多少数据影响备份频率，能容忍停机多久影响恢复方式。演练退出会清理临时文件。

## 快照里做了哪些保护

```python
def snapshot(source, target):
    source = Path(source).resolve(strict=True)
    target = Path(target).resolve()
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as live:
        with target.open("xb"):
            pass
        with closing(sqlite3.connect(target)) as copy:
            live.backup(copy)
            if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise RuntimeError("备份完整性检查失败")
            if copy.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("存在无效关联")
            return copy.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
```

源文件必须存在，否则不应悄悄新建空库。只读连接保护源文件，xb 要求新文件不存在。使用 [SQLite 的备份接口](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)生成副本。完整性检查和外键检查各自回答一个问题，文件内部结构是否健康、记录之间的引用是否有效。即便这两项都通过，也要抽查业务数据。失败的快照不能用于恢复。

对于第 19 课默认生成的教学数据库，可以另存一份副本。确保目标名称尚未使用，副本同样需要妥善保管。

```sh
python -m examples.backup weekend.sqlite3 weekend-copy.sqlite3
```

## 处理一次故障

如果页面连续出现 503，先停止新的写入尝试，记录时间、接口、状态码和不含私密内容的错误摘要。保留现场文件。检查目录权限、磁盘空间和锁等待。确定必须恢复时，用副本恢复到新路径，设定 WEEKEND_DB 指向该路径启动隔离服务，先验收再切换。记录恢复点以后需要人工核对的报名。不要直接覆盖原件。

## 练习

修改恢复演练，让同一个目标连续接收两次备份。写出你期待的错误，并说明为什么将备份放在同一块硬盘不能应付所有故障。

<details>
<summary>做完再看参考解法</summary>

在第一条 snapshot 之后再次调用 `snapshot(live, saved)`。第二次应出现 FileExistsError，这是防止意外覆盖可用版本。另取新文件名再运行。若整块盘损坏，同盘副本也可能不可用。正式方案还需要独立存储、访问控制、保留期限与定期恢复演练。

</details>
