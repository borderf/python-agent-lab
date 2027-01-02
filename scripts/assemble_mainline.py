"""编排可直接阅读的 Markdown 主线。源讲义仍可独立维护，代码围栏内的文本按原样处理。"""
import argparse
import ast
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
from course_plan import (
    CHECKPOINT_KEYS, COMPANIONS, DEEP, LESSON_TIPS, PRINCIPLES, QUIZ_SECTION_NAME,
    REF_SECTION_NAME, STAGES, STAGE_REVIEW, SUPPLEMENTS, TITLES,
)
from learning_overlays import DOCS, OVERLAY_START, strip_overlay
from narrative_supplements import (
    NARRATIVE_CARD_BRIDGES, NARRATIVE_DROP_SECTIONS, NARRATIVE_EXTRA_CARDS,
    NARRATIVE_EXTRA_STEPS, NARRATIVE_MECH_FIRST_PARA_ONLY, NARRATIVE_MECH_PLACEMENT,
    NARRATIVE_PROMOTE_SUMMARY,
)
from lesson_coaching import apply_coaching, verify_coaching_hits

OUT = DOCS / "mainline"
ORIGINAL = DOCS / "karovia-roadmap"
KEYS = [key for _, keys, _ in STAGES for key in keys.split()]
SECTIONS = {key: title for title, keys, _ in STAGES for key in keys.split()}
GOALS = {key: goal for _, keys, goal in STAGES for key in keys.split()}
CHECKPOINTS = {key: GOALS[key] for key in CHECKPOINT_KEYS}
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
SECTION_NUM = re.compile(r"^(?:\d+(?:\.\d+)+[.、]?|\d+[.、])\s+")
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


def in_context(line, chapter=None):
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
        ("参考第五节", "参考本课“环境变量与 PATH”一节"),
        ("把上一节的 timer 放在 retry 上方", "把前面的计时装饰器 timer 放在 retry 上方"),
        ("（下一节就讲）", "（后面的“反向通信”一步就讲）"),
        ("上一节手动创建 Thread", "前面手动创建 Thread 的做法"),
        ("上一节手动创建 `Thread`", "前面手动创建 `Thread` 的做法"),
        ("每一节都在解释上一节留下的麻烦", "每一步都在解释上一步留下的麻烦"),
        ("下一节先在固定的模拟资料里练习", "本课随后就在固定的模拟资料里练习"),
        ("（已在第 3 节）", "（已在“new 操作符做了什么”一步讲过）"),
        ("把第 10 节的助手扩充", "把“完整代码：4 工具助手”中的助手扩充"),
        ("后面第 7 步人工审批还会专门处理写工具", "后面“人工审批”那一步还会专门处理写工具"),
        ("第六层的", "第 6 步的"),
        ("第一层的列表切片", "第 1 步的列表切片"), ("把第二层的输入", "把第 2 步的输入"),
        ("（第 4 层还会", "（第 4 步还会"), ("第四层用来接回", "第 4 步用来接回"),
        ("前两层用查询计划回答", "前两步用查询计划回答"), ("从第三层起", "从第 3 步起"),
        ("（第 4 层细讲）", "（第 4 步细讲）"),
        ("第 1–5 节是把同一个协议说了四遍。", "前面几步其实是在用不同写法实现同一个迭代器协议。"),
        ("大文件按行处理一节", "后面的 10GB 日志流式处理"),
        ("前半段 1–5 节都在回答", "前面几步都在回答"),
        ("把前六节收成一套决策", "把上面几种容器收成一套决策"),
    ):
        line = line.replace(old, new)
    if chapter == "08":
        line = line.replace("原课 W09", "原课早期评测")
        line = line.replace("原课 W10 未锁版本", "旧版示例未锁版本")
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
    return "\n".join(LOCAL_LINK.sub(r"\1", map_weeks(in_context(line, chapter), chapter))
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
            line = map_weeks(in_context(line, chapter), chapter)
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


ATX_HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
EMOJI_CHARS = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u00A9\u00AE\u203C\u2049\u3030\u303D\u3297\u3299]"
)


def clean_heading_name(name: str) -> str:
    """清理标题里的 emoji、装饰性“必背/核心”标记与多余空格，避免右侧大纲和离线书目录花乱。"""
    name = EMOJI_CHARS.sub("", name)
    name = re.sub(r"[（(](?:必背|核心！?|重点！?)[）)]", "", name)
    name = re.sub(r"\s+([：，。）！？])", r"\1", name)
    name = re.sub(r"[ \t]{2,}", " ", name).strip()
    return re.sub(r"\s*[·|]\s*$", "", name).strip()


def shift_headings(text: str, delta: int) -> str:
    """围栏感知地整体平移标题层级并清理标题 emoji；超过 6 级的深层小标题转为加粗引导行。"""
    out = []
    for line, code in lines(text):
        m = ATX_HEADING.match(line) if not code else None
        if m:
            level, name = len(m.group(1)) + delta, clean_heading_name(m.group(2).strip())
            if level > 6:
                out.extend(["", f"**{SECTION_NUM.sub('', name)}**", ""])
            else:
                out.append("#" * max(1, level) + " " + name)
        else:
            out.append(line)
    return "\n".join(out)


def at_least_level(text: str, min_level: int) -> str:
    """保持内部相对层级不变，只把整组标题压到 min_level 以下（用于塞进 H3 卡片内部）。"""
    levels = [len(ATX_HEADING.match(l).group(1)) for l, c in lines(text) if not c and ATX_HEADING.match(l)]
    if not levels:
        return text
    delta = min_level - min(levels)
    return shift_headings(text, delta) if delta > 0 else text


def clean_text(text: str, chapter: str | None = None) -> str:
    """对补入正文做围栏感知的指代、周次、本地链接和 wiki 链接清理。"""
    out = []
    for line, code in lines(text):
        if not code:
            line = clean_wiki(line)
            line = LOCAL_LINK.sub(r"\1", map_weeks(in_context(line, chapter), chapter))
        out.append(line)
    return "\n".join(out)


def topic_body(text):
    """重排原课后，清掉内层标题里的旧序号和 emoji（代码块内容保持原样）。"""
    out = []
    for line, code in lines(text):
        m = ATX_HEADING.match(line) if not code else None
        if m and len(m.group(1)) >= 2:
            name = clean_heading_name(m.group(2))
            name = SECTION_NUM.sub("", name)
            line = m.group(1) + " " + name
        out.append(line)
    return "\n".join(out)


def nested(text):
    return shift_headings(text, 1)


def clean_h2_name(h: str) -> str:
    """去掉原课 H2 的 emoji、旧序号和“第 N 步”前缀（避免嵌套在主线“第 M 步”下撞号），保留知识点名称。"""
    name = re.sub(r"^[^\w`]*\s*(?:[一二三四五六七八九十\d]+[.、]\s*)?", "", display_h2(h)).strip()
    name = re.sub(r"^第\s*\d+\s*步\s*[：:]\s*", "", name).strip()
    name = re.sub(r"第\s*\d+\s*章(?:总结|总复习)|本章总结|周小结", "本课小结", name)
    return clean_heading_name(name)


def readable_size(text: str) -> int:
    """估算展开后需要精读的字符数，折叠的自测清单不计入首轮阅读时长。"""
    return len(DETAILS_BLOCK.sub("", text))


