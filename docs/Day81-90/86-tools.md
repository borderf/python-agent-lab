# 第 86 课　工具调用与智能体的执行过程

昨天资料写着还有一席，今天已经有人报了名。如果把余位放进问答文档，答得越流畅越容易误导人。今天把会变化的事实交给一个只读查询，再用独立小实验理解 Agent 的执行循环。

## 决定从哪里取答案

`weekend/main.py` 在收到问题时读取活动快照，再把 rows 传给 answer。针对“名额”“余位”“还有位置”，程序先确认提到了几个完整的活动名。

```python
if any(word in question for word in ("余位", "名额", "还有位置")):
    hits = [r for r in rows if r["title"] in question]
    if len(hits) != 1:
        return {"mode": "追问", "text": "请用一个完整的活动名称来查余位。"}
    row = hits[0]
    return {"mode": "实时查询", "text": f"{row['title']}还剩 {row['seats']} 个名额。",
            "source": row["id"]}
if question in ("推荐免费室内活动", "免费室内"):
    titles = [r["title"] for r in rows
              if r["indoors"] and r["price"] == 0 and r["seats"] > 0]
    return {"mode": "条件筛选", "text": "、".join(titles) or "没有符合条件的余位。"}
```

以上是函数内片段。若用户只说“还有位置吗”，请他先给出一个完整活动名称。若同时说“蓝晒工作坊和河岸观鸟还有名额吗”，也先追问。只匹配一条时，source 返回那场活动的 id。这个回答反映服务器查询时的快照，真正报名仍要执行第 51 课的事务。

启动网站，先问“蓝晒工作坊还有名额吗”，再报名或取消，再问一次。检查浏览器里的 POST 返回值。材料说明的编号以 F 开头，余位的来源用 blue。观察为什么这类问题即使断开模型也能回答。

## 谁提出动作，谁执行动作

在助手程序里，**工具**是系统允许它调用的功能，例如读取活动清单。提出“查询余位”这几个字还没有得到数字。程序要执行查询，把结果交回来，后面的判断才能依据这个结果继续。这一次拿到的新信息叫**观察结果**。

以“推荐免费室内活动”为例。刚开始不知道有哪些场次，于是先取清单。拿到清单后，按费用、场地和余位过滤。看到筛选结果后，才能决定是给出场次名，还是告诉用户暂无合适活动。

当程序重复“看已有信息、决定下一步、执行并收集结果”，就形成了一个决策循环。**停止条件**同样是循环的一部分，既要知道任务何时完成，也要知道何时应该放弃无效尝试。

**如果查询结果是空列表，和根本没有执行查询一样吗？**

不一样。`"matches" not in seen` 说明还没有筛选结论。`seen["matches"] == []` 说明已经查过，只是没有匹配项。后者可以正常结束。如果只看列表真假，就可能一遍遍重复同样的查询。

## 把动作拆开，理解决策循环

固定任务“推荐免费室内活动”用一次筛选就能完成。为了看清智能体如何选择下一步，在 `examples/agent.py` 里把它拆成观察、选择动作、执行、再观察。这里用可预测的规则扮演决策者，方便测试，未接入自主推理模型。

```python
def decide(observations):
    if "events" not in observations:
        return "list_events"
    if "matches" not in observations:
        return "filter_free_inside"
    return "finish"


def run(path, policy=decide, limit=3):
    seen = {}
    trace = []
    for _ in range(limit):
        action = policy(seen)
        trace.append(action)
        if action == "list_events" and "events" not in seen:
            seen["events"] = store.events(path, "")
        elif action == "filter_free_inside" and "events" in seen and "matches" not in seen:
            seen["matches"] = [r["title"] for r in seen["events"]
                               if r["indoors"] and r["price"] == 0 and r["seats"] > 0]
        elif action == "finish" and "matches" in seen:
            return trace, "、".join(seen["matches"]) or "没有符合条件的余位。"
        else:
            return trace, "动作无效，已停止。"
    return trace, "已达到步数上限。"
```

运行 `python -m examples.agent`，第一行有三个动作和“室内速写”。第二行展示预算只有一步时怎样停止。第三行请求 book，动作没有注册，直接停下。即便未来改用模型提议动作，服务器仍应独立检查允许的操作、参数、权限、顺序和次数。这里不向决策者提供访问者凭证，也没有自动报名的分支。

## 练习

把 policy 临时换成总是要求 list_events 的函数。什么时候停止？如果要支持“只看一小时以内”，怎样加一条限制，保证不改变原来的免费和室内条件？

<details>
<summary>参考解答</summary>

在脚本临时目录仍打开的位置调用 `print(run(path, policy=lambda seen: "list_events"))`。第一次成功，第二次因已有 events 进入无效动作分支。给筛选条件再加 `and r["minutes"] <= 60`。把限制缩成 59 应明确显示没有符合条件的余位。记录这两次的动作序列，结果不同但执行顺序应相同。

</details>
