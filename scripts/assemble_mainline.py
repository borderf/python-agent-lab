"""编排可直接阅读的 Markdown 主线。源讲义仍可独立维护，代码围栏内的文本按原样处理。"""
import argparse
from collections import Counter
from functools import cache
from pathlib import Path
import re

from course_work import COMMANDS, EXERCISES, GUIDES, INTERVIEWS, SOLUTIONS
from course_concepts import CONCEPTS
from course_cases import CASES, REFERENCE_EXTRAS, REPLACED_INTROS
from course_depth import DEPTH
from course_mechanisms import MAPS, MECHANISMS, REFERENCE_H2, REFERENCE_H3
from course_narratives import NARRATIVES
from course_plan import COMPANIONS, DEEP, PRINCIPLES, STAGES, SUPPLEMENTS, TITLES
from learning_overlays import DOCS, OVERLAY_START, strip_overlay

OUT = DOCS / "mainline"
ORIGINAL = DOCS / "karovia-roadmap"
KEYS = [key for _, keys, _ in STAGES for key in keys.split()]
SECTIONS = {key: title for title, keys, _ in STAGES for key in keys.split()}
CHECKPOINTS = {keys.split()[-1]: goal for _, keys, goal in STAGES}
LICENSE = "[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)"
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LOCAL_LINK = re.compile(r"\[([^\]\n]+)\]\((?![a-z]+:|//)[^)]+\.md(?:#[^)]*)?\)")
OLD_NAV = re.compile(
    r"^(?:[>*🎯🎉🚀✅\s]*(?:下周|下一[周章站篇]|上一篇|回到索引|进入下一|全部打勾|完成全部 5 项考核)"
    r"|> 🎉 .*下(?:一)?周|🎉 你已经能独立搭|恭喜！你已具备|读完这一周，你已经|第 08 章到此结束)"
)
END_NAV = re.compile(r"(?:下一步(?:看|将|，)?|下一节 |继续 \[|再读 \[|接 \[|进入 \[|回到 \[|不会的部分回到 |扩展阅读 \[|接下来做 \[).*")
UPSTREAM = re.compile(r"\[上游原文\]\((https://github\.com/[^)]+)\)")
WEEK_MAP = {(k.split(".")[0], k.split(".")[1]): str(i + 1)
            for i, k in enumerate(KEYS) if re.fullmatch(r"\d{2}\.\d{2}", k)}
INLINE_OR_URL = re.compile(r"(`[^`]*`|https?://[^\s)\]>]+)")
WEEK_RANGE = re.compile(r"(?<![\w/])W(\d{2})[–—-]W(\d{2})(?![\w-])")
WEEK_ONE = re.compile(r"(?<![\w/])W(\d{2})(?![\w-])")
ARCHIVE_HEADING = re.compile(r"前\s*\d+\s*周阶段小结|第\s*07\s*章总结")
HEAD_NUM_PREFIX = re.compile(r"^(?:\d+|[一二三四五六七八九十]+)[.、]\s*")
CHECKLIST_NAME = re.compile(
    r"(?:checklist|本周检查清单|本课检查清单|本周\s*checklist|本课\s*checklist|周末\s*checklist|周末检查|自测\s*checklist|我学完了吗？\s*✅?\s*checklist)",
    re.IGNORECASE,
)
RESOURCE_HEADINGS = {"📚 延伸阅读", "📚 推荐资源", "📚 资源", "资源"}

DETAILS_BLOCK = re.compile(r"<details>.*?</details>", re.S)

