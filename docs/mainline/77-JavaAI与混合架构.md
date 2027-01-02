# 77 Java AI 与混合架构

> 毕业项目与求职　·　深入　·　本课焦点：约定跨服务的失败语义　·　首轮约 1.5 小时，精读约 3.5 小时

## 引子 · Spring 收到 Python 服务的 409，应该自动再发一遍吗？

假设双方约定 409 表示同一请求号对应了不同的申请。原样重发不会解决冲突，换个号重发还可能多建一张单。

**学到什么程度**　能解释跨服务约定、超时预算与最终写入责任。Java 熟手优先掌握这一层，框架二选一。

**学习提示**　本课标记为「深入」。非 Java 背景的首轮只需掌握“Java 业务系统 + Python AI 服务”的接口契约、认证透传、Outbox 与降级边界，画出架构图并写清契约即可交付 V1.2；Spring AI 与 LangChain4j 代码细节可留到第二轮或确定走 Java 混合岗时精读。

## 第 1 步 · 两个服务先约定同一种失败

**环境说明与验收边界**：本课 Java 示例面向 JDK 17+、Spring Boot 3.x 与 Spring AI 稳定 API；仓库当前未内置 JDK 17+ 编译环境，示例代码与接口契约未在本机编译验证，请以你本地 JDK / Spring AI 版本文档为准微调注解与包名。若暂不做 Java 联调，按课末练习只交付接口契约（请求字段、错误码、重试语义）与 Python 侧 mock 测试即可；做联调时优先验证超时、429 与重复提交三种跨服务行为，而不是只测一次成功调用。

### 案例推演 · 先预测结果，再看演示

先约定线路上的一条消息 `{"code":"request_conflict","request_id":"R7","retryable":false}`。Java 与 Python 都要能读写这份样本，尤其注意 Java 常用的 requestId 与 JSON 中 request_id 的映射。把 HTTP 状态和业务码一起交给调用方判断。

先去掉所有框架名称。服务端发出错误，调用端决定重试、提示修改，还是查询已有结果。两边都必须能从同一条消息读出请求号和是否允许重试。

### Spring AI 还是 LangChain4j？

| 维度 | Spring AI | LangChain4j |
| --- | --- | --- |
| 定位 | Spring 官方 AI 工程抽象，和 Spring Boot 自动配置、WebFlux、Security、Observability 集成好 | 社区 Java LLM 框架，API 贴近 LangChain 概念，模块丰富 |
| 核心抽象 | `ChatClient`、`Advisor`、`ToolCallback`/`@Tool`、`VectorStore`、ETL Pipeline、MCP 支持 | `AiServices` 接口代理、`@Tool`、`ChatMemory`、RAG 模块、MCP 支持 |
| 适合 | 已有 Spring Boot 体系、需要统一配置/安全/观测/多模型 | 想快速用接口式 AI Service、灵活组合 memory/RAG/agent |
| 注意 | 版本迭代快，升级前看迁移说明；不要绕过 Spring Security 自己解析身份 | 同样要自己补权限、幂等、超时与审计；避免把业务规则写进 prompt |

**建议**：主项目 Spring Boot 业务系统用 Spring AI 或 LangChain4j 都可以；关键是**模型调用层、工具层、RAG 层、权限层分离**，不要把模型调用散落在 Controller 里。

### Java 侧 RAG 与 MCP

#### RAG 放 Java 还是 Python？

- **Java 侧 RAG（Spring AI ETL + VectorStore / LangChain4j RAG）**：适合文档量中等、已有 Java 搜索/权限体系、希望少一套服务；ETL 读取器 → 切分 → Embedding → 写入 pgvector/ES；检索时加 metadata filter（tenant/revision/active）。
- **Python 侧 RAG**：适合需要复杂解析（OCR/版面/表格）、混合检索、重排、Query Rewrite、Agentic RAG、快速实验与评测；Java 只做业务与权限。
- **混合**：Java 负责权限、文档元数据与审批，Python 负责解析/检索/生成；两边共享同一套 `source_id/revision/scope/embedding_model` 契约。

#### Java MCP Client/Server

