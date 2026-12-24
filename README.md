# AI Agent 工程实验室

[在线阅读](https://borderf.github.io/python-agent-lab/) · [00–09 全栈路线](docs/karovia-roadmap/index.md) · [AI 工程精讲](docs/ai/index.md) · [项目实验](docs/practice/index.md) · [岗位对照](docs/ai/13-portfolio.md)

按 Karovia 原章节继续学，在每节顶部进入本站配套实验。下载仓库后，双击 [从这里开始.html](从这里开始.html) 即可离线查找课程、复制代码、标记完成。网站首页会显示上次阅读的课程，章节顶部可以标记学完。线上与离线的进度分别保存在当前浏览器。

## 建议起点

- 正在练 Python，先把 [六个练习](docs/practice/python.md) 用在文档导入。个人练习在 `src/python_agent_lab`。
- 已经会写后端，先跑一次服务台问答，再读 [混合检索](docs/ai/05-search.md) 和 [评测](docs/ai/06-evals.md)。
- 准备 Agent 研发面试，重点看 [审批恢复](docs/ai/09-graph.md)、[MCP 兼容性](docs/ai/10-mcp.md) 和 [线上故障排查](docs/ai/12-ops.md)。

## 在本地复现实验

仓库根目录使用 Python 3.12 虚拟环境。默认使用虚构制度与手工向量，不需要 GPU、云端密钥或真实企业数据。

```powershell
python -m pip install -r requirements.txt -r requirements-agent.txt
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m examples.approval_lab
python -m examples.mcp_lab
python -m unittest discover -s tests -v
python -m uvicorn examples.helpdesk:app --host 127.0.0.1 --port 8000
```

打开 [本机接口文档](http://127.0.0.1:8000/docs)。只读服务与审批、MCP 实验独立运行，接到同一业务系统属于毕业任务。可选本地模型配置见 [模型接入](docs/ai/01-model.md)。

## 维护阅读站

使用 Node.js 22，运行 `npm ci`，然后 `npm run docs:dev`。修改教材后执行 `npm run book`、`npm run docs:test`、`npm run docs:build`。发布目录为 `.vitepress/dist`。

原课来自 [Karovia/fullstack-ai-agent-roadmap](https://github.com/Karovia/fullstack-ai-agent-roadmap/tree/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752)，网页与离线适配保留作者和出处，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 提供。原文页的格式、双链转换和学习入口由导入脚本维护。编辑本站讲义请改 `docs/ai` 或 `docs/practice`。原课重新导入只读指定 Git 提交，不收录本机未提交的笔记。

```powershell
python -X utf8 scripts/import_karovia_roadmap.py ..\fullstack-ai-agent-roadmap 8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752
```
