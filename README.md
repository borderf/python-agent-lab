# python-agent-lab

零基础从[第一课](docs/karovia-roadmap/00-学习方法论/00-如何高效学习编程.md)开始。学会判断、循环和函数后，动手做一个[离线短句分类器](docs/karovia-roadmap/01-Python-从零到源码/实作-问题分类器.md)。再给分类器加上网页，用 SQL 查询数据。到 [AI 基础](docs/karovia-roadmap/index.md#stage-ai)时，回到同一个问题，让程序从例句中学出分类规则，分析新句子为什么会分错。最后完成可以引用制度原文的 DocPilot 和能暂停审批、重启恢复的 ProcureAgent。

[学习路线](docs/学习导航.md)按作品说明每个阶段学到哪里可以继续。[完整目录](docs/karovia-roadmap/index.md)与网站的“下一课”顺序一致。已经会编程的读者可以先做阶段验收，再回到第一个没能独立完成的步骤。

[知识索引](docs/核心知识依赖图.md)按问题定位统一课程中的知识点与实验，[项目实战](docs/karovia-roadmap/09-综合实战-毕业项目/项目-index.md)集中提供代码入口、启动方式和验收。

写好自己的检索和工具函数后，用[学习者契约](tests/learner/练习说明.md)继续验收五组行为：DocPilot 检索（20 条）、工具循环 Agent（12 条）、审批接收方（8 条）、持久化（6 条）、任务恢复（6 条）；[TS配套工程](typescript-examples/README.md)提供React、Hono、SQLite的实际回归。架构与产品练习可从[原始材料包](practice/case_studies/README.md)开始，先独立作答再读反馈。

手机阅读版使用 VitePress 构建，包含中文搜索、学习路线、字号、已读标记、续读和可放大的架构图。首次发布与本地预览见[文档网站使用说明](docs/文档网站使用说明.md)。

[原理选读](docs/karovia-roadmap/原理选读.md)用小实验解释容易混淆的概念。[带着问题读代码](docs/karovia-roadmap/_资源库/资源总览.md)供做完课内练习后选用。教材来源和改编许可见[课程说明](docs/karovia-roadmap/index.md#来源与许可)。

环境已准备好，可以直接读[数字与文字](docs/karovia-roadmap/01-Python-从零到源码/实作-数字与文字.md)。[原章号索引](docs/karovia-roadmap/01-Python-从零到源码/Python-教材目录.md)仅用于复习和查找旧链接。

## 第一次开始

刚开始可以先用纸笔做第一课。下面的命令用于准备配套仓库，等学到环境配置再运行。只要能运行 Python 并打印出 100，就能开始 Python 练习。

在终端用 `uv --version` 确认工具可用。首次使用时可按系统选择安装方式。[uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/)

从仓库根目录执行下列命令，按锁文件准备项目的 Python 3.12 环境。教程统一使用 `--frozen` 复用已锁定版本，不在运行示例时重新解析或改写锁文件；主动升级依赖时再单独更新与验证锁文件：

```powershell
uv sync --frozen --inexact
uv run --frozen python -X utf8 -m practice.python_ai_course.preflight
uv run --frozen python -m pytest practice/python_ai_course/checks_week01.py -q -k "name or format"
```

最后一条确认配套练习可以运行。第一次写代码从 [Python 数字与文字](docs/karovia-roadmap/01-Python-从零到源码/实作-数字与文字.md)开始。

## 学完函数、类型和测试后再改订单项目

到 [Python 综合项目](docs/karovia-roadmap/01-Python-从零到源码/进阶12-Python综合项目与独立验收.md)时，打开[整数分迁移练习](practice/python_ai_course/练习说明.md#从旧订单迁移到整数分)，只实现 [week01_orders.py](practice/python_ai_course/week01_orders.py) 的 `total_amount_cents`，用下面的命令验证空输入、按状态汇总和换一组金额：

```powershell
uv run --frozen python -m pytest practice/python_ai_course/checks_week01.py -q -k "money_total or money_not_hardcoded"
```

起始代码在这里抛出 `NotImplementedError`，实现后应通过。同一批订单随后会用于去重、报告、HTTP 接口和只读工具。

## 独立实现AI项目

第23章提供[从空文件完成DocPilot的20步](docs/karovia-roadmap/09-综合实战-毕业项目/进阶23-项目实战一：DocPilot从零到检索系统.md)，第24章提供[工具循环的12步](docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#42-从零-12-步写出可验收的工具循环)。[学习者验收](tests/learner/练习说明.md)可以导入你的模块，逐步检查资料、切块、权限、日期、引用、工具执行、模型故障、幂等与跨进程恢复；默认 `pytest` 通过不代表这些任务完成。

## 需要时打开

| 当前任务 | 入口 |
| --- | --- |
| 找章节、决定下一步 | [学习导航](docs/学习导航.md) · [Python 与 AI 工程进阶](docs/karovia-roadmap/01-Python-从零到源码/Python-教材目录.md) · [AI 基础原理](docs/karovia-roadmap/07-AI基础-Prompt与LLM/AI-教材目录.md) · [TypeScript 与 AI 交付](docs/karovia-roadmap/02-JavaScript-从零到源码/TS-教材目录.md) · [软件架构](docs/karovia-roadmap/11-软件架构/教材目录.md) · [产品与创业](docs/karovia-roadmap/12-产品与创业/教材目录.md) |
| 练语言、找代码位置 | [语言检查表](docs/karovia-roadmap/01-Python-从零到源码/Python-附录C-Python能力检查表.md) · [章节实验区](practice/chapter_labs/练习说明.md) · [配套练习及检查文件](practice/python_ai_course/练习说明.md) |
| 实现两份 AI 作品 | [从实验到项目交付](docs/karovia-roadmap/09-综合实战-毕业项目/项目-从实验到项目交付.md) · [虚构数据与可运行实验](practice/enterprise_ai/虚构数据说明.md) · [接口、工具与审批规格](docs/karovia-roadmap/09-综合实战-毕业项目/项目-项目实践规格.md) |
| 比较语言、做架构与试点决定 | [Go 语言与后端原理](docs/karovia-roadmap/10-Go语言补充/教材目录.md) · [逐笔对账与试点评审](docs/karovia-roadmap/09-综合实战-毕业项目/项目-逐笔对账与试点评审.md) |
| 读源码、换场景做一次交付 | [源码阅读与改造](docs/karovia-roadmap/09-综合实战-毕业项目/项目-源码阅读与改造.md) · [毕业项目与交付验收](docs/karovia-roadmap/09-综合实战-毕业项目/项目-毕业项目与交付验收.md) |
| 验收与复盘 | [项目里程碑](docs/karovia-roadmap/01-Python-从零到源码/Python-附录E-项目里程碑与交付检查.md) · [评测与故障演练](docs/karovia-roadmap/09-综合实战-毕业项目/项目-评测与故障演练.md) · [学习记录模板](docs/karovia-roadmap/01-Python-从零到源码/Python-附录D-学习记录模板.md) |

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
