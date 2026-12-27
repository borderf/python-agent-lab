"""对 Karovia 原课本地快照应用本站精确勘误（幂等；上游漂移时显式报错，不静默漏改）。

每条勘误： (相对 karovia-roadmap 的路径, 原文片段, 修正后片段)
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KAROVIA = ROOT / "docs" / "karovia-roadmap"

SAFE_CALC_BLOCK = '''def safe_calc(expr: str) -> float:
    """只允许数值与四则/取模/有限幂的 AST 白名单计算器（替代不安全的 eval）。"""
    import ast
    import operator

    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
           ast.Mod: operator.mod, ast.Pow: operator.pow}

    def ev(node, depth=0):
        if depth > 20:
            raise ValueError("表达式嵌套过深")
        if isinstance(node, ast.Expression):
            return ev(node.body, depth + 1)
        if (isinstance(node, ast.Constant) and not isinstance(node.value, bool)
                and isinstance(node.value, (int, float))):
            value = node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in ops:
            left, right = ev(node.left, depth + 1), ev(node.right, depth + 1)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("除数不能为 0")
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("指数过大")
            value = ops[type(node.op)](left, right)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            operand = ev(node.operand, depth + 1)
            value = operand if isinstance(node.op, ast.UAdd) else -operand
        else:
            raise ValueError(f"不支持的语法: {type(node).__name__}")
        if abs(value) > 1e15:
            raise ValueError("结果过大")
        return value

    return ev(ast.parse(expr.strip(), mode="eval"))'''

ERRATA: list[tuple[str, str, str]] = [
    (
        "00-学习方法论/04-VSCode与AI辅助编程.md",
        "进入下一章《01 - 编程基础》🚀",
        "进入下一章：**01 Python 从零到源码**（主线第 06–15 课）🚀",
    ),
    (
        "01-Python-从零到源码/W04-面向对象.md",
        '> 🎉 你已经具备"造一个复杂系统"的能力。下周是 W01 阶段的高潮 — **装饰器与上下文管理器**：Python 最优雅的两件法宝。',
        '> 🎉 你已经具备"造一个复杂系统"的能力。下周进入前 5 周阶段的收尾 — **装饰器与上下文管理器**：Python 最优雅的两件法宝（学完 W05–W10 才算完成 Python 章）。',
    ),
    (
        "01-Python-从零到源码/W05-装饰器与上下文.md",
        "## 🎓 第 01 章总结",
        "## 🎓 前 5 周阶段小结（W01–W05）",
    ),
    (
        "01-Python-从零到源码/W05-装饰器与上下文.md",
        '恭喜你 — 你已经从"零基础"毕业，进入"能读代码、能写脚本"的阶段。继续保持 **每天写代码** 的习惯！🐍✨',
        '恭喜你 — 你已完成前 5 周（W01–W05）阶段小结，进入"能读代码、能写脚本"的阶段；后面还有 W06 生成器、W07 并发异步、W08 类型与 Pydantic、W09 工程化、W10 CPython 源码，继续保持 **每天写代码** 的习惯！🐍✨',
    ),
    (
        "01-Python-从零到源码/W10-CPython源码导读.md",
        "> **下一站**：[03-HTML-CSS总纲](../03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/03-HTML-CSS%E6%80%BB%E7%BA%B2.md) —— 把后端能力延伸到浏览器，让世界看到你写的东西。",
        "> **下一站**：[02-JavaScript总纲](../02-JavaScript-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/02-JavaScript%E6%80%BB%E7%BA%B2.md) —— 先补齐 JavaScript 与浏览器运行时基础，再进入 HTML/CSS 与 React。",
    ),
    (
        "02-JavaScript-从零到源码/W10-V8引擎与性能优化.md",
        "> 🎯 **下一站**：第 03 章——前端三大框架（Vue 3 / React / 鸿蒙 ArkUI），把这 10 周的内功用到真实工程！",
        "> 🎯 **下一站**：第 03 章 HTML/CSS 现代 Web（随后按系统主线进入 React 04 章），把这 10 周的内功用到真实工程！",
    ),
    (
        "04-前端框架-React/W05-路由与表单.md",
        "🎉 恭喜完成第 04 章！你已经能独立搭完整的 React SPA。下一章我们进入 **Next.js + Server Components**——React 的未来形态。",
        "🎉 你已经能独立搭完整的 React SPA！继续完成本章 W07 测试与 W08 性能优化后，才算完成 React 章；W06 Next.js 为选读，下一章为 **05 后端开发（FastAPI / Node）**。",
    ),
    (
        "04-前端框架-React/W10-手写mini-react-v2.md",
        "下一章见——**第 05 章 Vue 生态**。",
        "下一章见——**第 05 章 后端开发（FastAPI / Node）**。",
    ),
    (
        "06-数据库与工程化/W06-K8s与监控.md",
        "下一章我们拐进**前端工程化与现代框架**，把后端的输出展示出来。但记住：**数据库才是系统的引力中心，监控才是工程师的眼睛**——这两件事一辈子都在精进。",
        "下一章我们进入 **07 AI 基础：Prompt 与 LLM**，把数据与后端能力接到智能应用上。但记住：**数据库才是系统的引力中心，监控才是工程师的眼睛**——这两件事一辈子都在精进。",
    ),
    (
        "04-前端框架-React/W06-Next.js全栈.md",
        """```tsx
// 1. SSG（默认 force-cache）：构建时取一次，永远复用
const res = await fetch('https://api.example.com/posts')

// 2. SSR：每次请求都重取
const res = await fetch(url, { cache: 'no-store' })

// 3. ISR：60 秒后重新生成
const res = await fetch(url, { next: { revalidate: 60 } })

// 4. 带 tag，便于按标签精确刷新
const res = await fetch(url, { next: { tags: ['posts'] } })
```""",
        """```tsx
// 1. SSG（Next 15+ 需显式 force-cache；旧版本默认缓存）：构建时取一次，永远复用
const cached = await fetch('https://api.example.com/posts', { cache: 'force-cache' })

// 2. SSR：每次请求都重取（Next 15+ 默认即不缓存，显式写出更清晰）
const fresh = await fetch(url, { cache: 'no-store' })

// 3. ISR：60 秒后重新生成
const revalidated = await fetch(url, { next: { revalidate: 60 } })

// 4. 带 tag，便于按标签精确刷新
const tagged = await fetch(url, { next: { tags: ['posts'] } })
```""",
    ),
    (
        "04-前端框架-React/W06-Next.js全栈.md",
        "| `fetch 一直返回旧数据` | 默认 force-cache | 加 `cache: 'no-store'` 或 `revalidate` |",
        "| `fetch 一直返回旧数据` | Next 15+ 默认不缓存；旧版本默认 force-cache，或显式 force-cache/静态预渲染/CDN 缓存 | 加 `cache: 'no-store'` 或 `next: { revalidate }`，并逐层检查路由缓存/CDN |",
    ),
    (
        "07-AI基础-Prompt与LLM/W01-LLM全景与API.md",
        "| **Claude Opus 4.5** | 最强旗舰 | 1M | 长任务规划、复杂代码 |",
        "| **Claude Opus 4.5** | 复杂任务 | 200K（基础窗口） | 长任务规划、复杂代码 |",
    ),
    (
        "07-AI基础-Prompt与LLM/W01-LLM全景与API.md",
        "| **Claude Sonnet 4.5** | 主力 | 1M | 性价比之王，extended thinking |",
        "| **Claude Sonnet 4.5** | 主力 | 200K（基础窗口） | 支持 extended thinking |",
    ),
    (
        "07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md",
        "7. **Prefill response** — 用 assistant 起始词锁定格式",
        "7. **Structured Outputs** — 用 JSON Schema / 工具 Schema 锁定格式（旧模型的 assistant prefill 在 Claude 4.6+ 已不支持，会返回 400）",
    ),
    (
        "07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md",
        """## 14. Prefill 技巧（重要）