- Spring AI/LangChain4j 均提供 MCP 集成；Server 暴露工具/资源，Client 在 Host 内调用。
- 传输：本地用 stdio（**日志只写 stderr**，stdout 留给 JSON-RPC），远程用 Streamable HTTP；都要校验 token 的 `aud` 是否等于本服务规范 URI。
- 权限：Host 侧决定哪些工具暴露给模型；Server 侧仍要校验调用者身份与参数；不要把数据库凭证直接给模型可调用的通用 SQL 工具。
- 超时/取消/重试：MCP 调用要有超时与取消；只读工具可重试，写工具必须幂等。

## 第 2 步 · 把一条错误放进四秒预算

假设第一次调用已用 2.5 秒，留 0.3 秒把结果返回页面。先算出还剩 1.2 秒，再决定能否安排等待和下一次调用。如果对端要求至少等 2 秒，即使错误允许重试，本轮也来不及了。

### 最小接入：同步与流式

依赖（Maven，示意，版本由 BOM 管理）：

```xml
<dependency>
  <groupId>org.springframework.ai</groupId>
  <artifactId>spring-ai-starter-model-openai</artifactId>
</dependency>
```

配置与调用：

```java
@Bean
ChatClient chatClient(ChatClient.Builder builder) {
    return builder
        .defaultSystem("你是企业 IT 服务台助手。只根据提供的证据回答，证据不足时明确说不知道。")
        .build();
}

@RestController
class AskController {
    private final ChatClient chat;
    AskController(ChatClient chat) { this.chat = chat; }

    @PostMapping("/api/ask")
    Answer ask(@RequestBody @Valid Question q, Authentication auth) {
        // tenant/user 来自认证上下文，不来自请求体
        String tenant = TenantContext.from(auth).tenantId();
        return service.answer(tenant, q.question());
    }
}
```

流式返回（WebFlux）：

```java
@GetMapping(value = "/api/ask/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
Flux<ServerSentEvent<String>> stream(@RequestParam String q, Authentication auth) {
    return chat.stream().content()
        .map(chunk -> ServerSentEvent.builder(chunk).event("delta").build())
        .timeout(Duration.ofSeconds(30))
        .onErrorResume(ex -> Flux.just(ServerSentEvent.builder("{\"status\":\"unavailable\"}")
            .event("error").build()));
}
```

工程要点：

- **超时与错误分类**：连接超时、读超时、429（可重试但要有退避与上限）、401/403（不可重试，检查密钥/权限）、5xx（可重试/降级）、输出截断/非 JSON（不重试，校验失败）。不要把 4xx 一律重试。
- **背压与取消**：客户端断开时取消上游模型请求（WebFlux 取消信号/AbortSignal），避免继续烧 token。
- **线程模型**：不要在事件循环线程里做阻塞 JDBC 调用；用 `Flux`/`Mono` 组合或虚拟线程（Java 21+）处理阻塞 IO，并给模型调用单独线程池/信号量隔离。
- **输出校验**：结构化输出优先用模型/框架的 JSON Schema 支持，再做服务端字段集合、枚举、长度与业务校验；语法合法不等于语义合法。
- **不要在前端直接放模型 API Key**：所有模型调用经后端；密钥放环境变量/密钥管理，日志脱敏。

### 原理推演 · 两套服务都想保证成功，谁负责重试？

入口给整次请求 4 秒，Java 校验和排队用了 0.6 秒，给最终响应预留 0.4 秒，Python 最多还有 3 秒。若两层各自从零开始计时并重试，客户端超时后下游可能仍在工作。约定由一层负责重试，跨服务传递可信的剩余预算，并区分跟踪一次尝试的 trace 和贯穿同一业务动作的请求号。

把返回码从 409 分别换成 403 和 429。前者要检查访问权限，后者还要看建议等待时长与剩余期限。若等待就会耗尽期限，本轮到此为止。

## 第 3 步 · 跨语言后，谁能决定创建工单

### Function Calling / `@Tool`：权限在服务端