# 原课 10 篇 GitHub 项目精选与 5 篇资源库精编为一张按课号配好“何时读、怎么用”的清单：
# 不复制原课带时效性的 star 数，只保留对学习路径真正有用的仓库与用法。
CURATED_REPOS = [
    ("Python 与工程基础", [
        ("01.03", "TheAlgorithms/Python", "https://github.com/TheAlgorithms/Python",
         "学完函数与数据结构后，按目录挑对应算法读一份最简实现并手写单测，比刷零散题更贴近工程代码。"),
        ("01.09", "pypa/sampleproject 与 uv 文档", "https://github.com/pypa/sampleproject",
         "学包装与发布时对照最小可发布项目结构；现代 Python 环境统一用 uv。"),
    ]),
    ("后端、数据库与前端", [
        ("05.02", "fastapi/full-stack-fastapi-template", "https://github.com/fastapi/full-stack-fastapi-template",
         "做完服务台 CRUD 后读它的目录分层、依赖注入与测试组织，再回头看自己的项目缺什么。"),
        ("05.08", "zhanymkanov/fastapi-best-practices", "https://github.com/zhanymkanov/fastapi-best-practices",
         "部署前后对照检查：路由拆分、依赖、配置、异步边界与项目结构。"),
        ("06.01", "gothinkster/realworld", "https://github.com/gothinkster/realworld",
         "同一套 API 规范有多语言实现，适合对照接口契约与前端调用方式。"),
        ("03.04", "bradtraversy/50projects50days", "https://github.com/bradtraversy/50projects50days",
         "纯 HTML/CSS/JS 小练习，用来快速补交互手感，不必全做。"),
    ]),
    ("AI、RAG 与 Agent", [
        ("07.01", "anthropics/courses 与 openai/openai-cookbook", "https://github.com/anthropics/courses",
         "模型 API 与提示词的官方示例库，配合第 53、54 课按主题查，不要从头通读。"),
        ("07.04", "anthropics/anthropic-cookbook", "https://github.com/anthropics/anthropic-cookbook",
         "重点看 RAG、工具调用与评测相关 notebook，与第 55–57 课对照。"),
        ("07.06", "rasbt/LLMs-from-scratch", "https://github.com/rasbt/LLMs-from-scratch",
         "第 59 课从零实现 GPT 的配套教材，章节式讲解，适合边读边跑。"),
        ("08.02", "anthropics/anthropic-quickstarts", "https://github.com/anthropics/anthropic-quickstarts",
         "看官方如何组织一个最小可用 Agent 应用，再对比自己第 63 课的手写循环。"),
        ("08.05", "modelcontextprotocol/servers", "https://github.com/modelcontextprotocol/servers",
         "第 66 课学 MCP 时对照官方 server 实现，挑一个改造成自己的工具。"),
        ("08.12", "langchain-ai/langgraph", "https://github.com/langchain-ai/langgraph",
         "第 64、65、72 课学完图编排与持久化后，带着问题读源码里的执行与检查点实现。"),
        ("08.10", "langfuse/langfuse", "https://github.com/langfuse/langfuse",
         "可观测性课的参考实现，了解 trace、span 与评估数据如何落库。"),
    ]),
    ("毕业项目与长期进阶", [
        ("09.01", "codecrafters-io/build-your-own-x", "https://github.com/codecrafters-io/build-your-own-x",
         "“从零造一个 X”的合集，毕设选题或想深入某个组件时按主题挑一个跟做。"),
        ("09.02", "t3-oss/create-t3-app 与 vercel/ai-chatbot", "https://github.com/vercel/ai-chatbot",
         "全栈 AI 应用模板，读它们的鉴权、流式响应与数据库 schema 设计。"),
        ("job", "sindresorhus/awesome", "https://github.com/sindresorhus/awesome",
         "按领域查找社区精选清单的入口，求职前用来补知识面而不是当教程读。"),
    ]),
]


def fold_kind(h: str) -> str | None:
    """把原课纯自测清单与外链资源列表折起，避免挤占主线本课验收与大纲。"""
    if h.strip() in RESOURCE_HEADINGS:
        return "补充阅读"
    name = HEAD_NUM_PREFIX.sub("", h).strip()
    if name.startswith("✅"):
        name = name[1:].strip()
    if CHECKLIST_NAME.fullmatch(name):
        return "原课自测清单"
    return None


def chapter_of(key: str) -> str | None:
    match = re.match(r"^(\d{2})-", source(key).parent.name)
    return match.group(1) if match else None


def map_weeks(line: str, chapter: str | None) -> str:
    """把原课同一章里的 W 周次换算成当前主线课号；代码与网址保持原样。"""
    if not chapter:
        return line

    def convert(text: str) -> str:
        text = WEEK_RANGE.sub(
            lambda m: (f"第 {WEEK_MAP[chapter, m[1]]}–{WEEK_MAP[chapter, m[2]]} 课"
                       if (chapter, m[1]) in WEEK_MAP and (chapter, m[2]) in WEEK_MAP else m[0]),
            text,
        )
        return WEEK_ONE.sub(
            lambda m: f"第 {WEEK_MAP[chapter, m[1]]} 课" if (chapter, m[1]) in WEEK_MAP else m[0],
            text,
        )

    return "".join(part if INLINE_OR_URL.fullmatch(part) else convert(part)
                   for part in INLINE_OR_URL.split(line))


def est_hours(size: int) -> float:
    return max(1.0, min(7.0, round(size / 3800 * 2) / 2))


def first_pass_hours(size: int, deep: bool) -> float:
    full = est_hours(size)
    return max(1.0, round(full * 0.4 * 2) / 2) if deep else full


@cache
def source(key):
    if key in SUPPLEMENTS:
        return source(SUPPLEMENTS[key])
    if key == "job":
        pattern = "karovia-roadmap/_附录*/求职准备.md"
    elif "/" in key:
        pattern = key + ("-*" if key[-1].isdigit() else "") + ".md"
    else:
        chapter, number = key.split(".")
        prefix = "" if chapter in {"00", "09"} else "W"
        pattern = f"karovia-roadmap/{chapter}-*/{prefix}{number}-*.md"
    path, = DOCS.glob(pattern)
    return path


@cache
def read(key):
    return source(key).read_text(encoding="utf-8")


def lines(text):
    """标记围栏和代码块，避免把示例 README、Shell 注释等识别为章节。"""
    fence = ""
    for line in text.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            yield line, True
        elif marker:
            fence = marker[1]
            yield line, True
        else:
            yield line, False
    if fence:
        raise ValueError(f"代码围栏未闭合：{text[:80]}")


def heading(title):
    return re.sub(r"^\d+[.、\s]*", "", title).strip()


