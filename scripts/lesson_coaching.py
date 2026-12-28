"""为正文里“纯代码/一句话带过”的薄叶子小节插入贴着该节代码的定制讲解。

- 配置来源：scripts/coaching_notes_*.py 中的 NOTES 字典，键为 (课号 key, 标题路径 path)。
- path 规则：去掉步骤 H2 的“第 N 步 · ”编号前缀（避免重排步骤后失效），保留各级子标题原文；
  各级标题之间用 " / " 连接，只统计围栏与 <details> 之外的标题。
- 插入位置：该标题直属正文（到下一个任意级别标题或同级/上级标题结束）的第一个代码围栏或
  <details> 折叠块之前；若该段没有代码，则放在这段正文的开头，保证先读解释再看代码。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ATX = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")


def _load_coaching() -> dict[tuple[str, str], str]:
    merged: dict[tuple[str, str], str] = {}
    for path in sorted(Path(__file__).resolve().parent.glob("coaching_notes_*.py")):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for key, note in mod.NOTES.items():
            if key in merged:
                raise ValueError(f"重复的 coaching 键：{key}（文件 {path.name}）")
            merged[key] = note.strip()
    return merged


COACHING: dict[tuple[str, str], str] = _load_coaching()
_COACH_HITS: set[tuple[str, str]] = set()


def _scan_headings(text: str, clean_name) -> tuple[list[str], dict[int, dict]]:
    """返回行列表与每个非 details 标题行的段信息（含祖先路径与直属正文范围）。"""
    raw_lines = text.split("\n")
    fence = ""
    details = 0
    entries: list[tuple[int, int, str]] = []  # (line_idx, level, raw_title)
    for idx, line in enumerate(raw_lines):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            continue
        opens = len(re.findall(r"<details\b[^>]*>", line, re.I))
        closes = len(re.findall(r"</details\s*>", line, re.I))
        if details > 0 or opens > 0:
            details += opens - closes
            if details < 0:
                raise ValueError(f"details 标签不配对：{line[:80]}")
            continue
        m = ATX.match(line)
        if m:
            entries.append((idx, len(m.group(1)), m.group(2).strip()))
    if fence or details != 0:
        raise ValueError(f"围栏或 details 未闭合（depth={details}）")

    infos: dict[int, dict] = {}
    stack: list[tuple[int, str]] = []  # (level, normalized_title)
    for pos, (idx, level, raw_title) in enumerate(entries):
        while stack and stack[-1][0] >= level:
            stack.pop()
        title = clean_name(raw_title)
        if level == 2:
            title = re.sub(r"^第\s*\d+\s*步\s*[·：:]\s*", "", title)
        ancestors = [t for _, t in stack]
        stack.append((level, title))
        path = " / ".join([*ancestors, title])

        # 直属正文：到下一个任意级别标题为止（即不被任何子标题抢走的那部分）
        next_any = entries[pos + 1][0] if pos + 1 < len(entries) else len(raw_lines)
        # 本小节整体结束：到下一个 level <= 当前 level 的标题为止
        end_all = len(raw_lines)
        for nidx, nlevel, _ in entries[pos + 1:]:
            if nlevel <= level:
                end_all = nidx
                break
        # 若下一个任意级别标题本身在 details 外（entries 已排除 details 内标题）
        body_lines = raw_lines[idx + 1:next_any]
        # 第一个插入锚点：正文里第一个代码围栏起始行或 <details> 行
        insert_at = idx + 1
        for off, l in enumerate(body_lines):
            if FENCE.match(l) or re.search(r"<details\b", l, re.I):
                insert_at = idx + 1 + off
                break
        else:
            # 无代码无折叠时放在直属正文开头（若正文只有空行则紧跟标题）
            insert_at = idx + 1
            while insert_at < next_any and not raw_lines[insert_at].strip():
                insert_at += 1
            if insert_at >= next_any:
                insert_at = idx + 1
        infos[idx] = {"path": path, "insert_at": insert_at, "end_all": end_all, "level": level}
    return raw_lines, infos


def apply_coaching(step_md: str, key: str, clean_name) -> str:
    """给 step_md（以 ## 第 N 步 开头）里配置了讲解的标题段插入讲解。"""
    if not COACHING:
        return step_md
    raw_lines, infos = _scan_headings(step_md, clean_name)
    insertions: dict[int, list[str]] = {}
    seen_paths: set[str] = set()
    for idx, info in infos.items():
        path = info["path"]
        note = COACHING.get((key, path))
        if note is None:
            continue
        if path in seen_paths:
            raise ValueError(f"{key} 讲解路径重复，无法唯一定位：{path}")
        seen_paths.add(path)
        _COACH_HITS.add((key, path))
        at = info["insert_at"]
        # 保证前后各有一个空行，不黏连上下文
        prefix = [] if at == 0 or not raw_lines[at - 1].strip() else [""]
        suffix = [] if at < len(raw_lines) and not raw_lines[at].strip() else [""]
        insertions.setdefault(at, []).extend([*prefix, *note.split("\n"), *suffix])

    if not insertions:
        return step_md
    out = list(raw_lines)
    for at in sorted(insertions, reverse=True):
        out[at:at] = insertions[at]
    return "\n".join(out)


def verify_coaching_hits() -> None:
    missing = set(COACHING) - _COACH_HITS
    if missing:
        sample = sorted(missing)[:10]
        raise ValueError(f"COACHING 有 {len(missing)} 条未命中标题路径，示例：{sample}")