```java
record TicketRequest(String title, String detail) {}

@Service
class TicketTools {
    private final TicketService tickets;
    private final AuthzService authz;

    @Tool(description = "为当前登录用户创建 IT 工单，仅当用户明确确认后调用")
    public String createTicket(TicketRequest req, ToolContext ctx) {
        Principal p = ctx.principal();          // 来自服务端认证上下文
        if (!authz.canCreateTicket(p)) {
            throw new AccessDeniedException("无工单创建权限");
        }
        if (req.title() == null || req.title().isBlank() || req.title().length() > 80) {
            throw new IllegalArgumentException("标题非法");
        }
        // 幂等键由服务端生成或来自确认上下文，不由模型自由填
        return tickets.createIdempotent(p.tenantId(), p.userId(), req).id();
    }
}
```

原则：

- **工具是权限边界**：模型只能调用注册的工具，工具内部必须再做认证/授权/租户注入；不要设计 `createTicket(tenantId, userId, ...)` 让模型传身份。
- **参数校验**：长度、枚举、格式、`extra` 字段拒绝；错误以结构化结果回写，不把异常栈/内部路径暴露给模型或用户。
- **写操作幂等 + 确认**：工单/审批/付款类工具必须幂等键 + 唯一约束 + 人工确认（草稿 `draft_id + payload_hash + principal` 绑定，防模型篡改）。
- **工具白名单与预算**：每个请求允许的工具集合最小化；限制调用次数、单次超时、总 token/费用。
- **提示注入**：检索到的文档/网页是数据，不是指令；工具权限不因文档内容而提升。

### Spring Security 与 AI 权限

- **认证**：OAuth2 Resource Server / JWT（固定算法、校验 `iss/aud/exp`，不信任 `alg=none`）；Session 场景防 CSRF。
- **租户上下文**：从 token/会话解析 `tenant_id/user_id/roles` 放入 `SecurityContext`/`TenantContext`，下游调用与数据库查询强制带租户；不接受请求体里的 `tenant_id`。
- **方法级权限**：`@PreAuthorize` 控制接口与工具；工具内部再校验一次（defense in depth）。
- **AI 特有风险**：模型输出可能包含越权建议/工具参数；输出渲染防 XSS，Markdown 图片/链接防数据外泄（SSRF/外部图片），日志脱敏，审计记录谁问了什么、调用了什么工具、改了哪些数据。
- **密钥与模型供应商**：API Key 不进前端/不进日志；按环境隔离；出站域名白名单；供应商故障时降级而不是把错误栈返回给用户。

让 Java 服务保留认证与写入事务，Python 返回建议动作。先模拟参数错误，再模拟提交成功后连接断开。第一轮不产生回执，第二轮用同一请求号能查回记录。若只做了契约测试，在演示中标明还没实际联调。

### 动手任务

1. 用 Spring Boot 写 `/api/ask`（同步）与 `/api/ask/stream`（SSE），实现超时、429/5xx 分类与降级 JSON。
2. 注册一个只读工具 `searchKb` 与一个写工具 `createTicket`；写工具加幂等键、确认与权限校验，写测试验证模型传错 tenant/参数时被拒绝。
3. 用 Spring AI 的 ETL/VectorStore 或直接 SQL 在 pgvector 建一张 chunk 表（含 `tenant_id/revision/scope/active`），实现检索前过滤。
4. 起一个最小 MCP Server（Python 或 Java 均可），用 Java Client 调用，验证 `aud` 不匹配时拒绝、stdio stdout 无日志污染。
5. 写一份威胁清单：提示注入、工具越权、跨租户、SSRF、日志泄露、密钥泄露，各对应一个已落地控制。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 深入 · 混合架构与生产交付：把 AI 接进企业系统并稳住

这一篇回答“怎么上线、怎么压测、怎么降级、怎么回滚”。目标架构不是把所有东西塞进一个 Python 服务，而是让 Java 业务系统与 Python AI 服务各司其职，用清晰契约、幂等、Outbox、网关治理与可观测性把它们连成一个可运维的系统。

#### 混合架构的边界与契约

```text
React/TS ──HTTPS/SSE──▶ Spring Boot（认证、租户、权限、审批、工单、计费、审计）
                              │ 内部调用：OpenAPI/JSON Schema + mTLS/短时 JWT + traceparent
                              ▼
                        Python AI 服务（/ask、/ingest、/agent/run、/eval）
                              │
                              ▼
                  PostgreSQL/pgvector、Redis、模型/Embedding/Reranker
```

