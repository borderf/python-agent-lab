# 资料对照表 · 原课周次与专题

**[进入学习主线 · 81 课](./mainline/index.md)**　[从第 01 课开始 →](./mainline/01-学习方法与反馈.md)

按顺序学习只需使用合编版。下方保留旧版分周计划、学前诊断、勘误与 Java 背景对照，便于按原章节查资料。这里的阶段编号沿用旧版，和主线课号分开。

**配套入口**：[原理精讲总览](foundations/index.md) · [AI 00：把已有后端经验用到 AI 项目](ai/00-bridge.md) · [原书总览](karovia-roadmap/README.md) · [实验总览：企业 IT 服务台](practice/index.md)

**进阶模块入口**：[AI 数学与大模型底层：模块入口](ai-core/index.md) · [企业级 RAG 深度实战：模块入口](rag-advanced/index.md) · [Agent Runtime 与高级工程：模块入口](agent-runtime/index.md) · [Java AI 与混合生产架构：模块入口](java-ai/index.md) · [企业项目演进 V0.1–V1.5：模块入口](project/index.md) · [面试与求职专项：模块入口](interview/index.md)

## 一、这套材料怎么分工

| 层 | 在哪里 | 作用 | 怎么用 |
| --- | --- | --- | --- |
| 学习主线 | [合编课程](./mainline/index.md) | 按知识点合并原课、原理和实验 | 逐课阅读，同页验收 |
| 原理精讲 | `docs/foundations/`（18 篇） | 补齐机制、公式、状态机、失败边界与不变量 | **每个阶段先读**；每篇末尾闭卷自测答不出就重读 |
| 原课讲义 | `docs/karovia-roadmap/`（107 篇） | 提供语法、API、示例与广度 | 按主线标注「精读 / 快读 / 暂缓」取用；每页顶部「本站导学」给出定位与勘误 |
| AI 工程精讲 | `docs/ai/`（15 篇） | 把 AI 应用从 demo 推到可上线工程标准 | 每篇都有「过关」要求，配合主项目逐步实现 |
| 进阶模块 | `docs/ai-core`、`rag-advanced`、`agent-runtime`、`java-ai`、`project`、`interview`（21 篇） | 把原理推到可推导、可落地、可面试的深度 | 按阶段 4–6 与「Java 加速路线」插入；每篇都有自测与可运行实验 |
| 代码实验 | `examples/`、`src/`、`tests/` | 把原理变成可运行、可测试的证据 | 每阶段必须跑通对应命令，不能只看不写 |

**一条主线原则**：所有材料最终服务于同一个可交付系统——**企业 IT 服务台**：多租户 RAG 问答（带引用与拒答）→ 有界 Agent 工具循环 → 审批后恢复的工单写入（幂等）→ MCP 工具暴露 → 流式前端与可观测性/安全验收。全栈部分保证你能把系统**建起来、跑得稳、能排查**；AI 部分保证它**答得准、敢执行、可评估、可上线**。

### 原课周次 ↔ 主线课号对照

主线不按原课 00→09 章号顺排，而是按“先 Python 与后端、再前端与 React、最后 AI 集中突破”重新编序。查原课材料或回看旧笔记时，用下表换算（左侧为原课目录名与文件编号——W 周次或 00–04 / 01–06 篇号，右侧为主线课号）：

| 原课目录（`docs/` 下） | 原编号 → 主线课号 |
| --- | --- |
| `karovia-roadmap/00-学习方法论` | 00→01、01→02、03→03、02→04、04→05 |
| `karovia-roadmap/01-Python-从零到源码` | W01→06、W02→07、W03→08、W04→09、W05→10、W06→11、W07→12、W08→13、W09→14、W10→15 |
| `karovia-roadmap/05-后端开发-FastAPI-Node` | W01→16、W02→20、W03→21、W06→23、W07→24、W05→25、W08→26、W04→47 |
| `karovia-roadmap/06-数据库与工程化` | W01→17、W02→18、W04→19、W03→22、W06→27、W05→55 |
| `karovia-roadmap/02-JavaScript-从零到源码` | W01→28、W02→29、W03→30、W04→31、W05→32、W06→35、W07→36、W08→37、W09→38、W10→41 |
| `karovia-roadmap/03-HTML-CSS-现代Web` | W01→33、W02→34、W03→39、W04→40 |
| `karovia-roadmap/04-前端框架-React` | W01→42、W02→43、W03→44、W04→45、W05→46、W07→48、W06→49、W08→50、W09→51、W10→52 |
| `karovia-roadmap/07-AI基础-Prompt与LLM` | W01→53、W02→54、W04→56、W05→57、W06→59、W03→61 |
| `karovia-roadmap/08-AI-Agent-框架与源码` | W01→62、W02→63、W03→64、W04→65、W05→66、W06→67、W07→68、W08→69、W09→70、W10→71、W11→72、W12→73 |
| `karovia-roadmap/09-综合实战-毕业项目` | 01→74、02→75、03→77、04→78、05→79、06→80 |

另有 4 课不来自原课周次：第 58 课数学底层（`ai-core/01`）、第 60 课微调与部署（`foundations/18`）、第 76 课 Java AI（以 `java-ai/01` 为底稿）、第 81 课求职与答辩（原课附录 + `interview/01–02`）。

> **注意**：本表后文（第五至九节）保留的是旧版按原课章序排列的分周计划与阶段编号，仅供按主题检索；点击其中的原课链接进入的是**未合编的原课单页**，不含主线课内插入的原理精讲（`### 原理 ·`）、核心进阶、项目练习与课末参考解答。系统学习请始终以[合编主线](./mainline/index.md)为准。

## 二、时间预算与学习节奏

按**每周 12 小时**设计（有 Java / Spring 后端经验可压缩到 8–10 小时，路线见第七节；零基础请给足 15 小时以上）：

| 每周投入 | 时间 | 做什么 |
| --- | --- | --- |
| 原理推导与手算 | 3 小时 | 读本周原理篇，**手算公式/画状态图**，做闭卷自测 |
| 原课精读 | 4 小时 | 只读主线标注为「精读」的周次，快读部分扫标题与代码 |
| 主项目编码 | 4 小时 | 把本周原理落到 `examples/` 或主项目，写测试 |
| 闭卷复盘 | 1 小时 | 合上资料复述本周不变量；把答不出的题记成下周第一件事 |

**每条原理五步法**（详见 [原理精讲总览](foundations/index.md)）：画状态或数据流 → 找不变量 → 构造最小反例 → 跑最小实验 → 闭卷讲给别人听。

**卡住时的处理顺序**：先回到对应原理页的公式/状态图重推 → 跑 `examples/principles_lab.py` 或 `examples/principles_web.mjs` 看对应测试 → 再看原课示例 → 仍卡住就跳过细节先过“最小动手验收”，标记问题，进入下一节后回看（不要在安装环境或版本差异上耗超过 30 分钟）。进阶模块另有独立实验：`examples/ai_core_lab.py`、`examples/rag_evolution_lab.py`、`examples/agent_runtime_lab.py`、`examples/ai_infra_lab.py`。

## 三、学前诊断（10 分钟，决定你能跳过什么）

逐条自问，**能闭卷说清并写出代码**的才允许跳过对应原课周次；**原理页与验收测试不能跳**。

