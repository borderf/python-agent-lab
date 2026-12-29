# 00　把已有后端经验用到 AI 项目里

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读（有后端经验者入口） · 建议 30 分钟 · 先修：[01　网络、HTTP 与浏览器安全边界](../foundations/01-web-http-network.md) · [02　Python 对象模型、装饰器与异步事件循环](../foundations/02-python-object-async.md)

**核心原理（先懂再写）**
- 把 Spring/Java 经验迁移到 AI 应用时，真正可复用的不是框架 API，而是**契约思维**：明确的输入输出 Schema、错误分类、幂等边界、事务与可观测性。
- AI 服务把“计算”换成了“带不确定性的远程调用”：同一输入可能不同输出、延迟波动大、可能限流或截断。因此超时、重试预算、错误码和降级必须是接口的一等公民。
- 模型参数里的 `tenant_id`/`user_id`/`role` 一律视为用户可控的不可信输入，身份与权限只能来自服务端认证上下文。

**最小动手验收**
- 运行 `python -m unittest tests.test_helpdesk -v`，对照 `examples/helpdesk.py` 说出 429/403/超时/输出不合法各自的 `error_code` 与 `retryable`。
- 写出你熟悉的后端接口里，哪三处最容易被模型输出或用户传参绕过权限。

**主线下一步**：[01　网络、HTTP 与浏览器安全边界](../foundations/01-web-http-network.md) · [01　模型接入与结构化输出](01-model.md) —— 补齐 HTTP 幂等/超时原理后进入模型接入
:::

员工问“VPN 怎么申请？能帮我开个工单吗？”先拆成三件事。审批制度来自最新公告，已有工单状态来自服务台 API，创建新单需要用户确认和事务。模型可以帮你区分意图，但它生成的单号不能证明建单成功。

## 先把同一套环境跑通

在 [配套仓库](https://github.com/borderf/python-agent-lab) 根目录用 Python 3.12。已有虚拟环境可以直接激活。以下为 Windows PowerShell，其他系统用 `source .venv/bin/activate` 激活。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m unittest discover -s tests -p test_helpdesk.py -v
```

如果终端禁止激活，直接用 `.\.venv\Scripts\python.exe` 替换命令中的 `python`。以上实验只用本地虚构数据。学到主线第 65 课（LangGraph 持久化与审批恢复）与第 66 课（MCP 协议、实现与迁移）时，另装 `python -m pip install -r requirements-agent.txt`。

## 三道摸底题

1. **Python。** 把 `{"remaining": 0}`、`{}` 和 `{"remaining": "0"}` 分开处理。若用 `if not row.get("remaining")`，前两种都会进入空分支，第三种反而当真。用主线第 13 课（类型系统与 Pydantic）的严格校验来做这件事。把下面存为 `check_row.py` 运行。
2. **并发。** 同一张工单被两人同时接单。两人先读再改，最后一次写入会覆盖先前的领取人。用主线第 18 课（索引、事务、锁与 MVCC）的道理解释 `UPDATE ticket SET owner = ? WHERE id = ? AND owner IS NULL` 为什么要检查影响行数。模型调用放在事务外，写入时重验资格。异步请求里直接调同步模型客户端会阻塞事件循环，回看主线第 12 课（线程、异步与事件循环）。
3. **浏览器。** 连发 A、B 两次搜索，让 A 最后返回。用递增请求号丢弃过期响应。取消请求只减少浪费，界面仍需检查序号。按主线第 38 课（TypeScript 与接口校验）将结果定义成 `quote | unknown | unavailable` 三种分支，再到第 43 课的慢响应实验完成前端联调。TS 类型在运行时消失，实际响应仍要校验。

```python
from pydantic import BaseModel, Field, ValidationError

class Snapshot(BaseModel):
    remaining: int = Field(strict=True, ge=0)

for row in [{"remaining": 0}, {}, {"remaining": "0"}]:
    try:
        print(Snapshot.model_validate(row).remaining)
    except ValidationError as exc:
        print(exc.errors()[0]["type"])
```

输出依次是 `0`、`missing`、`int_type`。再试 `True` 和 `-1`。前者在 Python 中能参与整数运算，严格整数校验会拒绝它，后者违反非负约束。把两个失败保存成测试。

## Java 服务保留哪些职责

已有 Spring 服务时，让它继续持有登录态、工单事务和幂等记录。Python 服务只接收必要的上下文，返回候选来源或待确认动作。浏览器通过后端访问模型。画一张时序图，在每条箭头标明超时、凭证、重试条件。单机练习可先全用 Python，按主线第 20 课（FastAPI 入门）的请求体验证观察错误返回。

**过关**　关掉模型仍能查公告，字符串形式的剩余配额会被拒绝，回答文本不能改变工单记录。不会的部分回到 [00–09 路线](../karovia-roadmap/index.md) 补读。接下来做 [模型接入](./01-model.md)。