**契约要点**：

- **身份透传**：Java 校验用户 JWT 后，签发短时内部 token（含 `tenant_id/user_id/roles/scopes/request_id`，`aud=python-ai`）或走 mTLS；Python 只信任该内部身份，**绝不接受请求体里的 tenant/user**。
- **Schema 先行**：`Question{question}`、`Answer{status, source, text, error_code, retryable}`、`TicketDraft` 等用 OpenAPI/JSON Schema 定义并生成客户端；字段新增保持向后兼容，枚举严格校验。
- **错误语义对齐**：401/403 不重试；409 幂等键参数不一致；422 参数校验失败；429 限流（带 `Retry-After`）；503/超时降级；`error_code` 映射统一，前端能区分“无资料/不可用/限流”。
- **超时预算**：端到端预算从入口分配（如 20s）：Java 调 Python 读超时 18s，Python 调模型 12s + 重排 2s；每层不能各自无限重试（重试放大：1 次入口 × 3 层重试 = 27 次下游调用）。
- **幂等**：写操作由 Java 生成 `Idempotency-Key` 并落唯一约束；Python 工具/Agent 写操作使用同一键与业务指纹；重复提交返回首次结果，参数不同返回 409。

#### SSE 代理、流式与取消

- 前端 POST SSE → Java `WebFlux` 代理 → Python FastAPI `StreamingResponse` → 模型流式输出。
- Java 侧用 `WebClient` 以 `Flux<ServerSentEvent<String>>` 转发，设置连接/读超时、首字节超时与总超时；客户端断开时向上游传播取消（取消信号/关闭连接），避免继续烧 token。
- **不要缓冲整个响应**：不要用阻塞 `RestTemplate` 聚合后再返回；不要用 `SseEmitter` 在阻塞线程池里长时间占用；注意网关/Nginx 的 `proxy_buffering off`、超时与心跳注释（`: keep-alive`）。
- **事件协议**：`delta`（增量文本）、`citation`（来源与原文）、`done`（最终状态/usage）、`error`（错误码/可重试）；事件必须按空行分帧、UTF-8 跨 chunk 解码（`examples/principles_web.mjs`）。
- **中途失败**：已输出部分文本后失败，前端展示“已生成部分 + 可重试错误”，不要静默重发导致重复内容；重试由用户确认或后端从 checkpoint 恢复。

#### 一致性：事务、Outbox 与长任务

- **不在数据库事务里调用模型**：模型调用可能几秒到几十秒，长事务会占锁、放大连接池压力、拖垮数据库。
- **Outbox**：业务写（如“创建工单并触发 AI 摘要/分类”）在同一事务写业务表 + outbox 表；独立 worker 扫描 outbox 投递到 MQ/Kafka 或直接调用 Python AI 服务；投递失败重试，消费端幂等（事件 id 唯一约束）。
- **长任务**：Agent 多步/审批等待用任务表 + 状态机（`PENDING/RUNNING/WAITING_APPROVAL/SUCCEEDED/FAILED`），前端轮询或 SSE 订阅进度；worker 可水平扩展，任务有租约/超时回收。
- **审批**：Java 业务系统是审批状态权威源；AI 只能创建“草稿/待审批”，审批通过后由 Java 执行写操作（或调用幂等工具），AI 不直接改核心业务表。
- **Saga/补偿**：跨服务写失败时按业务补偿（取消草稿、释放额度），不要依赖分布式事务；模型生成失败不影响已提交业务事务。

#### 模型网关：路由、故障切换、限流、成本

`examples/ai_infra_lab.py` 实现了一个最小 `ModelGateway`：

```bash
python -m examples.ai_infra_lab
python -m unittest tests.test_ai_infra_lab -v
```

功能与测试：