| # | 自测问题 | 答不上来 → 必读 | 说明 |
| --- | --- | --- | --- |
| 1 | 装饰器 `@wraps` 保留了什么？`__exit__` 返回 `True` 会怎样？ | [原理 02：Python 对象模型与异步事件循环](foundations/02-python-object-async.md) + [W05-装饰器与上下文](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W05-%E8%A3%85%E9%A5%B0%E5%99%A8%E4%B8%8E%E4%B8%8A%E4%B8%8B%E6%96%87.md) | 不熟就老实过 01 章 Python 核心 |
| 2 | 为什么 `await asyncio.sleep()` 不阻塞其他协程，而 `time.sleep()` 会？ | [原理 02：Python 对象模型与异步事件循环](foundations/02-python-object-async.md) + [W07-并发与异步](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W07-%E5%B9%B6%E5%8F%91%E4%B8%8E%E5%BC%82%E6%AD%A5.md) | 不会区分就补异步 |
| 3 | 浏览器一次点击到页面更新经历哪些渲染阶段？`setState` 三次为什么只加 1？ | [原理 03：JavaScript 运行时与 TypeScript 类型边界](foundations/03-js-ts-runtime-types.md) + [原理 04：浏览器渲染、React 状态快照与流式交互](foundations/04-browser-react-state.md) | 前端基础薄弱必读 03/04 |
| 4 | `WHERE tenant_id=? AND user_id=?` 为什么不能被前端传参替代？ | [原理 05：SQL、B+ 树索引、事务隔离与 MVCC](foundations/05-sql-index-mvcc.md) + [原理 11：工具调用、权限与幂等副作用](foundations/11-tool-calling-auth-idempotency.md) | 所有写接口的底线 |
| 5 | 为什么给高频查询建了索引还是慢？怎么看 `EXPLAIN (ANALYZE, BUFFERS)`？ | [原理 05：SQL、B+ 树索引、事务隔离与 MVCC](foundations/05-sql-index-mvcc.md) + [W02-索引事务锁](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W02-%E7%B4%A2%E5%BC%95%E4%BA%8B%E5%8A%A1%E9%94%81.md) | 数据库必须动手看一次执行计划 |
| 6 | 模型生成是并行的还是逐 token 串行的？KV Cache 省掉了什么计算？ | [原理 07：Tokenizer、Transformer 与采样解码](foundations/07-tokenizer-transformer-decoding.md) + [原理 08：自回归推理、KV Cache 与结构化输出](foundations/08-context-kvcache-structured-output.md) | 不区分 Prefill/Decode 就学不好推理优化 |
| 7 | 向量检索为什么不能只在结果上做权限过滤？BM25 的 IDF 起什么作用？ | [原理 09：向量检索、BM25、ANN 与重排](foundations/09-embedding-bm25-ann-rerank.md) + [原理 10：RAG 数据谱系、切片、版本与权限](foundations/10-rag-chunking-version-acl.md) | RAG 工程分水岭 |
| 8 | 为什么 `tool_call_id` 漏回填会直接 400？幂等键和唯一约束分别防什么？ | [原理 11：工具调用、权限与幂等副作用](foundations/11-tool-calling-auth-idempotency.md) + [原理 13：持久化执行、重放与事务 Outbox](foundations/13-durable-execution-replay-outbox.md) | Agent 写操作的命门 |
| 9 | 5 次评测全对，能说真实通过率是 100% 吗？ | [原理 15：AI 评测的统计基础与裁判校准](foundations/15-eval-statistics-judge.md) | 不会算置信区间就不算会评测 |
| 10 | 为什么两个实例的 p95 不能取平均当整体 p95？ | [原理 16：可观测性、排队论与推理容量](foundations/16-observability-capacity-kv.md) | 可观测性与容量基础 |

**已有 Java / Spring 后端经验**：先读 [AI 00：把已有后端经验用到 AI 项目](ai/00-bridge.md) 做工程摸底，再完成上表 10 题诊断；原课 05 章（FastAPI/Node）可快读对照 Spring 概念，但 06 章 SQL/Redis/迁移、01/02 章 Python/JS 语言特性不要跳，因为后面所有代码实验都用 Python 与 TypeScript。零基础则从阶段一完整开始，不跳任何周次。按加速路线走时，Java 相关深度直接看 [Java AI 与混合生产架构：模块入口](java-ai/index.md)，项目节奏看 [企业项目演进 V0.1–V1.5：模块入口](project/index.md)。

## 四、六个阶段总览

| 阶段 | 周数 | 核心目标 | 原理 | 主项目交付 |
| --- | --- | --- | --- | --- |
| 1 工程底座与 Python | 2 周 | 能写可测试、可重试、可调试的 Python | 01、02 | 6 个基础练习全绿 + 重试/计时工具 + 错误分类服务台 |
| 2 Web 前端与浏览器 | 3 周 | 能写类型安全、正确处理竞态与流式的前端 | 03、04 | 对话 + 审批前端（SSE、取消、类型守卫） |
| 3 后端、数据库与分布式 | 3 周 | API、事务、索引、缓存限流、幂等写入 | 05、06 | 工单写入接口 + 迁移 + 限流 + 幂等表 |
| 4 模型原理与 RAG 工程 | 4 周 | 从 Tokenizer 到可评测的多租户 RAG | 07、08、09、10、15 + AI 底层 01–03 | 多租户 RAG + 评测集 + 上线判定报告 + 8 级演进实验 |
| 5 Agent、协议与持久化 | 3–4 周 | 有界循环、工具安全、审批恢复、MCP | 11、12、13、14 + Runtime 01–03 | 有界 Agent + 审批恢复工作流 + MCP Server + Runtime 实验 |
| 6 上线、可观测、安全与求职 | 2–3 周 | 能定位故障、算容量成本、过安全审查、能讲清项目 | 16、17（18 按需）+ Java 01/02 + 面试 01/02 | Docker 部署 + Trace + 威胁模型 + 答辩材料 |

合计约 **17–19 周**（Java 后端背景走加速路线约 10–12 周）。

```text
阶段:   1 工程底座   2 前端/浏览器   3 后端/DB/分布式   4 模型/RAG   5 Agent/协议   6 上线/安全
原理:   01,02        03,04            05,06              07,08,09,10,15  11,12,13,14   16,17(,18)
产出:   服务台 API  对话/审批 UI     工单写入+幂等       多租户RAG+评测  Agent+审批+MCP 部署+Trace+安全
                                              ↘ 所有阶段汇入同一个系统：企业 IT 服务台 ↗
```

## 五、阶段详细计划

### 阶段 1：工程底座与 Python 核心（2 周）

**先修原理**：[原理 01：网络、HTTP 与浏览器安全边界](foundations/01-web-http-network.md) → [原理 02：Python 对象模型与异步事件循环](foundations/02-python-object-async.md)（先读，约 2.5 小时，手算/推演 HTTP 幂等与协程调度）。

**原课选读**：
- 环境与方法：[00-如何高效学习编程](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/00-%E5%A6%82%E4%BD%95%E9%AB%98%E6%95%88%E5%AD%A6%E4%B9%A0%E7%BC%96%E7%A8%8B.md)、[01-环境配置完全指南](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/01-%E7%8E%AF%E5%A2%83%E9%85%8D%E7%BD%AE%E5%AE%8C%E5%85%A8%E6%8C%87%E5%8D%97.md)（Windows/macOS 环境按需）、[02-Git与GitHub入门](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/02-Git%E4%B8%8EGitHub%E5%85%A5%E9%97%A8.md)、[03-命令行终端基础](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/03-%E5%91%BD%E4%BB%A4%E8%A1%8C%E7%BB%88%E7%AB%AF%E5%9F%BA%E7%A1%80.md)、[04-VSCode与AI辅助编程](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/04-VSCode%E4%B8%8EAI%E8%BE%85%E5%8A%A9%E7%BC%96%E7%A8%8B.md)、[06-费曼学习法与笔记系统](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/06-%E8%B4%B9%E6%9B%BC%E5%AD%A6%E4%B9%A0%E6%B3%95%E4%B8%8E%E7%AC%94%E8%AE%B0%E7%B3%BB%E7%BB%9F.md) 快读（每篇 15–20 分钟，掌握即可，不要抄笔记）。
- Python 主课：[W01-语法基础](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W01-%E8%AF%AD%E6%B3%95%E5%9F%BA%E7%A1%80.md)、[W02-数据结构](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W02-%E6%95%B0%E6%8D%AE%E7%BB%93%E6%9E%84.md)、[W03-函数与模块](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W03-%E5%87%BD%E6%95%B0%E4%B8%8E%E6%A8%A1%E5%9D%97.md) **快读/按诊断跳过**；[W04-面向对象](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W04-%E9%9D%A2%E5%90%91%E5%AF%B9%E8%B1%A1.md)、[W05-装饰器与上下文](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W05-%E8%A3%85%E9%A5%B0%E5%99%A8%E4%B8%8E%E4%B8%8A%E4%B8%8B%E6%96%87.md)、[W06-迭代器与生成器](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W06-%E8%BF%AD%E4%BB%A3%E5%99%A8%E4%B8%8E%E7%94%9F%E6%88%90%E5%99%A8.md)、[W07-并发与异步](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W07-%E5%B9%B6%E5%8F%91%E4%B8%8E%E5%BC%82%E6%AD%A5.md)、[W08-类型系统与Pydantic](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W08-%E7%B1%BB%E5%9E%8B%E7%B3%BB%E7%BB%9F%E4%B8%8EPydantic.md)、[W09-工程化与发布](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W09-%E5%B7%A5%E7%A8%8B%E5%8C%96%E4%B8%8E%E5%8F%91%E5%B8%83.md) **精读**；[W10-CPython源码导读](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) 选读（想看 CPython 时再读，读完知道 GIL 与字节码即可）。
- 配套：[Python 实验：从六个语言练习到文档导入](practice/python.md)。

