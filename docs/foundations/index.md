# 原理精讲：把“会用”变成“知道为什么”

本模块是全栈 + AI 系统主线的**原理底座**。它不替代原课的大量语法与 API 示例，也不替代本站 AI 精讲的工程验收，而是专门补齐两者之间最容易空掉的一层：**机制、数学、状态机、失败边界与不变量**。

**先读总路线**：[全栈 + AI 系统学习主线](../roadmap.md)。主线每一周都会指定这里的一到两篇先修原理；原课和 AI 精讲每一页顶部的「本站导学」也会链接回来。

## 一、怎么学原理才不会学完就忘

只背定义，两周后就会忘；把原理按下面五步走一遍，才会长在脑子里：

1. **画状态或数据流**：这个东西接收什么输入，内部状态怎么变，输出是什么？例如 `asyncio` 不是“多线程替代品”，而是“单线程按就绪队列调度协程”。
2. **找一个不变量**：无论怎么调用，什么条件永远必须成立？例如“任何模型参数里的 tenant_id 都不可信，业务归属只能来自服务端 principal”“assistant 消息里的每个 tool_call_id 都必须有对应 tool 响应”。
3. **构造一个最小反例**：亲手让系统坏一次。例如两个响应乱序返回让旧数据覆盖新数据；两个实例的 p95 分别是 10ms 和 100ms，平均后是 55ms，但全局真实 p95 是 100ms。
4. **跑一段最小实验**：不依赖 GPU、云端密钥或大型框架，用几十行代码把机制跑出来。本模块所有实验都在 `examples/principles_lab.py`（纯 Python 标准库）和 `examples/principles_web.mjs`（Node 22 原生 ESM）里，有自动化测试保证正确。
5. **闭卷讲给别人听**：合上资料回答每篇末尾的「闭卷自测」。答不出来的题不要抄答案，回到第 2 步重推公式或状态图。

## 二、18 个原理专题地图

### A. 全栈与系统底座（先把这部分学硬，后面少踩 80% 的坑）

| 编号 | 专题 | 解决什么核心问题 | 主要支撑后续章节 |
| --- | --- | --- | --- |
| 01 | [网络、HTTP 与浏览器安全边界](./01-web-http-network.md) | TCP/TLS/HTTP 分层、幂等语义、超时与背压、Cookie/CORS/CSRF/XSS | 后端 API、SSE 流式、OAuth/MCP 授权 |
| 02 | [Python 对象模型、装饰器与异步事件循环](./02-python-object-async.md) | 引用与哈希、闭包与描述符、生成器状态机、GIL 边界、协程取消传播 | Python 全课、FastAPI 异步、重试装饰器、工具循环 |
| 03 | [JavaScript 运行时与 TypeScript 类型边界](./03-js-ts-runtime-types.md) | 闭包捕获绑定、宏/微任务顺序、Promise 不可取消本质、TS 类型擦除与收窄 | JS/TS、React Hooks、前后端 DTO 校验 |
| 04 | [浏览器渲染、React 状态快照与流式交互](./04-browser-react-state.md) | 渲染管线、回流重绘、不可变快照、effect 同步语义、竞态与取消、POST SSE 解码 | React 全课、AI 对话与审批前端 |
| 05 | [SQL、B+ 树索引、事务隔离与 MVCC](./05-sql-index-mvcc.md) | 最左前缀与回表、EXPLAIN 代价、ACID/MVCC、写偏斜与唯一约束、WAL | 后端 CRUD、RAG 元数据、幂等与审批落库 |
| 06 | [缓存、限流与分布式原语](./06-cache-rate-limit-distributed.md) | 穿透/击穿/雪崩、Cache-Aside 竞态、四种限流算法、锁与 fencing token、至少一次投递 | Redis、接口限流、权限/语料版本缓存键 |

### B. 模型与 RAG 核心原理（不背名词，推得动公式）

| 编号 | 专题 | 解决什么核心问题 | 主要支撑后续章节 |
| --- | --- | --- | --- |
| 07 | [Tokenizer、Transformer 与采样解码](./07-tokenizer-transformer-decoding.md) | BPE 切分、QKV 注意力与缩放因子、RoPE 直觉、Logits/温度/Top-p、幻觉根因 | 原课 07 W01/W02/W06、模型选型 |
| 08 | [自回归推理、KV Cache 与结构化输出](./08-context-kvcache-structured-output.md) | Prefill/Decode 差异、KV 显存公式、上下文预算、约束解码为何优于口头约定、Prefill 弃用 | 模型接入、上下文工程、推理成本与延迟 |
| 09 | [向量检索、BM25、ANN/HNSW 与重排](./09-embedding-bm25-ann-rerank.md) | 余弦相似度、BM25 饱和公式、HNSW 召回率与 ef_search、窄权限候选不足、RRF、Cross-Encoder | 原课 06 W05、07 W04、本站 04/05 |
| 10 | [RAG 数据谱系、切片、版本与权限一致性](./10-rag-chunking-version-acl.md) | 切块信息损失、编码器坐标系、蓝绿索引原子切换、ACL 继承、RAG 故障定位树 | 入库、检索、版本切换与撤权 |
| 18 | [模型适配原理：SFT 掩码、LoRA 参数量与偏好对齐](./18-lora-sft-alignment.md) | RAG/微调决策、Completion-only Loss 与 -100、低秩分解手算、QLoRA 显存账、DPO/KL 约束 | 原课 07 W06、本站 07-serving、何时该微调 |