WIKI_LINK = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]|\[\[([^\]]+)\]\]")


def clean_wiki(line: str) -> str:
    """只清理行内代码之外的 wiki 链接，保留 `[[OwnKeys]]`、Obsidian 语法示例等字面量。"""
    parts = line.split("`")
    for i in range(0, len(parts), 2):
        parts[i] = WIKI_LINK.sub(lambda m: m[2] or m[3], parts[i])
    return "`".join(parts)


def clean_summary(text: str) -> str:
    """summary 文本不能含 < 或 &，否则离线书还原折叠块的正则不匹配。"""
    return (text.replace("&", "和").replace("<", "").replace(">", "").replace("`", "")
            .replace("必会 ", "").replace("必装", "可选").replace("（必背）", "").strip())


def fold_reference(label: str, body: str) -> str:
    """把正文折成单层 details：先摊平原有的折叠块、把内部标题降为加粗段落，绝不产生嵌套 details。"""
    body = flatten_details_html(body)
    out = []
    for line, code in lines(body):
        if code:
            out.append(line)
            continue
        line = clean_wiki(line)
        if line.lstrip().startswith("#"):
            title = SECTION_NUM.sub("", clean_heading_name(re.sub(r"^#+\s*", "", line.strip())))
            out.extend(["", "**" + title + "**", ""])
        else:
            out.append(line.rstrip())
    inner = "\n".join(out).strip()
    assert "<details" not in inner and "</details>" not in inner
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
        clean_title = re.sub(r"^\d+(?:\.\d+)*[.、]?\s*", "", clean_heading_name(title)) or clean_heading_name(title)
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
    """把正文里的 <details><summary>…</summary>…</details> 摊平为加粗标题，避免嵌套折叠或残留裸标签。"""
    block = re.compile(r"<details[^>]*>\s*<summary>(.*?)</summary>(.*?)</details>", re.S | re.I)
    for _ in range(10):
        if not block.search(text):
            break
        text = block.sub(lambda m: f"**{m.group(1).strip()}**\n\n{m.group(2).strip()}", text)
    text = re.sub(r"<summary>(.*?)</summary>", r"**\1**", text, flags=re.S | re.I)
    text = re.sub(r"</?(?:details|summary)[^>]*>", "", text, flags=re.I)
    return re.sub(r"\n{3,}", "\n\n", text)


def format_mech_block(block: str, chapter: str | None, title_override: str | None = None,
                      only_first_para: bool = False) -> str:
    """把机制串讲首行加粗标题提升为 H3（进右侧大纲、不再黏在前一小节末尾），内部标题压到 H4 以下。"""
    cleaned = clean_text(block, chapter)
    raw = cleaned.splitlines()
    first_idx = next((i for i, l in enumerate(raw) if l.strip()), None)
    raw_title = None
    if first_idx is not None:
        m = re.match(r"^\*\*(.+)\*\*$", raw[first_idx].strip())
        if m:
            raw_title = m.group(1).strip()
            del raw[first_idx]
    title = clean_heading_name(title_override or raw_title or "机制串讲")
    if not title.startswith("机制串讲"):
        title = "机制串讲 · " + title
    body = "\n".join(raw).strip()
    if only_first_para:
        paras = re.split(r"\n\s*\n", body)
        body = next((p.strip() for p in paras if p.strip()), body)
    body_md = at_least_level(topic_body(body), 4)
    return f"### {title}\n\n{body_md}" if body_md else f"### {title}"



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


COMPANION_CATEGORIES = ["工程实践", "配套实验", "核心进阶", "深入", "方法与工具", "专项练习", "面试演练"]

# CONCEPTS 原稿中有 20 个难点漏写了卡点或自测题，在这里补齐（键为 课键 + 难点标题）。
_PATCH_HITS = set()

CONCEPT_PATCH = {
    ("02.08", "为什么需要构建工具"): {
        "quiz": "在浏览器里直接运行 `import { ref } from \"vue\"` 为什么会报错？开发态的 Vite 和生产构建分别做了什么？"},
    ("04.08", "虚拟列表为什么能治长列表"): {
        "quiz": "列表有 1 万行时 DOM 里只渲染约 20 行，为什么滚动条长度仍和渲染 1 万行一致？上下的空白高度靠什么撑起？"},
    ("08.01", "五种模式不是五种 Agent"): {
        "quiz": "“先判断问题类型，再分流去查知识库或调计算器，最后检查答案格式”依次组合了哪几种编排模式？"},
    ("08.03", "图是怎么跑起来的"): {
        "quiz": "一个图节点返回新的 `messages`，另一个并行分支也返回 `messages`，最终状态由谁决定？条件边返回的又是什么？"},
    ("08.06", "handoff 不是普通函数调用"): {
        "trap": "把 handoff 当成普通函数调用，以为原 Agent 还会拿着返回值继续往下走；实际上控制权已经移交，不会再回到原调用栈继续执行。",
        "quiz": "子 Agent 接手后，是把结果 `return` 给原 Agent 继续总结，还是直接接管后续对话？用“控制权是否归还”区分二者。"},
    ("08.07", "共享状态与消息传递"): {
        "trap": "以为所有多 Agent 框架都共享同一份内存状态；消息传递模式下各 Agent 只看别人发来的消息，不共享对方的私有上下文。",
        "quiz": "两个子 Agent 同时改同一个共享 State 字段时需要什么机制防止互相覆盖？改用消息传递时又要额外约定什么？"},
    ("08.09", "失败分类的价值"): {
        "quiz": "50 题错 15 题，其中 10 题是检索根本没召回正确段落。为什么此时先改提示词性价比极低，应该先动哪一层？"},
    ("08.11", "channel 是状态容器"): {
        "quiz": "两个并行分支同时往一个列表字段写结果，如果该字段没有配置 reducer 会发生什么？配上 `add_messages` 后又会怎样合并？"},
    ("08.12", "可测试性来自注入"): {
        "quiz": "不调真实大模型、不花一分钱，怎样测试“Agent 连续调用 3 次工具后必须停止”？需要把哪个依赖做成可替换参数？"},
    ("09.01", "MVP 是最小可验证产品"): {
        "quiz": "第一版砍掉权限校验和日志、只留漂亮界面，算不算合格的 MVP？为什么“最小”不能砍掉验证闭环？"},
    ("09.02", "API 先行"): {
        "trap": "接口字段边写边改、不通知调用方也不升版本；前端按旧契约写完才发现字段改名，联调时间全耗在猜测上。",
        "quiz": "后端业务逻辑还没写完时，前端和测试怎样并行开工？接口契约里至少要提前冻结哪几样东西？"},
    ("java", "混合架构的分工"): {
        "quiz": "企业已有 Spring Boot 工单系统，要加“自动总结工单并给处理建议”，为什么通常让 Java 管权限与落库、Python 管模型与检索？"},
    ("09.03", "为什么小步提交与短分支"): {
        "quiz": "一个分支开发 3 周、改 5000 行才合并，会带来哪三类具体风险？怎样拆成可独立合并和回滚的小步？"},
    ("09.03", "范围控制"): {
        "trap": "把“顺手加一个好用的功能”当免费午餐；每多一个未验证功能就多一份测试与维护面，稀释对核心假设的验证结果。",
        "quiz": "迭代进行中有人提议“顺便把深色模式和导出 PDF 也加上”，怎样用本迭代的验证目标决定是否放进当前迭代？"},
    ("09.04", "冷启动先找已有聚集地"): {
        "quiz": "产品刚上线只有 3 个试用用户，与其立刻花钱买广告，第一步应该去哪里找下一批 20 个目标用户？"},
    ("09.04", "留存比拉新更重要"): {
        "trap": "只看注册数和访问量上涨就加大投放；新用户第一次用就没完成核心动作时，拉新越快浪费越多。",
        "quiz": "某工具每周新增注册翻倍，但次周留存只有 10%。继续加大投流前必须先查哪两个指标、先修哪个环节？"},
    ("09.05", "定价锚定价值不是成本"): {
        "quiz": "一次 AI 调用成本 0.2 元，帮客户省下约值 50 元的 20 分钟人工。定价 0.5 元和定价 15 元各有什么商业后果？"},
    ("09.05", "单位经济"): {
        "trap": "毛利只扣服务器不扣模型 token 和人工审核成本，结果越卖越亏；或用补贴期留存估算 LTV，恢复原价后流失率骤升。",
        "quiz": "月订阅费 29 元，单用户月均 token 成本 12 元、服务器与支付成本 3 元，月毛利是多少？若获客成本 150 元，约需留存几个月回本？"},
    ("09.06", "案例的幸存者偏差"): {
        "quiz": "看到一个开源 Agent 项目拿到高 star 就照搬技术栈做毕设，可能忽略了哪两类看不见的失败样本？"},
    ("job", "项目答辩的三层结构"): {
        "quiz": "用“业务目标—技术权衡—验证与局限”三层结构，各用一句话介绍你做过的项目，不许只说“用到了某某框架”。"},
}