**代码实验**：
```bash
python -m examples.principles_lab            # 观察 TokenBucket / retry_with_budget / MiniEventLoop / safe_calc
python -m unittest tests.test_basics tests.test_principles_lab tests.test_helpdesk -v
```

**交付物**：
1. 跑通 `tests/test_basics.py`，理解每个练习修复前为什么会挂（`basic_decorator.py` 原缺 `Any` 导入且 `timer/retry` 是空壳；`basic_thread.py` 的 `None` 哨兵漏 `task_done()` 会让 `q.join()` 死锁）。
2. 给 `examples/helpdesk.py` 的错误分类写一个本地 mock 测试，覆盖 429/403/超时/非法 JSON/截断 5 类错误（`tests/test_helpdesk.py` 已给示例，自己再补一类）。
3. 用 `retry_with_budget` 包一个会失败两次的假调用，打印指数退避间隔与最终成功结果。

**过关标准**：能闭卷解释引用/可变默认参数、`__exit__` 吞异常、生成器 `yield from` 返回值、GIL 与 asyncio 的区别；`tests/test_basics.py`、`tests/test_principles_lab.py` 全绿；能说出 401/403/409/422/429 各自含义。

---

### 阶段 2：Web 前端、浏览器与流式交互（3 周）

**先修原理**：[原理 03：JavaScript 运行时与 TypeScript 类型边界](foundations/03-js-ts-runtime-types.md) → [原理 04：浏览器渲染、React 状态快照与流式交互](foundations/04-browser-react-state.md)（重点：闭包与事件循环顺序、Promise 不可取消、React 快照与批处理、POST SSE 三大坑）。

**原课选读**：
- JavaScript：[02-JavaScript总纲](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/02-JavaScript%E6%80%BB%E7%BA%B2.md) 扫读；[W01-语法与类型](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W01-%E8%AF%AD%E6%B3%95%E4%B8%8E%E7%B1%BB%E5%9E%8B.md)、[W02-函数与this](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W02-%E5%87%BD%E6%95%B0%E4%B8%8Ethis.md)、[W04-原型与继承](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W04-%E5%8E%9F%E5%9E%8B%E4%B8%8E%E7%BB%A7%E6%89%BF.md) **快读**；[W03-闭包与作用域](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W03-%E9%97%AD%E5%8C%85%E4%B8%8E%E4%BD%9C%E7%94%A8%E5%9F%9F.md)、[W05-异步与事件循环](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W05-%E5%BC%82%E6%AD%A5%E4%B8%8E%E4%BA%8B%E4%BB%B6%E5%BE%AA%E7%8E%AF.md)、[W07-ES6进阶特性](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W07-ES6%E8%BF%9B%E9%98%B6%E7%89%B9%E6%80%A7.md)、[W08-模块系统与工程化](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W08-%E6%A8%A1%E5%9D%97%E7%B3%BB%E7%BB%9F%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96.md)、[W09-TypeScript完全指南](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W09-TypeScript%E5%AE%8C%E5%85%A8%E6%8C%87%E5%8D%97.md) **精读**；[W06-DOM与事件](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W06-DOM%E4%B8%8E%E4%BA%8B%E4%BB%B6.md) 快读；[W10-V8引擎与性能优化](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-V8%E5%BC%95%E6%93%8E%E4%B8%8E%E6%80%A7%E8%83%BD%E4%BC%98%E5%8C%96.md) 选读（性能与 V8 内联缓存，面试前看）。
- HTML/CSS：[03-HTML-CSS总纲](karovia-roadmap/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/03-HTML-CSS%E6%80%BB%E7%BA%B2.md)；[W01-HTML5与可访问性](karovia-roadmap/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W01-HTML5%E4%B8%8E%E5%8F%AF%E8%AE%BF%E9%97%AE%E6%80%A7.md)、[W02-CSS基础与Flex-Grid](karovia-roadmap/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W02-CSS%E5%9F%BA%E7%A1%80%E4%B8%8EFlex-Grid.md) **精读**（可访问性、Flex/Grid 够用）；[W03-CSS进阶与动画](karovia-roadmap/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W03-CSS%E8%BF%9B%E9%98%B6%E4%B8%8E%E5%8A%A8%E7%94%BB.md)、[W04-Tailwind与渲染原理](karovia-roadmap/03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/W04-Tailwind%E4%B8%8E%E6%B8%B2%E6%9F%93%E5%8E%9F%E7%90%86.md) 快读（渲染原理部分对应原理 04）。
- React：[04-React总纲](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/04-React%E6%80%BB%E7%BA%B2.md)；[W01-React入门与JSX](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W01-React%E5%85%A5%E9%97%A8%E4%B8%8EJSX.md)、[W02-Hooks全集](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W02-Hooks%E5%85%A8%E9%9B%86.md)、[W03-自定义Hook与Context](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W03-%E8%87%AA%E5%AE%9A%E4%B9%89Hook%E4%B8%8EContext.md)、[W04-状态管理与数据获取](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W04-%E7%8A%B6%E6%80%81%E7%AE%A1%E7%90%86%E4%B8%8E%E6%95%B0%E6%8D%AE%E8%8E%B7%E5%8F%96.md)、[W05-路由与表单](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W05-%E8%B7%AF%E7%94%B1%E4%B8%8E%E8%A1%A8%E5%8D%95.md) **精读**；[W06-Next.js全栈](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W06-Next.js%E5%85%A8%E6%A0%88.md) 选读（Next.js 全栈可按兴趣学，本站主项目前端用 Vite/纯 React 即可，若要学请留意导学里的缓存勘误）；[W07-测试与质量](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W07-%E6%B5%8B%E8%AF%95%E4%B8%8E%E8%B4%A8%E9%87%8F.md)、[W08-性能优化](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W08-%E6%80%A7%E8%83%BD%E4%BC%98%E5%8C%96.md) **精读**；[W09-手写mini-react-v1](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W09-%E6%89%8B%E5%86%99mini-react-v1.md)、[W10-手写mini-react-v2](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W10-%E6%89%8B%E5%86%99mini-react-v2.md) 选读（手写 mini-react 用于面试深挖）。
- 配套：[Web 实验：让前端正确展示证据和失败](practice/web.md)。

**代码实验**：
```bash
node examples/principles_web.mjs
node --test tests/test_web_principles.mjs
```

**交付物**：
1. 写一个最小对话/问答页面：提交问题 → 用 `fetch` + `ReadableStream` 解析 SSE（可复用 `createSseParser`），正确处理汉字跨 chunk、取消请求（`AbortController`）与慢响应覆盖（`createRequestGate`）。
2. 用 `narrowReply` 或等价类型守卫校验后端响应，非法 `status`/`error_code` 时展示降级提示而不是崩溃。
3. 给流式区域加 `aria-live="polite"`，给表单做键盘可提交与焦点可见；回答 `POST SSE 为什么不能直接用 EventSource`。