def in_context(line):
    """原讲义的篇号在合编后不再指向同一课。就地说清所指的概念。"""
    line = re.sub(r"（(?:手算)?(?:见)?(?:原理 \d\d(?:/\d\d)?|第 \d\d 篇(?:详推|原理|公式|能力隔离)?)）", "", line)
    line = re.sub(r"，(?:见)?原理 (?:18|09|08/ai-core 02)(?=）)", "", line)
    for old, new in (
        ("写完晒到群里 / Twitter / 朋友圈，逼自己公开承诺。", "隔天只看笔记，试着复现一次。把仍说不清楚的地方改成具体问题。"),
        ("必背 16 个：", "先区分成功、客户端错误和服务端错误，其余状态码用到再查。"),
        ("（详见原课 08 W10 顶部导学）", ""),
        ("（详见第 5 节）", ""),
        ("原课 08 W12", "原课的 mini-agent-sdk 示例"),
        ("原课 08 W05", "旧版 MCP 示例"),
        ("原课 W09", "原课早期评测"),
        ("原课 W10 未锁版本", "旧版示例未锁版本"),
        ("第 18 节演示前后端协议", "本课扩展示例演示前后端协议"),
        ("本站已把第 14 节替换为", "本课改用"),
        ("（详见 W05）", ""), ("详见 W03。", "工具调用课会展开这个例子。"),
        ("第 11 篇的“原请求号查状态 / 幂等键重放”", "先用原请求号查询状态，再用同一幂等键重放"),
        ("估算公式见第 16 篇 `L = λW`", "稳态下平均占用连接数约为每秒借用次数乘以平均持有秒数，即 `L = λW`"),
        ("这与第 13 篇的", "这与工作流的"), ("第 17 篇讲清为什么提示词不是硬隔离", "应由服务端代码约束工具权限"),
        ("第 11 篇的协议 400 错误在压缩时最常犯", "否则接口可能因消息配对错误返回 400"),
        ("原理 07 给了直觉，这一篇", "理解了注意力之后，本节"),
        ("配合第 08 篇 KV Cache 原理", "注意 KV Cache 会随上下文增长"),
        ("第 11 篇 `safe_note_path`", "例如 `safe_note_path`"),
        ("MHA/GQA 见第 02 篇", "按实际的 KV 头数计算"),
        ("参考原理 13 与 ", "参考 "), ("，详见原理 18 的边界说明", ""),
        ("（原理 04、`principles_web.mjs`）", "（`examples/principles_web.mjs`）"),
        ("本周目标", "本课目标"), ("这周我们要学的是", "这一课要学的是"),
        ("为什么这周很重要", "为什么这一部分很重要"), ("为什么这周决定你的", "为什么这一主题决定你的"),
        ("这周内容是", "这部分内容是"), ("本周不用，第 5 章讲 Next.js 时再深入", "本课不用，主线第 49 课（Next.js）再深入"),
        ("第 08 章笔记整理进 vault", "把 Agent 部分的笔记整理好"), ("第 09 章选题已定", "毕业选题方向初步想好"),
        ("进入毕业项目（第 09 章）的准备清单", "进入毕业项目的准备清单"),
        ("接下来我们用这两周", "接下来我们用这一部分"),
        ("理解 W02 手写循环与 MCP 协议后", "理解了手写 Agent 循环与 MCP 协议后"),
        ("> 这一章不在主路线必学，但是**学完 09 章后必读**。",
         "> 这一课对应主线的求职与作品集验收阶段，准备简历和面试前建议完整精读。"),
        ("上周你已经能用 Vite + React + Router + Zustand 写一个 SPA", "前面几课你已经学过用 Vite + React + Router + Zustand 搭 SPA"),
        ("和本周联动学最佳", "和当前课的 GPT 实现对照着学最佳"),
        ("本周", "本课"), ("这周", "这一课"), ("上周", "上一课"), ("下周", "下一课"),
    ):
        line = line.replace(old, new)
    return line


def title(key):
    return TITLES.get(key) or source(key).stem.split("-", 1)[-1]


def number(key):
    return f"{KEYS.index(key) + 1:02}"


def filename(key):
    return f"{number(key)}-{title(key).replace('/', '-').replace(' ', '')}.md"


def link(key, label=""):
    return f"[{label or number(key) + ' ' + title(key)}](./{filename(key)})"


def intro_note(key, block):
    if OVERLAY_START not in read(key):
        return ""
    overlay = read(key).split(OVERLAY_START, 1)[1].split("\n:::", 1)[0]
    match = re.search(r"\*\*" + re.escape(block) + r"\*\*\n(.*?)(?:\n\n|\Z)", overlay, re.S)
    if not match:
        return ""
    chapter = chapter_of(key)
    return "\n".join(LOCAL_LINK.sub(r"\1", map_weeks(in_context(line), chapter))
                     for line in match[1].strip().splitlines()
                     if line.strip() and not re.search(r"原文末尾|^\s*-\s*(?:下一章|下一站)|详见原理 14", line))


@cache
def split(key):
    """只切正文二级标题；原有配套导航、定位与本课下一站由主线统一提供。"""
    raw = strip_overlay(read(key)).split("\n", 1)[1]
    chapter = chapter_of(key)
    sections = [("", [])]
    skip = False
    for line, code in lines(raw):
        if not code:
            if line.startswith(("> 原作者：", "> 网页适配：", "**本站配套**", "> 先修位置：")):
                continue
            if line.startswith("## 下一步"):
                skip = True  # 原课的旧周次导航整节跳过，主线用统一的上一课/目录/下一课页脚替代
                continue
            if skip:
                if line.startswith("## "):
                    skip = False
                else:
                    continue
            if OLD_NAV.match(line):
                continue
            line = line.replace("上周写完了 Next.js 全栈博客。这周给它", "本课用一个示例博客练习测试，给它")
            line = map_weeks(in_context(line), chapter)
            if line.startswith("## "):
                sections.append((line[3:], []))
                continue
            if line.startswith(("跟读 [", "接 [", "配套 [")):
                line = line.partition("。")[2]
            if line.startswith("**过关**"):
                line = END_NAV.sub("", line) if ".md)" in line else line
            line = LOCAL_LINK.sub(r"\1", line)
        elif "提示注入，不是检索问题（第 17 篇）" in line:
            line = line.replace("（第 17 篇）", "")
        if code and re.match(r"^(?:<{7}|={7}|>{7})(?: |$)", line):
            line = "    " + line  # Git 冲突演示，避免被识别为未解决的冲突。
        sections[-1][1].append(line.rstrip())
    return [(h, "\n".join(body).strip().removesuffix("\n---").strip()) for h, body in sections]


