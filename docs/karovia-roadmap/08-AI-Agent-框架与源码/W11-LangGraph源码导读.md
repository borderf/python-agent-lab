---
courseOwned: true
---

# LangGraph 源码阅读

<!-- course-reading -->

### 从一条消息读懂图的执行过程

同一轮里，先执行的节点改了一个数，后执行的节点会立刻读到它吗？

先做一个只有 A、B 和汇总节点的图。A、B 同一轮都读取 `count=0`，分别提交增加 1 和增加 2 的更新。若这个字段按加法合并，下一轮汇总节点读到 3。

沿这个例子查源码，只追踪三件事。哪里选择本轮运行的节点，节点把更新暂存在哪里，哪里把更新合并成下一轮可见的状态。按轮推进的执行方式让同一轮的节点能读取一致的起始状态。

**试一试**　如果没有为同一个字段指定并发合并规则，会怎样？

<details class="course-answer">
<summary>核对思路</summary>

框架可能拒绝同一轮的多次写入。先检查状态类型和更新规则，不能假定最后完成的节点一定覆盖其他节点。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 画出一次状态更新的时间线</summary>

<!-- course-material -->

## 画出一次状态更新的时间线

| 时刻 | 读到的值 | 等待合并的更新 |
| --- | --- | --- |
| 本轮开始 | 0 | 无 |
| A 完成 | 0 | +1 |
| B 完成 | 0 | +1、+2 |
| 下一轮开始 | 3 | 无 |

把 A、B 的完成顺序交换一次。加法合并仍得到 3。如果直接用后一次写入覆盖前一次，最终值就可能随完成顺序改变。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W11-LangGraph%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
