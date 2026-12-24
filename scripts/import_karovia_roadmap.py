"""Convert a local Karovia roadmap snapshot into VitePress reading pages."""

import argparse
from collections import Counter
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_karovia_errata import apply_errata  # noqa: E402
from learning_overlays import apply_overlay, load_entries  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "docs" / "karovia-roadmap"
UPSTREAM = "https://github.com/Karovia/fullstack-ai-agent-roadmap"
VAULT = "全栈学习路线"
PUBLIC_GROUP = re.compile(r"(?:0[0-9]-.*|_资源库|_附录-面试与简历)")
FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
INLINE = re.compile(r"(`+)[^`]*?\1|!?\[\[([^\[\]\n]+)\]\]")
RENAMED_NOTES = {
    "02-Web前端基础": "03-HTML-CSS-现代Web/03-HTML-CSS总纲",
}


def upstream_url(revision, relative):
    return f"{UPSTREAM}/blob/{revision}/{quote(VAULT + '/' + relative)}"


def read_body(path):
    return FRONTMATTER.sub("", path.read_text(encoding="utf-8-sig"), count=1).strip()


def title_for(relative, body):
    heading = re.search(r"^# (.+)$", body, re.MULTILINE)
    return heading[1].strip() if heading else Path(relative).stem


def slug(text):
    return "".join(
        char for char in text.lower()
        if char.isalnum() or char in "_- "
    ).replace(" ", "-")


def convert_page(relative, body, catalog, stems, pages, revision, unresolved):
    def replace(match):
        if match[1]:
            return match[0]
        target, separator, alias = match[2].replace(r"\|", "|").partition("|")
        note, _, heading = unquote(target).partition("#")
        note = note.removeprefix(VAULT + "/").strip()
        if note == "OwnKeys":
            return "`[[OwnKeys]]`"
        note = RENAMED_NOTES.get(note, note)
        label = alias if separator else Path(note).stem or heading
        label = label.replace("[", r"\[").replace("]", r"\]").replace("|", r"\|")
        if not note:
            candidate = relative
        else:
            name = note if Path(note).suffix in (".md", ".canvas") else note + ".md"
            nearby = posixpath.normpath(posixpath.join(posixpath.dirname(relative), name))
            candidate = next(
                (entry for entry in (nearby, name, stems.get(Path(name).name)) if entry in catalog),
                None,
            )
        if candidate is None:
            unresolved[(relative, target)] += 1
            return label
        fragment = f"#{quote(slug(heading))}" if heading else ""
        if candidate in pages:
            href = quote(posixpath.relpath(candidate, posixpath.dirname(relative) or "."))
        else:
            href = upstream_url(revision, candidate)
        return f"[{label}]({href}{fragment})"

    lines = []
    fence = None
    for line in body.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        else:
            line = INLINE.sub(replace, line)
        lines.append(line)
    return "\n".join(lines)


def write_page(relative, text):
    output = DESTINATION / relative
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def companion(relative):
    group, _, name = relative.partition("/")
    chapter = group[:2]
    if chapter in ("07", "08"):
        topics = {
            "07": ["01-model", "02-context", "03-tools", "04-ingest", "06-evals", "07-serving"],
            "08": ["08-loop", "08-loop", "09-graph", "09-graph", "10-mcp", "08-loop",
                   "11-skills", "11-skills", "12-ops", "12-ops", "09-graph", "08-loop"],
        }
        week = re.match(r"W(\d+)-", name)
        if week and 1 <= int(week[1]) <= len(topics[chapter]):
            return "ai/" + topics[chapter][int(week[1]) - 1]
        return "ai/index"
    return {"00": "ai/00-bridge", "01": "practice/python", "02": "practice/web",
            "03": "practice/web", "04": "practice/web", "05": "practice/backend",
            "06": "practice/backend", "09": "ai/13-portfolio", "_附": "ai/13-portfolio"}.get(
                chapter, "ai/index")


def import_roadmap(checkout, revision):
    source = checkout / VAULT
    if not source.is_dir() or not (source / "README.md").is_file():
        raise ValueError(f"找不到上游教材目录：{source}")
    catalog = {file.relative_to(source).as_posix() for file in source.rglob("*") if file.is_file()}
    names = Counter(Path(entry).name for entry in catalog)
    stems = {Path(entry).name: entry for entry in catalog if names[Path(entry).name] == 1}
    pages = {}
    for relative in sorted(catalog):
        group, _, _ = relative.partition("/")
        selected = relative in ("README.md", "学习路线全景图.md") or PUBLIC_GROUP.fullmatch(group)
        if relative.endswith(".md") and selected:
            body = read_body(source / relative)
            pages[relative] = (title_for(relative, body), body)

    if not pages:
        raise ValueError("上游教材目录没有匹配的 Markdown")
    existing = {file.relative_to(DESTINATION).as_posix() for file in DESTINATION.rglob("*.md")}
    stale = existing - pages.keys() - {"index.md"}
    if stale:
        raise ValueError("请先核对上游已移除的页面，再更新快照：\n" + "\n".join(sorted(stale)))
    unresolved = Counter()
    entries = load_entries()
    rendered: dict[str, str] = {}
    # 第一遍：落盘原文 + 署名 + 精确勘误（此时不叠加导学，避免全新导入时原课互链目标尚未写入）
    for relative, (_, body) in pages.items():
        text = convert_page(relative, body, catalog, stems, pages, revision, unresolved)
        attribution = (
            f"> 原作者：Karovia · [上游原文]({upstream_url(revision, relative)}) · "
            "[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)\n"
            "> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。"
        )
        lesson = companion(relative)
        target = ROOT / "docs" / (lesson + ".md")
        label = target.read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
        prefix = "../../" if "/" in relative else "../"
        attribution += f"\n\n**本站配套**　[{label}]({prefix}{lesson}.md)"
        if lesson == "ai/04-ingest":
            attribution += " · [混合检索实验](../../ai/05-search.md)"
        if relative.startswith("08-") and "/W09-" in relative:
            attribution += " · [评测与上线](../../ai/06-evals.md)"
        title, *rest = text.splitlines()
        if title.startswith("# "):
            final = "\n".join([title, "", attribution, *rest])
        else:
            final = f"# {pages[relative][0]}\n\n{attribution}\n\n{text}"
        final = apply_errata(final, relative)
        rendered[relative] = final
        write_page(relative, final)

    # 第二遍：叠加顶部导学层（此时全部原课页面已存在，互链可校验；幂等，重复导入不会丢导学）
    for relative, final in rendered.items():
        doc_key = "karovia-roadmap/" + relative
        if doc_key not in entries:
            raise KeyError(f"新导入页面缺少导学条目，请先在 scripts/overlays_*.py 中补充: {doc_key}")
        write_page(relative, apply_overlay(final, doc_key, entries[doc_key]))

    for (relative, target), times in sorted(unresolved.items()):
        print(f"{relative}: 保留文字 {target!r} ({times})")
    print(f"导入 {len(pages)} 篇，{sum(unresolved.values())} 处双链无法指向现有文件。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="上游仓库本地目录")
    parser.add_argument("revision", help="用在原文链接中的上游完整提交 SHA")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.revision):
        parser.error("revision 需要 40 位 Git 提交 SHA")
    # Read the named tree only. Never publish a learner's local notes.
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / "snapshot.tar"
        subprocess.run(["git", "-C", str(args.checkout), "archive", "-o", str(archive),
                        args.revision, "--", VAULT], check=True)
        with tarfile.open(archive) as snapshot:
            snapshot.extractall(folder, filter="data")
        import_roadmap(Path(folder), args.revision)