def topic_body(text):
    """重排原课后，旧标题里的 4.1、6.2 等编号不再对应当前讲解顺序。"""
    return "\n".join(line if code else re.sub(r"^(###\s+)\d+\.\d+\s+", r"\1", line)
                     for line, code in lines(text))


def nested(text):
    return "\n".join("#" + l if not code and l.startswith("###") else l for l, code in lines(text))


def companion(spec):
    key, _, indexes = spec.partition(":")
    sections = split(key)
    if indexes:
        parts = []
        for i in map(int, indexes.split(",")):
            h0, body = sections[i]
            title = h0 or "六个基础练习如何用于制度导入"
            prefix = "项目验收清单" if key.startswith("project/") and not re.match(r"^V\d\.\d(?:\s|$)", title) else "项目练习"
            parts.append(f"## {prefix} · {title}\n\n{body}")
        return "\n\n".join(parts)
    label = {"ai": "工程实践", "practice": "配套实验", "interview": "面试演练",
             "00": "方法与工具", "rag-advanced": "核心进阶", "agent-runtime": "核心进阶"}.get(
        key.partition("/")[0], "深入")
    if key in {"00.06", "00.07"}:
        label = "笔记方法与练习模板" if key == "00.06" else "如何安排一次独立的源码阅读"
        materials = "\n\n".join(("### " + h + "\n\n" if h else "") + body for h, body in sections)
        return fold_reference("选读 · " + label, flatten_details_html(materials))
    name = heading(read(key).splitlines()[0][2:])
    chunks = [f"## {label} · {name}", nested(sections[0][1])]
    for h, body in sections[1:]:
        if key.startswith("interview/") and ("题" in h or "20 问" in h):
            block = fold_reference("按需查阅 · " + heading(h), nested(body))
            if block:
                chunks.append(block)
                continue
        chunks += ["### " + heading(h), nested(body)]
    return "\n\n".join(c for c in chunks if c)


def readable_size(text: str) -> int:
    """估算展开后需要精读的字符数，折叠的自测清单不计入首轮阅读时长。"""
    return len(DETAILS_BLOCK.sub("", text))


WIKI_LINK = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]|\[\[([^\]]+)\]\]")


def clean_summary(text: str) -> str:
    """summary 文本不能含 < 或 &，否则离线书还原折叠块的正则不匹配。"""
    return (text.replace("&", "和").replace("<", "").replace(">", "").replace("`", "")
            .replace("必会 ", "").replace("必装", "可选").replace("（必背）", "").strip())


def fold_reference(label: str, body: str) -> str | None:
    """把纯速查正文折成 details；内部标题降为加粗段落以不进大纲；含嵌套折叠则放弃折叠。"""
    if "<details" in body or "</details>" in body:
        return None
    out = []
    for line, code in lines(body):
        if code:
            out.append(line)
            continue
        line = WIKI_LINK.sub(lambda m: m[2] or m[3], line)
        if line.lstrip().startswith("#"):
            out.extend(["", "**" + re.sub(r"^#+\s*", "", line.strip()) + "**", ""])
        else:
            out.append(line.rstrip())
    inner = "\n".join(out).strip()
    return f"<details>\n<summary>{clean_summary(label)}</summary>\n\n{inner}\n\n</details>"


def fold_reference_subsections(body: str, patterns: list[str]) -> str:
    """折叠正文里的速查 H3 子小节，前后保留的概念小节照常展开。"""
    if not patterns:
        return body
    chunks = [[]]
    for line, code in lines(body):
        if not code and line.startswith("### "):
            chunks.append([line])
        else:
            chunks[-1].append(line)
    chunks = ["\n".join(c).strip() for c in chunks]
    titles = [c.splitlines()[0][4:].strip() for c in chunks if c.startswith("### ")]
    active = [p for p in patterns if any(p in t for t in titles)]
    if not active:
        return body
    out = []
    used = set()
    for chunk in chunks:
        first = chunk.splitlines()[0] if chunk else ""
        title = first[4:].strip() if first.startswith("### ") else ""
        matched = next((p for p in active if p in title), None)
        clean_title = title[3:] if re.match(r"^0\.\s", title) else title
        block = fold_reference(f"速查手册：{clean_title} · 用到再查，不必背", chunk) if matched else None
        if block is not None:
            used.add(matched)
            out.append(block)
        else:
            out.append(chunk.strip())
    missing = set(active) - used
    if missing:
        raise ValueError(f"速查 H3 未命中或被跳过：{missing}")
    return "\n\n".join(p for p in out if p)


