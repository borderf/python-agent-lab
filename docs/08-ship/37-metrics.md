# 37　算一次转化率，决定下一周做什么

“报名按钮被点了十次”听起来不错。但也许只有一个人在网络不好时反复点。先说清什么算一次成功、统计谁、在哪段时间里统计，再去计算比率。

## 在纸上定义事件

我们只用人工编造的八次访问练习，不在页面加入追踪。假定每一行是一段完整会话，内部事件按时间排序。view 代表进入列表，filter 表示使用筛选，reserve 表示服务确认报名，full 和 error 分别代表满员与技术失败。cancel 表示取消。

```python
TRACES = [
    ["view", "filter", "reserve", "reserve"],
    ["view", "filter", "ask"],
    ["view", "reserve"],
    ["view", "filter", "full"],
    ["view", "filter", "reserve", "cancel"],
    ["view", "filter", "reserve"],
    ["view", "filter", "error"],
    ["view"],
]


def reached(trace, steps):
    cursor = iter(trace)
    return all(step in cursor for step in steps)


def summarize(traces):
    path = ["view", "filter", "reserve"]
    counts = [sum(reached(t, path[:i]) for t in traces) for i in range(1, 4)]
    return counts


if __name__ == "__main__":
    counts = summarize(TRACES)
    print("访问、筛选、筛选后成功", counts)
    print("所有报名成功会话", sum("reserve" in t for t in TRACES))
    print("报名后取消的会话", sum(reached(t, ["reserve", "cancel"]) for t in TRACES))
```

运行 `python -m examples.funnel`。先拿笔在第一行划掉重复的 reserve，一次访问到达某一步只计一次。第三行有没有筛选？没有，所以它是整体报名成功，却没走完“访问 → 筛选 → 成功”这条指定路径。

## 理解这个计数方法

iter 创建一个只向前移动的迭代器。检查某个词是否在 cursor 中时，会一直读到它出现的位置。下一次从剩余部分继续找。这样 `["reserve","view","filter"]` 不会被误算为按顺序走完。all 要求路径里每一步都能找到。

| 问题 | 计算 | 结果 |
| --- | --- | --- |
| 有多少会话使用了筛选 | 6 / 8 | 75% |
| 筛选后有多少会话报上 | 3 / 6 | 50% |
| 有多少会话至少成功过一次 | 4 / 8 | 50% |
| 走完整条指定路径的比例 | 3 / 8 | 37.5% |

第五行报名后又取消。若目标是到场，光统计成功会高估。若目标是能顺利调整计划，取消成功本身也有价值。还有一人遇到错误、一人遇到满员，不能把两者全归因为按钮颜色。

## 做一个带成本的取舍

假设一次本地生成平均占用 4 秒，每 100 次提问中 40 次能由实时查询或规则直接处理。全部调用模型约需 400 秒模型工作时间，分流后约 240 秒。这个数只是串行工作量的估算，不能直接当作用户的等待时间。还应记录最慢的一部分请求、拒答率和错误引用。

计划下周只改一处，例如把准备清单放到卡片上。先写出预期效果和不能变差的指标。若做 A/B 实验，应随机分配且同一观察单位保持版本一致，预先确定观察周期和判断标准。八个示例只够练计算，无法证明筛选会提高报名率。

## 练习

在样本中再加 `["view","reserve","filter"]`。重新计算筛选后成功和整体成功。如果没有任何人使用筛选，应把前一个指标显示成什么？

<details>
<summary>做完再看参考解法</summary>

筛选人数变成 7，新增访问先报名再筛选，不满足规定顺序，所以筛选后成功为 3/7。整体成功是 5/9。分母为零时应该显示“没有符合条件的会话”，可以用 `success / filtered if filtered else None` 表示。记得保留分子、分母和观察期间，让别人能复核。

</details>
