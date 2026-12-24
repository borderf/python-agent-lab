# 企业 IT 服务台实验

::: tip 本站导学：定位、原理与勘误

**学习定位**：导航页 · 精读 · 建议 15 分钟 · 先修：[学习主线目录](../mainline/index.md) · [00　把已有后端经验用到 AI 项目里](../ai/00-bridge.md)

**核心原理（先懂再写）**
- 整个实践体系围绕同一个主项目——**企业 IT 服务台**：只读问答（Python/检索）→ 工单写入（后端/幂等）→ 前端流式与审批 UI → Agent 循环 → 审批恢复 → MCP 暴露。
- 每个实验文件都故意保持小而可读，目的是让你能把机制抄进主项目，而不是直接调用一个黑盒库；测试文件就是验收标准。

**最小动手验收**
- 先跑通 `python -m examples.helpdesk`、`python -m examples.retrieval_lab` 与 `python -m unittest discover -s tests -v`，确认本地基线。
- 在三个方向（Python/Web/后端）中选择与你当前阶段匹配的一篇进入。

**主线下一步**：[Python　从六个语言练习到文档导入](python.md) · [Web　让前端正确展示证据和失败](web.md) · [后端　从 FastAPI 到可重试的工单事务](backend.md) —— 按当前阶段选择对应实践页
:::

一家虚构企业有四条公开制度，一条仅乙部门可见的公告，一条已废止的旧规。让员工查到正确的原文，证据不足时明确说不知道。需要办事时，先生成草稿，再由有权限的人确认。

## 在本机跑起来

在已下载的 [项目代码](https://github.com/borderf/python-agent-lab) 根目录激活 Python 3.12 环境。实验无需云端密钥。如果配置过本地模型，在当前 PowerShell 执行 `$env:HELPDESK_MODEL=""`，先使用离线规则。

```powershell
python -m pip install -r requirements.txt
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m uvicorn examples.helpdesk:app --host 127.0.0.1 --port 8000
```

打开 [本机接口调试页](http://127.0.0.1:8000/docs)，展开 POST /ask，点 Try it out，输入 `{"question":"VPN 申请入口"}`，执行后应看到 `quote`、`F2` 和申请原文。改为 `VPN 报销标准` 应返回 `unknown`。用 Ctrl+C 停掉服务。

## 哪些已经能跑

本课先完成 `/ask` 验证。下表后两项会在 Agent 阶段动手，想预览时可在停止服务后运行下面的命令。

```powershell
python -m pip install -r requirements-agent.txt
python -m examples.approval_lab
python -m examples.mcp_lab
python -m unittest discover -s tests -v
```

最后一条命令应以 `OK` 结束。若显示 `skipped`，检查跳过原因和安装依赖所用的解释器。MCP 测试会启动本地 Python 子进程。LangGraph 演示使用临时 SQLite 文件，结束后自动清理。

| 文件 | 实现范围 | 动手改一个条件 |
| --- | --- | --- |
| `examples/retrieval_lab.py` | 字面检索、手工向量或可选本地嵌入、RRF | [加入没见过的说法](../ai/05-search.md) |
| `examples/helpdesk.py` | 只读 FastAPI、规则选文或本地模型选文 | [复现误答并分组评测](../ai/06-evals.md) |
| `examples/approval_lab.py` | 独立的 LangGraph 审批与模拟工单回执 | [重启和重复提交](../ai/09-graph.md) |
| `examples/mcp_lab.py` | 本地标准输入输出，只读工具 | [验证兼容性](../ai/10-mcp.md) |

## 自己完成的毕业项目

沿用制度导入器的数据，先写只读查询，再做提问界面。服务端从登录态确定身份，问答只读，另一个接口保存待确认工单，人工确认时重验权限、写入并返回可查询的单号。保留回放测试。

配套代码没有接入公司身份系统、真实工单平台或生产向量库。`/ask` 不会创建工单。当前先验证查询，毕业演示时再补齐身份校验、审批与重复提交的记录。
