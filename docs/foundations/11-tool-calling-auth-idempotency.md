# 11　工具调用协议、权限与幂等副作用

> 先修位置：第 05、06 篇之后，主线第 4 阶段。支撑原课 07 W03、08 W02，以及本站 [03-tools](../ai/03-tools.md)、[08-loop](../ai/08-loop.md)。

工具调用（Function Calling / Tool Use）是 LLM 从“聊天生成文字”跨向“操作真实业务系统”的那一步。跨越这一步最危险的误解是：**把模型当成了可信内部函数调用者**。实际上模型是外部输入源，工具参数和工具选择都必须按不可信输入处理。

## 1. 消息状态机：为什么 `tool_call_id` 配错会被 API 直接 400 拒绝

Function Calling 并不是“模型直接运行你的 Python 函数”，而是**模型在输出文本的位置改输出一种结构化的“我想调用工具 X，参数 JSON 是 Y”请求**，由你的后端代码决定是否执行、怎么执行。

以典型 OpenAI 消息序列（Anthropic 对应为 `tool_use` / `tool_result` 内容块，思想一致）看一轮完整状态迁移：

```text
1. user: "帮我查工单 T-100 状态，并申请把优先级改为高"
2. assistant: 带 2 个 tool_calls：
     - tool_call_1: name="get_ticket", arguments='{"ticket_id":"T-100"}'
     - tool_call_2: name="update_priority", arguments='{"ticket_id":"T-100","priority":"high"}'
        │  注意：此刻业务函数还没执行！模型只是请求执行。
        ▼
3. 后端执行器逐个处理这 2 个调用，并生成 2 条 role="tool" 响应消息：
     - role="tool", tool_call_id="tool_call_1", content='{"status":"open",...}'
     - role="tool", tool_call_id="tool_call_2", content='{"ok":false,"reason":"需要主管审批"}'
        │
        ▼
4. 把这 4 条新消息（user + assistant(tool_calls) + 2 条 tool 响应）连同已有历史原样发回模型请求下一轮
```

**硬不变量：在一个 assistant 消息声明了 N 个 `tool_calls` 后，下一轮发给模型的消息序列里，这 N 个 `tool_call_id` 必须全部有对应的 `role: "tool"` 响应，一个不多一个不少。**

这正好解释了为什么原课 08 W12 会出现协议级 bug（`tool_call` 配对缺失）：它循环处理 `tool_calls` 时遇到 handoff 直接 `break` 跳出循环——第 1 个工具执行了，第 2 个工具没生成 tool 响应就 `break`；下一轮把历史发给模型 API 时，因为 `tool_call_2` 没有回答，接口直接返回 400 错误。正确做法：handoff/提前终止前，**为所有未执行的工具调用补齐一条 tool 消息**（例如 `content='{"skipped": true, "reason": "handoff_before_execution"}'`），维护协议完整性，再决定是否继续请求模型。

同理，如果某工具入参 JSON 解析失败或参数校验失败，**也要回一条对应 `tool_call_id` 的 tool 错误结果**（如 `{"error":"invalid_arguments","detail":"priority must be in ['low','normal','high']"}`），让模型下一轮修正参数，而不是直接抛异常让整轮会话崩掉。

## 2. JSON Schema 是接口契约，不是权限系统

工具定义的 Schema（如 `{"type":"object","required":["ticket_id"],"properties":{"ticket_id":{"type":"string"}},"additionalProperties":false}`）作用是指引模型**写出格式正确的参数**。即使客户端/供应商支持严格 Schema 校验，模型仍然可能：

- 写出一个格式合法但**不存在或属于别人**的 `ticket_id`（如 `T-99999` 或 `org-b` 的工单）；
- 在 Schema 允许的自由字符串参数里注入危险文本（SQL 片段、shell 命令、文件路径 `../../etc/passwd`、内网 URL）；
- 决定调用一个当前用户**没权限调用**的工具（如普通用户发起 `refund_order`）。