**过关标准**：能口述一次点击到像素的渲染管线；能解释 `setCount(c=>c+1)` 与 `setCount(count+1)` 差异；`tests/test_web_principles.mjs` 全部通过；前端能对 429/超时/unknown 给出不同且可读的状态。

---

### 阶段 3：后端、数据库与分布式基础（3 周）

**先修原理**：[原理 05：SQL、B+ 树索引、事务隔离与 MVCC](foundations/05-sql-index-mvcc.md) → [原理 06：缓存、限流与分布式原语](foundations/06-cache-rate-limit-distributed.md)（重点：B+ 树与最左前缀、EXPLAIN 指标、隔离级别与写偏斜、Cache-Aside 竞态、令牌桶、幂等唯一约束）。

**原课选读**：
- 后端：[05-后端总纲](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/05-%E5%90%8E%E7%AB%AF%E6%80%BB%E7%BA%B2.md)；[W01-HTTP与REST](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W01-HTTP%E4%B8%8EREST.md)、[W02-FastAPI入门](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W02-FastAPI%E5%85%A5%E9%97%A8.md)、[W03-认证授权](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W03-%E8%AE%A4%E8%AF%81%E6%8E%88%E6%9D%83.md)、[W04-WebSocket与SSE](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W04-WebSocket%E4%B8%8ESSE.md)、[W06-限流缓存日志](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W06-%E9%99%90%E6%B5%81%E7%BC%93%E5%AD%98%E6%97%A5%E5%BF%97.md)、[W07-测试](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W07-%E6%B5%8B%E8%AF%95.md)、[W08-Docker部署](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W08-Docker%E9%83%A8%E7%BD%B2.md) **精读**；[W05-Node与Hono](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/W05-Node%E4%B8%8EHono.md) 快读（Node/Hono 了解即可，主项目用 FastAPI）。
- 数据库：[06-数据库工程化总纲](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E5%B7%A5%E7%A8%8B%E5%8C%96%E6%80%BB%E7%BA%B2.md)；[W01-SQL与PostgreSQL](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W01-SQL%E4%B8%8EPostgreSQL.md)、[W02-索引事务锁](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W02-%E7%B4%A2%E5%BC%95%E4%BA%8B%E5%8A%A1%E9%94%81.md)、[W03-Redis全集](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W03-Redis%E5%85%A8%E9%9B%86.md)、[W04-ORM与迁移](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W04-ORM%E4%B8%8E%E8%BF%81%E7%A7%BB.md) **精读**；[W05-向量数据库与全文搜索](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W05-%E5%90%91%E9%87%8F%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%85%A8%E6%96%87%E6%90%9C%E7%B4%A2.md) 快读并配合 [原理 09：向量检索、BM25、ANN 与重排](foundations/09-embedding-bm25-ann-rerank.md)；[W06-K8s与监控](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W06-K8s%E4%B8%8E%E7%9B%91%E6%8E%A7.md) 选读（K8s 概念了解，本地用 Docker Compose 即可）。
- 配套：[后端实验：从 FastAPI 到可重试的工单事务](practice/backend.md)。

**代码实验**：
```bash
python -m examples.helpdesk
python -m unittest tests.test_helpdesk -v
python -m examples.retrieval_lab
```

**交付物**：
1. 用 FastAPI 扩展工单写入接口：请求体**不含** `tenant_id`/`user_id`（从认证 principal 注入）；重复提交同一 `Idempotency-Key` 只生成一张工单并返回首次结果（参考原理 11 的 `IdempotentStore`，落成 PostgreSQL 唯一约束 + 事务）。
2. 给关键查询写 `EXPLAIN (ANALYZE, BUFFERS)` 报告：证明最左前缀/覆盖索引生效，并给出一个“建了索引但没走”的反例与修复。
3. 给 `/ask` 或写接口加令牌桶限流（RPM 或 TPM 维度），并用测试验证：耗尽立即拒绝、时间推进后精确恢复、闲置不超容量。
4. 写一份一页的缓存键设计：键里必须包含租户/权限范围/语料版本，并说明为何不能只按 `question` 缓存。

**过关标准**：能解释 401/403、READ COMMITTED 与 REPEATABLE READ、写偏斜、为什么事务里不调慢 LLM；能默写 Cache-Aside 先更 DB 再删缓存的残余竞态与兜底；测试覆盖重复提交只写一次。

---

### 阶段 4：模型原理与 RAG 工程（4 周）

**先修原理**：[原理 07：Tokenizer、Transformer 与采样解码](foundations/07-tokenizer-transformer-decoding.md) → [原理 08：自回归推理、KV Cache 与结构化输出](foundations/08-context-kvcache-structured-output.md) → [原理 09：向量检索、BM25、ANN 与重排](foundations/09-embedding-bm25-ann-rerank.md) → [原理 10：RAG 数据谱系、切片、版本与权限](foundations/10-rag-chunking-version-acl.md) → [原理 15：AI 评测的统计基础与裁判校准](foundations/15-eval-statistics-judge.md)（顺序不能乱：先懂生成与上下文，再懂检索，再懂数据谱系与评测）。

**进阶模块（阶段 4 内插入，共 1 周）**：
- 第 1 周加餐：[AI 数学与大模型底层：模块入口](ai-core/index.md) 的 [AI 底层 01：数学基础与反向传播](ai-core/01-math-foundations.md)、[AI 底层 02：Transformer 内部结构](ai-core/02-transformer-internals.md)、[AI 底层 03：训练与推理系统](ai-core/03-training-inference.md)——把注意力、KV Cache、MoE、Prefill/Decode、量化与投机解码算清楚；配套 `examples/ai_core_lab.py`（自动微分、softmax 梯度、注意力熵、KV 手算、BPE、投机解码期望产出）。
- 第 3–4 周加餐：[企业级 RAG 深度实战：模块入口](rag-advanced/index.md) 的 [RAG 进阶 01：文档接入、解析与切分](rag-advanced/01-ingestion-chunking.md)、[RAG 进阶 02：检索、重排与查询优化](rag-advanced/02-retrieval-rerank-query.md)、[RAG 进阶 03：高级 RAG、增量更新、ACL 与评测](rag-advanced/03-advanced-rag-update-acl-eval.md)——解析切分、混合检索与重排、查询改写、增量更新、ACL、评测门禁；配套 `examples/rag_evolution_lab.py` 的 8 级演进（基线 → 解析切分 → 混合检索 → 查询改写 → 重排 → 多轮 → ACL/版本/引用 → 评测门禁），每一级都要能解释指标为什么这样变。

**原课选读**：
- AI 基础：[07-AI基础总纲](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/07-AI%E5%9F%BA%E7%A1%80%E6%80%BB%E7%BA%B2.md)；[W01-LLM全景与API](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W01-LLM%E5%85%A8%E6%99%AF%E4%B8%8EAPI.md)、[W02-Prompt工程进阶](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W02-Prompt%E5%B7%A5%E7%A8%8B%E8%BF%9B%E9%98%B6.md)、[W03-Function-Calling与Tool-Use](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W03-Function-Calling%E4%B8%8ETool-Use.md)、[W04-RAG完整实现](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W04-RAG%E5%AE%8C%E6%95%B4%E5%AE%9E%E7%8E%B0.md)、[W05-评测与LLM-as-Judge](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W05-%E8%AF%84%E6%B5%8B%E4%B8%8ELLM-as-Judge.md) **精读**（W01 的模型价格/上下文表已过时，以导学勘误为准；W02 的 Prefill 技巧仅适用于旧模型，已标注替代方案；W03 的 `eval` 已替换为 AST 白名单安全计算；W04 的 `pipeline` 未给实现且流式解码有缺陷，见勘误表与 [RAG 进阶 01：文档接入、解析与切分](rag-advanced/01-ingestion-chunking.md)）；[W06-从零实现GPT](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W06-%E4%BB%8E%E9%9B%B6%E5%AE%9E%E7%8E%B0GPT.md) 选读，配合 [原理 18：SFT 掩码、LoRA 与偏好对齐](foundations/18-lora-sft-alignment.md) 手算 LoRA 参数量后再决定是否动手微调。
- 本站 AI 精讲：[AI 01：模型接入与结构化输出](ai/01-model.md)、[AI 02：上下文工程、记忆与缓存](ai/02-context.md)、[AI 03：工具调用、参数校验与授权](ai/03-tools.md)、[AI 04：文档解析、切片与版本切换](ai/04-ingest.md)、[AI 05：混合检索、RRF 与重排](ai/05-search.md)、[AI 06：从十道题到一次上线判定](ai/06-evals.md) 依次精读并完成各页「过关」。
- 配套：[实验总览：企业 IT 服务台](practice/index.md)。

