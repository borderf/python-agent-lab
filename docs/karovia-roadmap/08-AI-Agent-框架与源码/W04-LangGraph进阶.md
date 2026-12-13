---
courseOwned: true
---

# Day87.1 · 并行检查与合并

<!-- course-reading -->

### 并行查三项风险，结果怎样合并？

两项检查都从空列表开始。一项写入“超支”，另一项写入“过期”。如果后写的列表直接覆盖先写的，你会漏掉哪条？让每个来源只提交自己的发现。

```python
findings = {}
for source, code in [("budget", "over"), ("cert", "expired"), ("budget", "over")]:
    findings[source] = code
print(sorted(findings.items()))
```

这里同一来源只给一个结论，所以按来源合并，重复返回一次也只保留一项。在图中，负责把旧值和新值合成结果的函数称为 reducer。保存检查点后，重启时能取回已完成的状态。

### 合并前先检查结果是否一致

试把同一来源的记录放进集合，重复和冲突就能分开。

```python
reports = {}
for source, code in [("budget", "over"), ("budget", "over"), ("budget", "ok")]:
    reports.setdefault(source, set()).add(code)
print(sorted(reports["budget"]))
```

结果是 `['ok', 'over']`。相同结论只出现一次，两种相反的结论却都留了下来。如果报告还附带版本，先核对它们是否针对同一个版本。同一份输入得到两种结果，要保留两份证据再复核。

### 如果同一份检查返回了两种结果

用集合保存每个来源给过的结论。相同值会被去重，不同值则都保留。

```python
results = {}
for source, value in [("A", "通过"), ("A", "通过"), ("A", "复核")]:
    results.setdefault(source, set()).add(value)
print(len(results["A"]))
```

输出 2。结论超过一种时先停下核对。这种合并方式不依赖完成顺序，重复收到同一份结果也不会增加计数。

### 调换完成顺序，结论会不会变

```python
def merge(events):
    reports = {}
    for version, source, code in events:
        reports.setdefault((version, source), set()).add(code)
    return reports

events = [(3, "预算", "超出"), (3, "证书", "正常"), (4, "预算", "正常")]
assert merge(events) == merge(reversed(events))
assert merge(events + events) == merge(events)
print(sorted(merge(events)))
```

版本 3 和版本 4 的预算各占一项，版本 3 的证书只属于版本 3。现在追加 `(3, "预算", "正常")`。同一版本、同一来源的集合出现两个元素，这才是要复核的冲突。若 UI 要按固定顺序列出结果，在显示前排序，避免把随机到达顺序当成优先级。

### 课后练习

**试一试**　同一来源返回两个互相冲突的结论，还能直接覆盖吗？

<details class="course-answer">
<summary>核对思路</summary>

不能依赖谁最后返回。先检查版本和证据，若同版本冲突，将两份结果都交给复核。

</details>

**独立练习**

颠倒预算和资质检查的完成顺序，再重复提交同一结果。最终应各保留一条发现，不能丢项或重复。

<!-- /course-reading -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W04-LangGraph%E8%BF%9B%E9%98%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。
