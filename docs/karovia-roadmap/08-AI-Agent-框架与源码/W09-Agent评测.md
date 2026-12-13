---
courseOwned: true
---

# Agent 评测

<!-- course-reading -->

### 结论碰巧对了，Agent 就算通过吗？

审查答案列出了三项正确风险，调用记录却显示只看过项目，没查供应商和当日制度。这样的答案值得复用吗？把结论和取得结论的过程分开检查。

| 要检查的事 | 可以核对的证据 |
| --- | --- |
| 风险是否算对 | 预算、比例、日期和计算结果 |
| 资料是否齐全 | 实际工具调用和来源编号 |
| 有无多余写入 | 操作前后的业务记录 |

这样即使模型凭已有示例猜中了结论，也会在资料核对这一步失败。再换一个只差日期的案例，检查结果是否相应改变。

### 同一道题可以有不同的正确路径

预算查询和证书查询彼此独立时，先预算后证书、先证书后预算都可能正确。若测试要求完整调用顺序一模一样，其中一种就会被误判。可以分别记录必须完成的动作和必须遵守的先后关系。

例如，必须查项目、供应商和制度，且查供应商之前要拿到项目中的供应商编号。少查制度要扣分，只把两项独立读取的先后顺序交换则不应扣分。把这两种记录都放进测试，才能确定评分规则确实在判断任务要求。

**试一试**　工具的先后顺序不同，一定算错吗？

<details class="course-answer">
<summary>核对思路</summary>

只检查必要的依赖。供应商编号来自项目，就必须先查项目。两个互不依赖的查询谁先完成都可以。

</details>

<details class="course-practice">
<summary>独立练习</summary>

做两条故意有缺陷的记录，一条结论对但没查制度，另一条资料齐全却算错。评分应分别暴露过程和结果问题。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 把一次碰巧答对的结果留作测试</summary>

<!-- course-material -->

## 把一次碰巧答对的结果留作测试

```python
required = {"项目", "供应商", "制度"}
actual = {"项目", "制度"}
print(sorted(required - actual))
```

输出 `['供应商']`。集合差能发现漏查，不能判断先后顺序。若任务规定先确认团队再查资料，还要按记录里的调用顺序核对。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W09-Agent%E8%AF%84%E6%B5%8B.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
