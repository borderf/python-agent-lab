# 10　MCP 工具联调与协议迁移

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 60 分钟 · 先修：[14　MCP：JSON-RPC、无状态生命周期与授权安全](../foundations/14-mcp-jsonrpc-lifecycle-auth.md) · [03　工具调用、参数校验与授权](03-tools.md)

**核心原理（先懂再写）**
- MCP 是 **JSON-RPC 2.0 上的工具/资源/提示协议**：请求靠 `id` 配对（允许乱序响应），通知（notification）没有 `id` 且不产生响应；协议错误（`error` 对象）与业务工具失败（正常 result 里的 `isError: true`）要分开处理。
- stdio 传输中 stdout 只能承载 JSON-RPC 消息，任何 `print()` 调试输出都会污染协议流导致客户端解析失败，日志必须写 stderr。
- 协议版本演进要区分：`2025-11-25` 有 initialize/initialized 握手与 `Mcp-Session-Id`、SSE 恢复；`2026-07-28` 去除握手与会话、改用 `_meta` 携带协议版本与能力、新增 `server/discover` 与 `subscriptions/listen`、以 MRTR（`InputRequiredResult`）支持多轮请求，并弃用 Roots/Sampling/Logging 与 DCR（转 CIMD）。
- 授权用 OAuth 且必须校验 token 的 `aud` 等于本 Server 规范 URI，防止给 A 服务签发的 token 被拿去调 B 服务；严禁把用户 token 原样透传给下游第三方 API（Token Passthrough）。
- 工具描述与返回内容都是不可信输入：防工具描述投毒与 Rug Pull（上线后改描述）、防混淆代理人（Confused Deputy），本机 stdio 配置里的 `command` 启动命令本身也需要人工审查。

**最小动手验收**
- 运行 `python -m examples.mcp_lab` 与 `tests/test_engineering.py::test_stdio`，确认协议版本、返回内容与非法输入拒绝。
- 用 `examples/principles_lab.py` 的 `JsonRpcDispatcher` 与 `validate_token_audience` 写测试：乱序响应按 id 配对、通知无响应、业务 `isError` 不产生协议 error。

**主线下一步**：[11　Skills、子智能体与浏览器操作](11-skills.md) · [12　Agent 循环、状态机、终止性与多智能体成本](../foundations/12-agent-loop-state-machine.md) —— 协议与工具就绪后，看 Skills、子智能体与浏览器操作的取舍
:::

接 [08 W05 MCP](../karovia-roadmap/08-AI-Agent-框架与源码/W05-MCP协议详解.md)。原课示例有初始化握手。阅读新版规范时看到它被移除，先查两端实现使用的协议日期。SDK 包版本和协议版本是两个维度。

## 跑一对真正通信的本地进程

```powershell
python -m pip install -r requirements-agent.txt
python -m examples.mcp_lab
```

`examples/mcp_lab.py` 从当前 Python 解释器启动子进程，传入 `serve`。父进程建 ClientSession，列出工具、查询 VPN 公告、再传一个空问题。固定 `mcp==1.30.0` 的实验输出应包含下面两行，日志可能穿插出现。

```text
2025-11-25 ['find_notice']
{'result': ['F2']} 空输入报错 True
```

这里**工具也可以只读**。find_notice 执行检索并返回候选编号。资源适合让客户端按地址读取原文，提示模板可封装重复的问答步骤。标准输入输出承载协议消息，服务端普通日志应走 stderr。排查时先看子进程能否导入模块，再看协议、工具列表、参数和结果，最后才接模型。

## 对照原文看迁移差异

| 检查项 | 本实验使用的 [2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) | [2026-07-28 修订](https://modelcontextprotocol.io/specification/2026-07-28/changelog) |
| --- | --- | --- |
| 启动 | initialize 协商，之后发送 initialized 通知 | 移除这对握手，每个请求在 `_meta` 带协议版本与客户端能力 |
| 状态 | 部分远程实现使用协议会话 | 移除协议层会话和 `Mcp-Session-Id`，跨调用业务状态用显式句柄 |
| HTTP 路由 | 遵照旧端实现 | 核对 Streamable HTTP 的方法头及适用的名称头要求 |

升级时为旧客户端、新客户端分别准备兼容测试。先用双方共同支持的版本联调。只删掉 `initialize()` 不能把 1.x 客户端升级成新版。新规范的迁移点来自官方变更记录，配套程序实测范围是表格中间一列。

## 接到企业系统前

工具描述可以帮助选择，无法授予权限。只暴露服务台需要的查询，服务端再次检查身份，限制返回行数和字段。远程服务要验证令牌确实签发给自身，下游访问使用面向下游的授权，避免原样转发。参考 [MCP 安全实践](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices)。

**过关**　给工具返回值加上修订号，先让旧断言失败，再修改客户端解析并写兼容测试。解释为什么工具能列出、参数能通过、操作被允许是三件事。