让 assistant 的开头**预填**一段，模型必然按这个延续：

```python
messages=[
    {"role": "user", "content": "翻译成日语：你好"},
    {"role": "assistant", "content": "{\\"jp\\": \\""}   # ← 预填
]
```

输出会从 `{"jp": "` 后面接，几乎肯定得到合法 JSON。""",
        """## 14. 结构化输出锁格式（重要：Prefill 已弃用）

> 版本说明：自 Claude 4.6 及更新模型起，最后一轮 assistant prefill 不再受支持（请求会返回 400）。下面改为通用的结构化输出方案。

用 **JSON Schema / 结构化输出**约束模型只能输出合法 JSON（例如 Ollama 的 `format` 参数、OpenAI 的 `response_format`、Anthropic 的工具 Schema / 结构化输出）：

```python
schema = {
    "type": "object",
    "properties": {"jp": {"type": "string"}},
    "required": ["jp"],
    "additionalProperties": False,
}
# 伪代码：调用时传入 response_format / format=schema，并要求只返回符合 schema 的 JSON
# messages=[{"role": "user", "content": "翻译成日语：你好"}]
```

即使有约束解码，也必须在代码侧再次校验字段集合与类型（语法合法 ≠ 语义合法）。""",
    ),
    (
        "07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md",
        "2. 用 prefill 技巧让模型 100% 输出合法 JSON 数组。",
        "2. 用 JSON Schema / 结构化输出让模型 100% 输出合法 JSON 数组（Claude 4.6+ 已不支持 assistant prefill）。",
    ),
    (
        "07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md",
        "- [ ] 会用 prefill 锁格式",
        "- [ ] 会用 JSON Schema / 结构化输出锁格式（知道 prefill 在 Claude 4.6+ 已弃用）",
    ),
    (
        "07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md",
        """def calculator(expr: str):
    return eval(expr, {"__builtins__": {}}, math.__dict__)""",
        SAFE_CALC_BLOCK + """


