# 全栈 AI Agent 学习路线

按 Karovia 的 **00–09** 继续学。每行先看原课，遇到卡点进中间一列，能独立完成右侧任务就往下走。已在学 AI 的同学可以直接去 [07、08 逐周对照表](../ai/index.md)。

| 原课 | 本站配套 | 过关任务 |
| --- | --- | --- |
| [00 学习方法](./00-学习方法论/00-如何高效学习编程.md) | [环境与摸底](../ai/00-bridge.md) | 独立复现一条错例 |
| [01 Python](./01-Python-从零到源码/01-Python总纲.md) | [迭代器、异步与数据校验](../practice/python.md) | 流式读取记录，定位坏行 |
| [02 JavaScript](./02-JavaScript-从零到源码/02-JavaScript总纲.md) | [TypeScript 响应契约](../practice/web.md) | 拒绝非法响应 |
| [03 HTML 与 CSS](./03-HTML-CSS-现代Web/03-HTML-CSS总纲.md) | [无障碍表单](../practice/web.md) | 键盘提交问题并读到来源 |
| [04 React](./04-前端框架-React/04-React总纲.md) | [并发搜索](../practice/web.md) | 慢响应不能覆盖新答案 |
| [05 后端](./05-后端开发-FastAPI-Node/05-后端总纲.md) | [FastAPI 与 Spring 分工](../practice/backend.md) | 请求体不能指定租户 |
| [06 数据库](./06-数据库与工程化/06-数据库工程化总纲.md) | [事务与幂等](../practice/backend.md) | 重复提交只生成一张工单 |
| [07 大模型](./07-AI基础-Prompt与LLM/07-AI基础总纲.md) | [模型与 RAG 实验](../ai/01-model.md) | 给出可追溯答案，证据不足就拒答 |
| [08 Agent](./08-AI-Agent-框架与源码/08-Agent总纲.md) | [有边界的执行循环](../ai/08-loop.md) | 审批后恢复，重放不重复写入 |
| [09 毕业项目](./09-综合实战-毕业项目/09-毕业项目总纲.md) | [交付与答辩](../ai/13-portfolio.md) | 现场演示失败、修复、回归和回滚 |

## 怎么选

- 有 Java 后端经验，先做 [工程摸底](../ai/00-bridge.md)。会的章节直接跳过。投应用研发先做问答，投 Agent 岗再加写操作。
- 从零自学，按左侧目录顺序读。每次只开一篇原课和一份配套练习。用 [首页](../index.md) 选择下一步任务。
- 按原书查 [总览](./README.md)、[全景图](./学习路线全景图.md)、[资源](./_资源库/资源总览.md) 和 [求职准备](./_附录-面试与简历/求职准备.md)。原课中的模型价格、排行和工具安装示例有时间性，做项目先核对对应精讲中的版本说明。

## 版本与署名

[Karovia 原仓库](https://github.com/Karovia/fullstack-ai-agent-roadmap/tree/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752) 的 106 篇阅读页按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 署名并以相同许可提供。本站转换了双链和页面格式，添加了学习入口。缺少目标的 14 处双链保留文字。原课与本站编写的工程实验分开维护。
