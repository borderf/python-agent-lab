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
        "进入下一章：**01 Python 从零到源码**（本站系统主线阶段一）🚀",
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
        "| **Claude Opus 4.5** | 最强旗舰 | 200K（基础窗口） | 长任务规划、复杂代码 |",
    ),
    (
        "07-AI基础-Prompt与LLM/W01-LLM全景与API.md",
        "| **Claude Sonnet 4.5** | 主力 | 1M | 性价比之王，extended thinking |",
        "| **Claude Sonnet 4.5** | 主力 | 200K（基础窗口） | 性价比之王，extended thinking |",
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