def calculator(expr: str):
    return safe_calc(expr)""",
    ),
    (
        "08-AI-Agent-框架与源码/W02-手写Agent不用框架.md",
        """def run_tool(name, args):
    if name == "calculator":
        return str(eval(args["expr"]))  # demo 用 eval，生产别用
    return f"unknown tool: {name}\"""",
        SAFE_CALC_BLOCK + """


def run_tool(name, args):
    if name == "calculator":
        return str(safe_calc(args["expr"]))
    return f"unknown tool: {name}\"""",
    ),
    (
        "08-AI-Agent-框架与源码/W02-手写Agent不用框架.md",
        '    if name == "calculator": return str(eval(args["expr"]))',
        '    if name == "calculator": return str(safe_calc(args["expr"]))  # 复用第 1 版定义的 safe_calc',
    ),
    (
        "08-AI-Agent-框架与源码/W05-MCP协议详解.md",
        'pip install "mcp[cli]"',
        'pip install "mcp[cli]<2"  # 本页示例使用 v1 FastMCP；v2 与 2026-07-28 迁移见顶部导学',
    ),
]


def add_corrections(page: str, replacements: list[tuple[str, str]]) -> None:
    ERRATA.extend((page, old, new) for old, new in replacements)


add_corrections("00-学习方法论/01-环境配置完全指南.md", [
    ("⚠️ **强烈建议用 WSL2，不要直接在 Windows 原生环境开发。** 90% 的教程是为 Linux/macOS 写的，WSL2 让你在 Windows 里直接跑 Linux。",
     "本仓库的 Python、Node 和 Git 实验可以直接在 Windows PowerShell 中运行。若希望跟着下文使用 Linux 命令，可选 WSL2。已有开发环境只需核对版本。"),
    ("nvm install --lts    # 装最新长期支持版\nnvm use --lts\nnode --version       # 应显示 v20.x.x 或更新",
     "nvm install 22\nnvm use 22\nnode --version       # 本仓库使用 Node.js 22"),
    ("我装好了 Homebrew（mac）或 WSL2（win）", "我能打开终端，知道下列命令适用的环境"),
    ("我用 nvm 装了 Node.js LTS", "我能运行 Node.js 22"),
])
add_corrections("01-Python-从零到源码/W01-语法基础.md", [
    ("变量：贴标签的盒子 📦", "变量与赋值"),
    ("**类比**：变量 = 一个**贴着标签的盒子**。盒子里能放东西，也能换东西，标签是你给它起的名字。",
     "先算出等号右边的值，再让左边的名字指向它。下面的 `age` 会先后指向两个不同的整数。"),
    ("把字符串\"李雷\"放进名为 name 的盒子", "让 name 指向字符串“李雷”"),
    ("把整数 18 放进名为 age 的盒子", "让 age 指向整数 18"),
    ("取出盒子里的值 + 1，再放回去 → 现在 age = 19", "先计算 18 + 1，再把 age 绑定到结果 19"),
    ("打印两个盒子里的内容", "打印两个名字当前指向的值"),
    ('`=` 不是"等于"，而是"把右边塞进左边的盒子"。判断相等要用 `==`（双等号）。',
     "`=` 用来赋值，`==` 用来比较值。在加一之前插入 `previous = age`，最后打印 `previous`。它仍然指向 18。"),
    ("知道缩进必须是 4 空格", "保持同一代码块缩进一致，按惯例每级使用 4 个空格"),
    ("// 是整除，丢弃小数", "// 向下取整，例如 -7 // 3 得到 -3"),
])
add_corrections("01-Python-从零到源码/W07-并发与异步.md", [
    ('搞清"并发 vs 并行"、"线程 vs 进程 vs 协程"，能写出比同步快 30 倍的异步爬虫，理解为什么 Python 多线程做 CPU 密集任务**没用**。',
     "用同一组任务比较同步、线程和协程，记录耗时与峰值并发。区分等待 I/O 和执行纯 Python 计算两种瓶颈。"),
    ("| **协程** coroutine | 用 `async def` 定义的函数 |", "| **协程** coroutine | 调用协程函数得到的对象，可以交给任务调度 |"),
    ('| **await** | "我要等 IO，先暂停，让别人跑" |', "| **await** | 等待结果。等待需要挂起时，事件循环能推进其他任务 |"),
    ("异步比多线程更快、更省内存（一个线程默认 8MB 栈，1000 个协程才几 MB）。",
     "在大量等待 I/O 的任务中，协程常能降低调度开销。实际吞吐还取决于连接数、并发上限和上游响应，用相同输入实测。"),
])
add_corrections("01-Python-从零到源码/W09-工程化与发布.md", [
    ("```markdown\n# mytodo", "````markdown\n# mytodo"),
    ("\nMIT\n```\n\n### LICENSE", "\nMIT\n````\n\n### LICENSE"),
])
add_corrections("08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md", [
    ("## 九、第 08 章总结：你现在会什么", "## 九、前六周小结"),
    ('> 这一章是整条路线的"皇冠"——后面的 RAG、Eval、生产部署，都是给这章里写出来的 Agent 加 buff。\n\n下一章预告：**第 09 章 RAG 与向量检索**——给你的 Agent 一颗"会查资料的脑子"。',
     "下一周继续 W07 多 Agent 协作。先比较单个 Agent 和多个 Agent 的任务完成率与成本，再决定是否拆分。"),
])
add_corrections("07-AI基础-Prompt与LLM/W04-RAG完整实现.md", [
    ("引用 `[n]` 与上面的列表一一对应，前端可点击跳转到 PDF 第 n 页。",
     "引用 `[n]` 对应候选列表的第 n 项。点击时读取这一项的 `page` 和 `source`，避免把候选序号误当作 PDF 页码。"),
    ("## 18. 实战：完整 RAG 系统", """## 18. 实战：对接 RAG 检索与流式界面

先沿着一条请求读完下面两个文件。前端把问题放入 JSON，后端选出 top，流中先发送答复片段，再发送来源列表。注意最后的 citations 包含全部入选候选，尚未证明每条都支持回答。把返回的编号与候选和原文逐一核对，才能展示为已核验的引用。

这是接口骨架，仅适合用公开的模拟材料演示传输。上传、检索和返回来源前还需自行实现身份校验、文件限制与资料授权。需要自己提供 `pipeline`、配置模型客户端，并将同源 `/api/ask` 代理到 FastAPI。下文用单行 JSON 和 LF 换行发送 SSE 事件。仓库可直接运行的 `examples.helpdesk` 另有只读 `/ask` 接口，返回普通 JSON。"""),
    ("from fastapi.responses import StreamingResponse\nimport voyageai, anthropic\nfrom pipeline",
     "from fastapi.responses import StreamingResponse\nfrom pydantic import BaseModel, ConfigDict, Field\nimport anthropic\nimport json\nfrom pipeline"),
    ("async def upload(file: UploadFile):\n    text = parse(await file.read(), file.filename)",
     "def upload(file: UploadFile):\n    text = parse(file.file.read(), file.filename)"),
    ('@app.post("/ask")\nasync def ask(q: str):', '''class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    q: str = Field(min_length=1, max_length=200)

@app.post("/api/ask")
def ask(body: Query):
    q = body.q.strip()'''),
    (r'''                yield t
        yield "\n\n__CITATIONS__:" + json.dumps(top)
    return StreamingResponse(gen(), media_type="text/plain")''',
     r'''                yield "data: " + json.dumps({"delta": t}) + "\n\n"
        sources = [{"source": c["source"], "page": c["page"]} for c in top]
        yield "data: " + json.dumps({"citations": sources}) + "\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")'''),
    ('''    const r = await fetch("/api/ask", {method:"POST", body: JSON.stringify({q})});
    const reader = r.body!.getReader(); const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { done, value } = await reader.read(); if (done) break;
      buf += dec.decode(value);
      if (buf.includes("__CITATIONS__:")) {
        const [text, json] = buf.split("__CITATIONS__:");
        setAns(text); setCites(JSON.parse(json));
      } else setAns(buf);
    }''',
     r'''    const r = await fetch("/api/ask", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({q})
    });
    if (!r.ok || !r.body) { setAns("请求失败"); return; }
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
    let buf = "";
    let complete = false;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += value;
      let end;
      while ((end = buf.indexOf("\n\n")) >= 0) {
        const frame = buf.slice(0, end);
        buf = buf.slice(end + 2);
        if (!frame.startsWith("data: ")) continue;
        const msg = JSON.parse(frame.slice(6));
        if (typeof msg.delta === "string") setAns(prev => prev + msg.delta);
        if (Array.isArray(msg.citations)) { setCites(msg.citations); complete = true; }
      }
    }
    if (!complete) setAns("响应中断，请重试");'''),
])


