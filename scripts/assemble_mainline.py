"""编排可直接阅读的 Markdown 主线。源讲义仍可独立维护，代码围栏内的文本按原样处理。"""
import argparse
from collections import Counter
from functools import cache
from pathlib import Path
import re

from course_work import COMMANDS, EXERCISES, GUIDES, INTERVIEWS, SOLUTIONS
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
    for line, code in lines(raw):
        if not code:
            if line.startswith(("> 原作者：", "> 网页适配：", "**本站配套**", "> 先修位置：")):
                continue
            if OLD_NAV.match(line) or line.startswith("## 下一步"):
                if line.startswith("## 下一步"):
                    break
                continue
            line = map_weeks(in_context(line), chapter)
            if line.startswith("## "):
                sections.append((line[3:], []))
                continue
            if line.startswith(("跟读 [", "接 [", "配套 [")):
                line = line.partition("。")[2]
            if line.startswith("**过关**"):
                line = END_NAV.sub("", line) if ".md)" in line else line
            line = line.replace("上周写完了 Next.js 全栈博客。这周给它", "本课用一个示例博客练习测试，给它")
            line = LOCAL_LINK.sub(r"\1", line)
        elif "提示注入，不是检索问题（第 17 篇）" in line:
            line = line.replace("（第 17 篇）", "")
        if code and re.match(r"^(?:<{7}|={7}|>{7})(?: |$)", line):
            line = "    " + line  # Git 冲突演示，避免被识别为未解决的冲突。
        sections[-1][1].append(line.rstrip())
    return [(h, "\n".join(body).strip().removesuffix("\n---").strip()) for h, body in sections]


def nested(text):
    return "\n".join("#" + l if not code and l.startswith("###") else l for l, code in lines(text))


def companion(spec):
    key, _, indexes = spec.partition(":")
    sections = split(key)
    if key == "00.06":
        return "## 用自己的话讲清判断依据\n\n" + sections[1][1]
    if indexes:
        parts = []
        for i in map(int, indexes.split(",")):
            h0, body = sections[i]
            title = h0 or "六个基础练习如何用于制度导入"
            prefix = "项目验收清单" if key.startswith("project/") and not re.match(r"^V\d\.\d(?:\s|$)", title) else "项目练习"
            parts.append(f"## {prefix} · {title}\n\n{body}")
        return "\n\n".join(parts)
    label = {"ai": "工程实践", "practice": "配套实验", "interview": "面试演练",
             "rag-advanced": "核心进阶", "agent-runtime": "核心进阶"}.get(
        key.partition("/")[0], "深入")
    name = heading(read(key).splitlines()[0][2:])
    chunks = [f"## {label} · {name}", nested(sections[0][1])]
    for h, body in sections[1:]:
        chunks += ["### " + heading(h), nested(body)]
    return "\n\n".join(c for c in chunks if c)


@cache
def render(key):
    index = KEYS.index(key)
    sections = split(key)
    attach = {}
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
            label = "原理" if target else heading(read(f"foundations/{topic:02}").splitlines()[0][2:])
            attach.setdefault(target, []).append(f"### {label} · {h}\n\n{nested(body)}")

    kind = "深入" if key in DEEP else "主课"
    focus, task = EXERCISES[key]
    subtitle = f"> {SECTIONS[key]}　·　{kind}　·　本课焦点：{focus}"
    chunks = [f"# {number(key)} {title(key)}", subtitle]
    notes = intro_note(key, "勘误与版本边界")
    if notes:
        chunks.append("**阅读提示**\n\n" + notes)
    if key in GUIDES:
        chunks.append(GUIDES[key])
    if key not in ("00.00", "job"):
        chunks.append(sections[0][1])
    for h, body in sections[1:]:
        # 首课的环境、Git、进度要求由紧随其后的专课和本地验收替代。
        if key == "00.00" and not h.startswith(("1.", "2.", "6.")):
            continue
        if ARCHIVE_HEADING.search(h):
            chunks.append("<details>\n<summary>原课阶段小结存档（课序已按主线重排，此处仅供回看，可跳过）</summary>\n\n"
                          + body + "\n\n</details>")
            continue
        kind_label = fold_kind(h)
        if kind_label:
            chunks.append(f"<details>\n<summary>{kind_label}（选做）</summary>\n\n{body}\n\n</details>")
            continue
        display = (h.replace("本周大实战", "选做实战").replace("本周实战", "选做实战")
                   .replace("本周练习", "加练").replace("本周常见错误", "常见错误")
                   .replace("本周学完", "本课学完").replace("本周覆盖", "本课覆盖"))
        if display.startswith("0. "):
            display = display[3:]
        chunks += ["## " + (heading(h) if key == "00.00" else display), body]
        chunks.extend(attach.get(h, []))

    if None in attach:
        chunks += ["## 原理复盘", *attach[None]]
    if not attach and key != "00.00" and OVERLAY_START in read(key):
        chunks += ["## 要点复盘", intro_note(key, "核心原理（先懂再写）")]
    for spec in COMPANIONS.get(key, []):
        chunks.append(companion(spec))

    chunks += ["## 本课验收", task]
    if key in SOLUTIONS:
        chunks.append("<details>\n<summary>先自己做，再展开核对过程与结果</summary>\n\n"
                      + SOLUTIONS[key] + "\n\n</details>")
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
    full = est_hours(len(text))
    if key in DEEP:
        pace = (f"**建议节奏**：首轮精简约 {first_pass_hours(len(text), True):g} 小时（读本课开头与本课验收，"
                f"选读原理复盘，跳过加练与长代码逐行推导）；全量精读约 {full:g} 小时。")
    else:
        pace = (f"**建议节奏**：约 {full:g} 小时（含本课验收与原理复盘）。「工程实践 / 核心进阶」是主线要求掌握的实践与进阶知识，"
                "不要当作可选项跳过；「加练 / 选做实战」与折叠的「补充阅读 / 原课自测清单 / 阶段小结存档」可留到第二轮。")
    return text.replace(subtitle, subtitle + "\n\n" + pace, 1)


