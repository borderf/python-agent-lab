# 课程目录

每课按「用法 → 本节原理 → 深入推导与例子」连续阅读。完成一课后按页尾的下一课继续。先在下面选择阶段，再使用页首学习路线跟踪进度。

## 怎样交替阅读

同一知识点的用法与原理已经合并在同一页。原伴读文章和相关专题链接会带到合并位置，深入推导也紧接在对应知识点后。每次只沿当前阶段向下读，完成阶段任务后再进入下一阶段。

## Python

先按 W01–W10 完成基础与原理，再用第 12 章交付订单 CLI。每课都包含原有用法和已合并的讲解与实验。

| 顺序 | 连续阅读课程 |
| --- | --- |
| 1 | [W01-语法基础](../karovia-roadmap/01-Python-从零到源码/W01-语法基础.md) |
| 2 | [W02-数据结构](../karovia-roadmap/01-Python-从零到源码/W02-数据结构.md) |
| 3 | [W03-函数与模块](../karovia-roadmap/01-Python-从零到源码/W03-函数与模块.md) |
| 4 | [W04-面向对象](../karovia-roadmap/01-Python-从零到源码/W04-面向对象.md) |
| 5 | [W05-装饰器与上下文](../karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md) |
| 6 | [W06-迭代器与生成器](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md) |
| 7 | [W07-并发与异步](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md) |
| 8 | [W08-类型系统与Pydantic](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md) |
| 9 | [W09-工程化与发布](../karovia-roadmap/01-Python-从零到源码/W09-工程化与发布.md) |
| 10 | [W10-CPython源码导读](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md) |
| 11 | [订单 CLI 综合验收](../python-book/12-Python综合项目与独立验收.md) |

## TypeScript 与 AI

### TypeScript 与全栈页面

先用[JavaScript 与浏览器基础](../typescript-book/附录D-JavaScript与浏览器基础.md)跑通普通请求。随后读类型课，再进入异步、工程化与页面。

1. [TypeScript 类型用法、原理与反例（合并课程）](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md)
2. [异步与取消](../typescript-book/05-异步并发与取消.md) → [模块与构建](../typescript-book/07-模块构建与工程化.md) → [React 组件](../typescript-book/08-React组件与状态.md) → [请求状态](../typescript-book/09-异步数据缓存与错误边界.md)。
3. [BFF](../typescript-book/11-Hono-BFF.md) → [完整搜索切片](../project-practice/最小全栈切片.md)，之后按项目需要接 HTTP 流式、数据、认证、测试与部署。

### AI 模型、检索与评测

先按六课建立机制与工具模型，再按后面的工程任务实现。数学手算可在需要时查 [AI 机制专题](../ai-foundations/教材目录.md)。

| 顺序 | 连续阅读课程 |
| --- | --- |
| 1 | [W01-LLM全景与API](../karovia-roadmap/07-AI基础-Prompt与LLM/W01-LLM全景与API.md) |
| 2 | [W02-Prompt工程进阶](../karovia-roadmap/07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md) |
| 3 | [W03-Function-Calling与Tool-Use](../karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md) |
| 4 | [W04-RAG完整实现](../karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md) |
| 5 | [W05-评测与LLM-as-Judge](../karovia-roadmap/07-AI基础-Prompt与LLM/W05-评测与LLM-as-Judge.md) |
| 6 | [W06-从零实现GPT](../karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md) |

## 可靠服务与 Agent

1. 订单 CLI 完成后，读 Python 13–17 的环境、外部 HTTP、FastAPI、持久化与部署。
2. AI 课程完成后，沿 Python 18–23 把调用、文档解析、检索与评测接成 DocPilot。这一阶段验证实际接口和故障恢复。
3. 需要执行受控动作时，沿 Python 24–26 完成工具循环、人工批准与采购审查。MCP 与多 Agent 在有对应需求时接入。

[工程与项目目录](../python-book/教材目录.md#项目实战) · [项目装配](../project-practice/从实验到项目交付.md) · [阶段验收](../project-practice/阶段整合任务.md)

## 架构产品与创业

选择一个自己的作品，把设计与经营问题接到实际输入上。

| 时机 | 阅读与成果 |
| --- | --- |
| 确定项目题目 | 产品 01–04，说明用户任务、购买方和最小需求 |
| 服务可运行 | 架构 01–07，推导资源边界、事务、缓存和消息 |
| 页面可试用 | 产品 05–09，观察独立任务成功与人工复核 |
| 准备扩大试点 | 架构 08–14 与产品 10–14，分析容量、发布、成本和投入条件 |

[架构章节](../architecture-book/教材目录.md) · [产品与创业章节](../product-founder-book/教材目录.md) · [试点评审案例](../project-practice/逐笔对账与试点评审.md)

## Go 语言补充

用同一份对账输入，依次学 Go 的值语义、接口、错误、并发、HTTP 与性能。[Go 教材目录](../go-book/教材目录.md)

## 版本条件怎样核对

示例按仓库锁定环境运行，新版本语义与供应方接口的适用条件在[阅读与版本说明](阅读与版本说明.md)中核对。
