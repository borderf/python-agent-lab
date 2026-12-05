# python-agent-lab

顺着扩展教程学习时，使用[同序原理伴读](docs/roadmap-notes/index.md)。网页上的用法小节提供对应原理入口，伴读文章再连接进阶教材的推导与实验。

从 Java 后端转向 Python、AI 应用与 Agent 开发的项目练习仓库。先用 Python 独立交付一个订单工具，再完成两份可单独演示的作品：能引用制度原文的 DocPilot，以及能暂停审批、重启恢复的 ProcureAgent。

**从[学习导航](docs/学习导航.md)开始。** 首次系统学习选「六册全科精读（含 Go）」，从 Karovia 基础课起步，按前置知识穿插 93 个本地正文章节。已有项目经验可从阶段自测接入。架构、产品与创业使用同一组作品训练设计与经营判断；[Go 语言与后端原理](docs/go-book/教材目录.md)用逐笔对账讲解类型、并发和服务契约。

[知识索引](docs/核心知识依赖图.md)按问题连接 Karovia 基础课和本地教材，[项目实战](docs/project-practice/index.md)集中提供代码入口、启动方式和验收。

已有核心后，用[学习者契约](tests/learner/练习说明.md)继续验收五套契约：DocPilot 检索（20 条）、工具循环 Agent（12 条）、审批接收方（8 条）、持久化（6 条）、任务恢复（6 条）；[TS配套工程](typescript-examples/README.md)提供React、Hono、SQLite的实际回归。架构与产品练习可从[原始材料包](practice/case_studies/README.md)开始，先独立作答再读反馈。

手机阅读版使用 VitePress 构建，包含中文搜索、学习路线、字号、已读标记、续读和可放大的架构图。首次发布与本地预览见[文档网站使用说明](docs/文档网站使用说明.md)。

[全栈 AI Agent 扩展教程](docs/karovia-roadmap/index.md)收录 Karovia 的学习方法、全栈章节和开源资源。该专区的引入文章及其网页适配沿用 CC BY-SA 4.0。

Python 语法和工具用法从 [Karovia 的 Python 章节](docs/karovia-roadmap/01-Python-从零到源码/01-Python总纲.md)按需补读。[Python 与 AI 工程进阶](docs/python-book/教材目录.md)提供原理实验、订单 CLI、DocPilot 和 ProcureAgent 实战。

## 第一次开始

在终端用 `uv --version` 确认工具可用。首次使用时可按系统选择安装方式。[uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/)

从仓库根目录执行下列命令，按锁文件准备项目的 Python 3.12 环境。教程统一使用 `--frozen` 复用已锁定版本，不在运行示例时重新解析或改写锁文件；主动升级依赖时再单独更新与验证锁文件：

```powershell
uv sync --frozen --inexact
uv run --frozen python -X utf8 -m practice.python_ai_course.preflight
uv run --frozen python -m pytest practice/python_ai_course/checks_week01.py -q -k "name or format"
```

最后一条检查起始代码已经接通的名称清理与金额展示。第一次自己动手时，打开[整数分迁移练习](practice/python_ai_course/练习说明.md#从旧订单迁移到整数分)，只实现 [week01_orders.py](practice/python_ai_course/week01_orders.py) 的 `total_amount_cents`，用下面的命令验证空输入、按状态汇总和换一组金额：

```powershell
uv run --frozen python -m pytest practice/python_ai_course/checks_week01.py -q -k "money_total or money_not_hardcoded"
```

起始代码在这里抛出 `NotImplementedError`，实现后应通过。同一批订单随后会用于去重、报告、HTTP 接口和只读工具。

## 独立实现AI项目

第23章提供[从空文件完成DocPilot的20步](docs/python-book/23-项目实战一：DocPilot从零到检索系统.md)，第24章提供[工具循环的12步](docs/python-book/24-ToolCalling与手写AgentLoop.md#42-从零-12-步写出可验收的工具循环)。[学习者验收](tests/learner/练习说明.md)可以导入你的模块，逐步检查资料、切块、权限、日期、引用、工具执行、模型故障、幂等与跨进程恢复；默认 `pytest` 通过不代表这些任务完成。

## 需要时打开

| 当前任务 | 入口 |
| --- | --- |
| 找章节、决定下一步 | [学习导航](docs/学习导航.md) · [Python 与 AI 工程进阶](docs/python-book/教材目录.md) · [AI 基础原理](docs/ai-foundations/教材目录.md) · [TypeScript 与 AI 交付](docs/typescript-book/教材目录.md) · [软件架构](docs/architecture-book/教材目录.md) · [产品与创业](docs/product-founder-book/教材目录.md) |
| 练语言、找代码位置 | [语言检查表](docs/python-book/附录C-Python能力检查表.md) · [章节实验区](practice/chapter_labs/练习说明.md) · [配套练习及检查文件](practice/python_ai_course/练习说明.md) |
| 实现两份 AI 作品 | [从实验到项目交付](docs/project-practice/从实验到项目交付.md) · [虚构数据与可运行实验](practice/enterprise_ai/虚构数据说明.md) · [接口、工具与审批规格](docs/project-practice/项目实践规格.md) |
| 比较语言、做架构与试点决定 | [Go 语言与后端原理](docs/go-book/教材目录.md) · [逐笔对账与试点评审](docs/project-practice/逐笔对账与试点评审.md) |
| 读源码、换场景做一次交付 | [源码阅读与改造](docs/project-practice/源码阅读与改造.md) · [毕业项目与交付验收](docs/project-practice/毕业项目与交付验收.md) |
| 验收与复盘 | [项目里程碑](docs/python-book/附录E-项目里程碑与交付检查.md) · [评测与故障演练](docs/project-practice/评测与故障演练.md) · [学习记录模板](docs/python-book/附录D-学习记录模板.md) |

接口与持久化参考切片从 `uv sync --frozen --group web --inexact` 开始；LangGraph、向量库、MCP 和 PostgreSQL 分别安装对应可选组，命令见项目装配手册。默认 `uv run --frozen python -m pytest` 会跳过未安装组的集成实验。使用模块入口使仓库根目录在导入路径中；直接调用 pytest 命令可能找不到 practice。GitHub 的 Python 工作流安装 web、agent、vector、mcp 组，检查教材及这些离线集成；外部模型、PostgreSQL 服务与 Docker 另按实际环境验收。

## 当前验证状态

| 范围 | 已能证明 | 仍需环境/未验证 |
| --- | --- | --- |
| Python 教材 | 离线示例、契约与静态检查 | 真实模型、PostgreSQL、Docker、部署 |
| Go 配套 | 语言小程序、逐笔对账 CLI、HTTP 处理器、取消实验与离线测试 | 大批次容量、并发批处理与实际业务接入 |
| TS 示例 | typecheck、单元/集成/React/server 测试、BFF→Python HTTP | Playwright 浏览器交互、真实供应商流 |
| 最小全栈宿主 | React 页面、BFF、Python 搜索、来源面板 | 独立来源页、真实浏览器证据 |
| 架构/产品 | 结构检查、案例与算例 | 真实负载、客户访谈、支付与经营结果 |

“可运行配套”“需装配”“待实现目标”按上表区分；静态检查通过不等于外部环境已经打通。

## 常用命令

```powershell
# 运行已有的订单集合示例
uv run --frozen python -m python_agent_lab.basics.basic_collections

# 验证已实现的仓库代码；配套 TODO 用上面的显式路径检查
uv run --frozen python -m pytest

# 检查教材结构、本地链接和配套实验
uv run --frozen python -X utf8 scripts/verify_learning_tracks.py
```
