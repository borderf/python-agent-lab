"""为 docs/ 下每一篇学习页面生成幂等的「本站导学」顶部容器。

设计目标：
- 不覆盖上游原文主体，只做可重复生成的叠加层（定位 / 内联原理 / 勘误 / 最小验收 / 主线下一步）；
- 使用 VitePress 自定义容器 `::: tip ... :::`，在 VitePress 与离线 HTML 构建中都能正常渲染；
- 导学文本不包含字面“本站配套”，避免干扰 scripts/check.mjs 对原课 07/08 双向链接的提取；
- 所有链接只指向 docs/ 下已登记进 scripts/contents.mjs 的 `.md` 页面，不链接代码文件。
"""
from __future__ import annotations

from pathlib import Path
import posixpath
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

OVERLAY_START = "::: tip 本站导学：定位、原理与勘误"
OVERLAY_END = ":::"

# 本站原创的体系化模块（原理精讲与六个进阶模块）自带定位、原理、动手与自测结构，
# 不需要再套一层面向原课/精讲页的「本站导学」叠加层。
SELF_AUTHORED_PREFIXES = (
    "mainline/",
    "foundations/",
    "ai-core/",
    "rag-advanced/",
    "agent-runtime/",
    "java-ai/",
    "project/",
    "interview/",
)

FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
H1_RE = re.compile(r"^# (.+)$")


