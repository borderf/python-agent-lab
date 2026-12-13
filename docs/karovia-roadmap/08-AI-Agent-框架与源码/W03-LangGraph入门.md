---
courseOwned: true
---

# Day86 · LangGraph 节点与条件分支

<!-- course-reading -->

### 把一段循环画成有出口的图

循环里一旦出现“资料不齐就补充，齐了才审核”，只看代码容易漏掉一条路。把每一步画成一个点，选择画成箭头。会改变下一步的信息，放进 `state`。

```python
def route(state):
    if state.get("budget") is None:
        return "review"
    return "compare"

print(route({"budget": 0}), route({}))
```

输出 `compare review`。在 LangGraph 里把读取、复核和比较写成节点，把 `route` 用作条件边。读取节点返回需要更新的字段，路由函数读取合并后的状态。最终两条路径都要有结束位置。

### 从一段判断扩展成可执行的图

先保留上面的 `route`。接着让返回的名字在一张表里找到要执行的函数。这里用普通 Python 观察条件边的作用。

```python
def review(state):
    return "缺少预算"

def compare(state):
    return "超出" if state["cost"] > state["budget"] else "未超出"

nodes = {"review": review, "compare": compare}
for state in [{"cost": 3}, {"cost": 3, "budget": 0}]:
    name = route(state)
    print(name, nodes[name](state))
```

第一条去复核，第二条去比较。预算为零也是已知数据。若复核节点允许补充信息，只有新增了有效数据才值得回到比较步骤，否则就暂停并保存原因。

### 先用普通函数走一遍图

每个节点是一项工作，边决定接着去哪里。用一张表记录两个出口，就能观察路由条件是否正确。

```python
def next_step(state):
    return "补资料" if state.get("budget") is None else "比较"

for state in [{}, {"budget": 0}, {"budget": 30}]:
    print("开始 →", next_step(state))
```

输出依次是补资料、比较、比较。换成 `if not state.get("budget")` 就会把 0 也当成缺失。用 LangGraph 组织流程时，可以先单独测这样的路由函数，再把返回值对应到目标节点。

### 把普通函数接进 LangGraph

先在项目根目录运行 `uv sync --frozen --group agent --inexact`。保留前文的 `route`、`review` 和 `compare` 三个函数，把下面的代码接在同一个脚本中。用 `uv run --frozen --group agent python 文件名.py` 运行。练习在本地完成，无需模型密钥。

```python
from typing import TypedDict, NotRequired
from langgraph.graph import START, END, StateGraph

class State(TypedDict):
    cost: int
    budget: NotRequired[int]
    answer: NotRequired[str]

builder = StateGraph(State)
builder.add_node("review", lambda state: {"answer": review(state)})
builder.add_node("compare", lambda state: {"answer": compare(state)})
builder.add_conditional_edges(START, route, {"review": "review", "compare": "compare"})
builder.add_edge("review", END)
builder.add_edge("compare", END)
graph = builder.compile()

for request in [{"cost": 3}, {"cost": 3, "budget": 0}, {"cost": 3, "budget": 3}]:
    print(graph.invoke(request)["answer"])
```

```text
缺少预算
超出
未超出
```

图从 `START` 进入，路由函数选中一个节点。我们的普通函数只返回文字，节点用 `{"answer": ...}` 说明要更新哪个字段。执行到 `END` 后，读取最终状态中的 `answer`。试着把输出换成完整的 `graph.invoke(request)`，原来的成本也还在。

这里用 `NotRequired` 表示字段可以缺席。它并不会在运行时检查每项输入。先用三条有效输入核对图和普通函数的结果，再决定外部请求要在哪里校验。

### 课后练习

**试一试**　允许复核后重新读取，怎样防止一直回到起点？

<details class="course-answer">
<summary>核对思路</summary>

把补充次数和已收到的字段写入状态。没有新材料或达到次数限制时，停在待人工处理的结果。

</details>

**独立练习**

给流程增加“材料不全”分支，画出补齐、拒绝和一直缺失的路径。每条都应能结束或暂停。

<!-- /course-reading -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W03-LangGraph%E5%85%A5%E9%97%A8.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。
