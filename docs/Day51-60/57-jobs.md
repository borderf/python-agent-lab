# 第 57 课　后台任务、重试与去重

生成报表可能需要几分钟。若使用者只需先知道请求有没有被接受，可以先创建任务并返回编号，稍后再查询结果。提交成功和执行成功是两个不同的状态。

## 队列与工作者

队列暂存待处理消息。生产者将任务放入队列，消费者从中取出消息处理。下面用一个进程模拟两个角色，故意让第一份报表第一次失败。

```python
from collections import deque

queue = deque(["A", "B", "A"])
attempts, results = {}, {}
failed = set()
while queue:
    job = queue.popleft()
    if job in results or job in failed:
        continue
    attempts[job] = attempts.get(job, 0) + 1
    try:
        if job == "A" and attempts[job] == 1:
            raise TimeoutError("模拟临时超时")
        results[job] = f"report-{job}.csv"
    except TimeoutError:
        if attempts[job] < 3:
            queue.append(job)
        else:
            failed.add(job)

print(attempts)  # {'A': 2, 'B': 1}
print(results)   # B、A 各一份结果
```

第一次处理 A 时又向队尾加入一条 A。B 成功，原本排在第三位的 A 再试成功。之后遇到重复消息，通过 results 跳过。这里保存的是文件名，没有实际生成磁盘文件。

## 定时任务和可靠性

定时调度器负责在约定时刻产生任务，队列决定哪个工作者执行。按日汇总时可以用报表类型和业务日期组成任务键。每天执行一次和失败后重试是两件事。

上面的内存队列在进程退出后丢失。实际系统通常需要保存任务状态、设置重试上限、记录失败原因，并处理执行完成但未确认的情况。多个工作者一起执行时，先查字典再写入也不够，需要唯一约束或原子状态变更。

## 练习

如果 A 每次都超时，最终 attempts、results、failed 各是什么？哪些错误不应原样重试？

<details>
<summary>参考解答</summary>

把条件改为 `if job == "A":`。A 尝试三次后进入 failed，B 一次成功，results 中只有 B。必填字段缺失和日期格式错误通常需要修正输入，重复相同请求不会解决问题。

</details>
