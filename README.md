# AI Agent 工程实验室

**[从第 01 课开始 →](docs/mainline/01-学习方法与反馈.md)**　[完整目录](docs/mainline/index.md)　[离线书](从这里开始.html)　[在线阅读](https://borderf.github.io/python-agent-lab/)

只需要打开 **`docs/mainline/`**。81 课按两位数字排列，原课的讲解、代码和练习与对应原理、工程案例、课末验收合在同一份 Markdown 里。点“下一课”一路往下学，原课 W 编号留作出处。下载完整仓库后也可以双击根目录的 `从这里开始.html`。在线和离线进度分别保存在浏览器本地。

**每课怎么读**　从引子开始，先预测结果，再跟着每一步的实验改变一个条件。比如[第 06 课](docs/mainline/06-Python语法基础.md)从一行空格开始，逐步做出能清洗、判断和计数的过滤器。[第 12 课](docs/mainline/12-线程、异步与事件循环.md)从串行等待开始，逐步处理并发、限流和取消。每课在「闭卷复盘」先合上资料自测，最后独立做「本课验收」，再展开参考答案。

[完整目录](docs/mainline/index.md)列出八个阶段的逐课要求和按正文篇幅估算的用时，独立开发项目需另留时间。原课速查表与拓展练习可以在课内按需展开。工程实践和 V0.1–V1.5 的项目验收围绕同一个服务台展开。

原课按主题重新编排，保留原作者和出处。对照 Karovia 原课周次和 18 个原理专题可查[资料对照表](docs/roadmap.md)。练手仓库集中在目录页，进度记录模板放在第 01 课。

## 学完后能展示什么

| 课次 | 学习主题 | 作品产出 |
| --- | --- | --- |
| 01–15 | 环境、Python 与并发 | 能定位坏行的文档导入器 |
| 16–27 | HTTP、SQL、FastAPI、缓存与部署 | 只读接口、错误分类、幂等回执 |
| 28–52 | JS、TS、HTML/CSS、React 与 SSE | 可取消的问答界面与交互测试 |
| 53–60 | 模型接入、RAG、评测与推理 | 带依据的问答、逐题对比与拒答分析 |
| 61–73 | Agent、审批、MCP 与可观测性 | 可重放的工具调用和失败记录 |
| 74–81 | 项目集成、上线与求职 | 运行说明、演示、复盘和答辩 |

目标是独立完成一个企业 IT 服务台。仓库提供可运行的分项实验。把它们接成完整应用、记录自己的评测结果和取舍，是学习过程中的作品任务。原课项目、源码深读和其他技术栈放在相应主题里供加练。

## 在本地复现实验

仓库根目录使用 **Python 3.12** 虚拟环境（`pyproject.toml` 已声明 `>=3.12,<3.13` 与依赖）。默认使用虚构制度与手工向量，不需要 GPU、云端密钥或真实企业数据。

```powershell
# 方式一：按 pyproject.toml 可编辑安装（含 Agent 可选依赖）
python -m pip install -e ".[agent]"
# 方式二：直接按锁定的 requirements 安装
python -m pip install -r requirements.txt -r requirements-agent.txt

python -m examples.principles_lab
python -m examples.ai_core_lab
python -m examples.rag_evolution_lab
python -m examples.agent_runtime_lab
python -m examples.ai_infra_lab
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m examples.approval_lab
python -m examples.mcp_lab
python -m unittest discover -s tests -v
python -m uvicorn examples.helpdesk:app --host 127.0.0.1 --port 8000
```

前端原理实验只需 Node 22（零第三方依赖）：

```powershell
node examples/principles_web.mjs
node --test tests/test_web_principles.mjs
```

打开 [本机接口文档](http://127.0.0.1:8000/docs)。只读服务与审批、MCP 实验独立运行，接到同一业务系统属于毕业任务。可选本地模型配置见 [模型接入](docs/ai/01-model.md)。

> Windows 提示：如系统临时目录权限受限，可先 `New-Item -ItemType Directory -Force .learning-labs/tmp`，再把 `TEMP`、`TMP` 指向该目录后运行测试；VitePress 构建请在 PowerShell 中进入大写盘符路径（如 `D:\...`）执行。

## 维护阅读站

使用 Node.js 22，运行 `npm ci`，然后 `npm run docs:dev`。修改教材后执行 `npm run book`（重新合编主线与离线书）、`npm run docs:test`（目录、双向链接与离线书一致性校验）、`npm run docs:build`。发布目录为 `.vitepress/dist`。

主线的编排和插入位置在 `scripts/course_plan.py`，分层讲解和案例实验在 `scripts/progression/`，课内补充与验收在 `scripts/course_work.py`。原课、原理及配套材料按主题合编，`docs/mainline/` 是可直接阅读的生成文件，修改来源后可用 `npm run course` 单独刷新。`npm run docs:test` 检查原课周次、原理小节、项目版本、相邻导航和离线书一致性。[旧版资料对照表](docs/roadmap.md)保留分周计划和勘误索引。

原课来自 [Karovia/fullstack-ai-agent-roadmap](https://github.com/Karovia/fullstack-ai-agent-roadmap/tree/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752)，网页与离线适配保留作者和出处，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 提供。原文页的格式、双链转换、**每页导学层与原课勘误**由导入脚本自动维护；导入脚本会自动调用 `scripts/apply_karovia_errata.py` 和 `scripts/learning_overlays.py` 保留勘误与导学。编辑本站讲义请改 `docs/ai`、`docs/practice`、`docs/foundations`、`docs/ai-core`、`docs/rag-advanced`、`docs/agent-runtime`、`docs/java-ai`、`docs/project`、`docs/interview` 或 `docs/roadmap.md`。原课重新导入只读指定 Git 提交，不收录本机未提交的笔记。

```powershell
python -X utf8 scripts/import_karovia_roadmap.py ..\fullstack-ai-agent-roadmap 8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752
# 仅刷新现有页面的导学层（幂等，可重复运行）
python -X utf8 scripts/apply_learning_overlays.py
```

## 许可证

- **代码**（`src/`、`examples/`、`tests/`、`scripts/`、`.vitepress/` 等）：[Apache License 2.0](LICENSES/Apache-2.0.txt)
- **教材与文档**（`docs/` 全部 Markdown 与离线书）：[CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt)，其中原课部分署名 Karovia 并注明本地导学与勘误修改。
- 根目录 [LICENSE](LICENSE) 文件给出完整范围说明。