def parse_concepts(text: str, key: str):
    """把 CONCEPTS 文本按难点块解析为直觉/卡点/自测三字段，兼容折行并补齐原稿漏写项。"""
    blocks, cur, field = [], None, None
    field_map = {"直觉": "intuition", "卡点": "trap", "自测": "quiz"}
    bullet = re.compile(r"^-\s*(直觉|卡点|自测)\s*[：:]\s*(.*)$")
    for raw in text.strip().splitlines():
        s = raw.strip()
        m = re.match(r"^\*\*难点\s*\d+\s*[·:：、]?\s*(.*?)\*\*$", s)
        if m:
            cur = {"title": m.group(1).strip(), "intuition": "", "trap": "", "quiz": ""}
            blocks.append(cur)
            field = None
            continue
        if cur is None:
            if s:
                raise ValueError(f"{key} CONCEPTS 首块前出现正文: {s[:50]}")
            continue
        if not s:
            continue
        bm = bullet.match(s)
        if bm:
            field = field_map[bm.group(1)]
            cur[field] = bm.group(2).strip()
        elif s.startswith("- "):
            raise ValueError(f"{key} CONCEPTS 无法识别的列表行: {s[:60]}")
        elif field:
            cur[field] += " " + s
        else:
            raise ValueError(f"{key} CONCEPTS 游离正文: {s[:60]}")
    for b in blocks:
        for f in ("intuition", "trap", "quiz"):
            if not b[f] and (key, b["title"]) in CONCEPT_PATCH and f in CONCEPT_PATCH[(key, b["title"])]:
                b[f] = CONCEPT_PATCH[(key, b["title"])][f]
                _PATCH_HITS.add((key, b["title"], f))
        b["intuition"] = clean_text(b["intuition"])
        b["trap"] = clean_text(b["trap"])
        b["quiz"] = clean_text(b["quiz"])
        if not all(b[f] for f in ("title", "intuition", "trap", "quiz")):
            raise ValueError(f"{key} 难点字段不完整: {b['title']}")
    if len(blocks) != text.count("**难点 ") or not blocks:
        raise ValueError(f"{key} 难点块数与标题数不一致: {len(blocks)} vs {text.count('**难点 ')}")
    return blocks


SELF_ANSWER_HEAD = re.compile(r"^#{2,5}\s*[^\n]*自测参考[^\n]*$")
SELF_QUIZ_HEAD = re.compile(r"^#{2,5}\s*[^\n]*闭卷自测[^\n]*$")


def split_quiz_body(text: str):
    """把含“自测参考”子标题的正文拆成 (前置实验文本, 题目正文, 参考答案)；拆不出完整问答返回 None。"""
    pairs = list(lines(text))
    ans_idx = next((i for i, (l, c) in enumerate(pairs) if not c and SELF_ANSWER_HEAD.match(l)), None)
    if ans_idx is None:
        return None
    q_idx = next((i for i, (l, c) in enumerate(pairs[:ans_idx]) if not c and SELF_QUIZ_HEAD.match(l)), None)
    if q_idx is None:
        pre, quiz = "", "\n".join(l for l, _ in pairs[:ans_idx]).strip()
    else:
        pre = "\n".join(l for l, _ in pairs[:q_idx]).strip()
        quiz = "\n".join(l for l, _ in pairs[q_idx + 1:ans_idx]).strip()
    ans = "\n".join(l for l, _ in pairs[ans_idx + 1:]).strip()
    return (pre, quiz, ans) if quiz and ans else None


def organize_unanchored(items):
    """把无插入锚点的原理精讲小节拆为：动手实验块（放专题深化）和闭卷自测问答对（放闭卷复盘）。"""
    labs, quizzes = [], []
    i = 0
    while i < len(items):
        it = items[i]
        h_clean = clean_heading_name(heading(it["h"]))
        sq = split_quiz_body(it["body"])
        if sq is not None:
            pre, quiz, ans = sq
            if pre:
                labs.append(f"### 原理配套实验 · {it['label']}\n\n{at_least_level(topic_body(pre), 4)}")
            quizzes.append((it["label"], at_least_level(topic_body(quiz), 4), ans))
            i += 1
            continue
        if "闭卷自测" in h_clean and "自测参考" not in h_clean:
            if i + 1 >= len(items) or "自测参考" not in items[i + 1]["h"]:
                raise ValueError(f"闭卷自测缺少配对的自测参考: {it['h']}")
            quizzes.append((it["label"], at_least_level(topic_body(it["body"]), 4), items[i + 1]["body"]))
            i += 2
            continue
        if "自测参考" in h_clean:
            raise ValueError(f"孤立的自测参考块: {it['h']}")
        labs.append(f"### 原理配套实验 · {h_clean}\n\n{at_least_level(topic_body(it['body']), 4)}")
        i += 1
    return labs, quizzes


def quiz_pair_html(label: str, quiz_md: str, ans_body: str, tag: str = "原理闭卷自测") -> str:
    return "\n\n".join([
        f"**{tag} · {label}**",
        quiz_md,
        fold_reference(f"展开核对 · {label} 自测参考答案", ans_body),
    ])


def source_quiz_html(h: str, body: str) -> str:
    sq = split_quiz_body(body)
    if sq is None or sq[0]:
        raise ValueError(f"原课闭卷自测小节结构需单独处理: {h}")
    return quiz_pair_html(clean_h2_name(display_h2(h)), at_least_level(topic_body(sq[1]), 4), sq[2], tag="原课闭卷自测")