@cache
def display_h2(h):
    display = (h.replace("本周大实战", "选做实战").replace("本周实战", "选做实战")
               .replace("本周练习", "加练").replace("本周常见错误", "常见错误")
               .replace("本周学完", "本课学完").replace("本周覆盖", "本课覆盖"))
    return display[3:] if display.startswith("0. ") else display


def flatten_details_html(text):
    """把正文里的 <details><summary>…</summary>…</details> 摊平为加粗标题，避免嵌套折叠。"""
    block = re.compile(r"<details>\s*<summary>(.*?)</summary>(.*?)</details>", re.S)
    for _ in range(10):
        if not block.search(text):
            break
        text = block.sub(lambda m: f"**{m.group(1).strip()}**\n\n{m.group(2).strip()}", text)
    text = re.sub(r"</?(?:details|summary)[^>]*>", "**", text)
    return text


def narrative_archive(key, sections):
    """把原分节讲义、原课指引完整收进一个折叠存档：不进大纲、无本地 .md 链接、无嵌套 details。"""
    raw_parts = []
    if key in GUIDES:
        raw_parts.append("**原课分节练习指引**（编号对应下方原课分节存档）\n\n" + GUIDES[key])
    if sections[0][1] and key not in REPLACED_INTROS:
        raw_parts.append(sections[0][1])
    for h, body in sections[1:]:
        raw_parts.append(f"**原课小节 · {heading(display_h2(h))}**\n\n{body}")
    merged = flatten_details_html("\n\n".join(raw_parts))
    out = []
    for line, code in lines(merged):
        if code:
            out.append(line)
            continue
        line = WIKI_LINK.sub(lambda m: m[2] or m[3], line)
        line = LOCAL_LINK.sub(r"\1", line)
        if line.lstrip().startswith("#"):
            out.extend(["", "**" + re.sub(r"^#+\s*", "", line.strip()) + "**", ""])
        else:
            out.append(line.rstrip())
    inner = "\n".join(out).strip()
    assert "<details" not in inner and "</details" not in inner
    return ("<details>\n<summary>原课分节讲义与原课练习存档（本课已按问题链重讲，查原表述或原课分节练习时展开）</summary>\n\n"
            + inner + "\n\n</details>")



def load_progression():
    """每课一段 Markdown。@数字引用本课按原顺序编号的二级节，指令仅在围栏外生效。"""
    lessons = {}
    for path in sorted(Path(__file__).with_name("progression").glob("*.md")):
        key = None
        for line, code in lines(path.read_text(encoding="utf-8")):
            if not code and line.startswith("# "):
                key = line[2:].strip()
                if key in lessons:
                    raise ValueError(f"{path} 重复课号 {key}")
                lessons[key] = []
            elif key:
                lessons[key].append((line, code))
    return lessons


PROGRESSION = load_progression()


def layered_lesson(key, sections, attach, mech_attach, notes):
    """作者指定讲解顺序，未点名的原课材料仍留在同一页，按题目展开。"""
    case, depth = CASES[key], DEPTH[key]
    question, context = case.opening.removeprefix("**").split("**", 1)
    chunks = ["## 引子 · " + question, context.strip(), "**学到什么程度**　" + depth.target]
    if notes:
        chunks.append(fold_reference("版本说明与示例差异", notes))

    used, pending, layer = set(), [], 0
    layer_start = 0
    def flush():
        if pending:
            chunks.append("\n".join(pending).strip())
            pending.clear()

    for line, code in PROGRESSION[key]:
        if code or not line.startswith(("## ", "@")):
            pending.append(line)
            continue
        flush()
        if line.startswith("## "):
            layer += 1
            chunks.append("## 第" + "一二三四五六七八九"[layer-1] + "层 · " + line[3:])
            layer_start = len(chunks)
        elif line == "@case":
            chunks.append(case.walkthrough)
        elif line == "@depth":
            if not any(chunks[layer_start:]):
                raise ValueError(f"{key} 第 {layer} 层缺少原理推演之前的用法或示例")
            chunks.extend(["### 原理推演 · " + depth.question, depth.explanation])
        elif line == "@guide":
            chunks.append(nested(GUIDES[key]).replace("## ", "### ", 1) if GUIDES[key].startswith("## ") else GUIDES[key])
        else:
            optional = line.startswith("@more ")
            indices = line[6:] if optional else line[1:]
            for i in map(int, indices.split()):
                if i in used or i <= 0 or i >= len(sections):
                    raise ValueError(f"{key} 重复或无效章节 {i}")
                used.add(i)
                h, body = sections[i]
                name = re.sub(r"^[^\w`]*\s*(?:[一二三四五六七八九十\d]+[.、]\s*)?", "", display_h2(h))
                if optional:
                    if h in attach:
                        raise ValueError(f"{key} 核心原理不能被折起 {h}")
                    extra = "\n\n".join([body, *mech_attach.get(h, [])])
                    chunks.append(fold_reference("按需展开 · " + name, flatten_details_html(extra)))
                    continue
                body = fold_reference_subsections(body, REFERENCE_H3.get(key, []))
                chunks.extend(["### " + name, nested(topic_body(body)), *attach.get(h, []), *mech_attach.get(h, [])])
    flush()
    if layer < 3 or sum(line == "@guide" for line, _ in PROGRESSION[key]) != int(key in GUIDES):
        raise ValueError(f"{key} 缺少讲解层次或导学")
    missing = (set(attach) | set(mech_attach)) - {None} - {sections[i][0] for i in used}
    if missing:
        raise ValueError(f"{key} 原理没有随相应的小节讲解 {missing}")
    chunks.extend(mech_attach.get(None, []))
    if None in attach:
        chunks += ["## 原理复盘", *attach[None]]
    elif not attach and key != "00.00" and OVERLAY_START in read(key):
        chunks += ["## 要点复盘", intro_note(key, "核心原理（先懂再写）")]
    for spec in COMPANIONS.get(key, []):
        chunks.append(companion(spec))
    chunks.append(fold_reference("难点复盘 · 试着解释案例中发生了什么", CONCEPTS[key]))
    extras = []
    if key in MAPS:
        extras.append(MAPS[key])
    if key not in REPLACED_INTROS:
        extras.append(sections[0][1])
    for i, (h, body) in enumerate(sections[1:], 1):
        if i in used:
            continue
        label = fold_kind(h) or display_h2(h)
        extras.extend(["### " + label, body])
    if any(extras):
        archive = flatten_details_html("\n\n".join(extras))
        chunks.append(fold_reference("选读 · 原课补充讲解、速查与练习", archive))
    if None in chunks:
        raise ValueError(f"{key} 存在无法展示的折叠资料")
    return chunks