**代码实验**：
```bash
python -m examples.principles_lab
python -m examples.retrieval_lab
python -m examples.ai_core_lab
python -m examples.rag_evolution_lab
python -m examples.transformer_torch_demo      # 可选：装了 torch 才训练，未装会提示并跳过
python -m unittest tests.test_engineering tests.test_principles_lab tests.test_ai_core_lab tests.test_rag_evolution_lab -v
```

**交付物**：
1. 多租户 RAG 管道：文档解析与切片（保留 source/revision/position/acl/parser/embedding 版本字段）、蓝绿索引原子切换、检索前 ACL 过滤（禁止先取全局 Top-K 再过滤）、BM25 + 向量 + RRF + 重排。
2. 评测集：至少 20 题，划分 dev 与 holdout，按主题/文档分组防泄漏；报告包含 Hit@k/Recall@k、拒答正确率、Wilson 95% 区间、成本与延迟。
3. 写一份「RAG 故障定位树」：给出 5 类坏回答（无检索结果、检索到无权限/过期文档、切块丢上下文、模型不按证据作答、拒答误杀）各自的定位字段与修复动作。
4. 手算：`softmax([2,1,0])` 概率、KV Cache 在 `L=32,H_kv=8,D=128,S=4096` 下的单条显存、BM25 在 `N=100,df=5,f=1/2/5/10` 的分数，与 `examples/principles_lab.py` 输出对照；再用 `examples/ai_core_lab.py` 的 MHA/GQA/MQA/MLA 输出验证你对 KV 显存比例的理解。
5. 跑完 `examples/rag_evolution_lab.py` 的 8 级演进，提交一张指标表并解释每一级 recall / leakage / refusal 变化的原因。

**过关标准**：能推导 `1/√d_k` 的作用与 KV Cache 公式；能解释 HNSW 的 `ef_search` 与窄权限过滤召回不足；能说明约束解码为何把非法 token 概率置 0、它不能替代语义权限校验；能讲清 GQA/MQA/MLA 的显存与效果权衡、投机解码的期望产出公式；`tests/test_ai_core_lab.py`、`tests/test_rag_evolution_lab.py` 与原有评测测试全绿。

---

### 阶段 5：Agent、工具协议与持久化（3–4 周）

**先修原理**：[原理 11：工具调用、权限与幂等副作用](foundations/11-tool-calling-auth-idempotency.md) → [原理 12：Agent 循环、状态机与多智能体成本](foundations/12-agent-loop-state-machine.md) → [原理 13：持久化执行、重放与事务 Outbox](foundations/13-durable-execution-replay-outbox.md) → [原理 14：MCP、JSON-RPC 与授权安全](foundations/14-mcp-jsonrpc-lifecycle-auth.md)（先懂工具状态机与幂等，再懂循环终止性，再懂崩溃恢复，最后学 MCP 协议）。

**进阶模块（阶段 5 内插入，约 1 周）**：[Agent Runtime 与高级工程：模块入口](agent-runtime/index.md) 的 [Runtime 01：Memory Engineering](agent-runtime/01-memory.md)（Memory 作为可治理数据系统：写入门禁、冲突、TTL、多租户、记忆收益评估）、[Runtime 02：Planning 与任务执行](agent-runtime/02-planning.md)（Planner–Executor、DAG、失败重试与重规划、暂停恢复）、[Runtime 03：Harness 与 Coding Agent](agent-runtime/03-harness-coding-agent.md)（Harness 组件与预算、Coding Agent 最小闭环与安全边界）；配套 `examples/agent_runtime_lab.py`。

**原课选读**：
- Agent：[08-Agent总纲](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/08-Agent%E6%80%BB%E7%BA%B2.md)；[W01-Agent全景与5模式](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W01-Agent%E5%85%A8%E6%99%AF%E4%B8%8E5%E6%A8%A1%E5%BC%8F.md)、[W02-手写Agent不用框架](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W02-%E6%89%8B%E5%86%99Agent%E4%B8%8D%E7%94%A8%E6%A1%86%E6%9E%B6.md)、[W03-LangGraph入门](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W03-LangGraph%E5%85%A5%E9%97%A8.md)、[W04-LangGraph进阶](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W04-LangGraph%E8%BF%9B%E9%98%B6.md)、[W05-MCP协议详解](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W05-MCP%E5%8D%8F%E8%AE%AE%E8%AF%A6%E8%A7%A3.md)、[W07-多Agent协作](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W07-%E5%A4%9AAgent%E5%8D%8F%E4%BD%9C.md)、[W08-浏览器与Computer-Use](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W08-%E6%B5%8F%E8%A7%88%E5%99%A8%E4%B8%8EComputer-Use.md)、[W09-Agent评测](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W09-Agent%E8%AF%84%E6%B5%8B.md) **精读**；[W06-Claude与OpenAI-Agent-SDK](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W06-Claude%E4%B8%8EOpenAI-Agent-SDK.md) 快读（了解 SDK 设计）；[W10-可观测性](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W10-%E5%8F%AF%E8%A7%82%E6%B5%8B%E6%80%A7.md) 快读并配合 [原理 16：可观测性、排队论与推理容量](foundations/16-observability-capacity-kv.md)；[W11-LangGraph源码导读](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W11-LangGraph%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) 选读（读 LangGraph 源码前必须 checkout 到与本机安装包一致的 tag/commit，见导学）；[W12-写mini-agent-sdk](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W12-%E5%86%99mini-agent-sdk.md) 选做。
- 本站 AI 精讲：[AI 08：从工作流到有边界的 Agent](ai/08-loop.md)、[AI 09：LangGraph 审批、恢复与幂等](ai/09-graph.md)、[AI 10：MCP 工具联调与协议迁移](ai/10-mcp.md)、[AI 11：Skills、子智能体与浏览器操作](ai/11-skills.md) 精读并完成「过关」。
- 配套：[实验总览：企业 IT 服务台](practice/index.md)、[后端实验：从 FastAPI 到可重试的工单事务](practice/backend.md)。

**代码实验**：
```bash
python -m examples.principles_lab
python -m examples.approval_lab
python -m examples.mcp_lab
python -m examples.agent_runtime_lab
python -m unittest discover -s tests -v
```

**交付物**：
1. 有界 Agent 循环：实现最大步数、墙钟预算、token/费用预算、规范化动作哈希重复检测、连续工具错误熔断；任何终止分支（包括 handoff/熔断）都补齐未执行 `tool_calls` 的 tool 响应，保证 `tool_call_id` 全部配对。
2. 写操作工具：服务端注入 principal、参数 `extra="forbid"`、路径限制在根目录内（`safe_note_path`）、幂等键 + 参数指纹 + 唯一约束；把一次“草稿→用户确认→提交”做成绑定 `draft_id + payload_hash + 用户身份` 的防篡改确认。
3. 审批恢复工作流：用 LangGraph checkpoint（SQLite）或自写 `DurableWorkflow` 实现崩溃/等待审批后恢复，证明已完成步骤不重跑、外部副作用只生效一次、重放使用日志中的 LLM 响应与随机数/时间。
4. MCP Server：暴露一个只读检索工具和一个需确认的写工具，校验 token 的 `aud` 等于本 Server 规范 URI，stdio 日志只写 stderr，不向 stdout 打印调试信息。
5. Runtime 实验：用 `MemoryStore` 演示低重要性拒写、冲突需确认、同键覆盖保留历史与租户隔离；用 `PlanExecutor` 演示失败重试、同 id 重规划与暂停后恢复；用 `MiniHarness` 演示策略拒绝、调用次数/预算熔断与 checkpoint 恢复。