add_corrections("01-Python-从零到源码/W02-数据结构.md", [
    ('> 上一周你学会了"一个变量装一个值"。', '> 前面学了名字如何指向对象。这次让两个名字指向同一份数据，观察谁能看到修改。'),
    ("list 不能当 dict 的键 → 用 tuple", "列表不可哈希。可改用元素都可哈希的元组"),
])
add_corrections("07-AI基础-Prompt与LLM/W01-LLM全景与API.md", [
    ("## 3. 2026 主流模型现状（重要！背下来）", "## 3. 从历史样例学习模型选型"),
    ("> 截至 2026 年 6 月，下面是真实在用的旗舰阵容。",
     "> 下面是原课 2026 年 6 月的型号样例。型号、可用区域、价格与上下文限制会变，表格仅说明怎样比较。实际接入前按账户可用列表核对，并保存测试日期和模型 ID。"),
    ("### 3.1 Claude（Anthropic）— 代码与 Agent 之王", "### 3.1 Claude（Anthropic）"),
    ("亮点：1M 上下文、Tool Use 稳定、prompt caching 省钱、computer use。",
     "测试时分别记录上下文上限、工具调用成功率、前缀缓存命中率与端到端延迟。"),
    ("多模态最强（视频原生）", "可用视频理解任务测试多模态能力"),
    ("推理强 + 价格屠夫", "可对比推理质量与费用"), ("中文最强开源", "可用中文任务评测"),
    ("| 质量 | 最强 | 中-强 | 弱-中 |\n| 成本 | 按 token | 按 token / 自建 | 一次电费 |\n| 隐私 | 数据出境 | 看供应商 | 100% 本地 |\n| 延迟 | 网络 | 网络 | 取决于硬件 |\n| 适合 | 产品上线 | 国内合规 | 学习/原型 |",
     """| 质量 | 用同一批题实测 | 固定模型与版本 | 还需记录量化方式 |
| 成本 | 输入、输出与缓存计费 | 服务用量或自建成本 | 硬件、电力与运维 |
| 数据路径 | 核对处理地域与留存 | 核对部署方和数据流 | 检查是否还有外部工具与日志 |
| 延迟 | 网络、排队、生成 | 网络、排队、生成 | 硬件、排队、生成 |
| 验证方式 | 记录实际请求 | 记录服务与版本 | 记录硬件与内存峰值 |"""),
    ("2. Billing 充值（最低 5 美元）", "2. 仅在准备调用付费服务时核对账户计费和用量上限。离线实验不需要充值。"),
    ("## 8. Prompt Caching（重点！能省 90%）", "## 8. Prompt Caching 与实际命中成本"),
    ("第一次写入贵 25%，之后 5 分钟内命中只收 10%。RAG / Agent / 长 system 必开。",
     "把缓存写入、缓存读取、未命中的输入和输出分别计费。假设一次写入按普通输入的 1.25 倍收费，读取按 0.1 倍收费，同一前缀一次写入、九次命中共花 2.15 份普通输入费。输出费用还要另算。费率与有效期按实际模型核对。"),
    ("能背出 2026 年 5 家主流厂商的旗舰名字", "能用同一组问题比较两种方案的完成率、延迟、费用和数据范围"),
    ("API Key 已配好，第一个请求跑通", "用模拟响应或真实客户端完成一次请求，验证来源和结束原因"),
])
add_corrections("08-AI-Agent-框架与源码/W04-LangGraph进阶.md", [
    ("默认 Graph 跑完 state 就丢。加 Checkpointer 后**每一步都存盘**，能恢复、能回放。",
     "Checkpointer 在图执行过程中保存状态快照。内存版仅适合当前进程，SQLite 等持久化实现才能在关闭连接或进程退出后重新读取。外部业务写入仍需单独保证幂等。"),
])