def render(key):
    index = KEYS.index(key)
    sections = split(key)
    attach = {}
    inline_principles = {}
    for anchor, topic, numbers in PRINCIPLES.get(key, []):
        if anchor:
            matches = [h for h, _ in sections if anchor.lower() in h.lower()]
            if len(matches) != 1:
                raise ValueError(f"{key} 插入点 {anchor} 匹配 {matches}")
            target = matches[0]
        else:
            target = None
        for i in numbers:
            h, body = split(f"foundations/{topic:02}")[i]
            h = heading(h)
            label = "原理精讲" if target else heading(read(f"foundations/{topic:02}").splitlines()[0][2:])
            block = f"### {label} · {h}\n\n{nested(body)}"
            attach.setdefault(target, []).append(block)
            if key in NARRATIVES and target:
                inline_principles[f"@@PRINCIPLE:{topic}.{i}@@"] = block

    mech_attach = {}
    for anchor, block in MECHANISMS.get(key, []):
        matches = [h for h, _ in sections if anchor.lower() in h.lower()] if anchor else []
        if anchor and len(matches) != 1:
            raise ValueError(f"{key} 机制串讲锚点 {anchor} 匹配 {matches}")
        target = matches[0] if matches else None
        mech_attach.setdefault(target, []).append(block)

    ref_h2 = set()
    for pat in [*REFERENCE_H2.get(key, []), *REFERENCE_EXTRAS.get(key, [])]:
        matches = [h for h, _ in sections if pat in h]
        if len(matches) != 1:
            raise ValueError(f"{key} 速查 H2 锚点 {pat} 匹配 {matches}")
        ref_h2.add(matches[0])

    kind = "深入" if key in DEEP else "主课"
    focus, task = EXERCISES[key]
    subtitle = f"> {SECTIONS[key]}　·　{kind}　·　本课焦点：{focus}"
    case = CASES[key]
    anchors = [h for h, _ in sections[1:] if case.anchor in h]
    if len(anchors) != 1 or anchors[0] in ref_h2 or fold_kind(anchors[0]):
        raise ValueError(f"{key} 案例需要一个可见小节，实际匹配 {anchors}")
    anchor = anchors[0]
    depth = DEPTH[key]
    topics = [h for h, _ in sections[1:] if depth.anchor in h]
    if len(topics) != 1 or topics[0] in ref_h2 or fold_kind(topics[0]):
        raise ValueError(f"{key} 原理推演需要一个可见小节，实际匹配 {topics}")
    notes = intro_note(key, "勘误与版本边界")
    if key in NARRATIVES:
        # 问题驱动长讲：连贯主线取代分节拼贴；案例推演、原理推演与原理精讲嵌在对应位置，原课讲义折叠存档。
        body = NARRATIVES[key]
        for marker, block in inline_principles.items():
            if body.count(marker) != 1:
                raise ValueError(f"{key} 需要在对应知识点之后插入一次 {marker}")
            body = body.replace(marker, block)
        body = (body.replace("@@CASE@@", "**主线案例推演**\n\n" + case.walkthrough)
                    .replace("@@DEPTH@@", "### 原理推演 · " + depth.question + "\n\n" + depth.explanation))
        if None in attach:
            body += "\n\n## 实验与自测\n\n" + "\n\n".join(attach[None])
        elif not inline_principles and OVERLAY_START in read(key):
            body += "\n\n## 要点复盘\n\n" + intro_note(key, "核心原理（先懂再写）")
        if "@@" in body:
            raise ValueError(f"{key} 长讲存在未替换占位符")
        chunks = [f"# {number(key)} {title(key)}", subtitle]
        if notes:
            chunks.append("**阅读提示**\n\n" + notes)
        chunks.append(body)
        chunks.append(narrative_archive(key, sections))
        for spec in COMPANIONS.get(key, []):
            chunks.append(companion(spec))
    else:
        chunks = [f"# {number(key)} {title(key)}", subtitle]
        chunks.extend(layered_lesson(key, sections, attach, mech_attach, notes))
    chunks += ["## 本课验收", task]
    chunks.append("<details>\n<summary>先自己做，再展开核对过程与结果</summary>\n\n"
                  + (case.check or SOLUTIONS[key]) + "\n\n</details>")
    if key in COMMANDS:
        chunks.append("**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。\n\n"
                      + "```powershell\n" + COMMANDS[key] + "\n```")
    if key in CHECKPOINTS:
        chunks += ["### 阶段交付", CHECKPOINTS[key], INTERVIEWS[key]]

    credits = []
    for origin in [key, *COMPANIONS.get(key, [])]:
        found = UPSTREAM.search(read(origin.partition(":")[0]))
        if found:
            credits.append(f"[{source(origin.partition(':')[0]).stem}]({found[1]})")
    credit = "原作者 Karovia · " + "、".join(credits) + " · " if credits else ""
    chunks += ["---", f"{credit}本站按主题合编，补充原理、勘误与实验。{LICENSE}"]
    nav = [link(KEYS[index - 1], "← 上一课")] if index else []
    nav.append("[主线目录](./index.md)")
    if index + 1 < len(KEYS):
        following = KEYS[index + 1]
        nav.append(link(following, f"下一课 · {number(following)} {title(following)} →"))
    chunks.append("　·　".join(nav))
    text = "\n\n".join(s for s in chunks if s).rstrip() + "\n"
    if text.count(case.walkthrough) != 1 or text.index(case.walkthrough) > text.index("## 本课验收"):
        raise ValueError(f"{key} 案例推演缺失、重复或位置有误")
    if text.count(depth.explanation) != 1 or text.index(depth.explanation) > text.index("## 本课验收"):
        raise ValueError(f"{key} 原理推演缺失、重复或位置有误")
    size = readable_size(text)
    full = est_hours(size)
    pace = (f"首轮约 {first_pass_hours(size, True):g} 小时，精读约 {full:g} 小时"
            if key in DEEP else f"含验收约 {full:g} 小时")
    return text.replace(subtitle, subtitle + "　·　" + pace, 1)


