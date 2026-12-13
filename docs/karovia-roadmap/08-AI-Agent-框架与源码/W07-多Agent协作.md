---
courseOwned: true
---

# 多 Agent 分工与协作

<!-- course-reading -->

### 一个人读合同，另一个人查预算

合同写着预付 25%，当日制度规定最多 20%。两个 Agent 各读一份资料，怎样让第三个人能复算出超了 5 个百分点？双方都要交出适用对象、日期和引用，不能只说“超了”。

分开处理可以让每个任务只读所需上下文，也增加了调用次数。若读取合同前根本不知道适用哪个团队，就先确定团队，再查询制度。并行之前要弄清先后依赖。

### 把两个同事的结论拼到一起

```python
contract = {"team": "甲", "day": "07-01", "rate": 25}
policy = {"team": "甲", "day": "07-01", "limit": 20}
same = all(contract[k] == policy[k] for k in ("team", "day"))
if same:
    print(contract["rate"] - policy["limit"], "个百分点")
else:
    print("资料范围不一致")
```

先把第二个团队改成乙。比例依然能相减，但新的输出应该拒绝比较。再把两边都换成同一个完整日期。实际报告还应从各自引用里找出这两个数。让两个 Agent 分别整理资料后，把确定的比较交给一段普通代码，检查过程就可以重放。

**试一试**　两边都说“通过”，能让汇总者直接照抄吗？

<details class="course-answer">
<summary>核对思路</summary>

要核对两边检查的是不是同一项目、同一天、同一版本。缺少数字和原文时，汇总者没法复算结论。

</details>

<details class="course-practice">
<summary>独立练习</summary>

让两位审查者分别引用不同日期的制度。汇总时应暂停并标出冲突，不能直接采用较新的数字。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 先核对能否比较，再算差值</summary>

<!-- course-material -->

## 先核对能否比较，再算差值

两份结果即使都有数字，也可能来自不同的合同。试着把第二个编号改成 B。

```python
contract = {"id": "A", "rate": 25}
policy = {"id": "A", "limit": 20}
if contract["id"] == policy["id"]:
    print(contract["rate"] - policy["limit"], "个百分点")
else:
    print("核对适用范围")
```

这里只用编号演示对齐。真实任务还要核对团队、适用日期、来源和单位。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W07-%E5%A4%9AAgent%E5%8D%8F%E4%BD%9C.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