add_corrections("00-学习方法论/00-如何高效学习编程.md", [
    ("""**铁律**：
- **第一次遇到的概念**，必须先自己读官方文档 30 分钟，再问 AI。
- AI 给的代码**先逐行解释一遍**给自己听，再粘贴。
- 项目代码必须能**关掉 AI 从头写一遍**才算掌握。""",
     """**怎样知道自己学会了**

- 先用自己的话写下预期结果，再跑一个最小例子。预期和实际不一致时，带着这条差异提问。
- 拿到代码后，找出决定结果的那一行，改一个输入，预测结果，再运行核对。
- 关掉示例，独立写出核心逻辑。留下一条正常用例和一条会暴露错误的用例。"""),
])
add_corrections("00-学习方法论/06-费曼学习法与笔记系统.md", [
    ('比如"什么是 React 的 useState"', '比如“搜到资料就能回答吗”'),
    ("""**示例 - 用费曼法讲 useState：**

> "你有一个白板（组件），白板上写了一个数字（状态）。useState 就是给你一支笔和一块橡皮：第一次用笔写下数字，以后想改数字的时候，必须用橡皮擦掉重写——你不能直接拿手指去抹（直接修改变量没用）。每次用橡皮擦了重写，房间里的灯就会闪一下（重新渲染），所有看着白板的人就知道数字变了。"

讲完发现讲不清"为什么必须重写不能直接改"——好，这就是漏洞，去补 React 的不可变性原理。""",
     """**试着把同一份资料讲给两位同事**

> 资料 F2 只写了“在服务门户申请 VPN，需要主管审批”。第一位同事问申请入口，可以告诉他去服务门户并标明 F2。第二位问 VPN 能报销多少，资料没有写费用，先说明依据不足。

现在把资料遮住。解释为什么两次都找到了 F2，只有一次可以回答。再把问题改成“VPN 需要谁批准”，找出直接支持答案的词。"""),
])
add_corrections("01-Python-从零到源码/W07-并发与异步.md", [
    ("q = queue.Queue()", "q = queue.Queue(maxsize=2)"),
    ("""        item = q.get()
        if item is None: break          # 哨兵值，结束信号
        print(f"消费 {item}")
        q.task_done()

threading.Thread(target=consumer, daemon=True).start()
producer()
q.put(None)                             # 通知消费者结束""",
     """        item = q.get()
        try:
            if item is None:
                break
            print(f"消费 {item}")
        finally:
            q.task_done()               # 哨兵也对应一次成功的 get

worker = threading.Thread(target=consumer)
worker.start()
producer()
q.put(None)
q.join()                                # 等所有入队项得到确认
worker.join()                           # 等消费者线程退出"""),
    ("""        item = await q.get()
        if item is None: break
        await asyncio.sleep(0.5)
        print(f"消费 {item}")""",
     """        item = await q.get()
        try:
            if item is None:
                break
            await asyncio.sleep(0.5)
            print(f"消费 {item}")
        finally:
            q.task_done()"""),
    ("""    q = asyncio.Queue()
    await asyncio.gather(producer(q), consumer(q))""",
     """    q = asyncio.Queue(maxsize=2)
    await asyncio.gather(producer(q), consumer(q))
    await q.join()  # 包括哨兵在内的每个入队项都已确认"""),
])
add_corrections("01-Python-从零到源码/W10-CPython源码导读.md", [
    ("f1 用 `LIST_APPEND`（专门优化的字节码），f2 用 `LOAD_METHOD` + `CALL`。**f1 显著更快**，这是为什么列表推导比 for 循环快 30%。",
     "留意推导式中的 `LIST_APPEND` 和显式循环中调用 `append` 的路径。字节码会随 Python 版本变化。先断言两个函数的结果相等，再用 `timeit.repeat` 比较相同输入下的耗时。单凭指令条数无法推导固定的提速比例。"),
    ('可变对象不可哈希——因为内容一改，hash 就变了，dict 就找不回来了。这是为什么 list 不能当 key、tuple 可以。',
     '字典键需要可哈希，且相等的键必须有相同的哈希值。`list` 不可哈希，`tuple` 的每一项都可哈希时才可作键。试比较 `hash((1, 2))` 和 `hash(([1], 2))`。'),
    ('`tuple(key)` 第一次是 `(1,2,3)`，第二次是 `(1,2,3,4)`，hash 不同，自然找不到。**dict 的 key 在存进去那一刻就被"拍照"了，后续改 key 没用**。',
     '两次调用 `tuple(key)` 得到的元组分别是 `(1, 2, 3)` 和 `(1, 2, 3, 4)`。原字典仍以第一个元组为键。两个元组不相等，即使哈希碰巧相同也不会匹配。再试 `d[(1, 2, 3)]` 验证原值还在。'),
])
add_corrections("05-后端开发-FastAPI-Node/W01-HTTP与REST.md", [
    ('HTTP（HyperText Transfer Protocol）是**应用层协议**，跑在 TCP 之上。它的核心模型只有一句话：**客户端发请求，服务端发响应，连接结束**。这是"无状态"的本质——每个请求都是独立的，服务器默认不记得你是谁。',
     'HTTP 是**应用层协议**。客户端发出请求，服务端返回响应。一条连接可以承载多次请求。HTTP/1.1 和 HTTP/2 通常运行在 TCP 上，HTTP/3 使用 QUIC。\n\n[无状态](https://www.rfc-editor.org/rfc/rfc9110.html#section-3.3)指每个请求的语义可以独立理解。比如连续两次查看工单，服务器可以在数据库中保存会话，但每次请求都要带上可验证的身份凭据，不能凭“还连着上次那条连接”认定用户身份。'),
    ('- **1.1**：文本协议，一个 TCP 连接一次只能跑一个请求（队头阻塞）；可 keep-alive 复用 TCP',
     '- **1.1** 支持持久连接。若采用[流水线请求](https://www.rfc-editor.org/rfc/rfc9112.html#section-9.3.2)，可以连续发送多个请求，响应仍需按请求顺序返回。'),
])