def companion_parts(spec):
    """把一条 COMPANIONS 配置拆成结构化项：V 里程碑、项目过关清单或专题/练习/工具条目。"""
    key, _, indexes = spec.partition(":")
    secs = split(key)
    out = []
    if indexes:
        for i in map(int, indexes.split(",")):
            h0, body = secs[i]
            name = h0 or "六个基础练习如何用于制度导入"
            if re.match(r"^V\d\.\d(?:\s|$)", name):
                ver = re.match(r"^V\d\.\d", name).group(0)
                html = f"## 项目练习 · {name}" + (f"\n\n{at_least_level(body, 3)}" if body else "")
                out.append({"kind": "milestone", "version": ver, "html": html})
            elif key.startswith("project/"):
                out.append({"kind": "checklist", "html": fold_reference(
                    f"项目阶段过关清单 · {name}（完成本阶段版本后逐项核对）", body)})
            else:
                html = f"### 专项练习 · {name}" + (f"\n\n{at_least_level(topic_body(body), 4)}" if body else "")
                out.append({"kind": "topic", "category": "专项练习", "html": html})
        return out
    label = {"ai": "工程实践", "practice": "配套实验", "interview": "面试演练",
             "00": "方法与工具", "rag-advanced": "核心进阶", "agent-runtime": "核心进阶"}.get(
        key.partition("/")[0], "深入")
    if key in {"00.06", "00.07"}:
        doc_label = "笔记方法与练习模板" if key == "00.06" else "如何安排一次独立的源码阅读"
        materials = "\n\n".join((f"**{clean_h2_name(h)}**\n\n" if h else "") + body for h, body in secs)
        html = f"### 方法与工具 · {doc_label}\n\n" + fold_reference("展开阅读这份选读材料（内文已平铺）", materials)
        out.append({"kind": "topic", "category": "方法与工具", "html": html})
        return out
    doc_title = clean_heading_name(heading(read(key).splitlines()[0][2:]))
    chunks = []
    if secs[0][1]:
        chunks.append(at_least_level(topic_body(secs[0][1]), 4))
    for h, body in secs[1:]:
        if key.startswith("interview/") and ("题" in h or "20 问" in h):
            chunks.append(fold_reference("按需查阅 · " + clean_h2_name(h), body))
            continue
        sub = at_least_level(topic_body(body), 5)
        chunks.append(f"#### {clean_h2_name(h)}" + (f"\n\n{sub}" if sub else ""))
    html = f"### {label} · {doc_title}\n\n" + "\n\n".join(c for c in chunks if c.strip())
    out.append({"kind": "topic", "category": label, "html": html})
    return out


def render_deep_section(topic_items, lab_items, topic_extra):
    """统一生成唯一的「专题深化与配套实验」H2：按类别排布的 H3 卡片，内层标题降到 H4 及以下。"""
    buckets = {cat: [] for cat in COMPANION_CATEGORIES}
    for item in topic_items:
        if item["kind"] == "topic":
            buckets[item["category"]].append(item["html"])
    buckets["配套实验"].extend(lab_items)
    inner = []
    for cat in COMPANION_CATEGORIES:
        if buckets[cat]:
            inner.extend(buckets[cat])
    inner.extend(topic_extra)
    if not inner:
        return None
    return "## 专题深化与配套实验\n\n" + (
        "主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；"
        "上面的编号步骤和后面的闭卷复盘才是主线必做内容。\n\n" + "\n\n".join(inner)
    )


def common_intro_extras(key, depth, notes):
    extras = ["**学到什么程度**　" + clean_text(depth.target)]
    if key in LESSON_TIPS:
        extras.append("**学习提示**　" + LESSON_TIPS[key])
    if key in MAPS:
        extras.append("**本课主线**　" + clean_text(MAPS[key], chapter_of(key)))
    if notes:
        extras.append("**阅读提示（版本与勘误）**\n\n" + notes)
    return extras


def base_review_parts(key):
    """每课都有的闭卷复盘底座：难点自测（可见题目+统一折叠解析）、原理要点清单折叠、原课自查清单合并折叠。"""
    concepts = parse_concepts(CONCEPTS[key], key)
    concept_qs = [f"**自测 {i} · {b['title']}**\n\n{b['quiz']}" for i, b in enumerate(concepts, 1)]
    answers = "\n\n".join(
        f"**{i}. {b['title']}**\n\n- 直觉：{b['intuition']}\n- 卡点：{b['trap']}"
        for i, b in enumerate(concepts, 1)
    )
    return concept_qs, fold_reference("展开核对「本课难点自测」的直觉与卡点解析", answers)


def assemble_review(concept_qs, concept_ans_fold, principle_quizzes, source_quizzes, points_fold, checklists):
    blocks = ["## 闭卷复盘",
              "先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。",
              "**本课难点自测（先逐题作答）**", *concept_qs, concept_ans_fold]
    blocks.extend(quiz_pair_html(lbl, q, a) for lbl, q, a in principle_quizzes)
    blocks.extend(source_quizzes)
    if points_fold:
        blocks.append(points_fold)
    if checklists:
        merged = "\n\n".join(f"**{t}**\n\n{b}" for t, b in checklists)
        blocks.append(fold_reference("原课自查清单汇总（逐项打勾，确认没有漏学）", merged))
    return "\n\n".join(blocks)