因此工具执行器内部必须做四道独立检查：
1. **结构校验（Schema/Pydantic）**：`ConfigDict(extra="forbid", strict=True)`——注意 `extra="forbid"` 特别重要：如果模型偷偷多传了 `tenant_id="org-b"` 而你的 Pydantic 模型默认忽略未知字段（Pydantic 默认行为就是 `ignore`！），你不会报错也不会用它的值（如果用 `**kwargs` 展开到函数参数则直接 TypeError），设为 `forbid` 能让协议越界显式失败并写进测试。
2. **身份与租户注入（Principal Injection）**：工具函数的业务参数里**根本不要定义 `tenant_id` / `user_id` 参数给模型填**。服务端执行工具时从请求上下文（JWT session / 登录态解析出的不可伪造 `Principal(user_id, tenant_id, roles)`）闭包绑定或显式注入。这就是本站 [03-tools](../ai/03-tools.md) 强调的“服务端持有 principal”原则。
3. **对象级授权（BOLA/IDOR 防护）**：按 `ticket_id` 查库时 SQL 必须写 `WHERE id = :ticket_id AND tenant_id = :principal.tenant_id`（以及工单所属人/部门 ACL 检查）。**只查 `WHERE id = :ticket_id` 就是典型的越权漏洞（OWASP Broken Object Level Authorization）**，哪怕 `ticket_id` 校验了是合法 UUID 也没用。
4. **危险能力隔离与沙箱**：文件路径必须 `Path(base_dir, name).resolve()` 后用 `.is_relative_to(Path(base_dir).resolve())` 校验没逃逸目录；URL 抓取要防 SSRF（第 17 篇）；代码执行放独立低权限沙箱，绝不 `eval` 模型字符串。

```python
from pathlib import Path

def safe_note_path(base: Path, name: str) -> Path:
    if "/" in name or "\\" in name or name.startswith("."):
        raise ValueError("非法文件名")
    root = base.resolve()
    candidate = (root / name).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("路径越界")
    return candidate

assert safe_note_path(Path("/tmp/notes"), "vpn.md") == Path("/tmp/notes/vpn.md").resolve()
```

## 3. 幂等性：处理“超时但可能已执行”的唯一正道

**为什么去重键不能只用工单内容？**

甲今天申请临时访问，明天还可能提出内容完全相同的新申请。只对内容做去重，会把第二次真实需求吞掉。若每次网络重试都给一个新号，同一次申请又会创建多张单。

让一次明确的用户意图产生一个请求号，重传沿用它，新意图才换号。把授权范围和请求号作为唯一键，用规范化后的参数摘要判断是否仍是原申请。遇到同号记录还在处理中时，返回处理中或让客户端稍后查询，不能再启动第二次写操作。

区分三类工具操作：
- **只读查询**（查工单、搜索知识库）：无副作用（或仅只读审计日志），超时重试相对安全（但要注意重试风暴）。
- **天然幂等写**（“把状态设为 open”重复设几次结果一样）：仍需注意顺序，旧请求晚到会覆盖新状态（用版本号/单调状态机保护，如只允许 `draft → approved → submitted` 单向迁移）。
- **非幂等写**（创建一张工单、发一封邮件、扣一笔款）：重复执行就会产生重复实体。这类操作必须显式设计幂等机制。

### 幂等三件套：幂等键 + 唯一约束 + 参数指纹

1. **幂等键（Idempotency Key）**：客户端/编排器为**一次逻辑业务意图**生成稳定唯一 ID（如 `request_id = uuid4()`，或从审批任务 ID 派生）。注意：网络超时后的自动重试必须复用**同一个**幂等键；如果重试时重新生成新 UUID，幂等键就白设计了！
2. **参数指纹（Payload Hash）**：同一幂等键重发时，必须核对请求体摘要。若同一个 `request_id` 第一次请求是 `{"amount": 100}`，第二次变成 `{"amount": 500}`，必须返回 **409 Conflict（参数冲突）**而不是返回第一次的 100 元结果假装成功（也不能真执行 500）——这往往是客户端 bug 或攻击信号。
3. **原子去重存储**：数据库 `UNIQUE(tenant_id, request_id)` 约束兜底并发，同一事务内“写去重记录 + 写业务单据 + 存首次响应结果”一起提交。命中已存在键时读回**首次保存的响应结果原样返回**，让调用方拿到一致体验。

`examples/principles_lab.py` 的 `IdempotentStore` 在内存里完整实现了这三点（同键同参返回缓存结果且不重复跑副作用、同键不同参抛 `ConflictError`、多线程 50 并发同一 key 只执行一次副作用），可直接运行观察。

### 乐观锁（CAS）防并发覆盖

审批流场景还有一个不同问题：主管 A 和主管 B 同时打开同一张待审批草稿（version = 1），A 点了“批准”，B 同时点了“驳回”。两个请求都是合法业务意图，后提交者不能把先提交者覆盖掉。用版本比较 `UPDATE approval SET status=?, version=version+1 WHERE id=? AND version=?`：先成功者 version 变 2，后成功者 WHERE 条件 `version=1` 匹配 0 行 → 返回 409，前端刷新提示 B“该申请已由他人处理”。

## 4. 重试策略与超时预算：别把故障放大成雪崩

一次不可靠的远程调用，失败率 1%，加上无限重试或疯狂重试，可能把下游 5% 的瞬间抖动放大成全系统 100% 过载。