add_corrections("_附录-面试与简历/求职准备.md", [
    ("""| 岗位 | 难度 | 你的优势 |
|------|------|----------|
| AI Agent 工程师 | ⭐⭐⭐ | 整条路线就是为这准备的 |
| 全栈工程师（含 AI） | ⭐⭐ | 前后端 + Agent 都会 |
| 前端 + AI | ⭐⭐ | React + Vercel AI SDK |
| 后端 + AI | ⭐⭐ | FastAPI + LangGraph |
| LLM 应用工程师 | ⭐⭐⭐ | Prompt + RAG + Agent |
| 独立开发者 / 副业 | ⭐⭐⭐⭐ | 不需要面试，看你产品 |""",
     """| 投递方向 | 优先演示 | 准备一个可追问的细节 |
| --- | --- | --- |
| AI Agent 开发 | 一次被拒绝的工具调用、一次审批后恢复 | 进程重启会不会重复写单 |
| LLM 应用开发 | 同一批题上比较检索、重排和拒答 | 如何区分检索失败、证据不足和模型故障 |
| 后端与 AI 集成 | FastAPI、权限过滤、事务与回放测试 | 为什么两个并发请求只能产生一个结果 |
| 前端与 AI 交互 | React 展示流式响应、引用和取消 | 怎样阻止迟到的响应覆盖最新结果 |
| 全栈应用 | 现场走通输入、服务端处理和数据库回执 | 输入不合法时各层分别做什么 |"""),
    ("### 算法（必刷）", "### 算法与系统设计题库（按岗位选练）"),
    ("""### 国内
- 应届：北上广深一线大厂 25-50w 总包
- 1-3 年：30-80w
- 资深：80-200w+

### 远程国外（推荐！）
- 远程岗薪资可达国内 2-5 倍""",
     """### 怎么对比实际机会

取三条你所在城市、经验要求接近且仍能投递的岗位，记录发布日期、工作地点、职责、月薪区间、固定发薪月数和浮动部分。未知项留空。把“职位明确写了什么”和“面试时还要问什么”分两列，单独确认是否接受转行、是否要求生产经验。

### 跨地区远程
- 先核对接受的工作地点、协作语言、时区重叠要求、合同形式、结算币种和试用期安排。"""),
    ("""- 至少 5 个高质量项目（不是 fork！）
- Contribution 图绿（持续提交）
- 拿一些真实 star（≥ 100 总 star）""",
     """- 置顶一个能独立演示的项目，写清上游来源、个人改动和实验限制。
- 请同学在新环境按说明运行，记录第一处卡点，修正后重试。
- 把一个可公开的失败用例、修复提交和回归测试放在一起，方便面试时展示。"""),
])