**过关标准**：能画出 Agent 状态机并解释 5 类终止条件；能解释 `interrupt` 节点为何从头重放、checkpoint 落盘前崩溃为何仍需幂等键；能区分 JSON-RPC 协议 error 与业务 `isError:true`；能说明长期记忆为什么必须有写入门禁与冲突策略、DAG 重规划为何要保持任务 id；`tests/test_engineering.py`、`tests/test_agent_runtime_lab.py` 与新增的 Agent/审批测试全绿。

---

### 阶段 6：上线、可观测、安全与求职交付（2–3 周）

**先修原理**：[原理 16：可观测性、排队论与推理容量](foundations/16-observability-capacity-kv.md) → [原理 17：威胁建模与 AI 原生安全](foundations/17-threat-modeling-ai-security.md)（[原理 18：SFT 掩码、LoRA 与偏好对齐](foundations/18-lora-sft-alignment.md) 按是否做微调选修）。

**进阶模块（阶段 6 内插入）**：[Java AI 与混合生产架构：模块入口](java-ai/index.md) 的 [Java AI 01：Spring AI 与 LangChain4j](java-ai/01-spring-ai-langchain4j.md)（Spring AI / LangChain4j 工程实践、SSE、`@Tool`、MCP、安全）、[Java AI 02：混合架构与生产交付](java-ai/02-hybrid-production.md)（Java + Python 混合架构契约、事务/Outbox/长任务/审批、ModelGateway、Ollama/vLLM/SGLang 与显存估算、可观测与 Runbook）；[企业项目演进 V0.1–V1.5：模块入口](project/index.md) 的 [项目演进 01：V0.1–V0.6 工程底座与 RAG](project/01-v0.1-v0.6-foundation-rag.md)、[项目演进 02：V0.7–V1.5 多租户、Agent 与 Java 集成](project/02-v0.7-v1.5-agent-java-production.md)（V0.1–V1.5 逐版本交付与验收）；[面试与求职专项：模块入口](interview/index.md) 的 [面试 01：AI 原理与工程题库](interview/01-principles-engineering.md)、[面试 02：系统设计与项目深挖](interview/02-system-design-project-deepdive.md)（原理/工程题库、系统设计、项目深挖与 Java 转型叙事）。

**原课选读**：
- 本站 AI 精讲：[AI 07：推理瓶颈、模型选型与微调](ai/07-serving.md)、[AI 12：从一次坏回答定位生产故障](ai/12-ops.md)、[AI 13：岗位对照、作品集与项目答辩](ai/13-portfolio.md) 精读并完成「过关」。
- 原课：[09-毕业项目总纲](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/09-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE%E6%80%BB%E7%BA%B2.md)、[01-选题与产品设计](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/01-%E9%80%89%E9%A2%98%E4%B8%8E%E4%BA%A7%E5%93%81%E8%AE%BE%E8%AE%A1.md)、[02-架构设计与技术选型](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/02-%E6%9E%B6%E6%9E%84%E8%AE%BE%E8%AE%A1%E4%B8%8E%E6%8A%80%E6%9C%AF%E9%80%89%E5%9E%8B.md)、[03-MVP开发流程](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/03-MVP%E5%BC%80%E5%8F%91%E6%B5%81%E7%A8%8B.md) 精读；[04-发布与冷启动](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/04-%E5%8F%91%E5%B8%83%E4%B8%8E%E5%86%B7%E5%90%AF%E5%8A%A8.md)、[05-商业化与持续迭代](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/05-%E5%95%86%E4%B8%9A%E5%8C%96%E4%B8%8E%E6%8C%81%E7%BB%AD%E8%BF%AD%E4%BB%A3.md) 快读；[06-真实毕业项目案例库](karovia-roadmap/09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/06-%E7%9C%9F%E5%AE%9E%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE%E6%A1%88%E4%BE%8B%E5%BA%93.md) 选读；[求职准备](karovia-roadmap/_%E9%99%84%E5%BD%95-%E9%9D%A2%E8%AF%95%E4%B8%8E%E7%AE%80%E5%8E%86/%E6%B1%82%E8%81%8C%E5%87%86%E5%A4%87.md) 精读；资源按需查 [资源总库](karovia-roadmap/_%E8%B5%84%E6%BA%90%E5%BA%93/%E8%B5%84%E6%BA%90%E6%80%BB%E8%A7%88.md)。

**代码实验**：
```bash
python -m examples.ai_infra_lab
python -m unittest tests.test_ai_infra_lab -v
```

**交付物**：
1. Docker 化一键启动（API + PostgreSQL/pgvector + Redis 可选），`.env` 管理密钥不入库；健康检查与优雅关闭。
2. 可观测性：为一次请求贯穿 W3C `traceparent`（API → 检索 → 模型 → 工具），记录 TTFT/TPOT/总延迟、token 用量、工具调用结果与错误码；用可合并直方图上报延迟分位（禁止对 p95 求平均）。
3. 容量与成本：用 Little's Law 估算所需并发与连接池大小，给出单次成功任务成本与预算熔断阈值；写清利用率接近 1 时延迟非线性爆炸的应对（限流/排队/降级）；跑 `examples/ai_infra_lab.py` 验证租户限流、预算拒绝、缓存/幂等与供应商 failover/熔断恢复。
4. 安全审查：按 STRIDE + Lethal Trifecta/Rule of Two 检查本项目（工具权限、SSRF 出站白名单、Markdown 外部图片、日志脱敏、慢哈希与 JWT 固定算法），输出风险清单与已落地控制。
5. 求职材料：按 [AI 13：岗位对照、作品集与项目答辩](ai/13-portfolio.md) 与 [面试 02：系统设计与项目深挖](interview/02-system-design-project-deepdive.md) 准备 5 分钟项目讲解（问题 → 架构 → 一次真实故障与修复 → 评测数据 → 权衡与回滚）与 3 个追问的应答。

**过关标准**：能解释 p95 不可平均反例、长尾放大公式、单次成功成本与总花费的区别；能复述三要素闭环与 SSRF 三种绕过及防护；能讲清 Java 与 Python 服务在 AI 链路中的职责边界与契约；演示一次“坏回答 → 定位 → 修复 → 回归 → 回滚”。

## 六、原课勘误与使用注意

原课整体结构很好，但存在章末导航错位、个别过时 API 与不安全示例。本站已通过 `scripts/apply_karovia_errata.py` 做精确修正（重新导入上游时自动重放），并在每页顶部「本站导学」框中给出上下文说明：