def layered_parts(key, sections, attach, mech_attach, ref_h2, notes, unanchored):
    """71 课分层模板：显式 PROGRESSION 步骤 + 统一专题深化 + 闭卷复盘。返回中间结构供 render 统一拼装。"""
    case, depth = CASES[key], DEPTH[key]
    question, context = case.opening.removeprefix("**").split("**", 1)
    intro = "\n\n".join(["## 引子 · " + question, context.strip(), *common_intro_extras(key, depth, notes)])

    steps, pending, cur_step = [], [], None
    used, used_more = set(), set()

    def flush_pending():
        nonlocal pending
        text = "\n".join(pending).strip()
        pending = []
        if text:
            cur_step["chunks"].append(clean_text(text, chapter_of(key)))

    for line, code in PROGRESSION[key]:
        if code or not line.startswith(("## ", "@")):
            pending.append(line)
            continue
        flush_pending()
        if line.startswith("## "):
            if cur_step is not None:
                steps.append(cur_step)
            cur_step = {"title": line[3:].strip(), "chunks": [], "has_before_depth": False}
            continue
        assert cur_step is not None, f"{key} 指令出现在步骤标题之前: {line}"
        if line == "@case":
            cur_step["chunks"].append("### 案例推演 · 先预测结果，再看演示\n\n" + case.walkthrough)
            cur_step["has_before_depth"] = True
        elif line == "@depth":
            if not (cur_step["has_before_depth"] or sum(len(c) for c in cur_step["chunks"]) >= 150
                    or any("```" in c for c in cur_step["chunks"])):
                raise ValueError(f"{key} 第 {len(steps) + 1} 步缺少原理推演之前的用法或示例")
            cur_step["chunks"].append(f"### 原理推演 · {depth.question}\n\n{depth.explanation}")
        elif line == "@guide":
            g = clean_text(GUIDES[key], chapter_of(key))
            cur_step["chunks"].append(shift_headings(g, 1))
            cur_step["has_before_depth"] = True
        else:
            optional = line.startswith("@more ")
            indices = line[6:] if optional else line[1:]
            for i in map(int, indices.split()):
                if i in used or i <= 0 or i >= len(sections):
                    raise ValueError(f"{key} 重复或无效章节 {i}")
                used.add(i)
                h, body = sections[i]
                name = clean_h2_name(h)
                body_sub = topic_body(fold_reference_subsections(body, REFERENCE_H3.get(key, [])))
                extras = [*attach.get(h, []),
                          *(format_mech_block(b, chapter_of(key)) for b in mech_attach.get(h, []))]
                if optional:
                    used_more.add(i)
                    cur_step["chunks"].append(fold_reference("按需展开 · " + name, body))
                elif fold_kind(h) or h in ref_h2:
                    cur_step["chunks"].append(fold_reference("速查 · " + name, body))
                    cur_step["has_before_depth"] = True
                else:
                    cur_step["chunks"].append(f"### {name}\n\n{at_least_level(body_sub, 4)}" if body_sub else f"### {name}")
                    cur_step["has_before_depth"] = True
                cur_step["chunks"].extend(extras)  # 原理精讲与机制串讲永远不藏在 @more 折叠里
    flush_pending()
    if cur_step is not None:
        steps.append(cur_step)
    if len(steps) < 3 or sum(line == "@guide" for line, _ in PROGRESSION[key]) != int(key in GUIDES):
        raise ValueError(f"{key} 缺少讲解层次或导学")
    missing_anchor = (set(attach) | set(mech_attach)) - {None} - {sections[i][0] for i in used}
    if missing_anchor:
        raise ValueError(f"{key} 原理或机制锚点没有进入分层步骤 {missing_anchor}")

    step_blocks = []
    for n, st in enumerate(steps, 1):
        body = "\n\n".join(c for c in st["chunks"] if c and c.strip())
        step_blocks.append(f"## 第 {n} 步 · {st['title']}" + (f"\n\n{body}" if body else ""))

    topic_items, milestones, project_checklists, topic_extra = [], [], [], []
    for spec in COMPANIONS.get(key, []):
        for item in companion_parts(spec):
            if item["kind"] == "milestone":
                milestones.append((item["version"], item["html"]))
            elif item["kind"] == "checklist":
                project_checklists.append(item["html"])
            else:
                topic_items.append(item)

    lab_items, principle_quizzes = organize_unanchored(unanchored)
    source_quizzes, checklists, ref_folds, resources = [], [], [], []
    for i, (h, body) in enumerate(sections[1:], 1):
        if i in used:
            continue
        if QUIZ_SECTION_NAME.search(h):
            source_quizzes.append(source_quiz_html(h, body))
        elif fold_kind(h) == "原课自测清单":
            checklists.append((clean_h2_name(h), body))
        elif fold_kind(h):
            resources.append(f"**{clean_h2_name(h)}**\n\n{flatten_details_html(body)}")
        elif h in ref_h2 or REF_SECTION_NAME.search(h):
            ref_folds.append(fold_reference("速查 · " + clean_h2_name(h) + "（用到再查）", body))
        else:
            raise ValueError(f"{key} 有未安排归宿的原课小节: {h}")
    if sections[0][1] and key not in REPLACED_INTROS:
        resources.insert(0, f"**原课开篇导言**\n\n{sections[0][1]}")
    topic_extra.extend(ref_folds)
    if resources:
        topic_extra.append(fold_reference("原课开篇导言与补充阅读资源汇总（按需展开）", "\n\n".join(resources)))

    points = intro_note(key, "核心原理（先懂再写）") if OVERLAY_START in read(key) else ""
    points_fold = fold_reference("核心原理要点清单（自测后展开核对）", points) if points.strip() else ""
    concept_qs, concept_ans_fold = base_review_parts(key)
    review = assemble_review(concept_qs, concept_ans_fold, principle_quizzes, source_quizzes, points_fold, checklists)

    return {
        "intro": intro, "steps": step_blocks, "summaries": [], "topic_items": topic_items,
        "lab_items": lab_items, "topic_extra": topic_extra, "milestones": milestones,
        "project_checklists": project_checklists, "review": review,
    }


MEMORY_COMPANION_KEY = "agent-runtime/01"


def memory_step_markdown(step_no: int) -> str:
    """把 agent-runtime/01 前置为第 63 课的最后一个编号步骤（含本专题自测）。"""
    secs = split(MEMORY_COMPANION_KEY)
    blocks = [f"## 第 {step_no} 步 · 长期记忆与上下文治理（Memory 前置）",
              "前面几步已经把循环、工具配对和审批钩子跑通。要让循环跨会话记住用户偏好与已确认事实，又不能把文档里的注入写进长期记忆，"
              "最后一步补长期记忆的写入策略。这一块学完，下一课做 Agent 与任务规划验收时就有记忆底座了。",
              secs[0][1]]
    for h, body in secs[1:]:
        if QUIZ_SECTION_NAME.search(h):
            sq = split_quiz_body(body)
            assert sq is not None
            blocks.append("**记忆专题自测（先闭卷作答）**\n\n" + at_least_level(topic_body(sq[1]), 4)
                          + "\n\n" + fold_reference("展开核对 · 记忆专题自测参考答案", sq[2]))
        else:
            blocks.append(f"### {clean_h2_name(h)}\n\n{at_least_level(topic_body(body), 4)}")
    return "\n\n".join(b for b in blocks if b and b.strip())


