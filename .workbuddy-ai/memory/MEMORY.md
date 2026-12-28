# 项目长期记忆（python-agent-lab）

## 教材合编架构
- 主线 81 课唯一入口：`docs/mainline/index.md`，由 `scripts/assemble_mainline.py` 生成（勿手改生成的 `docs/mainline/*.md`）。
- 71 课走 `scripts/progression/*.md` 步骤指令拼装（`layered_parts`），10 课走 `NARRATIVES` 长讲（`narrative_parts`），骨架与约束由 `assemble_mainline.py: render/validate` 与 `scripts/check.mjs` 双重保证。
- 课序唯一事实源：`scripts/course_plan.py` 的 `STAGES` / `CHECKPOINT_KEYS`；阶段交付 `CHECKPOINTS` 由 `GOALS` 映射，必须与 `INTERVIEWS`（`scripts/course_work.py`）和 `STAGE_REVIEW` 键集合一致，且不得放在 `DEEP` 深入课上。
- 项目 V0.1–V1.5 里程碑事实源：`docs/project/index.md` 表格，`check.mjs` 会校验主线 H2 `项目练习 Vx.y` 与之一致。

## 环境与命令坑（务必遵守）
- Python 必须用 `.learning-labs/venv312/Scripts/python.exe`（3.12），系统 Python 版本不对。
- **VitePress 构建（`npm run docs:build`）必须在 PowerShell 工具里运行**：Git Bash 下 `srcPath` 盘符为小写 `d:` 而 Rollup `facadeModuleId` 为大写 `D:`，会导致 `pageChunk` undefined 构建失败。
- 跑单测/代码实跑前设置 `TEMP` 和 `TMP` 到 `.learning-labs/tmp`，并 patch `tempfile.TemporaryDirectory.cleanup` 吞 `OSError`（参考 `.learning-labs/run_unittests.py`），否则 Windows 下会在仓库根留下 `tmp*` 目录，甚至被误提交进 git。
- `.learning-labs/migrate_progression.py` 是一次性迁移脚本，已经执行并写盘，**切勿再次运行**（会二次叠加 `SPEC`）。
- 改完主线后执行 `npm run book`（重建主线 + 离线书 `从这里开始.html`），再 `npm run docs:test`。
- **Windows 沙箱 `safe-delete` 钩子会让 `vitepress build` 的 `emptyDir(rmSync)` 因 `genie-trash` ETIMEDOUT 失败**：先在 Bash 里把 `.vitepress/dist` `mv` 到 `.learning-labs/tmp/` 下挪走，再在 PowerShell 里设 `$env:TEMP=$env:TMP='D:\workspace\ai\learn\python-agent-lab\.learning-labs\tmp'` 后跑 `npm run docs:build`。根目录若残留测试生成的空 `tmp*` 目录，用 `rmdir` 删空目录即可。

## 薄小节定制讲解（coaching）机制
- `scripts/lesson_coaching.py` 按 `(key, 标题路径)` 把 120–240 字左右的机制讲解插到薄小节直属散文后、代码/`<details>` 前；模块在 `scripts/coaching_notes_01.py`–`08.py`（由 `all_drafts.json` 经 `build_coaching_modules.py` 生成）。
- 标题路径口径：H2 剥 `第 N 步 · `，其余过 `clean_heading_name` 后以 `" / "` 连接；构建末尾 `verify_coaching_hits()` 强制 478 条全部命中，改标题或加/删注记后必须保持零未命中。

## 边界约束
- 用户未授权删除“查阅资料”源文档；`docs/karovia-roadmap` 原课源文件、`src/`、`tests/`、`examples/` 默认不动。
- `apply_karovia_errata.py --check`、`apply_learning_overlays.py --check` 在 HEAD 下原本就失败，非主线合编问题。