| 位置 | 原问题 | 本站处理 |
| --- | --- | --- |
| [04-VSCode与AI辅助编程](karovia-roadmap/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/04-VSCode%E4%B8%8EAI%E8%BE%85%E5%8A%A9%E7%BC%96%E7%A8%8B.md) 末尾 | 下一章指向不存在的《01 - 编程基础》 | 改为指向 01 Python 总纲 |
| [W04-面向对象](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W04-%E9%9D%A2%E5%90%91%E5%AF%B9%E8%B1%A1.md) / [W05-装饰器与上下文](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W05-%E8%A3%85%E9%A5%B0%E5%99%A8%E4%B8%8E%E4%B8%8A%E4%B8%8B%E6%96%87.md) | 把 W05 当“W01 阶段高潮”、把前 5 周称作“第 01 章总结/从零基础毕业” | 改为前 5 周阶段小结，避免误以为 Python 已学完 |
| [W10-CPython源码导读](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) 末尾 | 下一站跳到 03 HTML，跳过 JavaScript | 改为指向 02 JavaScript 总纲 |
| [W10-V8引擎与性能优化](karovia-roadmap/02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-V8%E5%BC%95%E6%93%8E%E4%B8%8E%E6%80%A7%E8%83%BD%E4%BC%98%E5%8C%96.md) 末尾 | 下一站写成“Vue 3 / React / 鸿蒙 ArkUI” | 改为指向 03 HTML/CSS 总纲，按主线再进 React |
| [W05-路由与表单](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W05-%E8%B7%AF%E7%94%B1%E4%B8%8E%E8%A1%A8%E5%8D%95.md) / [W10-手写mini-react-v2](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W10-%E6%89%8B%E5%86%99mini-react-v2.md) | 提前宣告“完成第 04 章/下一章 Vue 生态” | 修正为继续 W07/W08；下一章为 05 后端开发 |
| [W06-K8s与监控](karovia-roadmap/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/W06-K8s%E4%B8%8E%E7%9B%91%E6%8E%A7.md) 末尾 | 下一章写“前端工程化与现代框架” | 改为指向 07 AI 基础 |
| [W06-Next.js全栈](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W06-Next.js%E5%85%A8%E6%A0%88.md) | Next.js `fetch` 默认缓存说法已过时，且示例重复声明 `const res` 无法解析 | 示例改为四个独立变量并显式标注 `force-cache`/`no-store`/`revalidate`/`tags`，注明 Next 15+ 默认不缓存 |
| [W01-LLM全景与API](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W01-LLM%E5%85%A8%E6%99%AF%E4%B8%8EAPI.md) | 模型上下文表格写成 1M 且价格时效性强 | 基础窗口勘误为 200K，并提示以官方最新模型页为准，不背静态价格 |
| [W02-Prompt工程进阶](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W02-Prompt%E5%B7%A5%E7%A8%8B%E8%BF%9B%E9%98%B6.md) | 把 assistant prefill 当必备技巧 | 替换为 Claude 4.6+ 不支持 prefill（返回 400）与结构化输出替代方案 |
| [W03-Function-Calling与Tool-Use](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W03-Function-Calling%E4%B8%8ETool-Use.md) / [W02-手写Agent不用框架](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W02-%E6%89%8B%E5%86%99Agent%E4%B8%8D%E7%94%A8%E6%A1%86%E6%9E%B6.md) | 工具计算器用 `eval`（提示注入可直接 RCE） | 替换为 AST 白名单 `safe_calc`，拒绝属性访问/函数调用/超大指数 |
| [W04-RAG完整实现](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W04-RAG%E5%AE%8C%E6%95%B4%E5%AE%9E%E7%8E%B0.md) | 第 18 节为需要自己实现 `pipeline` 的接口骨架 | 前后端统一为 `POST /api/ask`，采用 JSON 请求体、流式解码与 SSE 空行分帧 |
| [W05-MCP协议详解](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W05-MCP%E5%8D%8F%E8%AE%AE%E8%AF%A6%E8%A7%A3.md) | `pip install "mcp[cli]"` 装到 v2 后与文中 v1 `FastMCP` 示例不兼容 | 固定 `"mcp[cli]<2"` 并提示 v2 迁移见导学链接 |

其他时效性内容（模型榜单、价格、框架版本、K8s 发行版）请以每页导学框的“版本边界”提示为准；**学原理和工程判断，不背静态名词表**。

## 七、Java / Spring 后端转型加速路线（约 10–12 周）

如果你已经做过 2 年以上 Java / Spring 后端，不必从零重学 Web 与数据库，而是把已有经验映射到 AI 工程，把省下的时间投到原理与 Runtime。按下面 9 步走（时间按每周 12 小时计，可压缩到 8–10 小时）：

| 阶段 | 时间 | 学什么 | 验收产出 |
| --- | --- | --- | --- |
| 1 摸底与诊断 | 2–3 天 | [AI 00：把已有后端经验用到 AI 项目](ai/00-bridge.md)；本页第三节 10 题诊断；[原理 01：网络、HTTP 与浏览器安全边界](foundations/01-web-http-network.md)、[原理 02：Python 对象模型与异步事件循环](foundations/02-python-object-async.md) 对照 Spring MVC / 线程池 / 响应式 | 能说出 Spring 与 FastAPI 的边界对应；诊断答不上的题列成补课单 |
| 2 Python 与后端底座 | 1 周 | [原理 02：Python 对象模型与异步事件循环](foundations/02-python-object-async.md) 精读；原课 01 章精读 W04–W09；[05-后端总纲](karovia-roadmap/05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/05-%E5%90%8E%E7%AB%AF%E6%80%BB%E7%BA%B2.md) 快读对照 Spring Boot | 用 FastAPI 重写一个 Spring Controller + Service，补测试与错误分类 |
| 3 数据库、缓存与幂等 | 1 周 | [原理 05：SQL、B+ 树索引、事务隔离与 MVCC](foundations/05-sql-index-mvcc.md)、[原理 06：缓存、限流与分布式原语](foundations/06-cache-rate-limit-distributed.md)；原课 06 章；[后端实验：从 FastAPI 到可重试的工单事务](practice/backend.md) | 工单写入接口幂等（唯一约束 + 事务）、限流、EXPLAIN 报告 |
| 4 模型原理加餐 | 1 周 | [原理 07：Tokenizer、Transformer 与采样解码](foundations/07-tokenizer-transformer-decoding.md)、[原理 08：自回归推理、KV Cache 与结构化输出](foundations/08-context-kvcache-structured-output.md)；[AI 底层 01：数学基础与反向传播](ai-core/01-math-foundations.md)、[AI 底层 02：Transformer 内部结构](ai-core/02-transformer-internals.md)、[AI 底层 03：训练与推理系统](ai-core/03-training-inference.md) | 手算注意力、KV Cache、GQA/MLA 显存、投机解码期望产出；`ai_core_lab.py` 测试全绿 |
| 5 RAG 工程与深度实战 | 2 周 | [原理 09：向量检索、BM25、ANN 与重排](foundations/09-embedding-bm25-ann-rerank.md)、[原理 10：RAG 数据谱系、切片、版本与权限](foundations/10-rag-chunking-version-acl.md)、[原理 15：AI 评测的统计基础与裁判校准](foundations/15-eval-statistics-judge.md)；[AI 01：模型接入与结构化输出](ai/01-model.md)–[AI 06：从十道题到一次上线判定](ai/06-evals.md)；[RAG 进阶 01：文档接入、解析与切分](rag-advanced/01-ingestion-chunking.md)–[RAG 进阶 03：高级 RAG、增量更新、ACL 与评测](rag-advanced/03-advanced-rag-update-acl-eval.md) | 多租户 RAG + 评测集 + 8 级演进指标表；ACL 检索前过滤与引用校验 |
| 6 Agent 与 Runtime | 2 周 | [原理 11：工具调用、权限与幂等副作用](foundations/11-tool-calling-auth-idempotency.md)–[原理 14：MCP、JSON-RPC 与授权安全](foundations/14-mcp-jsonrpc-lifecycle-auth.md)；[AI 08：从工作流到有边界的 Agent](ai/08-loop.md)–[AI 11：Skills、子智能体与浏览器操作](ai/11-skills.md)；[Runtime 01：Memory Engineering](agent-runtime/01-memory.md)–[Runtime 03：Harness 与 Coding Agent](agent-runtime/03-harness-coding-agent.md) | 有界 Agent + 审批恢复 + MCP Server；Memory/Plan/Harness 实验通过 |
| 7 Java 集成与生产 | 1–2 周 | [Java AI 01：Spring AI 与 LangChain4j](java-ai/01-spring-ai-langchain4j.md)、[Java AI 02：混合架构与生产交付](java-ai/02-hybrid-production.md)；[AI 07：推理瓶颈、模型选型与微调](ai/07-serving.md)、[AI 12：从一次坏回答定位生产故障](ai/12-ops.md)；[原理 16：可观测性、排队论与推理容量](foundations/16-observability-capacity-kv.md)、[原理 17：威胁建模与 AI 原生安全](foundations/17-threat-modeling-ai-security.md) | Spring Boot 网关 + 混合架构契约 + ModelGateway 限流/预算/failover + Trace + Runbook |
| 8 项目演进与上线 | 1–2 周 | [项目演进 01：V0.1–V0.6 工程底座与 RAG](project/01-v0.1-v0.6-foundation-rag.md)、[项目演进 02：V0.7–V1.5 多租户、Agent 与 Java 集成](project/02-v0.7-v1.5-agent-java-production.md)；[AI 13：岗位对照、作品集与项目答辩](ai/13-portfolio.md) | V0.1–V1.5 至少交付到 V1.0，能演示一次故障定位与回滚 |
| 9 面试与答辩 | 1 周 | [面试 01：AI 原理与工程题库](interview/01-principles-engineering.md)、[面试 02：系统设计与项目深挖](interview/02-system-design-project-deepdive.md)；[求职准备](karovia-roadmap/_%E9%99%84%E5%BD%95-%E9%9D%A2%E8%AF%95%E4%B8%8E%E7%AE%80%E5%8E%86/%E6%B1%82%E8%81%8C%E5%87%86%E5%A4%87.md) | 3 分钟 / 5 分钟项目讲解各一版，能接住 10 个追问 |