add_corrections("01-Python-从零到源码/W06-迭代器与生成器.md", [
    ("# 用法（边读边写，全程内存恒定）", "# 边读边写，但 seen 占用的内存随不同文本行的总大小增长"),
    ("> 💡 如果连 `seen` 集合都装不下（行特别多），可以换成 [Bloom Filter](https://en.wikipedia.org/wiki/Bloom_filter) 进一步省内存（W11 之后再聊）。",
     "> **换一份输入再判断。** 一百万条相同的短行只会在 `seen` 里留一项。一百万条不同的行会留下所有内容和集合开销。要精确去重且内存有限，可以用磁盘上的 SQLite 唯一约束。Bloom Filter 可能误判“已经见过”，不能只凭它丢弃一条制度。"),
    ("| `next(g)` 直接报错 | 生成器还没启动 | 先 `next(g)` 启动到第一个 yield |",
     "| 第一次 `g.send(1)` 抛出 `TypeError` | 生成器还没有暂停在 `yield` 处 | 先 `next(g)` 或 `g.send(None)`，再发送非空值 |"),
])
add_corrections("01-Python-从零到源码/W08-类型系统与Pydantic.md", [
    ("## 9. ruff：超快的代码风格 + 类型检查工具 ⚡", "## 9. Ruff 的代码检查与格式化"),
    ("ruff 用 Rust 写，比 flake8 / black / isort 快 10-100 倍。**一个工具替代三个**。",
     "用 `ruff check` 发现未使用的导入等问题，用 `ruff format` 统一排版。函数声明返回整数却返回了字符串，应再用静态类型检查器验证。运行时收到的请求体还需要数据校验。"),
])
add_corrections("00-学习方法论/01-环境配置完全指南.md", [
    ("## 四、安装 Python（用 uv，不要用 Anaconda）🐍", "## 四、用 uv 安装 Python 3.12（已有解释器可跳过）"),
    ("uv 是 2024 年开始流行的新工具，速度比 pip 快 10-100 倍，是当前**业界推荐**。",
     "uv 可以管理 Python 解释器、虚拟环境和依赖。已有 Python 3.12 的同学可以直接使用 venv 和 pip。"),
    ("跑完下面这一串都没报错，恭喜你环境齐活了：",
     "先确认 Python、Git 和 Node 的版本。brew、lsb_release、uv、pnpm 仅在安装了相应工具的环境中检查。"),
    ("- [ ] 我用 uv 装了 Python 3.12", "- [ ] 我能在虚拟环境运行 Python 3.12"),
    ("- [ ] 我装了 pnpm", "- [ ] 我能运行 npm，遇到要求 pnpm 的示例时再安装它"),
])