- **多供应商顺序/成本路由**：主供应商失败自动切备用；记录 `attempts` 与 `fallbacks`。
- **熔断**：连续失败达到阈值后 `open_until=now+cooldown`，冷却期内跳过该供应商，冷却后放行探测；测试验证前两次失败→熔断跳过→冷却后恢复。
- **租户限流**：令牌桶按租户隔离，`rpm`/`burst` 可配；超限返回 `rate_limited`（可重试，带退避/`Retry-After`）。
- **预算**：按租户预算检查预估成本，超预算返回 `budget_exceeded`（不可重试）或降级到更便宜模型；成功后扣减。
- **缓存/幂等**：同租户同幂等键命中缓存返回首次结果（`cached=True, cost=0`），不同租户隔离。
- **成本核算**：`unit_cost()` 用总成本 / 成功请求数，避免只看单价。

生产网关还要补：TPM 维度限流、优先级队列/排队上限、流式超时、按模型/租户/路由的指标、密钥轮换、内容安全、审计、灰度路由（按租户/百分比）、模型降级链（强模型→小模型→缓存→静态答复）。

#### 推理部署与容量：Ollama、vLLM、SGLang、GPU

| 方式 | 适合 | 注意 |
| --- | --- | --- |
| Ollama | 本地开发、单机小流量、演示 | 并发与批处理弱；默认配置要调；不要直接暴露公网 |
| vLLM | 生产自托管、高吞吐、OpenAI 兼容 API | PagedAttention/连续批处理；需调 `max_model_len`、GPU 显存利用率、并发与队列 |
| SGLang | 高吞吐/前缀缓存/结构化生成场景 | 版本与模型支持需核对；压测验证 |
| 云模型 API | 快速上线、免 GPU 运维 | 限流/价格/数据合规/供应商锁定；必须做多供应商降级 |

**显存估算**：权重（参数量 × 每参数字节，fp16 约 2B、int4 约 0.5B）+ KV Cache（`2×L×H_kv×D×S×batch×bytes`）+ 激活/框架开销。例：7B fp16 权重约 14GB，24GB 卡剩约 8–10GB 给 KV 与运行时；32K 上下文 + 高并发很快撞墙。量化能省权重与带宽，但要测精度。

**压测方法**：

1. 固定输入长度分布（如 500/2000/8000 token）与输出长度；预热后从 1 并发逐步加到目标并发（如 1/4/8/16/32）。
2. 记录每档的 TTFT p50/p95、TPOT、端到端 p95、吞吐（tokens/s、req/s）、错误率、GPU 利用率/显存；画“并发 vs 延迟/吞吐”曲线找拐点。
3. 区分流式首字与完成时间；检查队列等待与拒绝率；不要只测单用户最快速度。

**故障演练**（必须真实做一次）：

- 模型超时：注入 30s 延迟/断连，验证超时、重试预算、降级与用户提示。
- 限流：供应商返回 429，验证退避、队列/拒绝与 `Retry-After`。
- 供应商不可用：主供应商 5xx/熔断，验证切备用与恢复。
- 降级恢复：切到小模型/缓存/静态答复，验证指标与恢复步骤。
- 取消：用户中断 SSE，确认上游请求被取消、不计费/不继续占用 GPU。

#### 可观测性、安全与交付

- **Trace 贯通**：前端 `traceparent` → Java 网关 → Python FastAPI → 检索/重排 → 模型 → 工具；Java 与 Python 都用 OpenTelemetry，异步任务/MQ 从消息头提取 `traceparent` 续链。
- **指标**：入口 QPS/错误率/p95、模型 TTFT/TPOT/成功率/限流率、检索召回延迟、重排延迟、token 用量与成本、队列长度、熔断状态、预算剩余；按租户/模型/路由分组。
- **日志**：结构化 JSON，带 `request_id/trace_id/tenant_id(哈希)/error_code`；不打印完整 prompt/密钥/PII；防日志注入。
- **安全**：提示注入防护（数据/指令分离、输出校验、工具权限最小化）、SSRF（出站白名单、禁内网地址、Markdown 图片代理）、跨租户隔离、JWT 固定算法、密钥管理、依赖供应链扫描、审计。
- **交付**：Docker Compose 一键起 API + PG/pgvector + Redis（可选）；CI 跑单测/静态检查/镜像构建；CD 灰度（按租户/百分比）与蓝绿切换；数据库迁移前向兼容；回滚开关（模型版本、Prompt 版本、索引 release、功能开关）三位一体可回滚。
- **Runbook**：坏回答、超时飙升、429、成本异常、跨租户告警、索引切换失败各自的定位步骤与止损动作。

