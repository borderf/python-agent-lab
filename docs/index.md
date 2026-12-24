# 全栈 AI Agent 工程学习路线

沿着 Karovia 的 00–09 章学习，做一个能查制度、引用原文、经确认后创建工单的 **企业 IT 服务台**。原课保留章节和 W 编号。每篇顶部的「本站配套」通往对应实验。

**[按原章节继续学 →](./karovia-roadmap/index.md)**　　[按岗位选课](./ai/13-portfolio.md)　　[直接跑项目](./practice/index.md)

## 你学到哪里了？

| 现在的进度 | 下一步 | 今天做到什么程度 |
| --- | --- | --- |
| 刚开始学 Python | [01 语言基础](./karovia-roadmap/01-Python-从零到源码/W01-语法基础.md) → [自己的六个练习](./practice/python.md) | 能查出哪一行数据不合格 |
| 已经能写后端 | [工程摸底](./ai/00-bridge.md) → [接口与数据库](./practice/backend.md) | 解释跨租户请求为什么被拒绝 |
| 正在学 07 | [模型接入](./ai/01-model.md) → [RAG 检索](./ai/05-search.md) → [评测](./ai/06-evals.md) | 复现一次引用正确、回答错误 |
| 正在学 08 | [执行循环](./ai/08-loop.md) → [审批恢复](./ai/09-graph.md) → [MCP](./ai/10-mcp.md) | 服务重启后只创建一张工单 |
| 基础学完，准备进阶 | [AI 数学与大模型底层](./ai-core/index.md) → [企业级 RAG 实战](./rag-advanced/index.md) → [Agent Runtime](./agent-runtime/index.md) | 能推导 KV 显存与 8 级 RAG 指标 |
| 准备面试 | [生产排查](./ai/12-ops.md) → [面试专项](./interview/index.md) → [五分钟答辩](./ai/13-portfolio.md) | 演示一次失败，拿测试证明修复 |

## 第一轮只做一个问题

问“VPN 报销标准”。资料库只有 VPN 申请流程，检索器仍会命中。你需要找出错在召回、回答选择，还是业务根本没提供证据。先[跑出基线](./practice/index.md)，再回到 [07、08 逐周精讲](./ai/index.md)。每次只改一个变量，保存输入、观察和下一步。

## 查资料

[00–09 目录](./karovia-roadmap/index.md) · [全栈练习](./practice/index.md) · [原书资源](./karovia-roadmap/_资源库/资源总览.md) · [代码与离线阅读](https://github.com/borderf/python-agent-lab)

**进阶模块**：[AI 数学与大模型底层](./ai-core/index.md) · [企业级 RAG 实战](./rag-advanced/index.md) · [Agent Runtime](./agent-runtime/index.md) · [Java AI 与混合生产架构](./java-ai/index.md) · [企业项目演进](./project/index.md) · [面试与求职专项](./interview/index.md)