def narrative_parts(key, sections, attach, mech_attach, ref_h2, notes, inline_principles, unanchored):
    """10 课问题驱动长讲：统一编号步骤、主线小结、引子补充、闭卷复盘和原课存档。"""
    case, depth = CASES[key], DEPTH[key]
    body = NARRATIVES[key]
    for marker, block in inline_principles.items():
        if body.count(marker) != 1:
            raise ValueError(f"{key} 需要在对应知识点之后插入一次 {marker}")
        body = body.replace(marker, block)
    body = (body.replace("@@CASE@@", "### 案例推演 · 先自己预测结果，再看演示\n\n" + case.walkthrough)
                .replace("@@DEPTH@@", f"### 原理推演 · {depth.question}\n\n{depth.explanation}"))
    if "@@" in body:
        raise ValueError(f"{key} 长讲存在未替换占位符")
    body = clean_text(body, chapter_of(key))

    raw_blocks = []
    cur = None
    for line, code in lines(body):
        if not code and line.startswith("## "):
            cur = (line[3:].strip(), [])
            raw_blocks.append(cur)
        elif cur is not None:
            cur[1].append(line)
        elif line.strip():
            raise ValueError(f"{key} 长讲引子标题前存在正文")
    intro_body, steps, summaries = [], [], []
    for h, blines in raw_blocks:
        btext = topic_body("\n".join(blines).strip())
        if h.startswith("引子"):
            t = re.sub(r"^引子\s*[·：:]\s*", "", h)
            intro_body = [f"## 引子 · {t}", btext, *common_intro_extras(key, depth, notes)]
        elif re.match(r"^第\s*(?:[一二三四五六七八九十零]+层|\d+\s*步)\s*[·：:]\s*", h):
            t = re.sub(r"^第\s*(?:[一二三四五六七八九十零]+层|\d+\s*步)\s*[·：:]\s*", "", h)
            steps.append(f"## 第 {len(steps) + 1} 步 · {t}" + (f"\n\n{btext}" if btext else ""))
        elif h.startswith("收尾"):
            t = re.sub(r"^收尾\s*[·：:]\s*", "", h)
            summaries.append(f"## 主线小结 · {t}" + (f"\n\n{btext}" if btext else ""))
        else:
            raise ValueError(f"{key} 长讲出现计划外二级标题: {h}")
    if key == "08.02":
        steps.append(memory_step_markdown(len(steps) + 1))

    topic_items, milestones, project_checklists = [], [], []
    for spec in COMPANIONS.get(key, []):
        if spec == MEMORY_COMPANION_KEY and key == "08.02":
            continue  # 已提升为上面的编号正课步骤，不在配套材料中重复出现
        for item in companion_parts(spec):
            if item["kind"] == "milestone":
                milestones.append((item["version"], item["html"]))
            elif item["kind"] == "checklist":
                project_checklists.append(item["html"])
            else:
                topic_items.append(item)

    lab_items, principle_quizzes = organize_unanchored(unanchored)
    chapter = chapter_of(key)

    # 1. 机制串讲归位：放到正在讲对应机制的步骤末尾，或“选容器决策”放到主线小结（只取决策段）
    flat_mech = [(mh, b) for mh, blocks in mech_attach.items() for b in blocks]
    placed_mech: dict[int, list[str]] = {}
    summary_mech: list[str] = []
    used_mech_idx = set()
    for (pk, anchor), (kind, step_no, title_override) in NARRATIVE_MECH_PLACEMENT.items():
        if pk != key:
            continue
        matches = [(idx, b) for idx, (mh, b) in enumerate(flat_mech)
                   if mh and anchor.lower() in mh.lower() and idx not in used_mech_idx]
        if len(matches) != 1:
            raise ValueError(f"{key} 机制归位锚点 {anchor} 匹配到 {len(matches)} 块")
        idx, raw_block = matches[0]
        used_mech_idx.add(idx)
        rendered = format_mech_block(
            raw_block, chapter, title_override=title_override,
            only_first_para=(pk, anchor) in NARRATIVE_MECH_FIRST_PARA_ONLY,
        )
        if kind == "step":
            if not 1 <= step_no <= len(steps):
                raise ValueError(f"{key} 机制归位步骤越界: {step_no}（共 {len(steps)} 步）")
            placed_mech.setdefault(step_no, []).append(rendered)
        elif kind == "summary":
            summary_mech.append(rendered)
        else:
            raise ValueError(f"{key} 未知机制归位类型 {kind}")
    if len(used_mech_idx) != len(flat_mech):
        raise ValueError(f"{key} 还有未安排归宿的机制串讲: {set(range(len(flat_mech))) - used_mech_idx}")

    # 2. 独有知识点补充块追加到对应步骤末尾
    extra_by_step: dict[int, list[str]] = {}
    for step_no, md in NARRATIVE_EXTRA_STEPS.get(key, []):
        if not 1 <= step_no <= len(steps):
            raise ValueError(f"{key} 补充块步骤越界: {step_no}")
        extra_by_step.setdefault(step_no, []).append(md)
    for n in range(1, len(steps) + 1):
        tail = [*placed_mech.get(n, []), *extra_by_step.get(n, [])]
        if tail:
            steps[n - 1] += "\n\n" + "\n\n".join(tail)

    # 3. 提升到主线小结可见区的高价值速查表（如容器对比表）
    promote_idxs = set(NARRATIVE_PROMOTE_SUMMARY.get(key, []))
    drop_idxs = set(NARRATIVE_DROP_SECTIONS.get(key, []))
    for i in sorted(promote_idxs):
        h, b = sections[i]
        block = f"### {clean_h2_name(h)}\n\n{at_least_level(topic_body(b), 4)}"
        if not summaries:
            summaries.append("## 主线小结 · 补充速查")
        summaries[-1] += "\n\n" + block
    if summary_mech:
        if not summaries:
            summaries.append("## 主线小结 · 选型速查")
        # 把“选容器三个问题”放在对照表之前更符合“先怎么想、再查表”的顺序
        s_title, _, s_rest = summaries[-1].partition("\n\n")
        summaries[-1] = s_title + "\n\n" + "\n\n".join(summary_mech) + ("\n\n" + s_rest if s_rest else "")

    # 4. 原课其余小节各归各位：自测进闭卷复盘、速查单独折叠、外链合并、对照讲义拆成带导读的独立卡
    bridges = NARRATIVE_CARD_BRIDGES.get(key, {})
    used_bridges = set()
    card_blocks, ref_folds, resources = [], [], []
    source_quizzes, checklists = [], []
    seen_route = set()
    for i, (h, b) in enumerate(sections[1:], 1):
        if i in promote_idxs:
            seen_route.add(i)
            continue
        if i in drop_idxs:
            if i in bridges:
                raise ValueError(f"{key} 第 {i} 节既被去重省略又配置了导读")
            seen_route.add(i)
            continue
        seen_route.add(i)
        if QUIZ_SECTION_NAME.search(h):
            source_quizzes.append(source_quiz_html(h, b))
        elif fold_kind(h) == "原课自测清单":
            checklists.append((clean_h2_name(h), b))
        elif fold_kind(h):
            resources.append(f"**{clean_h2_name(h)}**\n\n{flatten_details_html(b)}")
        elif i in bridges:
            used_bridges.add(i)
            name = clean_h2_name(h)
            kind_label = "补充加练" if any(w in name for w in ("实战", "练习", "实例", "任务")) else "补充讲义"
            fold = fold_reference(f"展开原课对照小节 · {name}", topic_body(b))
            card_blocks.append(f"**{kind_label} · {name}**\n\n{bridges[i]}\n\n{fold}")
        elif h in ref_h2 or REF_SECTION_NAME.search(h):
            ref_folds.append(fold_reference("速查 · " + clean_h2_name(h) + "（用到再查）", b))
        else:
            raise ValueError(f"{key} 长讲原课小节未安排归宿: {i} {h}")
    unused_bridges = set(bridges) - used_bridges
    if unused_bridges:
        raise ValueError(f"{key} 有导读配置没有落到对照卡上: {sorted(unused_bridges)}")
    expected_route = set(range(1, len(sections)))
    if seen_route != expected_route:
        raise ValueError(f"{key} 原课小节路由不完整: 缺 {expected_route - seen_route}")

    for label, intro_md, body_md in NARRATIVE_EXTRA_CARDS.get(key, []):
        fold = fold_reference(f"展开{label}", body_md)
        card_blocks.append(f"**{label}**\n\n{intro_md}\n\n{fold}")

    if key in GUIDES:
        ref_folds.append(fold_reference(
            "原课分节练习指引（配合补充卡按需使用）", clean_text(GUIDES[key], chapter)))
    if sections[0][1] and key not in REPLACED_INTROS:
        resources.insert(0, f"**原课开篇导言**\n\n{sections[0][1]}")

    topic_extra = []
    if card_blocks:
        topic_extra.append(
            "### 补充讲义与独立加练（每张卡只补一个正文没展开的点）\n\n"
            "主线步骤已经用新的例子把核心概念讲过一遍，这里不再整课重复。下面每张卡上方都写了"
            "“这张卡比正文多讲了什么”，需要哪个主题再展开哪张，不必按顺序通读。\n\n"
            + "\n\n".join(card_blocks)
        )
    topic_extra.extend(ref_folds)
    if resources:
        topic_extra.append(fold_reference("原课开篇导言与补充阅读资源汇总（按需展开）", "\n\n".join(resources)))

    points = intro_note(key, "核心原理（先懂再写）") if OVERLAY_START in read(key) else ""
    points_fold = fold_reference("核心原理要点清单（自测后展开核对）", points) if points.strip() else ""
    concept_qs, concept_ans_fold = base_review_parts(key)
    review = assemble_review(concept_qs, concept_ans_fold, principle_quizzes, source_quizzes, points_fold, checklists)

    return {
        "intro": "\n\n".join(c for c in intro_body if c and c.strip()),
        "steps": steps, "summaries": summaries, "topic_items": topic_items,
        "lab_items": lab_items, "topic_extra": topic_extra, "milestones": milestones,
        "project_checklists": project_checklists, "review": review,
    }