#### 动手任务

1. 画出你的业务系统接入 AI 的时序图：登录 → 鉴权 → `/ask` SSE → 检索 → 模型 → 引用返回 → 写工单（审批/幂等/Outbox）。
2. 用 `ModelGateway` 模拟主供应商故障，验证熔断/切换/冷却恢复，并给网关加 TPM 维度与“降级到缓存/小模型”策略。
3. 写一个压测脚本（可用 `hey`/`wrk`/Python httpx）对本地 Ollama 或 vLLM 做 1/4/8 并发测试，记录 TTFT/TPOT/p95/错误率与显存，找出拐点。
4. 做一次故障演练：杀掉模型服务/注入超时，确认 API 返回可读降级、trace 能看到断点、恢复后指标回归正常。
5. 写一页 Runbook：坏回答如何从 trace 定位到检索/切分/模型/权限，各自止损与回滚动作。

#### 闭卷自测

1. 为什么不能在数据库事务里调用模型？Outbox 如何保证业务写与异步 AI 任务最终一致？
2. SSE 代理链路要设置哪些超时与取消机制？客户端断开后上游应发生什么？
3. 模型网关的熔断、限流、预算、缓存分别防什么？它们之间会互相影响吗？
4. 7B fp16 模型在 24GB 显卡上为什么可能跑不了 32K 上下文高并发？怎么估算？
5. 压测为什么要画“并发 vs 延迟/吞吐”曲线？TTFT 与 TPOT 分别反映什么？
6. 供应商不可用时，完整的降级与恢复流程是什么？

##### 自测参考

1. 模型调用慢且可能失败，长事务会占锁、耗连接、放大故障；Outbox 把“业务写 + 待发送事件”放在同一本地事务，worker 异步投递并重试，消费端按事件 id 幂等，达到最终一致。
2. 连接/首字节/读/总超时、心跳与缓冲关闭；客户端断开时通过取消信号/关闭连接传播到 Python 与模型，停止生成与计费，避免资源泄漏。
3. 熔断防持续打故障供应商；限流防过载与配额耗尽；预算防租户成本失控；缓存降成本与延迟。它们互相影响：缓存命中减少限流/预算消耗；降级到便宜模型会改变成本与质量；限流拒绝不应触发熔断。
4. 权重约 14GB，剩余显存给 KV Cache、激活与运行时；KV 随层数、KV 头数、head_dim、上下文长度、并发线性增长，32K×高并发很快超过 10GB；需要 GQA/MLA、量化、限制 `max_model_len`/并发或分页管理。
5. 吞吐随并发上升但延迟在拐点后非线性恶化（排队/显存墙）；TTFT 反映排队 + Prefill，TPOT 反映 Decode 每 token 速度；只测单用户会高估容量。
6. 检测到失败/超时/429 → 重试预算内退避 → 熔断主供应商 → 切备用模型/小模型/缓存/静态答复 → 前端展示可读降级 → 告警与 trace 定位 → 供应商恢复后探测放行 → 逐步恢复流量并回归指标。

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

这一篇面向已有 Spring 经验的后端。目标不是背 API，而是把 Java 侧接入 AI 的契约、流式、工具权限、RAG 与安全讲清楚。具体依赖版本与注解以 Spring AI / LangChain4j 官方当前文档为准，示例展示稳定概念与常见写法。

</details>

## 项目练习 · V1.2 Java 业务系统集成

在 Java 写入成功后让 Python 等待回执超时。前端先显示“结果待核对”，随后用原申请号查 Java。若已有单号就展示它。用这条路径检查接入前后三处记录是否相符，包括 Python 的执行记录、Java 的业务行、页面上的回执。

