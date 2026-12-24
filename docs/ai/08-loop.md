# 08　从工作流到有边界的 Agent

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 55 分钟 · 先修：[11　工具调用协议、权限与幂等副作用](../foundations/11-tool-calling-auth-idempotency.md) · [12　Agent 循环、状态机、终止性与多智能体成本](../foundations/12-agent-loop-state-machine.md) · [03　工具调用、参数校验与授权](03-tools.md)

**核心原理（先懂再写）**
- Agent 本质是**带终止条件的闭环控制系统**：每一步由模型产生动作（调用工具或给最终答复），由确定性代码执行工具、回写结果并检查预算；模型不直接控制系统退出。
- 五类终止条件缺一不可：任务完成、最大步数、token/费用预算、墙钟 deadline、重复动作/连续错误熔断（重复动作检测用规范化后的工具名+参数哈希，不靠自然语言判断）。
- 任何提前终止（包括 handoff/熔断）都必须为当前 assistant 消息里所有 `tool_calls` 补齐 tool 响应（如 `skipped`），否则消息历史不合法，后续人工接管或下一次调用会直接 400。
- 工具错误要回写成结构化 `tool` 消息而不是抛异常中断，让模型有机会修正；但同一错误连续出现要熔断转人工，避免烧钱死循环。

**最小动手验收**
- 运行 `python -m examples.principles_lab`，对照 `run_bounded_loop` 的测试理解“重复检测拦截且不留孤儿 tool_call_id”。
- 给 `run_bounded_loop` 加一个 token/费用预算参数并写测试：预算耗尽时返回明确终止原因且消息配对仍合法。

**主线下一步**：[09　LangGraph 审批、恢复与幂等](09-graph.md) · [13　持久化执行、重放决定论与事务 Outbox](../foundations/13-durable-execution-replay-outbox.md) —— 循环需要持久化与审批时，进入 LangGraph 恢复与幂等
:::

跟读 [08 W01 模式](../karovia-roadmap/08-AI-Agent-框架与源码/W01-Agent全景与5模式.md)、[W02 手写循环](../karovia-roadmap/08-AI-Agent-框架与源码/W02-手写Agent不用框架.md)、[W06 官方 SDK](../karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md)、[W12 自制 SDK](../karovia-roadmap/08-AI-Agent-框架与源码/W12-写mini-agent-sdk.md)。

## 一句话拆成三种复杂度

“申请入口在哪”只读检索一次。“帮我申请”按照收集资料、展示草稿、确认、提交的固定流程。“申请三天还没批，帮我查卡在哪里”需要根据返回值决定继续查状态、核对制度还是追问单号。第三类才值得先尝试开放的工具选择。

Agent Harness 指模型外部的执行环境。它维护状态、提供被允许的工具、检查调用、控制预算、记录观察结果并决定何时停止。下面用脚本化策略代替模型，把循环本身测清楚。保存为 `loop_demo.py`，在项目根目录执行。

```python
from examples.helpdesk import answer

def run(plan, limit=3):
    seen, trace = set(), []
    for name, arg in plan:
        if len(trace) >= limit:
            return "budget", trace
        if name == "finish":
            return ("done" if trace else "no_evidence"), trace
        if name != "search" or not isinstance(arg, str) or not arg.strip():
            return "invalid", trace
        key = (name, arg.strip())
        if key in seen:
            return "repeated", trace
        seen.add(key)
        result = answer(arg)
        trace.append((name, result.status, result.source))
        if result.status != "quote":
            return "handoff", trace
    return "incomplete", trace

step = ("search", "VPN 申请入口")
print(run([step, ("finish", "")]))
print(run([step, step]))
print(run([("open_ticket", "vpn")]))
```

依次得到 done、repeated、invalid。把第一条的 `limit` 设成 1，会在要求结束前遇到预算上限，因为这里检查的是进入下一轮的资格。想限制工具次数而允许最后一次总结，就把预算检查移到 finish 分支之后。两种语义都可以，测试要和定义一致。

## 替换成模型决策

循环开始时把候选工具和必要状态传给模型。每轮解析一个动作，运行前检查剩余截止时间、调用数、费用和授权，把工具的结构化返回连同调用 ID 追加到下一轮。只比较参数会错杀正常轮询，所以真实查单还需看状态是否变化，设置退避和最长等待时间。终止时返回可解释的结果类别，不让最后一句自然语言替代执行证据。

用 [LangChain 的 create_agent 与 middleware](https://docs.langchain.com/oss/python/langchain/agents) 时，把模型路由、工具过滤和计量放进中间件，权限仍在工具服务端执行。固定流程和需要跨进程恢复的节点可用 LangGraph 表达。选 SDK 先写同一组黑盒测试，比较调用记录、取消处理、恢复能力和供应商替换成本。

**过关**　加入空计划、先结束、找不到资料、重复搜索、越权写工具五个用例。说明每个用例何时终止、已经发生了哪些副作用。下一节 [审批与恢复](./09-graph.md)。