### C. 可靠 Agent、协议与生产系统（把“能跑的演示”变成“敢上线的产品”）

| 编号 | 专题 | 解决什么核心问题 | 主要支撑后续章节 |
| --- | --- | --- | --- |
| 11 | [工具调用协议、权限与幂等副作用](./11-tool-calling-auth-idempotency.md) | tool_call_id 配对状态机、Schema 非权限、principal 注入、幂等键/CAS/唯一约束、重试与超时预算 | Function Calling、工具层、写操作安全 |
| 12 | [Agent 循环、状态机、终止性与多智能体成本](./12-agent-loop-state-machine.md) | Agent 作为闭环控制系统、步数/墙钟/预算/重复检测、上下文压缩损失、多 Agent 误差放大 | 手写循环、create_agent、LangGraph、多 Agent |
| 13 | [持久化执行、重放决定论与事务 Outbox](./13-durable-execution-replay-outbox.md) | 崩溃丢什么、Checkpoint vs 事件日志、节点为何从头重放、恰好一次错觉、双写不一致 | LangGraph checkpoint、审批恢复、可靠消息 |
| 14 | [MCP：JSON-RPC、无状态生命周期与授权安全](./14-mcp-jsonrpc-lifecycle-auth.md) | JSON-RPC id 配对、2025-11-25 与 2026-07-28 生命周期差异、MRTR、OAuth aud/CIMD、工具投毒与混淆代理人 | 原课 08 W05、本站 10-mcp |
| 15 | [AI 评测的统计基础与裁判校准](./15-eval-statistics-judge.md) | 抽样偏差与数据泄漏、Wilson 置信区间、配对 A/B、LLM Judge 偏差与一致性、硬门禁 | 原课 07 W05/08 W09、本站 06-evals |
| 16 | [可观测性、排队论与推理容量](./16-observability-capacity-kv.md) | Trace/Span 与上下文传播、p95 不可平均反例、长尾放大、Little's Law、TTFT/TPOT、成本熔断与回滚 | 原课 05 W06/08 W10、本站 07/12 |
| 17 | [威胁建模与 AI 原生安全](./17-threat-modeling-ai-security.md) | 代码与数据同通道（SQL 注入与提示注入同构）、STRIDE、慢哈希与 JWT 签名、SSRF/沙箱、Lethal Trifecta | 认证授权、RAG 安全、浏览器 Agent、上线审查 |

### D. 按需进阶

- 想理解模型适配和微调边界：先读第 [18 篇 LoRA/SFT 与偏好对齐](./18-lora-sft-alignment.md)（在读完 07、08 后），结合原课 07 W06 与本站 [推理服务与 LoRA](../ai/07-serving.md) 做手算，再决定是否做单卡 SFT 选修。
- 想深入源码：主线完成第 4 阶段后再看原课 01 W10（CPython）、04 W09–W10（mini-react）和 08 W11（LangGraph 源码），并且一律先 checkout 到与本地安装包一致的 tag/commit。

### E. 从原理走进阶模块

18 篇原理是“为什么”，六个进阶模块是“怎么推导、怎么落地、怎么面试”。按主线在对应阶段插入，不要一次性全读：

| 进阶模块 | 解决什么问题 | 建议先修 |
| --- | --- | --- |
| [AI 数学与大模型底层](../ai-core/index.md) | 线代/概率/信息论/反向传播、Transformer 数据流、训练与推理优化（MoE、量化、PagedAttention、投机解码） | 07、08 |
| [企业级 RAG 深度实战](../rag-advanced/index.md) | 解析切分、混合检索与重排、查询改写、增量更新、ACL、8 级演进与评测门禁 | 09、10、15 |
| [Agent Runtime 与高级工程](../agent-runtime/index.md) | Memory 治理、Planner–Executor/DAG、Harness 预算、Coding Agent 安全闭环 | 11–14 |
| [Java AI 与混合生产架构](../java-ai/index.md) | Spring AI / LangChain4j、Java + Python 混合契约、网关与模型部署、生产 Runbook | 05、06、16、17 |
| [企业项目演进 V0.1–V1.5](../project/index.md) | 把主项目拆成 10 个可独立验收的版本，逐版对齐主线阶段 | 阶段 1–6 |
| [面试与求职专项](../interview/index.md) | 原理/工程题库、系统设计 5 题、项目深挖 20 问、Java 转型叙事 | 主线完成或进入阶段 6 |

## 三、一键运行原理实验

在仓库根目录、Python 3.12 环境下（Python 实验只用标准库；Web 实验只需要 Node 22）：

```bash
# Python 原理实验演示与全部测试
python -m examples.principles_lab
python -m unittest discover -s tests -v

# 前端原理实验（SSE 跨字节解码、竞态序号门、运行时类型收窄、批处理快照）
node examples/principles_web.mjs
node --test tests/test_web_principles.mjs
```

**过关标准**：不是“看完 18 篇”，而是随机抽 6 篇，你能闭卷写出核心不变量、手算一个公式或推一次状态变化，并说出对应实验里哪个测试专门抓这个错误。
