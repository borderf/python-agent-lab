---
courseOwned: true
---

# 封装一个工具注册表

<!-- course-reading -->

### 给工具循环写一个最小 SDK

如果再加一个工具就要改一次循环，工具多了会怎样？把登记和执行分开，再加一个函数，确认循环本身可以保持原样。

```python
class Registry:
    def __init__(self):
        self.tools = {}

    def add(self, name, fn):
        if name in self.tools:
            raise ValueError(name)
        self.tools[name] = fn

    def call(self, name, **args):
        return self.tools[name](**args)

r = Registry()
r.add("double", lambda n: 2 * n)
print(r.call("double", n=7))
```

结果是 14。模型适配器只产生工具名和参数，注册表负责定位函数。步数限制、权限、参数检查和记录由外层执行器统一完成。这样更换模型时，业务函数仍能原样复用。

### 复用现有的调用入口

```python
r.add("length", lambda text: len(text))
calls = [("double", {"n": 4}), ("length", {"text": "查询"})]
for name, args in calls:
    print(r.call(name, **args))
```

接在原来的程序后面，新增输出 8 和 2。两个函数的参数名不同，`**args` 把字典展开为关键字参数。把第二个字典的 `text` 改成 `n`，观察参数不匹配和工具名不存在时的异常有什么区别。

**试一试**　为什么不让后注册的同名函数直接覆盖旧函数？

<details class="course-answer">
<summary>核对思路</summary>

已有调用者可能在毫不知情的情况下改用另一套实现。明确拒绝重名，或提供单独的替换接口并记录版本。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 注册时检查什么</summary>

<!-- course-material -->

## 注册时检查什么

假设两个模块都想注册 `search`。若后一个悄悄覆盖前一个，换个导入顺序就会改变行为。先分别注册两个名字，再故意重复注册一个，确认注册失败后原来的工具仍在。

注册表只回答“能找到哪个函数”。执行前仍需检查调用者权限和参数，执行后只返回当前任务需要的结果。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W12-%E5%86%99mini-agent-sdk.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
