# 10　MCP 工具联调与协议迁移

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
