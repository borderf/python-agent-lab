# AI Agent 工程实验室

[系统学习主线](docs/roadmap.md) · [原理精讲（18 篇）](docs/foundations/index.md) · [00–09 全栈路线](docs/karovia-roadmap/index.md) · [AI 工程精讲](docs/ai/index.md) · [项目实验](docs/practice/index.md) · [岗位对照](docs/ai/13-portfolio.md) · [在线阅读](https://borderf.github.io/python-agent-lab/)

**进阶模块（21 篇）**：[AI 数学与大模型底层](docs/ai-core/index.md) · [企业级 RAG 深度实战](docs/rag-advanced/index.md) · [Agent Runtime 与高级工程](docs/agent-runtime/index.md) · [Java AI 与混合生产架构](docs/java-ai/index.md) · [企业项目演进 V0.1–V1.5](docs/project/index.md) · [面试与求职专项](docs/interview/index.md)

按 **主线路线图** 系统学：每个阶段先用 18 篇原理精讲补齐机制与数学，再读原课对应周次（每页顶部都有「本站导学」：学习定位、内联原理、勘误与下一步），然后跑实验代码并过验收门槛；六个进阶模块按主线在阶段 4–6 插入。下载仓库后，双击 [从这里开始.html](从这里开始.html) 即可离线查找课程、复制代码、标记完成。网站首页会显示上次阅读的课程，章节顶部可以标记学完。线上与离线的进度分别保存在当前浏览器。

## 建议起点

- **第一次来**：先读 [系统学习主线](docs/roadmap.md) 的“学前诊断”和阶段一，不要从原课 00 一路漫游。
- **正在练 Python**：先读 [原理 02：Python 对象与异步](docs/foundations/02-python-object-async.md)，再做 [六个基础练习](docs/practice/python.md)。练习代码在 `src/python_agent_lab`，已修复并可被自动化测试覆盖。
- **已经会写后端**：先读 [原理 05/06](docs/foundations/05-sql-index-mvcc.md)，再跑一次服务台问答，然后读 [混合检索](docs/ai/05-search.md) 和 [评测](docs/ai/06-evals.md)。Java / Spring 背景直接走主线里的「Java 后端转型加速路线」，配合 [Java AI 与混合生产架构](docs/java-ai/index.md)。
- **基础学完想加深度**：读 [AI 数学与大模型底层](docs/ai-core/index.md)、[企业级 RAG 深度实战](docs/rag-advanced/index.md)、[Agent Runtime](docs/agent-runtime/index.md)，并跑对应实验。
- **准备 Agent 研发面试**：重点看 [原理 11–14](docs/foundations/11-tool-calling-auth-idempotency.md)、[审批恢复](docs/ai/09-graph.md)、[MCP 兼容性](docs/ai/10-mcp.md)、[线上故障排查](docs/ai/12-ops.md) 和 [面试与求职专项](docs/interview/index.md)。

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

使用 Node.js 22，运行 `npm ci`，然后 `npm run docs:dev`。修改教材后执行 `npm run book`（重新生成离线 `从这里开始.html`）、`npm run docs:test`（目录、双向链接与离线书一致性校验）、`npm run docs:build`。发布目录为 `.vitepress/dist`。

原课来自 [Karovia/fullstack-ai-agent-roadmap](https://github.com/Karovia/fullstack-ai-agent-roadmap/tree/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752)，网页与离线适配保留作者和出处，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 提供。原文页的格式、双链转换、**每页导学层与原课勘误**由导入脚本自动维护；重新导入时先执行 `scripts/apply_karovia_errata.py` 与 `scripts/learning_overlays.py`，保证导学与修正不丢失。编辑本站讲义请改 `docs/ai`、`docs/practice`、`docs/foundations`、`docs/ai-core`、`docs/rag-advanced`、`docs/agent-runtime`、`docs/java-ai`、`docs/project`、`docs/interview` 或 `docs/roadmap.md`。原课重新导入只读指定 Git 提交，不收录本机未提交的笔记。

```powershell
python -X utf8 scripts/import_karovia_roadmap.py ..\fullstack-ai-agent-roadmap 8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752
# 仅刷新现有页面的导学层（幂等，可重复运行）
python -X utf8 scripts/apply_learning_overlays.py
```

## 许可证

- **代码**（`src/`、`examples/`、`tests/`、`scripts/`、`.vitepress/` 等）：[Apache License 2.0](LICENSES/Apache-2.0.txt)
- **教材与文档**（`docs/` 全部 Markdown 与离线书）：[CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt)，其中原课部分署名 Karovia 并注明本地导学与勘误修改。
- 根目录 [LICENSE](LICENSE) 文件给出完整范围说明。