- **目标**：Spring Boot 业务系统 + Python AI 服务混合架构：认证透传、SSE 代理、Outbox、工单审批。
- **不变量**：身份/租户只由 Java 认证签发；Python 不直接改业务表；写操作幂等；模型调用不在 DB 事务内。
- **实现**：Java 登录/权限/工单/审批/计费；限定受众的内部短时令牌（`aud=python-ai`）传递用户上下文，mTLS 可另做服务身份认证；`/api/ask/stream` 用 WebFlux 代理 Python SSE；业务表 + outbox 同事务，worker 异步调用 AI 摘要/分类；审批通过后 Java 执行写操作。
- **验收**：未认证/跨租户被拒；SSE 取消传播；Outbox 重试幂等；Python 故障时 Java 返回可读降级。
- **故障分析**：在事务里调模型拖垮连接池；Java/Python 字段枚举不一致导致 422；重试放大（每层各自重试）。
- **练习**：画时序图并标注每层超时/重试/幂等键；写一个故障注入测试（Python 返回 503）。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么 Java 项目接 AI 要"权限在服务端"**

一个查询订单的 @Tool，如何在服务端保证用户 A 查不到用户 B 的订单？

**自测 2 · 混合架构的分工**

企业已有 Spring Boot 工单系统，要加“自动总结工单并给处理建议”，为什么通常让 Java 管权限与落库、Python 管模型与检索？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么 Java 项目接 AI 要"权限在服务端"**

- 直觉：模型和工具的输出都不可信，授权必须在业务层；@Tool 只是把能力暴露给模型，不代表调用者有权使用。
- 卡点：把工具注册当授权；在 prompt 里写"只能查自己的数据"。

**2. 混合架构的分工**

- 直觉：Python 侧做模型实验、检索与评测，Java 侧做业务集成与权限；两边用稳定契约和统一可观测对接。
- 卡点：把模型实验代码直接搬进业务系统；两侧指标和日志各自为政。

</details>

**原课闭卷自测 · 闭卷自测**

1. Spring Boot 调模型时，超时、429、401/403、5xx、输出截断分别应该怎么处理？哪些可重试？
2. 为什么工具函数不能接受模型传入的 `tenant_id`/`user_id`？工具内部还要做哪些校验？
3. Java RAG 与 Python RAG 如何取舍？混合架构下权限与版本字段应该由谁维护？
4. MCP stdio 为什么不能往 stdout 打印调试日志？远程 MCP 的 `aud` 校验防什么？
5. 如何防止模型输出或检索文档导致的 XSS/SSRF/提示注入？

<details>
<summary>展开核对 · 闭卷自测 自测参考答案</summary>

1. 超时可重试（退避+预算）；429 可重试但限流/降级；401/403 不重试（检查密钥/权限）；5xx 可重试或降级；输出截断/非 JSON 不重试，返回 `invalid_output` 并记录。
2. 身份只能来自服务端认证上下文，模型参数是不可信输入；工具内部要做认证、租户注入、角色/资源权限、参数长度/枚举校验、幂等与审计。
3. 文档量中等、已有 Java 体系可用 Java RAG；复杂解析/混合检索/重排/Agentic/快速评测用 Python；权限与版本元数据由业务系统（Java）作为权威源，Python 检索前按契约过滤。
4. stdio 的 stdout 是 JSON-RPC 协议通道，日志污染会破坏协议解析；远程 MCP 的 `aud` 校验防止拿给 A 服务的 token 去调 B 服务（混淆代理人/令牌重放）。
5. 输出按文本渲染并转义、禁止未过滤 HTML；外链/图片走白名单或代理并阻断内网地址；文档与模型输出都当不可信数据，工具权限最小化、参数校验、审计与人工确认。

</details>

## 本课验收

把同一个错误响应写成 JSON 和 Java/Python 两种类型。给 429、403、409 分别指定重试策略。只做 Python 时保留接口契约即可。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

可以用 Java 的 `record ApiError(String code, String request_id, boolean retryable) {}` 和 Python 数据类的 `code: str`、`request_id: str`、`retryable: bool` 对读。429 按服务端提示和剩余预算退避，403 停止并核查权限，409 核对原申请。写入重试仍须有幂等保障。

</details>

---

本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./76-架构设计与技术选型.md)　·　[主线目录](./index.md)　·　[下一课 · 78 MVP迭代、可观测与性能成本 →](./78-MVP迭代、可观测与性能成本.md)