正确的重试函数要满足五个约束（`examples/principles_lab.py` 的 `retry_with_budget` 已实现异常过滤、次数上限、指数退避与截止时间预算并被测试验证；随机抖动和“写前查状态”仍需调用方补齐）：
- **只重试特定异常**（网络连接错误、超时、429、部分 5xx）；参数校验失败（4xx 非 429）、权限拒绝 403、业务拒绝绝不重试。
- **重试次数上限**（如最多额外重试 2 次，总尝试 3 次）。
- **指数退避，抖动是推荐增强**：第 i 次失败等待 `base * 2^i`。`retry_with_budget` 把这个间隔截到不超过剩余预算，即 `min(base * 2^i, deadline - now)`，**没有实现随机抖动**。生产环境建议再乘一个 `0.5 ~ 1.5` 的随机因子（jitter）：打散同时失败的大量客户端，避免大家同步在第 1、2、4 秒一起重试撞车。
- **总墙钟截止时间预算（Deadline Budget）**：整个工具链只有 3 秒总预算，重试循环每次开始前检查 `deadline - now > 最小必要剩余时间` 才允许重试。例如预算只剩 100ms 了还启动一次 timeout=2s 的新尝试，纯粹浪费资源。
- **非幂等写重试前必须先查状态**：如果工具没实现服务端幂等键，超时后第一步是调 `get_operation_status(request_id)` 查上次写到底成没成，而不是盲目重发。

## 5. 草稿—确认—提交：用架构而不是提示词防误操作

对于发邮件、改配置、提交报销、下单等影响外部世界的操作，业界最稳的模式是把一个工具拆成两阶段（或三阶段）：

```text
模型提议阶段：create_draft / plan_action
  → 只写草稿表（draft_id, payload, created_by_principal, status='draft'，或返回预览计划）
  → 返回给前端结构化预览（用户看到“将向 zhang@corp.com 发送以下请假邮件，附件…”，不是看模型随口编的总结）
人类确认阶段：UI 显式勾选/点击确认（确认令牌绑定 draft_id + payload_hash + 用户身份 + 短有效期）
  → 提交执行阶段：commit_draft(draft_id, confirm_token)
  → 服务端校验确认令牌签名、payload_hash 与草稿一致、草稿未被撤销、未过期、当前用户本人有权执行
  → 携带幂等键写入正式业务系统，状态迁移为 committed
```

为什么确认令牌要绑定 `payload_hash`？防 **TOCTOU（Time-of-check to time-of-use，检查与使用之间被篡改）**：用户确认的是“发邮件给 A，正文是请假”，攻击者不能趁确认后在队列里把草稿正文改成钓鱼链接再提交。确认令牌里（或数据库确认记录里）记录当时确认的哈希，执行时重算比对即可防住。

## 6. 闭卷自测

1. 模型一次返回 3 个并行 `tool_calls`，第 2 个参数非法抛异常导致你直接 raise 中断处理、只回了第 1 个 tool 结果，下一轮调模型 API 会发生什么？正确做法是什么？
2. 为什么工具参数里允许模型传 `tenant_id` 很危险，即使你在 Prompt 里写了“不要传错的租户”？
3. 客户端为了一次重试每次生成新的 UUID 作为 `request_id`，数据库唯一索引能挡住重复工单吗？为什么？
4. 什么情况下“重试 3 次”反而让服务更容易挂掉？写出至少两条防范措施。
5. 确认令牌为什么要绑定 `draft_id` 和 `payload_hash`？

## 7. 自测参考

1. 下一轮发给 API 的历史里第 2、3 个 `tool_call_id` 缺少对应 `role="tool"` 响应，违反消息协议，API 会直接返回 400。正确做法是把参数校验错误捕获并转成 `{"error":"invalid_arguments",...}` 作为对应 `tool_call_id` 的 tool 响应消息追加回去，让协议闭合，再交模型修正参数。
2. 模型可被用户输入或检索文档间接提示注入操控，也可能单纯幻觉；模型生成的参数属于不可信输入，绝不能用来确定数据隔离边界。租户身份必须从服务端已验证会话/凭证解析注入，SQL 强制带上。
3. 挡不住。重试被当成三次全新的不同请求。幂等键必须代表“同一次业务意图”，超时/网络重试时复用同一个键。
4. 下游已因过载变慢时，无上限/无退避/瞬时同步重试会成倍放大请求量形成重试风暴（thundering herd）；对非幂等操作重试还会重复产生业务写入。防范：只重试可重试错误、指数退避+jitter、严格总截止时间预算、服务端幂等键保护、熔断降级。
5. 把用户的同意与“哪一份具体内容”做密码学/数据库绑定，防止确认之后内容在传输或队列中被篡改（TOCTOU）；同时校验确认人身份与有效期，防止拿别人的确认单越权提交。
