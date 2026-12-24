# Python　从六个语言练习到文档导入

配套 [装饰器与上下文](../karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md)、[迭代器与生成器](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md)、[并发与异步](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md)。从 [src/python_agent_lab](https://github.com/borderf/python-agent-lab/tree/main/src/python_agent_lab) 里的练习出发，每次只改变一个条件，在新文件中做实验。

| 练习 | 先预测 | 放进知识库导入时 |
| --- | --- | --- |
| `basics/basic_iterator.py` 的 CountDown | 同一迭代器耗尽后再遍历还有数据吗 | 做完计数再写库，可能写入零条 |
| `basics/basic_generator.py` 的 outer | `yield from` 的返回值何时出现 | 区分逐条产出的记录和最终统计 |
| `basics/basic_context_manager.py` 的 Timer | 循环中途报错还能执行清理吗 | 关闭文件并保留原异常 |
| `basics/basic_decorator.py` 的 retry | 永久格式错误重试三次有什么收益 | 只对暂时错误重试，写入要幂等 |
| `threads/basic_thread.py` 的 test_queue | 消费端变慢后谁在积压 | 给队列设上限，观察生产者等待 |
| `threads/basic_async_io.py` 的 cook_one | 入口目前只跑 hello，换成 main 会怎样 | 用并发上限约束嵌入请求 |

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

## 并发练习

给 12 条记录模拟每条 100 毫秒的网络等待。先顺序 `await`，再用 `asyncio.Semaphore(3)` 包住实际请求。理想情况下分四批完成。把其中一次等待替换成阻塞式调用，观察其他协程也被推迟。记录峰值并发，不能只报总时间。大文件不要一次创建几十万个任务，用有界队列和固定数量消费者。

**过关**　构造空正文、损坏 JSON、重复导入、半途取消四种场景。上例只处理了空正文，自己给 JSON 解析异常附上行号并用 `raise ... from exc` 保留原因。再读 [版本切换](../ai/04-ingest.md)。
