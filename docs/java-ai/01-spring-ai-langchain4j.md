# 01　Spring AI 与 LangChain4j 工程实践

这一篇面向已有 Spring 经验的后端。目标不是背 API，而是把 Java 侧接入 AI 的契约、流式、工具权限、RAG 与安全讲清楚。具体依赖版本与注解以 Spring AI / LangChain4j 官方当前文档为准，示例展示稳定概念与常见写法。

## 1. Spring AI 还是 LangChain4j？

| 维度 | Spring AI | LangChain4j |
| --- | --- | --- |
| 定位 | Spring 官方 AI 工程抽象，和 Spring Boot 自动配置、WebFlux、Security、Observability 集成好 | 社区 Java LLM 框架，API 贴近 LangChain 概念，模块丰富 |
| 核心抽象 | `ChatClient`、`Advisor`、`ToolCallback`/`@Tool`、`VectorStore`、ETL Pipeline、MCP 支持 | `AiServices` 接口代理、`@Tool`、`ChatMemory`、RAG 模块、MCP 支持 |
| 适合 | 已有 Spring Boot 体系、需要统一配置/安全/观测/多模型 | 想快速用接口式 AI Service、灵活组合 memory/RAG/agent |
| 注意 | 版本迭代快，升级前看迁移说明；不要绕过 Spring Security 自己解析身份 | 同样要自己补权限、幂等、超时与审计；避免把业务规则写进 prompt |

**建议**：主项目 Spring Boot 业务系统用 Spring AI 或 LangChain4j 都可以；关键是**模型调用层、工具层、RAG 层、权限层分离**，不要把模型调用散落在 Controller 里。

## 2. 最小接入：同步与流式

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

## 3. Function Calling / `@Tool`：权限在服务端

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

## 4. Java 侧 RAG 与 MCP

### RAG 放 Java 还是 Python？

- **Java 侧 RAG（Spring AI ETL + VectorStore / LangChain4j RAG）**：适合文档量中等、已有 Java 搜索/权限体系、希望少一套服务；ETL 读取器 → 切分 → Embedding → 写入 pgvector/ES；检索时加 metadata filter（tenant/revision/active）。
- **Python 侧 RAG**：适合需要复杂解析（OCR/版面/表格）、混合检索、重排、Query Rewrite、Agentic RAG、快速实验与评测；Java 只做业务与权限。
- **混合**：Java 负责权限、文档元数据与审批，Python 负责解析/检索/生成；两边共享同一套 `source_id/revision/scope/embedding_model` 契约。

### Java MCP Client/Server

- Spring AI/LangChain4j 均提供 MCP 集成；Server 暴露工具/资源，Client 在 Host 内调用。
- 传输：本地用 stdio（**日志只写 stderr**，stdout 留给 JSON-RPC），远程用 Streamable HTTP；都要校验 token 的 `aud` 是否等于本服务规范 URI。
- 权限：Host 侧决定哪些工具暴露给模型；Server 侧仍要校验调用者身份与参数；不要把数据库凭证直接给模型可调用的通用 SQL 工具。
- 超时/取消/重试：MCP 调用要有超时与取消；只读工具可重试，写工具必须幂等。

## 5. Spring Security 与 AI 权限

- **认证**：OAuth2 Resource Server / JWT（固定算法、校验 `iss/aud/exp`，不信任 `alg=none`）；Session 场景防 CSRF。
- **租户上下文**：从 token/会话解析 `tenant_id/user_id/roles` 放入 `SecurityContext`/`TenantContext`，下游调用与数据库查询强制带租户；不接受请求体里的 `tenant_id`。
- **方法级权限**：`@PreAuthorize` 控制接口与工具；工具内部再校验一次（defense in depth）。
- **AI 特有风险**：模型输出可能包含越权建议/工具参数；输出渲染防 XSS，Markdown 图片/链接防数据外泄（SSRF/外部图片），日志脱敏，审计记录谁问了什么、调用了什么工具、改了哪些数据。
- **密钥与模型供应商**：API Key 不进前端/不进日志；按环境隔离；出站域名白名单；供应商故障时降级而不是把错误栈返回给用户。

## 6. 动手任务

1. 用 Spring Boot 写 `/api/ask`（同步）与 `/api/ask/stream`（SSE），实现超时、429/5xx 分类与降级 JSON。
2. 注册一个只读工具 `searchKb` 与一个写工具 `createTicket`；写工具加幂等键、确认与权限校验，写测试验证模型传错 tenant/参数时被拒绝。
3. 用 Spring AI 的 ETL/VectorStore 或直接 SQL 在 pgvector 建一张 chunk 表（含 `tenant_id/revision/scope/active`），实现检索前过滤。
4. 起一个最小 MCP Server（Python 或 Java 均可），用 Java Client 调用，验证 `aud` 不匹配时拒绝、stdio stdout 无日志污染。
5. 写一份威胁清单：提示注入、工具越权、跨租户、SSRF、日志泄露、密钥泄露，各对应一个已落地控制。

## 7. 闭卷自测

1. Spring Boot 调模型时，超时、429、401/403、5xx、输出截断分别应该怎么处理？哪些可重试？
2. 为什么工具函数不能接受模型传入的 `tenant_id`/`user_id`？工具内部还要做哪些校验？
3. Java RAG 与 Python RAG 如何取舍？混合架构下权限与版本字段应该由谁维护？
4. MCP stdio 为什么不能往 stdout 打印调试日志？远程 MCP 的 `aud` 校验防什么？
5. 如何防止模型输出或检索文档导致的 XSS/SSRF/提示注入？

### 自测参考

1. 超时可重试（退避+预算）；429 可重试但限流/降级；401/403 不重试（检查密钥/权限）；5xx 可重试或降级；输出截断/非 JSON 不重试，返回 `invalid_output` 并记录。
2. 身份只能来自服务端认证上下文，模型参数是不可信输入；工具内部要做认证、租户注入、角色/资源权限、参数长度/枚举校验、幂等与审计。
3. 文档量中等、已有 Java 体系可用 Java RAG；复杂解析/混合检索/重排/Agentic/快速评测用 Python；权限与版本元数据由业务系统（Java）作为权威源，Python 检索前按契约过滤。
4. stdio 的 stdout 是 JSON-RPC 协议通道，日志污染会破坏协议解析；远程 MCP 的 `aud` 校验防止拿给 A 服务的 token 去调 B 服务（混淆代理人/令牌重放）。
5. 输出按文本渲染并转义、禁止未过滤 HTML；外链/图片走白名单或代理并阻断内网地址；文档与模型输出都当不可信数据，工具权限最小化、参数校验、审计与人工确认。