add_corrections("05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md", [
    (r"SSE = HTTP 响应永远不结束，每条事件一行 `data: ...\n\n`。浏览器原生 `EventSource` 自动重连。",
     "SSE 通过 HTTP 响应连续发送事件，一个事件可以包含多行 `data:`。解析器读到空行才分发事件，流结束时未完成的事件会被丢弃。浏览器原生 `EventSource` 在连接断开后通常会尝试重连。一次性问答应约定完成事件，收到后主动关闭连接。参见 [HTML 事件流解析规则](https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream)。"),
])


add_corrections("04-前端框架-React/W03-自定义Hook与Context.md", [
    ("const ctrl = new AbortController()\n    setState", "const ctrl = new AbortController()\n    let active = true\n    setState"),
    (".then(data => setState({ data, loading: false, error: null }))",
     ".then(data => {\n        if (active) setState({ data, loading: false, error: null })\n      })"),
    ("if (error.name === 'AbortError') return", "if (!active || error.name === 'AbortError') return"),
    ("return () => ctrl.abort()", "return () => {\n      active = false\n      ctrl.abort()\n    }"),
])


def apply_errata(text: str, relative: str) -> str:
    """对单页应用勘误。已应用（包含新文本）则跳过；两者都不匹配则报错。"""
    for rel, old, new in ERRATA:
        if rel != relative:
            continue
        if new in text:
            continue
        if old not in text:
            raise ValueError(f"勘误目标未找到（上游可能已变更）: {rel}: {old[:70]!r}")
        text = text.replace(old, new, 1)
    return text


def apply_all(write: bool = True) -> tuple[int, int]:
    changed = 0
    for rel in sorted({rel for rel, _, _ in ERRATA}):
        path = KAROVIA / rel
        original = path.read_text(encoding="utf-8")
        updated = apply_errata(original, rel)
        if updated != original:
            changed += 1
            if write:
                path.write_text(updated, encoding="utf-8", newline="\n")
    return changed, len({rel for rel, _, _ in ERRATA})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查不写入")
    args = parser.parse_args()
    changed, total = apply_all(write=not args.check)
    action = "需要更新" if args.check else "已更新"
    print(f"{action} {changed}/{total} 篇原课页面（共 {len(ERRATA)} 条精确勘误）")


if __name__ == "__main__":
    main()
