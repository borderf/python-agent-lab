# 🚀 全栈 + AI Agent 源码级学习路线

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/README.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[企业 AI 应用与 Agent 工程](../ai/index.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：导航页 · 快读 · 建议 10 分钟 · 先修：[学习主线目录](../mainline/index.md)

**核心原理（先懂再写）**
- 原书 README 提供原课整体结构与学习理念；本站保留原文并叠加主线：先修原理 → 原课选读 → 配套精讲 → 动手验收，避免在 00–09 中平均用力。
- 原书章节顺序与部分章末导航存在错位（已在各页勘误），以系统主线的阶段顺序为准。

**最小动手验收**
- 对照系统主线总览表，确认你当前阶段的必读原课周次。

**主线下一步**：[学习主线目录](../mainline/index.md) · [原理精讲：把“会用”变成“知道为什么”](../foundations/index.md) —— 从系统主线开始按阶段学习
:::

> **目标**：从零基础起步，最终能独立设计并实现生产级 AI Agent 全栈应用，并对 Python、JavaScript、React、LLM 等核心技术达到**源码级理解**。

## 🎯 学习哲学（先读）

1. **不要速成**：源码级精通没有捷径。你需要在"理解 → 模仿 → 重写 → 教会别人"四个阶段反复循环。
2. **项目驱动**：每章配 1 个完整项目作为验收标准，没做完项目不算学完该章。
3. **费曼学习法**：每学完一节，**在本仓库写一篇笔记教会别人**（用你自己的话）。
4. **造轮子精神**：到了源码阶段，必须亲手实现 mini 版（mini-react / mini-vue / mini-langchain）。
5. **公开学习**：把代码 push 到 GitHub，把笔记发到博客/掘金/小红书，建立反馈回路。

详见 [00-如何高效学习编程](00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/00-%E5%A6%82%E4%BD%95%E9%AB%98%E6%95%88%E5%AD%A6%E4%B9%A0%E7%BC%96%E7%A8%8B.md)

## 🗺️ 路线图（按依赖顺序）

```mermaid
graph TD
    A[00 学习方法论] --> B[01 Python 基础]
    A --> C[02 JavaScript 基础]
    B --> D[05 后端 FastAPI]
    C --> E[03 HTML/CSS]
    E --> F[04 React 前端]
    D --> G[06 数据库与工程化]
    F --> G
    G --> H[07 AI 基础 Prompt+LLM]
    B --> H
    H --> I[08 AI Agent 框架]
    I --> J[09 毕业项目]
```

## 📚 章节索引

| # | 模块 | 周期 | 章节项目 | 状态 |
|---|------|------|----------|------|
| 00 | [学习方法论](00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/00-%E5%A6%82%E4%BD%95%E9%AB%98%E6%95%88%E5%AD%A6%E4%B9%A0%E7%BC%96%E7%A8%8B.md) | 1 周 | 写一份你的"学习契约" | ⬜ |
| 01 | [Python 从零到源码](01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/01-Python%E6%80%BB%E7%BA%B2.md) | 10 周 | 命令行工具 + 爬虫 + CPython 阅读 | ⬜ |
| 02 | [JavaScript 从零到源码](02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/02-JavaScript%E6%80%BB%E7%BA%B2.md) | 10 周 | 手写 Promise / 实现 mini-lodash | ⬜ |
| 03 | [HTML/CSS 现代 Web](03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/03-HTML-CSS%E6%80%BB%E7%BA%B2.md) | 4 周 | 像素级还原 3 个真实网站 | ⬜ |
| 04 | [React 从使用到源码](04-%E5%89%8D%E7%AB%AF%E6%A1%86%E6%9E%B6-React/04-React%E6%80%BB%E7%BA%B2.md) | 10 周 | 在线协作白板 + 手写 mini-react | ⬜ |
| 05 | [FastAPI + Node 后端](05-%E5%90%8E%E7%AB%AF%E5%BC%80%E5%8F%91-FastAPI-Node/05-%E5%90%8E%E7%AB%AF%E6%80%BB%E7%BA%B2.md) | 8 周 | 完整 RESTful API + JWT + 测试 | ⬜ |
| 06 | [数据库 + 工程化](06-%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%8E%E5%B7%A5%E7%A8%8B%E5%8C%96/06-%E6%95%B0%E6%8D%AE%E5%BA%93%E5%B7%A5%E7%A8%8B%E5%8C%96%E6%80%BB%E7%BA%B2.md) | 6 周 | PostgreSQL + Redis + Docker 部署 | ⬜ |
| 07 | [AI 基础：Prompt + LLM](07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/07-AI%E5%9F%BA%E7%A1%80%E6%80%BB%E7%BA%B2.md) | 6 周 | 从零实现 GPT (rasbt 课) | ⬜ |
| 08 | [AI Agent 框架与源码](08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/08-Agent%E6%80%BB%E7%BA%B2.md) | 12 周 | 多 Agent 协作系统 + MCP server | ⬜ |
| 09 | [毕业项目](09-%E7%BB%BC%E5%90%88%E5%AE%9E%E6%88%98-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE/09-%E6%AF%95%E4%B8%9A%E9%A1%B9%E7%9B%AE%E6%80%BB%E7%BA%B2.md) | 8-12 周 | 一个能上线、能赚钱、能写进简历的产品 | ⬜ |

## 🛠️ 工具栈（先备齐）

| 类型 | 工具 | 备注 |
|------|------|------|
| 编辑器 | VS Code / Cursor | 必装：Python、ESLint、Prettier、GitLens |
| 终端 | iTerm2 + Oh My Zsh | macOS；Windows 用 Windows Terminal + WSL2 |
| 版本控制 | Git + GitHub | 必学，第 0 周就要会 |
| Python | uv 或 pyenv + poetry | uv 是 2025 后新标准 |
| Node.js | nvm + pnpm | pnpm 比 npm 快很多 |
| 容器 | Docker Desktop | 第 06 章用到 |
| AI 助手 | Claude / Cursor | 学习而非依赖，详见学习方法论 |
| 笔记 | Obsidian（这里！） | 边学边写笔记 |

## 📖 资源总库

详见 [资源总览](_%E8%B5%84%E6%BA%90%E5%BA%93/%E8%B5%84%E6%BA%90%E6%80%BB%E8%A7%88.md)

**必读 Top 10**（按学习顺序）：
1. [MDN Web 文档（中文）](https://developer.mozilla.org/zh-CN/)
2. [廖雪峰 Python 教程](https://liaoxuefeng.com/books/python/)
3. [现代 JavaScript 教程](https://zh.javascript.info/)
4. [阮一峰 ES6 入门](https://es6.ruanyifeng.com/)
5. 《Fluent Python (2nd)》
6. [You Don't Know JS Yet](https://github.com/getify/You-Dont-Know-JS)
7. [React 中文文档](https://zh-hans.react.dev/) + [React 技术揭秘（卡颂）](https://react.iamkasong.com/)
8. [FastAPI 中文文档](https://fastapi.tiangolo.com/zh/)
9. [Anthropic Docs](https://docs.anthropic.com/) + [Cookbook](https://github.com/anthropics/anthropic-cookbook)
10. [build-your-own-x](https://github.com/codecrafters-io/build-your-own-x)

## ✅ 进度追踪

每周日晚在 [周报模板](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/_%E6%88%91%E7%9A%84%E8%BF%9B%E5%BA%A6%E8%BF%BD%E8%B8%AA/%E5%91%A8%E6%8A%A5%E6%A8%A1%E6%9D%BF.md) 写一份周报，强制复盘。

每完成一个章节项目，在 [项目里程碑](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/_%E6%88%91%E7%9A%84%E8%BF%9B%E5%BA%A6%E8%BF%BD%E8%B8%AA/%E9%A1%B9%E7%9B%AE%E9%87%8C%E7%A8%8B%E7%A2%91.md) 打卡。

## 🔥 下一步

→ 打开 [00-如何高效学习编程](00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/00-%E5%A6%82%E4%BD%95%E9%AB%98%E6%95%88%E5%AD%A6%E4%B9%A0%E7%BC%96%E7%A8%8B.md) 开始第 0 周。
