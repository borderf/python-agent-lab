# 03　工具调用、参数校验与授权

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 55 分钟 · 先修：[11　工具调用协议、权限与幂等副作用](../foundations/11-tool-calling-auth-idempotency.md) · [01　模型接入与结构化输出](01-model.md)

**核心原理（先懂再写）**
- 工具调用是**协议状态机**：assistant 发出的每个 `tool_calls[].id` 都必须在后续紧跟一条 `role='tool'`、`tool_call_id` 相同的响应；漏一条或顺序错乱，下一次请求会被 API 直接拒绝（400）。
- 工具参数用 Pydantic `extra='forbid'` 严格校验；模型给错参数时不要抛断循环，而应把结构化错误作为 tool 结果回写给模型，让它有机会修正。
- 鉴权与归属在服务端注入：principal 来自认证中间件/会话，工具函数只接受业务参数；不要设计 `get_orders(user_id)` 这种由模型传用户 ID 的工具。
- 写工具必须有幂等键（+ 参数指纹）+ 唯一约束 + 首次结果回放；只读工具也必须有范围限制（tenant/权限/路径根目录/出站域名白名单）。

**最小动手验收**
- 运行 `python -m examples.principles_lab`，观察 `safe_calc` 拦截 `().__class__` 与超大指数，并说明为什么 `eval(expr, {'__builtins__': {}})` 仍不安全。
- 给一个 `create_ticket` 工具补上 `Idempotency-Key` 校验与重复提交返回首次结果的测试。

**主线下一步**：[11　工具调用协议、权限与幂等副作用](../foundations/11-tool-calling-auth-idempotency.md) · [04　文档解析、切片与版本切换](04-ingest.md) —— 深入工具协议与幂等细节，再进入 RAG 数据管道
:::

接 [07 W03 Function Calling](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md)。制度写“主管审批”，员工问“我的 VPN 工单批了吗”。公告只能解释规则，当前状态必须查业务系统。

## 走完一次调用

先限定模型可见的工具为 `get_ticket(ticket_id)`。模型提出调用，应用读取调用 ID，解析参数，绑定登录用户，按租户、用户和工单号查询，再把最小化结果关联到原调用 ID。模型据此解释状态。工具输入只包含业务参数，权限由服务端注入。Spring AI 的 [ToolContext](https://docs.spring.io/spring-ai/reference/tools/reference.html) 可以传递运行时上下文，Python 也可以给执行器单独传入 principal。

下面是可单独运行的最小例子。将 `principal` 当作服务端已经验证的会话，模拟数据库用复合键表示行级范围。

```python
from pydantic import BaseModel, ConfigDict, Field

class Params(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket_id: str = Field(pattern=r"^T-[0-9]{3}$")

rows = {("alpha", "u1", "T-001"): "等待主管审批"}

def get_ticket(principal, raw):
    args = Params.model_validate(raw)
    return rows.get((*principal, args.ticket_id), "不可见或不存在")

for who in [("alpha", "u1"), ("beta", "u1"), ("alpha", "u2")]:
    print(get_ticket(who, {"ticket_id": "T-001"}))
```

只有第一次能见到状态。把 `tenant` 放进 raw 会触发 ValidationError。校验合法的 T-001 仍可能属于别人，所以必须同时测试格式和归属。禁止模型把任意字符串当函数名执行，工具路由用显式白名单。

## 从只读到写入

同一轮可并发读取两个互不依赖的工单，但“建单后查询”有先后关系。把写入拆成草稿、确认、提交。确认页面显示类别和目标，后端把确认绑定到当前用户、工单参数、过期时间和唯一请求号。参数变化需要重新确认。

超时有两种。读操作可在剩余预算内有限重试。写请求超时后，先持原请求号查状态，切勿让模型换个请求号再试。记录工具名、结果类别和耗时，凭证与敏感正文不进入模型消息或普通日志。

**过关**　给上例加三条断言，覆盖其他租户、同租户其他用户、输入含多余字段。再口述“模型想调用工具”和“业务允许执行”分别由谁判定。接 [有界循环](./08-loop.md) 与 [工单事务](../practice/backend.md)。
