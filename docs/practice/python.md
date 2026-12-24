# Python　从六个语言练习到文档导入

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 动手 · 建议 60 分钟 · 先修：[02　Python 对象模型、装饰器与异步事件循环](../foundations/02-python-object-async.md) · [05　SQL、B+ 树索引、事务隔离与 MVCC](../foundations/05-sql-index-mvcc.md)

**核心原理（先懂再写）**
- 六个基础练习对应真实工程里的六种能力：装饰器（横切关注：计时/重试）、上下文管理器（资源释放与异常传播）、迭代器/生成器（流式读取与惰性计算）、线程/队列（生产者消费者与背压）、asyncio（单线程并发 I/O）。
- 每个练习都要求理解“异常与取消的传播边界”：`__exit__` 返回真值会吞异常；`q.task_done()` 必须在 `finally` 中配对；协程取消抛的是 `BaseException` 子类，不能被 `except Exception` 吞掉。
- 流式读取记录必须逐行/逐块处理且跳过坏行并计数，而不是一次性 `read()` 后整体 `json.loads`——这是文档导入管线不因一条坏数据整体失败的基础。

**勘误与版本边界**
- 原 `basic_decorator.py` 缺 `Any` 导入且 `timer`/`retry` 是空实现；`basic_thread.py` 的 `None` 哨兵提前 `break` 漏调 `task_done()` 会让 `q.join()` 永久挂起。现均已在仓库修复并由 `tests/test_basics.py` 覆盖。

**最小动手验收**
- 跑 `python -m unittest tests.test_basics -v`，逐个解释测试分别保护了哪条不变量。
- 实现一个流式 JSONL 读取器：逐行解析、坏行记录行号与错误后继续、返回统计（总行数/成功/坏行），并写至少 3 个测试。

**主线下一步**：[原课 01 W05](../karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W05-%E8%A3%85%E9%A5%B0%E5%99%A8%E4%B8%8E%E4%B8%8A%E4%B8%8B%E6%96%87.md) · [02　Python 对象模型、装饰器与异步事件循环](../foundations/02-python-object-async.md) —— 对照原课 W05–W07 深入装饰器、生成器与并发异步
:::

配套 [装饰器与上下文](../karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md)、[迭代器与生成器](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md)、[并发与异步](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md)。从 [src/python_agent_lab](https://github.com/borderf/python-agent-lab/tree/main/src/python_agent_lab) 里的练习出发，每次只改变一个条件，在新文件中做实验。

| 练习 | 先预测 | 放进知识库导入时 |
| --- | --- | --- |
| `basics/basic_iterator.py` 的 CountDown | 同一迭代器耗尽后再遍历还有数据吗 | 做完计数再写库，可能写入零条 |
| `basics/basic_generator.py` 的 outer | `yield from` 的返回值何时出现 | 区分逐条产出的记录和最终统计 |
| `basics/basic_context_manager.py` 的 Timer | 循环中途报错还能执行清理吗 | 关闭文件并保留原异常 |
| `basics/basic_decorator.py` 的 retry | 永久格式错误重试三次有什么收益 | 只对暂时错误重试，写入要幂等 |
| `threads/basic_thread.py` 的 test_queue | 消费端变慢后谁在积压 | 给队列设上限，观察生产者等待 |
| `threads/basic_async_io.py` 的 run_with_concurrency | 把 `limit=2` 改成 1，峰值和耗时怎么变 | 用并发上限约束嵌入请求 |

## 观察惰性求值

保存成 `import_demo.py`。第二条记录缺失正文，调用生成器时还没有报错。先注释最后一行，再取消注释，比较异常在哪一刻发生。

```python
import json

def records(lines):
    for number, raw in enumerate(lines, 1):
        row = json.loads(raw)
        if not isinstance(row, dict) or not isinstance(row.get("text"), str) or not row["text"].strip():
            raise ValueError(f"第 {number} 行缺正文")
        yield number, row["text"].strip()

stream = records(['{"text":"VPN 申请"}', '{}'])
print(next(stream))
print(next(stream))
```

第一条已交给下游，第二条才抛异常。如果第一条已提交数据库，整批重跑会重复。可以把 `文档 ID + 修订号 + 片段号` 设为唯一键，批次完整后再将新版本标记为可见。文件对象要在 `with open(...)` 作用域内消费。若把生成器直接返回到作用域外，开始读取时文件已经关闭。

## 让一条坏记录只影响自己

JSONL 每行存一个 JSON 值。制度导入还要求它是含非空正文的对象。先猜下面四行里哪两行应该保留，再把整段保存成 `import_checked.py`，运行 `python import_checked.py`。

```python
import json

def read_rows(lines):
    for number, raw in enumerate(lines, 1):
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as exc:
            yield number, None, f"JSON 格式错误，第 {exc.colno} 列"
            continue
        text = row.get("text") if isinstance(row, dict) else None
        if not isinstance(text, str) or not text.strip():
            yield number, None, "缺少有效正文"
            continue
        yield number, text.strip(), None

lines = ['{"text":" VPN 申请 "}', '{"text":', '{"text":" "}', '{"text":"邮箱申请"}']
good, bad = 0, 0
for number, text, error in read_rows(lines):
    if error is not None:
        bad += 1
        print("跳过", number, error)
    else:
        good += 1
        print("写入", number, text)  # 先用打印代替真正写库
print("总计", good + bad, "成功", good, "跳过", bad)
assert (good, bad) == (2, 2)
```

第 2 行解析失败，第 3 行是合法 JSON 但正文为空。第 4 行仍会交给下游。把第 3 行改成 `null` 或 `{"text":0}`，验证它仍被标为无效，且错误里没有泄露原文。处理真实文件时，在 `with open(path, encoding="utf-8") as f:` 内遍历 `read_rows(f)`，无需将文件全部读进列表。

**为什么只捕获一种异常**　格式错误由当前行决定，重试也不会自动修复。若文件读取或写库失败，需要在任务层报告失败。把这两类错误一起吞掉，会把丢失数据的批次记成成功。

## 并发练习

给 12 条记录模拟每条 100 毫秒的网络等待。先顺序 `await`，再用 `asyncio.Semaphore(3)` 包住实际请求。理想情况下分四批完成。把其中一次等待替换成阻塞式调用，观察其他协程也被推迟。记录峰值并发，不能只报总时间。大文件不要一次创建几十万个任务，用有界队列和固定数量消费者。

**过关**　为导入器的损坏 JSON、空正文和末行正常写三条测试，分别检查行号、错误类型和保留的内容。再让消费端半途取消，记录已处理的编号。重新运行时哪些记录会被处理两次？为后续入库设计一个能区分版本的唯一键。