def contents():
    full_total = sum(est_hours(len(render(k))) for k in KEYS)
    first_total = sum(first_pass_hours(len(render(k)), k in DEEP) for k in KEYS)
    chunks = ["# 学习主线 · 从 Python 到 AI 应用与 Agent 开发",
              f"**{link(KEYS[0], '从第 01 课开始 →')}**　共 {len(KEYS)} 课。按文件名前的数字顺序读，课尾只有上一课、目录和下一课。",
              f"**总时间预算**：全量精读与验收约 **{full_total:g} 小时**（按每周 12 小时约 {round(full_total / 12):g} 周）；"
              f"15 个深入课首轮精简时约 **{first_total:g} 小时**（约 {round(first_total / 12):g} 周）。建议每天 1.5–2 小时、每次只推进一课的一个完整段落，别追求一天扫完两三课。",
              "原课的语法、代码与练习保留在正文。遇到「原理」就顺着读，接着做同页实验。每课最后的「本课验收」是本轮要交出的结果。",
              "**三个标签别混淆**：① 目录里标注「深入」的 15 个**整课**，首轮可略读正文、直接做课末验收；② 课内的 `## 核心进阶`（RAG 实战、Agent Memory/规划等）与 `## 工程实践` 是**主线必学内容**，后面课程的验收和项目版本会用到；③ 折叠的「补充阅读 / 原课阶段小结存档」和 `加练` 小节供第二轮巩固。",
              "**为什么第 53 课才正式调模型 API**：不是 AI 被砍掉了，而是先修“服务台的路”——没有 Python、接口、数据库、权限与前端底座，直接调模型只能做一次性脚本。想在前两周先见一眼效果建立正反馈，配好 Python 3.12 环境后可提前运行 `python -m examples.retrieval_lab`（离线混合检索与重排对照）和 `python -m examples.helpdesk`（离线制度问答与拒答演示），都无需 GPU 和密钥；看完现象再回到当前课顺序推进，系统的模型接入与 RAG 从第 53 课开始。",
              "**V0.1（第 20 课）到 V0.2（第 53 课）之间隔的 32 课在做什么**：它们都在给同一个服务台补生产化能力——第 21–27 课补鉴权、缓存、测试与部署，第 28–38 课补 JS/TS 与接口类型契约，第 42–47 课把问答组件与 SSE 流式管道跑通。到**第 47 课**结束时，服务台其实已经具备“前端流式界面 + 后端接口”的完整壳子，第 53 课接入模型只是给这个壳子换上 RAG 内核，所以第 53–57 课能连续交付 V0.2–V0.7。建议把第 24、38、47 课的验收产物分别记为服务台的“接口与测试”“类型契约”“流式管道”三个中间自检锚点。",
              "求职作品贯穿同一条业务线。先做制度导入器，再做只能查询公开资料的 IT 服务台，接着做引用、拒答、审批和恢复。每阶段保留一条失败输入、一份修复前后对比和复现命令。建议把实验记录分成『仓库已提供』『我独立实现』『尚未验证』三栏。"]
    for name, keys, goal in STAGES:
        klist = keys.split()
        full_h = sum(est_hours(len(render(k))) for k in klist)
        first_h = sum(first_pass_hours(len(render(k)), k in DEEP) for k in klist)
        budget = f"**本阶段时间预算**：全量约 {full_h:g} 小时（按每周 12 小时约 {round(full_h / 12, 1):g} 周）；首轮精简约 {first_h:g} 小时。"
        rows = [f"## {name}", goal + "\n\n" + budget]
        if name in ("JavaScript 与浏览器", "React 与流式交互"):
            rows.append("**以后端 / AI 工程为求职目标的首轮取舍**：JavaScript 与浏览器部分建议精读第 28、29、30、32、33、35、38 课，"
                        "其余课先读「本课验收」并快读代码；React 部分建议精读第 42、43、47 课（组件、Hooks 与 SSE 流式），"
                        "第 44–46、48 课做课末交互验收，Next.js、性能深挖、手写 mini-react（第 49、50、51、52 课）首轮只读概览。"
                        "全栈基础薄弱或以后要做前端主导的全栈岗位，则按顺序完整学。")
        rows.append("\n".join(f"- {link(k)}{'　深入' if k in DEEP else ''}　{EXERCISES[k][0]}" for k in klist))
        chunks.extend(rows)
    chunks.append("改编自 [Karovia 全栈学习路线](https://github.com/Karovia/fullstack-ai-agent-roadmap/tree/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752)，保留各课出处，补充原理、勘误、项目与求职练习。教材采用 " + LICENSE + "。")
    return "\n\n".join(chunks) + "\n"


def validate():
    expected = {p for p in ORIGINAL.glob("*/W*.md")}
    actual = [source(key) for key in KEYS]
    assert expected == {p for p in actual if p.name.startswith("W")}, "原课周次缺失"
    assert len(set(actual)) == len(actual) == len(EXERCISES) and set(KEYS) == set(EXERCISES)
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