def stage_review_html(key: str) -> str:
    pairs = STAGE_REVIEW[key]
    qs = "\n\n".join(f"{i}. {clean_text(q)}" for i, (q, _) in enumerate(pairs, 1))
    ans = "\n\n".join(f"**{i}.** {clean_text(a)}" for i, (_, a) in enumerate(pairs, 1))
    return "**跨课回炉自测（先闭卷作答，再展开核对）**\n\n" + qs + "\n\n" + fold_reference(
        "展开核对 · 跨课回炉自测参考思路", ans)


def check_details_and_vue(text: str, key: str):
    """确保 details 配平、无嵌套，且代码围栏外没有会被 Vue 当作插值的 {{。"""
    depth = 0
    for line, code in lines(text):
        if code:
            continue
        if "{{" in line:
            raise ValueError(f"{key} 非代码围栏文本含 Vue 插值符号: {line[:80]}")
        opens = len(re.findall(r"<details\b[^>]*>", line, re.I))
        closes = len(re.findall(r"</details\s*>", line, re.I))
        if opens:
            depth += opens
            if depth > 1:
                raise ValueError(f"{key} 存在嵌套 details")
        depth -= closes
        if depth < 0:
            raise ValueError(f"{key} details 闭合多余")
    if depth != 0:
        raise ValueError(f"{key} details 未闭合")


def render(key):
    index = KEYS.index(key)
    sections = split(key)
    chapter = chapter_of(key)
    attach = {}
    inline_principles = {}
    unanchored = []
    for anchor, topic, numbers in PRINCIPLES.get(key, []):
        if anchor:
            matches = [h for h, _ in sections if anchor.lower() in h.lower()]
            if len(matches) != 1:
                raise ValueError(f"{key} 插入点 {anchor} 匹配 {matches}")
            target = matches[0]
        else:
            target = None
        topic_label = heading(read(f"foundations/{topic:02}").splitlines()[0][2:])
        for i in numbers:
            h, body = split(f"foundations/{topic:02}")[i]
            h_clean = clean_heading_name(heading(h))
            if target:
                block = f"### 原理精讲 · {h_clean}\n\n{at_least_level(topic_body(body), 4)}"
                attach.setdefault(target, []).append(block)
                if key in NARRATIVES:
                    inline_principles[f"@@PRINCIPLE:{topic}.{i}@@"] = block
            else:
                unanchored.append({"label": topic_label, "h": h, "body": body})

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
    depth = DEPTH[key]
    topics = [h for h, _ in sections[1:] if depth.anchor in h]
    if len(topics) != 1 or topics[0] in ref_h2 or fold_kind(topics[0]):
        raise ValueError(f"{key} 原理推演需要一个可见小节，实际匹配 {topics}")
    notes = intro_note(key, "勘误与版本边界")
    if key in NARRATIVES:
        parts = narrative_parts(key, sections, attach, mech_attach, ref_h2, notes, inline_principles, unanchored)
    else:
        parts = layered_parts(key, sections, attach, mech_attach, ref_h2, notes, unanchored)
    parts["steps"] = [apply_coaching(s, key, clean_heading_name) for s in parts["steps"]]

    chunks = [f"# {number(key)} {title(key)}", subtitle, parts["intro"], *parts["steps"], *parts["summaries"]]
    deep = render_deep_section(parts["topic_items"], parts["lab_items"], parts["topic_extra"])
    if deep:
        chunks.append(deep)
    version_order = lambda v: (int(v[1:].split(".")[0]), int(v.split(".")[1]))
    chunks.extend(html for _, html in sorted(parts["milestones"], key=lambda pair: version_order(pair[0])))
    chunks.extend(parts["project_checklists"])
    chunks.append(parts["review"])
    chunks += ["## 本课验收", clean_text(task, chapter)]
    chunks.append("<details>\n<summary>先自己做，再展开核对过程与结果</summary>\n\n"
                  + clean_text(case.check or SOLUTIONS[key], chapter) + "\n\n</details>")
    if key in COMMANDS:
        chunks.append("**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。\n\n"
                      + "```powershell\n" + COMMANDS[key] + "\n```")
    if key in CHECKPOINTS:
        chunks += ["## 阶段交付", CHECKPOINTS[key], clean_text(INTERVIEWS[key]), stage_review_html(key)]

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
    text = "\n\n".join(s for s in chunks if s and s.strip()).rstrip() + "\n"
    walk_md = clean_text(case.walkthrough, chapter)
    depth_md = clean_text(depth.explanation, chapter)
    if text.count(walk_md) != 1 or text.index(walk_md) > text.index("## 本课验收"):
        raise ValueError(f"{key} 案例推演缺失、重复或位置有误")
    if text.count(depth_md) != 1 or text.index(depth_md) > text.index("## 本课验收"):
        raise ValueError(f"{key} 原理推演缺失、重复或位置有误")
    check_details_and_vue(text, key)
    size = readable_size(text)
    full = est_hours(size)
    pace = (f"首轮约 {first_pass_hours(size, True):g} 小时，精读约 {full:g} 小时"
            if key in DEEP else f"含验收约 {full:g} 小时")
    return text.replace(subtitle, subtitle + "　·　" + pace, 1)


