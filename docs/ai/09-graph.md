# 09　LangGraph 审批、恢复与幂等

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 60 分钟 · 先修：[13　持久化执行、重放决定论与事务 Outbox](../foundations/13-durable-execution-replay-outbox.md) · [11　工具调用协议、权限与幂等副作用](../foundations/11-tool-calling-auth-idempotency.md) · [08　从工作流到有边界的 Agent](08-loop.md)

**核心原理（先懂再写）**
- Checkpoint 保存的是**图执行状态**，不是外部副作用。节点在 `interrupt()` 恢复时**从头重跑**，所以 `interrupt()` 之前的代码必须可重入且不能放不可撤销的外部写操作。
- “恰好一次”是工程错觉：LLM 调用、HTTP 请求、数据库写入都可能成功但响应/落盘前崩溃。可靠做法是**外部幂等键 + 唯一约束 + 查询回执**，恢复时先查状态再决定是否重做。
- 审批必须绑定“谁 + 什么草稿 + 内容指纹”：用户确认的是某一版具体内容（`draft_id + payload_hash + principal`），审批前内容被篡改或换人确认都必须拒绝（防 TOCTOU）。
- 重放决定论：重放时不能重新调 LLM 或重新取当前时间/随机数；必须把首次 LLM 响应、随机值、时间戳作为事件写入日志/状态，重放读取固定值，否则分支会分叉。

**最小动手验收**
- 运行 `python -m examples.approval_lab`（需 `requirements-agent.txt`），再跑 `tests/test_engineering.py::test_restart_and_replay`，解释重复投递后回执仍只有一条的原因。
- 用 `examples/principles_lab.py` 的 `DurableWorkflow` 模拟“副作用已提交但完成事件未落盘”的崩溃窗口，验证业务幂等表让扣款只发生一次。

**主线下一步**：[10　MCP 工具联调与协议迁移](10-mcp.md) · [14　MCP：JSON-RPC、无状态生命周期与授权安全](../foundations/14-mcp-jsonrpc-lifecycle-auth.md) —— 持久化工作流之后，学习把工具标准化暴露给模型的 MCP 协议
:::

跟读 [08 W03 入门](../karovia-roadmap/08-AI-Agent-框架与源码/W03-LangGraph入门.md)、[W04 进阶](../karovia-roadmap/08-AI-Agent-框架与源码/W04-LangGraph进阶.md)、[W11 源码](../karovia-roadmap/08-AI-Agent-框架与源码/W11-LangGraph源码导读.md)。

## 先观察两份数据库

```powershell
python -m pip install -r requirements-agent.txt
python -m examples.approval_lab
```

打开 `examples/approval_lab.py`，从 `demo` 向上读。实验使用 LangGraph 1.2.20 和 SQLite 检查点包 3.1.3。第一次进入 review 返回待确认的 R1、vpn。关闭连接、重建图，并用同一个 `thread_id` 恢复。代码在同一进程内重建图，模拟重启时重新加载持久状态。换成仅驻内存的 saver 就不能靠重新构造实例找回旧检查点。

| 存储 | 保存什么 | 不能证明什么 |
| --- | --- | --- |
| graph.db | 流程进度、中断位置和状态 | 不能证明外部工单只创建一次 |
| business.db | R1 对应的工单类别与唯一回执 | 不能证明本次请求人有审批权限 |

第一轮拒绝，不应出现业务表写入。第二轮通过，程序额外重放一次写操作，回执总数仍是 1。两轮各自使用临时目录。实验结束文件自动清理。

## 为什么恢复时可能再次执行

`interrupt` 暂停流程。以 `Command(resume=...)` 重入时，节点从头执行，运行到相应中断位置才拿到恢复值。把写工单放在 interrupt 前，首次就可能越过确认，还可能在恢复时重复。把写入单独放在通过分支，并让写入本身可重放。参考 [LangGraph 中断规则](https://docs.langchain.com/oss/python/langgraph/interrupts) 和 [持久化机制](https://docs.langchain.com/oss/python/langgraph/persistence)。

设想业务表已经提交，进程恰好在图记录完成前退出。恢复后又进入 open_ticket。`INSERT ... ON CONFLICT DO NOTHING` 避免重复，接着核对已有类别，防止同号不同请求被静默当作成功。若调用第三方系统，应把相同的幂等键传过去，或者先查询外部结果。仅在本地写一条“已调用”标记仍有崩溃窗口。

## 把审批做成业务操作

本例只模拟 True 和 False。字符串 `"false"` 在 Python 条件判断里为真，示例用 `choice is True` 避免误批。真实服务必须核对审批人身份、组织、工单参数、草稿版本和有效期，拒绝过期或被修改的草稿。thread_id 是定位流程的键，不能作为访问凭证。

**过关**　读 `tests/test_engineering.py` 的 `test_restart_and_replay`，找到不同类别冲突断言。下一步将申请和恢复拆成两个命令，固定数据库路径，退出一次进程再恢复。写出“中断前、业务提交后、确认被拒绝”三个时点各自允许的回执数。