**取舍原则**：前端只需达到能改对话/审批页、看懂 SSE 与类型守卫（原课 02–04 章快读即可）；Java 侧不要停留在“会调 SDK”，要能讲清线程池与 Reactor 在流式链路里的阻塞点、事务边界与长任务拆分。加速不等于跳过原理页与验收测试。

## 八、项目版本演进（V0.1–V1.5）

[企业项目演进 V0.1–V1.5：模块入口](project/index.md) 把主项目拆成 15 个可独立验收的版本；每个版本都有目标、不变量、验收命令与故障分析。按阶段推进时直接对号入座：

| 版本 | 主题 | 对应主线阶段 | 关键不变量 |
| --- | --- | --- | --- |
| V0.1 | 工程底座 | 阶段 1 | 配置、依赖和测试可复现 |
| V0.2–V0.3 | 模型接入、流式与多轮对话 | 阶段 2、4 | 输出可校验，会话与取消可验证 |
| V0.4–V0.6 | 文档接入、检索与评测 | 阶段 4 | 引用可追溯，质量有对照 |
| V0.7 | 多租户权限 | 阶段 3、4 | 检索前过滤，撤权生效 |
| V0.8–V0.9 | 工具、记忆与规划 | 阶段 5 | 调用配对，执行有界 |
| V1.0–V1.1 | 审批恢复、MCP 与技能 | 阶段 5 | 副作用可重放，工具有授权 |
| V1.2–V1.5 | Java 集成、观测、发布与答辩 | 阶段 6 | 有故障演练和可复现证据 |

细节、验收命令与每版练习见 [项目演进 01：V0.1–V0.6 工程底座与 RAG](project/01-v0.1-v0.6-foundation-rag.md)、[项目演进 02：V0.7–V1.5 多租户、Agent 与 Java 集成](project/02-v0.7-v1.5-agent-java-production.md)。

## 九、阶段验收总表（毕业前逐项打勾）

- [ ] 阶段 1：`tests/test_basics.py`、`tests/test_principles_lab.py`、`tests/test_helpdesk.py` 全绿；能解释装饰器/生成器/GIL/协程取消。
- [ ] 阶段 2：`node --test tests/test_web_principles.mjs` 全绿；对话前端支持流式、取消、竞态保护与类型守卫。
- [ ] 阶段 3：工单写入接口幂等测试通过；有真实 `EXPLAIN (ANALYZE, BUFFERS)` 对比报告；限流与缓存键设计成文。
- [ ] 阶段 4：多租户 RAG + 蓝绿索引 + ACL 检索前过滤 + 混合检索重排；评测集（dev/holdout）与 Wilson 区间报告；`tests/test_ai_core_lab.py`、`tests/test_rag_evolution_lab.py` 全绿，能解释 8 级演进每级指标变化。
- [ ] 阶段 5：有界 Agent（全部终止条件与 tool 响应闭合）+ 审批恢复 + 幂等写工具 + MCP Server（aud 校验）；`tests/test_agent_runtime_lab.py` 全绿，Memory/Plan/Harness 演示通过。
- [ ] 阶段 6：Docker 部署、端到端 trace、容量与成本估算、安全威胁清单、5 分钟项目答辩材料；`tests/test_ai_infra_lab.py` 全绿；Java 混合契约与 Runbook 成文。
- [ ] 进阶模块：[AI 数学与大模型底层：模块入口](ai-core/index.md)、[企业级 RAG 深度实战：模块入口](rag-advanced/index.md)、[Agent Runtime 与高级工程：模块入口](agent-runtime/index.md)、[Java AI 与混合生产架构：模块入口](java-ai/index.md)、[企业项目演进 V0.1–V1.5：模块入口](project/index.md)、[面试与求职专项：模块入口](interview/index.md) 的闭卷自测各抽 3 题能答，面试题库随机抽 10 题能答。
- [ ] 随机抽 6 篇原理：能闭卷写出核心不变量、手算一个公式或推一次状态变化，并说出对应实验里哪个测试抓这个错误。

## 十、按需进阶与延伸

- **模型微调**：读 [原理 18：SFT 掩码、LoRA 与偏好对齐](foundations/18-lora-sft-alignment.md) 与 [AI 底层 03：训练与推理系统](ai-core/03-training-inference.md)，手算 LoRA 参数量与 SFT 掩码，再结合 [AI 07：推理瓶颈、模型选型与微调](ai/07-serving.md) 与 [W06-从零实现GPT](karovia-roadmap/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W06-%E4%BB%8E%E9%9B%B6%E5%AE%9E%E7%8E%B0GPT.md) 决定是否做单卡 SFT（先证明 RAG + Prompt + 结构化输出不够用再微调）。
- **深入 RAG 与 Agent Runtime**：[企业级 RAG 深度实战：模块入口](rag-advanced/index.md) 的增量更新与 ACL、[Agent Runtime 与高级工程：模块入口](agent-runtime/index.md) 的 Memory/Planning/Harness，是面试与生产中最容易被追问的两块。
- **源码深挖**：主线完成后可选 [W10-CPython源码导读](karovia-roadmap/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md)（CPython）、[W09-手写mini-react-v1](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W09-%E6%89%8B%E5%86%99mini-react-v1.md)、[W10-手写mini-react-v2](karovia-roadmap/04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/W10-%E6%89%8B%E5%86%99mini-react-v2.md)（mini-react）、[W11-LangGraph源码导读](karovia-roadmap/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W11-LangGraph%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md)（LangGraph 源码）；源码阅读必须锁定与本机安装版本一致的 tag/commit。
- **面试冲刺**：[面试与求职专项：模块入口](interview/index.md)（原理 20 题 + 工程 15 题 + 5 道系统设计 + 项目深挖 20 问）+ [求职准备](karovia-roadmap/_%E9%99%84%E5%BD%95-%E9%9D%A2%E8%AF%95%E4%B8%8E%E7%AE%80%E5%8E%86/%E6%B1%82%E8%81%8C%E5%87%86%E5%A4%87.md) + [AI 13：岗位对照、作品集与项目答辩](ai/13-portfolio.md) + 阶段六安全与故障排查清单；资源索引见 [资源总库](karovia-roadmap/_%E8%B5%84%E6%BA%90%E5%BA%93/%E8%B5%84%E6%BA%90%E6%80%BB%E8%A7%88.md)。