def contents():
    sizes = {k: readable_size(render(k)) for k in KEYS}
    full_total = sum(est_hours(sizes[k]) for k in KEYS)
    first_total = sum(first_pass_hours(sizes[k], k in DEEP) for k in KEYS)

    def lesson_link(k, prefix="第"):
        return link(k, f"{prefix} {number(k)} 课")

    chunks = ["# 学习主线 · 从 Python 到 AI 应用与 Agent 开发",
              f"**{link(KEYS[0], '从第 01 课开始 →')}**　全书 {len(KEYS)} 课。你会从清洗一份制度文件开始，逐步做出能给原文、会拒答、经批准才能建单的 IT 服务台。",
              "拿“VPN 在哪申请”和“VPN 报销标准”试一遍。前者应该有出处，后者在示例资料中没有依据。配好第 02 课的环境后，在仓库根目录运行 `python -m examples.retrieval_lab` 观察候选，再运行 `python -m examples.helpdesk` 比较增加报销规则前后的结果。两项演示都可离线运行。",
              "**选一条起步路线**",
              f"- **第一次写程序**　从第 01 课顺读。先练会导入制度，再把查询做成接口，到 {lesson_link('05.02')} 搭起可测试的服务骨架。\n"
              f"- **已有 Java 或 Web 后端经验**　先做 {lesson_link('01.02')}、{lesson_link('01.05')}、{lesson_link('01.07')}、{lesson_link('01.08')} 的验收，检查对象引用、重试与清理、并发和输入校验。到 {lesson_link('05.02')} 建服务骨架，用 {lesson_link('05.07')} 验证错误路径。能独立完成就接入模型，页面联调前补接口校验和流式交互。\n"
              f"- **已有可用的问答接口**　从 {lesson_link('07.04')} 核对版本与引用，到 {lesson_link('06.05')} 实验混合检索与重排。先在 {lesson_link('07.05')} 检查拒答和越权，再让模型调用工具。",
              "**按项目问题找课**　每次只追一条请求。下表按开发问题串起不同阶段，完整版本要求见[项目路线表](../project/index.md)。",
              "| 想解决的问题 | 按顺序回看 | 留下的证据 |\n"
              "| --- | --- | --- |\n"
              f"| 接口能跑，页面却显示错字段 | {lesson_link('05.02')} → {lesson_link('05.07')} → {lesson_link('02.09')} | V0.1 同一条坏响应的前后端测试 |\n"
              f"| 流中断后留下了半条答案 | {lesson_link('05.04')} → {lesson_link('04.07')} → {lesson_link('07.02')} | V0.2–0.3 取消和刷新记录 |\n"
              f"| 找到制度，引用却答非所问 | {lesson_link('07.04')} → {lesson_link('06.05')} → {lesson_link('07.05')} | V0.4–0.7 逐题候选、证据与拒答 |\n"
              f"| 审批后重启，重复建单 | {lesson_link('07.03')} → {lesson_link('08.03')} → {lesson_link('08.04')} | V0.8–1.0 一次申请的两次投递与唯一回执 |\n"
              f"| 跨服务调用找不到责任边界 | {lesson_link('08.05')} → {lesson_link('08.07')} → {lesson_link('java')} | V1.1–1.2 权限、超时和重试时序图 |\n"
              f"| 速度变快了，能发布吗 | {lesson_link('09.03')} → {lesson_link('09.04')} → {lesson_link('job')} | V1.3–1.5 压测对照、回滚记录和答辩 |",
              "**读到什么程度**　先读引子，遮住结果预测一次，改一个条件再运行。闭卷复盘后独立做本课验收，卡住时再看原理与折叠资料。标有「深入」的课首轮可以先读案例和验收。每阶段有一次「阶段交付」，位置见各阶段开头。",
              f"按每周 12 小时安排，深入课略读时约 **{first_total:g} 小时**（{round(first_total / 12):g} 周），全量精读与验收约 **{full_total:g} 小时**（{round(full_total / 12):g} 周）。估算按展开正文计算，不含折叠资料和独立项目耗时。",
              "每个项目版本留下一条失败输入、修复前后对比和复现命令。记录中分开写清仓库提供了什么、你独立实现了什么、还有什么没验证。"]
    for idx, (name, keys, goal) in enumerate(STAGES):
        klist = keys.split()
        full_h = sum(est_hours(sizes[k]) for k in klist)
        first_h = sum(first_pass_hours(sizes[k], k in DEEP) for k in klist)
        cp = CHECKPOINT_KEYS[idx]
        budget = f"本阶段首轮约 {first_h:g} 小时，精读约 {full_h:g} 小时。阶段交付在 {lesson_link(cp)}（{title(cp)}）末尾。"
        rows = [f"## {name}", goal + "\n\n" + budget]
        if name == "Python 与工程化":
            rows.append(f"拿一份包含空行、重复编号的制度文件贯穿这一阶段。每次改动前先预测哪些行会保留，再用输出验证。遇到副本一起变，回到第 {number('01.02')} 课画对象引用。遇到导入阻塞，回到第 {number('01.07')} 课画等待时间。")
        if name == "JavaScript 与浏览器":
            rows.append("后端方向先读 28–30、32–33、35、38。用同一个提问框验证旧请求不会覆盖新结果、缺少来源的响应不会被渲染成有效引用。")
        if name == "React 与流式交互":
            rows.append(f"从消息列表和状态更新开始，接着处理清理、切换账号与确认表单，再接入流式显示并用浏览器测试验证。第 {number('04.06')}–{number('04.10')} 课进一步解释服务端渲染、性能与组件实现。")
        if name == "模型、检索与评测":
            rows.append("本阶段把原课顺序微调为先应用后底层：第 55 课先做知识接入、切片版本与基础引用，第 56 课再学向量/BM25/混合检索与重排，第 57 课用评测集决定能否上线并完成本阶段交付；第 58–60 课再深入数学、从零实现 GPT 与微调决策。")
        if name == "毕业项目与求职":
            rows.append("案例启发（第 74 课）放在选题之前；Java 混合集成放在第 77 课并交付 V1.2，非 Java 学习者按课内提示画清接口契约即可；随后第 78、79 课分别交付 V1.3 可观测与成本、V1.4 部署压测与故障演练，第 81 课完成 V1.5 作品集与答辩。")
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
    for mapping in (COMMANDS, GUIDES, INTERVIEWS, SOLUTIONS, PRINCIPLES, COMPANIONS, TITLES, DEEP, LESSON_TIPS):
        assert not set(mapping).difference(KEYS), set(mapping).difference(KEYS)
    assert set(INTERVIEWS) == set(CHECKPOINTS) == set(CHECKPOINT_KEYS) == set(STAGE_REVIEW)
    assert len(set(CHECKPOINT_KEYS)) == len(STAGES) == 8
    assert not set(CHECKPOINT_KEYS).intersection(DEEP), "阶段交付必须放在非深入主课上"
    assert len(set(KEYS)) == len(KEYS)
    for key, body in CONCEPTS.items():
        parse_concepts(body, key)
    expected_patches = {(k, t, f) for (k, t), d in CONCEPT_PATCH.items() for f in d}
    assert _PATCH_HITS == expected_patches, f"CONCEPT_PATCH 未命中: {expected_patches - _PATCH_HITS}"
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


def check_python_snippets(name, markdown):
    """只解析明确标为 Python 的片段，不执行讲义中的代码或嵌套在示例 README 里的围栏。"""
    rows = markdown.splitlines()
    opening = None
    count = 0
    for i, line in enumerate(rows):
        marker = FENCE.match(line)
        if not marker:
            continue
        if opening is None:
            opening = marker
            start = i + 1
        elif marker[1].startswith(opening[1]) and not marker[2].strip():
            if opening[2].strip().lower() in {"python", "py"}:
                try:
                    # Markdown 列表中的围栏会剥掉与起始标记等宽的缩进。
                    indent = opening.start(1)
                    code = "\n".join(re.sub(r"^ {0,%d}" % indent, "", row) for row in rows[start:i])
                    ast.parse(code, filename=name)
                except SyntaxError as exc:
                    location = start + (exc.lineno or 1)
                    raise ValueError(f"{name}:{location} Python 示例语法错误 {exc.msg}") from exc
                count += 1
            opening = None
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    validate()
    files = {"index.md": contents(), **{filename(k): render(k) for k in KEYS}}
    verify_coaching_hits()
    checked = sum(check_python_snippets(name, text) for name, text in files.items())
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
    print(f"主线 {len(KEYS)} 课，{checked} 个 Python 示例通过语法检查，原课 66 周、18 个原理专题和全部配套模块已核对。")


if __name__ == "__main__":
    main()