def contents():
    full_total = sum(est_hours(readable_size(render(k))) for k in KEYS)
    first_total = sum(first_pass_hours(readable_size(render(k)), k in DEEP) for k in KEYS)
    chunks = ["# 学习主线 · 从 Python 到 AI 应用与 Agent 开发",
              f"**{link(KEYS[0], '从第 01 课开始 →')}**　全书 {len(KEYS)} 课。你会从清洗一份制度文件开始，逐步做出能给原文、会拒答、经批准才能建单的 IT 服务台。",
              "拿“VPN 在哪申请”和“VPN 报销标准”试一遍。前者应该有出处，后者在示例资料中没有依据。配好第 02 课的环境后，在仓库根目录运行 `python -m examples.retrieval_lab` 观察候选，再运行 `python -m examples.helpdesk` 比较增加报销规则前后的结果。两项演示都可离线运行。",
              "**选一条起步路线**",
              f"- **第一次写程序**　从第 01 课顺读。先练会导入制度，再把查询做成接口，到 {link('05.02', '第 20 课')} 交付第一个只读版本。\n"
              f"- **已有 Java 或 Web 后端经验**　先用第 07、10、12、13 课检查 Python 引用、重试与清理、并发和校验。用第 16–27 课的验收检查接口、事务与权限，能独立完成就进 {link('07.01', '第 53 课')}。前端按下面两阶段的建议选读，做跨语言接入时回到 {link('java', '第 76 课')}。\n"
              f"- **已有可用的问答接口**　从 {link('06.05', '第 55 课')} 对照检索结果。能解释拒答和越权后，再到 {link('07.03', '第 61 课')} 让模型调用工具。",
              "先读引子，预测结果。每遇到一个新知识点，先跟着示例做一遍，再用紧接着的原理解释刚才的现象。读完补充后只改一个条件，看看还能不能预测对。能解释原因、独立完成「本课验收」，就可以进入下一课。各阶段末尾可展开逐课对照。遇到「工程实践」「核心进阶」要动手做。标记「深入」的整课首轮可以先看案例和验收。",
              "原课的扩展材料和练习按主题保留在同页。初读时只展开当前实验需要的安装说明与速查表。每次暂停就记下最后一次输入、实际结果和还有哪个条件没试，继续时从下一层接着做。",
              f"按每周 12 小时安排，深入课略读时约 **{first_total:g} 小时**（{round(first_total / 12):g} 周），全量精读与验收约 **{full_total:g} 小时**（{round(full_total / 12):g} 周）。估算按展开正文计算，不含折叠资料和独立项目耗时。",
              "每个项目版本留下一条失败输入、修复前后对比和复现命令。记录中分开写清仓库提供了什么、你独立实现了什么、还有什么没验证。"]
    for name, keys, goal in STAGES:
        klist = keys.split()
        full_h = sum(est_hours(readable_size(render(k))) for k in klist)
        first_h = sum(first_pass_hours(readable_size(render(k)), k in DEEP) for k in klist)
        budget = f"本阶段首轮约 {first_h:g} 小时，精读约 {full_h:g} 小时。"
        rows = [f"## {name}", goal + "\n\n" + budget]
        if name == "Python 与工程化":
            rows.append("拿一份包含空行、重复编号的制度文件贯穿这一阶段。每次改动前先预测哪些行会保留，再用输出验证。遇到副本一起变，回到第 07 课画对象引用。遇到导入阻塞，回到第 12 课画等待时间。")
        if name == "JavaScript 与浏览器":
            rows.append("后端方向先读 28–30、32–33、35、38。用同一个提问框验证旧请求不会覆盖新结果、缺少来源的响应不会被渲染成有效引用。")
        if name == "React 与流式交互":
            rows.append("从消息列表和状态更新开始，接着处理清理、切换账号与确认表单，再接入流式显示并用浏览器测试验证。第 49–52 课进一步解释服务端渲染、性能与组件实现。")
        rows.append("\n".join(f"- {link(k)}{'　深入' if k in DEEP else ''}　{EXERCISES[k][0]}" for k in klist))
        targets = "\n".join(f"- **{number(k)} {title(k)}**　{DEPTH[k].target}" for k in klist)
        rows.append("<details>\n<summary>本阶段逐课对照 · 哪些原理现在就要掌握</summary>\n\n"
                    + targets + "\n\n</details>")
        chunks.extend(rows)
    repo_rows = ["<details>\n<summary>精选练手与源码阅读仓库（按课号配好用法，可跳过）</summary>",
                 "原课 10 篇 GitHub 项目精选与 5 篇资源库里的高价值条目，按主线课号重编成“何时读、怎么用”。仓库 star 数会变，这里不抄数字；每个仓库只在对应课学完后按需翻，不要当教程从头读。"]
    for group, items in CURATED_REPOS:
        repo_rows.append(f"**{group}**")
        repo_rows.append("\n".join(
            f"- **第 {KEYS.index(key) + 1:02d} 课** · [{name}]({url})　{how}" for key, name, url, how in items))
    repo_rows.append("</details>")
    chunks.extend(repo_rows)
    chunks.append("改编自 [Karovia 全栈学习路线](https://github.com/Karovia/fullstack-ai-agent-roadmap/tree/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752)，保留各课出处，补充原理、勘误、项目与求职练习。教材采用 " + LICENSE + "。")
    return "\n\n".join(chunks) + "\n"


