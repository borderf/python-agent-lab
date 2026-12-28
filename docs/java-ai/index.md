# Java AI 与混合生产架构：把后端经验变成 AI 岗位优势

很多 Java 后端转型 AI 的误区是“把 Java 丢掉，从零学 Python 全栈”。更现实的定位是：**保留你在事务、权限、工单流程、分布式系统、高并发与运维上的优势，用 Java 承载业务系统，用 Python 承载 AI 编排与模型生态**，两者通过清晰契约协作。你最终能讲清楚的不只是“我会调模型”，而是“我能把一个 AI 能力安全地接进企业现有业务系统并上线”。

## 一、模块内容

| 篇 | 主题 | 你要能回答 |
| --- | --- | --- |
| [01　Spring AI 与 LangChain4j 工程实践](./01-spring-ai-langchain4j.md) | Spring Boot 调模型、结构化输出、SSE/WebFlux、Function Calling、Java RAG、MCP Client/Server、Spring Security 与 AI 权限 | Java 侧怎么接模型、怎么流式、怎么把工具权限管住？ |
| [02　混合架构与生产交付](./02-hybrid-production.md) | Spring Boot 业务系统 + Python AI 服务、API 网关、认证透传、事务/Outbox/MQ、模型网关、限流/成本、推理部署、可观测、安全、灰度回滚 | 如何设计一个能上线、能压测、能降级、能回滚的企业 AI 系统？ |

**已合编位置**：01（Spring AI 与 LangChain4j）作为底稿、02（混合架构）作为「核心进阶」均已并入主线[第 77 课](../mainline/77-JavaAI与混合架构.md)。按主线顺序学习时直接读该课即可（第 77 课同时交付 V1.2 Java 业务系统集成）；代码面向 JDK 17+ / Spring Boot 3 编写，未在本机编译验证。

## 二、推荐的目标架构

```text
React + TypeScript
        │  HTTPS / SSE
        ▼
Spring Boot 业务系统（Java）
├── 用户、组织、角色、权限（Spring Security / OAuth2）
├── 业务流程与审批（工单、订单、状态机）
├── API Gateway（鉴权、限流、审计、计费）
└── Outbox / MQ（异步任务、可靠事件）
        │  内部契约（OpenAPI / JSON Schema / mTLS / 短时 JWT）
        ▼
Python AI 服务
├── FastAPI（/ask、/ingest、/agent/run、/eval）
├── RAG Pipeline（解析、切分、混合检索、重排、ACL）
├── Agent Runtime（循环、工具、Memory、审批、Checkpoint）
├── LangGraph / MCP
└── Evaluation（离线评测集、指标、回归）
        │
        ▼
PostgreSQL（业务库 + pgvector） / Redis / Elasticsearch
模型服务（API 或自托管 vLLM/SGLang） / Embedding / Reranker
```

**职责边界**：

- Java 负责**身份、租户、权限、审批、事务、计费、审计**等强一致/合规能力；
- Python 负责**模型调用、RAG、Agent 编排、记忆、评测**等快速演进的 AI 能力；
- 不要让 Python 直接改业务表，也不要让 Java 在数据库事务里调用慢 LLM；写操作通过明确的内部 API + 幂等键 + Outbox 完成。

## 三、学习顺序（约 12–16 小时）

1. 读 [01 Spring AI 与 LangChain4j](./01-spring-ai-langchain4j.md)，用 Spring Boot 写一个最小 `/chat`（同步 + SSE），再接一个 `@Tool` 工具并加权限校验。
2. 读 [02 混合架构](./02-hybrid-production.md)，画出你现有业务系统接入 AI 的边界图，写出认证透传、幂等、Outbox、超时降级与回滚方案。
3. 跑 `python -m examples.ai_infra_lab` 与 `python -m unittest tests.test_ai_infra_lab -v`，理解模型网关路由、熔断、限流、预算与成本核算。
4. 把主项目企业 IT 服务台的“工单审批”做成 Java 业务系统 + Python AI 服务的混合版本（或至少画出接口契约与失败时序图）。

## 四、过关标准

- [ ] 能用 Spring Boot 实现同步/流式模型调用，正确处理超时、429、5xx、截断与输出 Schema 校验。
- [ ] 能用 `@Tool`/Function Calling 定义工具，并在服务端做参数校验、租户注入、权限与幂等，而不是信任模型参数。
- [ ] 能解释 Java RAG（Spring AI ETL/VectorStore）与 Python RAG 的取舍，知道 ACL 过滤与版本切换必须放哪一层。
- [ ] 能实现或设计 Java MCP Client/Server，校验 token `aud`、隔离 stdio 日志、限制工具白名单。
- [ ] 能画出混合架构的认证透传、SSE 代理、Outbox 异步、幂等写入、超时降级与灰度回滚。
- [ ] 能算 GPU 显存/并发/TTFT/TPOT，设计压测与故障演练（模型超时、429、供应商不可用、降级恢复）。
- [ ] 能用“单次成功任务成本”而不是单次 API 价格做成本决策。