def _first_heading(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        match = H1_RE.match(line)
        if match:
            return match.group(1).strip()
    return path.stem


def _discover() -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    foundations: dict[str, str] = {"index": "foundations/index.md"}
    for file in sorted((DOCS / "foundations").glob("[0-9][0-9]-*.md")):
        foundations[file.name[:2]] = f"foundations/{file.name}"
    ai: dict[str, str] = {}
    for file in sorted((DOCS / "ai").glob("*.md")):
        key = "index" if file.name == "index.md" else file.name[:2]
        ai[key] = f"ai/{file.name}"
    practice: dict[str, str] = {}
    for file in sorted((DOCS / "practice").glob("*.md")):
        key = "index" if file.name == "index.md" else file.stem
        practice[key] = f"practice/{file.name}"
    return foundations, ai, practice


FOUNDATIONS, AI_PAGES, PRACTICE_PAGES = _discover()
TITLE_CACHE: dict[str, str] = {}


def _title(doc_rel: str) -> str:
    if doc_rel not in TITLE_CACHE:
        TITLE_CACHE[doc_rel] = _first_heading(DOCS / doc_rel)
    return TITLE_CACHE[doc_rel]


def _resolve_karovia(spec: str) -> str:
    base = DOCS / "karovia-roadmap"
    if spec.startswith("root/"):
        name = spec.split("/", 1)[1]
        mapping = {
            "README": base / "README.md",
            "全景图": base / "学习路线全景图.md",
            "资源总览": base / "_资源库" / "资源总览.md",
            "求职": base / "_附录-面试与简历" / "求职准备.md",
        }
        if name not in mapping:
            raise KeyError(f"未知 karovia 根页面: {spec}")
        return mapping[name].relative_to(DOCS).as_posix()
    if "/" not in spec:
        raise KeyError(f"karovia 链接需要 章节/文件 形式: {spec}")
    chapter, stem = spec.split("/", 1)
    dirs = [d for d in base.iterdir() if d.is_dir() and d.name.startswith(chapter + "-")]
    if len(dirs) != 1:
        raise KeyError(f"找不到章节目录: {spec}")
    if stem == "总纲":
        files = [p for p in dirs[0].glob("*.md") if "总纲" in p.name]
    elif stem == "G":
        files = [p for p in dirs[0].glob("*.md") if "GitHub" in p.name]
    else:
        files = [p for p in dirs[0].glob(f"{stem}-*.md")]
    if len(files) != 1:
        raise KeyError(f"找不到原课页面: {spec} -> {files}")
    return files[0].relative_to(DOCS).as_posix()


def resolve_token(token: str, current_rel: str) -> str:
    """把简写 token 解析为当前页面可用的相对 Markdown 链接。"""
    if token == "roadmap":
        target, label = "mainline/index.md", "学习主线目录"
    elif token.startswith("f:"):
        key = token[2:]
        if key not in FOUNDATIONS:
            raise KeyError(f"未知原理页: {token}")
        target = FOUNDATIONS[key]
        label = _title(target)
    elif token.startswith("a:"):
        key = token[2:]
        if key not in AI_PAGES:
            raise KeyError(f"未知 AI 页: {token}")
        target = AI_PAGES[key]
        label = _title(target)
    elif token.startswith("p:"):
        key = token[2:]
        if key not in PRACTICE_PAGES:
            raise KeyError(f"未知实践页: {token}")
        target = PRACTICE_PAGES[key]
        label = _title(target)
    elif token.startswith("k:"):
        spec = token[2:]
        target = _resolve_karovia(spec)
        chapter, _, stem = spec.partition("/")
        if spec.startswith("root/"):
            label = {"README": "原书总览", "全景图": "学习路线全景图", "资源总览": "资源总库", "求职": "求职准备"}[stem]
        elif stem == "总纲":
            label = f"原课 {chapter} 总纲"
        elif stem == "G":
            label = f"原课 {chapter} GitHub 精选"
        else:
            label = f"原课 {chapter} {stem}"
    else:
        raise KeyError(f"无法识别的链接 token: {token}")

    if not (DOCS / target).is_file():
        raise FileNotFoundError(f"导学链接目标不存在: {target} (from {current_rel})")
    start_dir = posixpath.dirname(current_rel)
    rel = posixpath.relpath(target, start_dir or ".")
    return f"[{label}]({quote(rel)})"


def _links(tokens: list[str], current_rel: str) -> str:
    return " · ".join(resolve_token(t, current_rel) for t in tokens)


def render_block(entry: dict, rel_path: str) -> list[str]:
    lines = [OVERLAY_START, ""]
    prereq = _links(entry.get("prereq", []), rel_path) if entry.get("prereq") else "无（可直接阅读）"
    lines.append(f"**学习定位**：{entry['level']} · 建议 {entry['time']} · 先修：{prereq}")
    lines.append("")
    lines.append("**核心原理（先懂再写）**")
    for item in entry["principles"]:
        lines.append(f"- {item}")
    if entry.get("errata"):
        lines.append("")
        lines.append("**勘误与版本边界**")
        for item in entry["errata"]:
            lines.append(f"- {item}")
    lines.append("")
    lines.append("**最小动手验收**")
    for item in entry["task"]:
        lines.append(f"- {item}")
    lines.append("")
    next_part = ""
    if entry.get("next"):
        next_part = _links(entry["next"], rel_path)
    note = entry.get("next_note", "")
    if next_part and note:
        lines.append(f"**主线下一步**：{next_part} —— {note}")
    elif next_part:
        lines.append(f"**主线下一步**：{next_part}")
    elif note:
        lines.append(f"**主线下一步**：{note}")
    lines.append(OVERLAY_END)
    return lines


def _normalize_blank_lines(lines: list[str]) -> list[str]:
    """把代码块之外的连续空行压缩为单个空行。"""
    out: list[str] = []
    fence: str | None = None
    blank_run = 0
    for line in lines:
        marker = FENCE_RE.match(line)
        if fence:
            out.append(line)
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            blank_run = 0
            out.append(line)
            continue
        if line.strip() == "":
            blank_run += 1
            if blank_run > 1:
                continue
            out.append("")
        else:
            blank_run = 0
            out.append(line)
    return out


def strip_overlay(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    skipping = False
    for line in lines:
        if not skipping and line.strip() == OVERLAY_START:
            skipping = True
            continue
        if skipping:
            if line.strip() == OVERLAY_END:
                skipping = False
            continue
        out.append(line)
    return "\n".join(_normalize_blank_lines(out)).rstrip("\n") + "\n"


def _find_anchor(lines: list[str], rel_path: str, entry: dict) -> int:
    anchor = entry.get("anchor", "auto")
    if anchor == "auto":
        if rel_path.startswith("karovia-roadmap/") and rel_path != "karovia-roadmap/index.md":
            anchor = "after:本站配套"
        elif rel_path == "karovia-roadmap/index.md":
            anchor = "before:table"
        else:
            anchor = "after_h1"
    if anchor == "before:table":
        for i, line in enumerate(lines):
            if line.startswith("| 原课 |"):
                return i - 1 if i > 0 and lines[i - 1].strip() == "" else i
        raise ValueError(f"{rel_path}: 找不到表格锚点")
    if anchor.startswith("after:"):
        needle = anchor[len("after:"):]
        for i, line in enumerate(lines):
            if needle in line:
                return i + 1
        raise ValueError(f"{rel_path}: 找不到锚点 {anchor!r}")
    if anchor == "after_h1":
        for i, line in enumerate(lines):
            if line.startswith("# "):
                return i + 1
        raise ValueError(f"{rel_path}: 缺少一级标题")
    raise ValueError(f"{rel_path}: 未知锚点模式 {anchor!r}")


def apply_overlay(text: str, rel_path: str, entry: dict) -> str:
    base = strip_overlay(text)
    lines = base.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    anchor_idx = _find_anchor(lines, rel_path, entry)
    block = render_block(entry, rel_path)
    insert = [""] + block
    if anchor_idx < len(lines) and lines[anchor_idx].strip() != "":
        insert.append("")
    lines[anchor_idx:anchor_idx] = insert
    normalized = _normalize_blank_lines(lines)
    return "\n".join(normalized).rstrip("\n") + "\n"


def load_entries() -> dict[str, dict]:
    import overlays_karovia_a
    import overlays_karovia_b
    import overlays_site

    entries: dict[str, dict] = {}
    for module in (overlays_site, overlays_karovia_a, overlays_karovia_b):
        for key, value in module.ENTRIES.items():
            if key in entries:
                raise KeyError(f"重复的导学条目: {key}")
            entries[key] = value
    return entries


def iter_targets() -> list[str]:
    targets: list[str] = []
    for file in sorted(DOCS.rglob("*.md")):
        rel = file.relative_to(DOCS).as_posix()
        if rel in ("index.md", "roadmap.md") or rel.startswith(SELF_AUTHORED_PREFIXES):
            continue
        targets.append(rel)
    return targets


def apply_all(write: bool = True) -> list[str]:
    entries = load_entries()
    targets = iter_targets()
    missing = [t for t in targets if t not in entries]
    extra = [k for k in entries if k not in targets]
    if missing or extra:
        raise ValueError(f"导学条目与文档不匹配。缺少条目: {missing}; 多余条目: {extra}")
    changed: list[str] = []
    for rel in targets:
        path = DOCS / rel
        original = path.read_text(encoding="utf-8")
        updated = apply_overlay(original, rel, entries[rel])
        # 幂等自检：再应用一次必须完全一致
        if apply_overlay(updated, rel, entries[rel]) != updated:
            raise AssertionError(f"导学应用非幂等: {rel}")
        if updated != original:
            changed.append(rel)
            if write:
                path.write_text(updated, encoding="utf-8", newline="\n")
    return changed