def validate():
    expected = {p for p in ORIGINAL.glob("*/W*.md")}
    actual = [source(key) for key in KEYS]
    assert expected == {p for p in actual if p.name.startswith("W")}, "原课周次缺失"
    assert len(set(actual)) == len(actual) == len(EXERCISES) and set(KEYS) == set(EXERCISES)
    assert set(CONCEPTS) == set(CASES) == set(DEPTH) == set(KEYS), "每课都必须有案例、学习边界和难点复盘"
    assert {k for k, c in CASES.items() if not c.check} == set(SOLUTIONS), "每课保留一份验收参考"
    assert set(MAPS) == set(MECHANISMS) and not set(MAPS).difference(KEYS), "机制串讲课号不匹配"
    assert set(PROGRESSION) == set(KEYS) - set(NARRATIVES), "分层讲解需覆盖所有其余课次"
    for key, body in NARRATIVES.items():
        assert "## 引子" in body and "@@CASE@@" in body and "@@DEPTH@@" in body, key
        assert "<details" not in body, key
        prose_only = "\n".join(line for line, code in lines(body) if not code)
        assert "{{" not in prose_only and "}}" not in prose_only, key
        assert not LOCAL_LINK.search(body), (key, "长讲正文不能包含本地 .md 链接")
    for key, pats in REFERENCE_H3.items():
        h3_text = "\n".join(body for _, body in split(key))
        for p in pats:
            assert any(l.startswith("### ") and p in l for l in h3_text.splitlines()), (key, p)
    for mapping in (COMMANDS, GUIDES, INTERVIEWS, SOLUTIONS, PRINCIPLES, COMPANIONS, TITLES, DEEP):
        assert not set(mapping).difference(KEYS), set(mapping).difference(KEYS)
    assert set(INTERVIEWS) == set(CHECKPOINTS)
    parts = Counter((topic, i) for rules in PRINCIPLES.values() for _, topic, ids in rules for i in ids)
    required = Counter((topic, i) for topic in range(1, 18) for i in range(1, len(split(f"foundations/{topic:02}"))))
    assert parts == required, (required - parts, parts - required)
    extras = [s for values in COMPANIONS.values() for s in values]
    paths = {source(k.partition(":")[0]) for k in [*extras, *KEYS]}
    for module in ("ai", "ai-core", "rag-advanced", "agent-runtime", "java-ai", "interview", "practice"):
        targets = {p for p in (DOCS / module).glob("*.md") if p.name != "index.md" or module == "practice"}
        assert {p for p in paths if p.parent.name == module} == targets, module
    assert len(set(extras)) == len(extras)
    for key in ("project/01", "project/02", "practice/web", "practice/python"):
        assert key not in extras
        ids = [int(i) for spec in extras if spec.startswith(key + ":") for i in spec.split(":")[1].split(",")]
        first = 0 if key == "practice/python" else 1
        assert sorted(ids) == list(range(first, len(split(key)))), key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    validate()
    files = {"index.md": contents(), **{filename(k): render(k) for k in KEYS}}
    stale = {p.name for p in OUT.glob("*.md")} - set(files)
    if stale:
        raise ValueError(f"目录存在计划外文件，请先检查：{sorted(stale)}")
    if not args.check:
        OUT.mkdir(exist_ok=True)
    for name, text in files.items():
        path = OUT / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            if args.check:
                raise ValueError(f"{name} 有改动，请执行 npm run course")
            path.write_text(text, encoding="utf-8", newline="\n")
    print(f"主线 {len(KEYS)} 课，原课 66 周、18 个原理专题和全部配套模块已核对。")


if __name__ == "__main__":
    main()
