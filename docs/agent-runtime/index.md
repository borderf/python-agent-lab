# Agent Runtime 与高级工程：从会调工具到能跑长任务

原理 11–14 讲清了工具协议、循环终止、持久化与 MCP；这一模块把它们组装成一套**可解释、可恢复、可评测的 Agent Runtime**，并落到两个企业级方向：长期记忆与规划执行、以及能改代码的 Coding Agent。对有 Java 后端经验的你，这一层最能复用工程能力：权限、状态机、事务、幂等、可观测、预算与降级。

## 一、Runtime 的 11 个部件

```text
Agent Runtime
├── Model Provider      多模型接入、超时/重试/降级、结构化输出
├── Context Manager     上下文预算、裁剪顺序、Prompt Cache 前缀
├── Memory Manager      短期会话记忆 + 长期事实记忆（写入门禁/冲突/遗忘）
├── Tool Registry       工具 schema、版本、幂等键、参数校验
├── Permission Policy   工具白名单、租户/角色/审批、危险操作二次确认
├── Task Scheduler      DAG/队列、并行、重试、超时、暂停/恢复
├── Sandbox             文件/网络/命令隔离，路径与出站白名单
├── Checkpoint          步骤结果、待审批状态、事件日志/重放
├── Budget Manager      token/费用/步数/墙钟预算与熔断
├── Trace               trace_id/span、输入输出摘要、错误码、审计
└── Evaluation          离线评测集 + 线上指标 + 回归门禁
```

学习目标不是背组件名，而是能回答：**每个部件解决哪类故障？去掉它会出什么问题？** 例如去掉 Budget Manager，循环可能烧光预算；去掉 Checkpoint，审批等待或崩溃后要从头重跑；去掉 Permission Policy，提示注入就能让模型调用删除工具。

## 二、三篇内容

| 篇 | 主题 | 核心产出 | 实验 |
| --- | --- | --- | --- |
| [01　Memory Engineering](./01-memory.md) | 短期/长期记忆、事实提取、写入门禁、冲突消解、遗忘、多租户隔离、记忆评估 | 一套记忆表结构与写入策略 | `MemoryStore`、`memory_impact` |
| [02　Planning 与任务执行](./02-planning.md) | ReAct、Planner–Executor、动态分解、DAG、并行、失败重规划、暂停恢复、自我检查 | 可恢复的任务编排器 | `PlanExecutor`、`plan_layers` |
| [03　Harness 与 Coding Agent](./03-harness-coding-agent.md) | Runtime 组件实现、LangGraph/SDK 取舍、受控 Coding Agent 项目 | 迷你 Runtime 与代码修改助手 | `MiniHarness`、`MiniCodingAgent` |

**已合编位置**：按顺序学主线时不必单独打开本页——01 Memory 已前置为[第 63 课](../mainline/63-手写有界Agent循环.md)的最后一步正课（第 9 步，紧接在手写循环之后、第 64 课 V0.9 Memory 验收之前），02 Planning 已并入[第 64 课](../mainline/64-LangGraph入门.md)（课内「核心进阶」），03 Harness 与 Coding Agent 已并入[第 73 课](../mainline/73-写mini-agent-sdk.md)（课内「核心进阶」）。

## 三、学习顺序（约 14–18 小时）

1. 先读 [01 Memory](./01-memory.md)：把“记忆”从“把聊天记录全塞上下文”升级为可治理的数据系统。
2. 再读 [02 Planning](./02-planning.md)：把线性 tool loop 升级为可分层、可重试、可恢复的 DAG。
3. 最后读 [03 Harness 与 Coding Agent](./03-harness-coding-agent.md)：把前两篇与原理 11–14 组装成 Runtime，并完成一个受控 Coding Agent。
4. 全程对照 `examples/agent_runtime_lab.py` 与 `tests/test_agent_runtime_lab.py`，每读一个机制就改一个测试验证。

```bash
python -m examples.agent_runtime_lab
python -m unittest tests.test_agent_runtime_lab -v
```

## 四、和现有主线的关系

- **AI 02 上下文工程**：短期记忆在上下文里，长期记忆在数据库里；两者都要做预算、权限与注入防护。
- **原理 12 Agent 循环**：循环终止条件（步数、墙钟、预算、重复、连续错误）是 Runtime 的 Budget Manager 与 Scheduler 的基础。
- **原理 13 持久化执行**：Checkpoint/事件日志/Outbox 让长任务可暂停、可恢复、副作用恰好一次。
- **原理 14 MCP**：Tool Registry 与 MCP Server/Client 对接；权限策略在 Host 侧，不能交给模型或远端 Server。
- **AI 08/09/10**：手写循环、LangGraph、MCP 联调；本模块在其上补 Memory、Planning 与 Harness 的系统设计。

## 五、过关标准

- [ ] 能画出 Agent Runtime 的组件图，并说出每个组件对应的故障模式。
- [ ] 能设计长期记忆表：租户、键、值、重要性、来源、时间、状态（active/superseded/deleted）、TTL；能解释写入门禁与冲突消解。
- [ ] 能把一个多步任务拆成 DAG，说明哪些可并行、失败如何重试/重规划、暂停后如何从 checkpoint 恢复。
- [ ] 能实现带工具白名单、预算、trace、checkpoint 的 MiniHarness，并测试越权/超预算拒绝。
- [ ] 能说明 Coding Agent 的受控边界（路径、命令、网络、人工确认）与“补丁→测试→修正→diff 审批”闭环。
- [ ] 能用同一批任务评估记忆或规划对成功率、延迟、token 成本的影响，并报告置信区间。
