"""Check textbook structure and execute explicitly identified offline examples.

Run from the repository root: python scripts/verify_textbook.py
Use --static-only for structure/syntax/links without executing any examples.
Framework examples are parsed, never executed or installed by this tool.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote

from course_content import expand_theory_references, read_lesson, lesson_location

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "docs" / "python-book"
SECTIONS = ["学习目标与前置知识", "基础知识讲解", "原理讲解与推导", "示例与逐步走查",
            "动手练习", "验收与自测", "面试问答与迁移", "本章小结与参考"]


def heading_slug(heading: str) -> str:
    plain = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading)
    return re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")


def anchors(text: str) -> set[str]:
    result: set[str] = set(re.findall(r'<a id="([^"<>]+)"></a>', text))
    used: Counter[str] = Counter()
    for heading in re.findall(r"^#{1,6} (.+)$", text, re.M):
        slug = heading_slug(heading)
        suffix = f"-{used[slug]}" if used[slug] else ""
        result.add(slug + suffix)
        used[slug] += 1
    return result


def details_boundary_errors(text: str) -> list[str]:
    lines = text.splitlines()
    errors = []
    for index, line in enumerate(lines):
        marker = line.strip()
        previous = lines[index - 1].strip() if index else ""
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        if marker == "<details>" and previous:
            errors.append(f"line {index + 1}: blank line required before <details>")
        if "<summary>" in marker and following:
            errors.append(f"line {index + 1}: blank line required after <summary>")
        if marker == "</details>" and following:
            errors.append(f"line {index + 1}: blank line required after </details>")
    return errors


def theory_pair_errors(text: str) -> list[str]:
    def subsections(section_number: int):
        section = text.split(f"## {section_number}. ", 1)[1].split(f"## {section_number + 1}. ", 1)[0]
        return re.findall(
            rf"^### ({section_number}\.(\d+) [^\n]+)\n(.*?)(?=^### |\Z)",
            section, re.M | re.S,
        )

    basics = subsections(2)
    theories = subsections(3)
    if not basics or [n for _, n, _ in basics] != [n for _, n, _ in theories]:
        return ["each basic topic must have a theory subsection in the same order"]
    errors = []
    for (basic, number, basic_text), (theory, _, theory_text) in zip(basics, theories):
        if f"[对应原理 {theory}](#{heading_slug(theory)})" not in basic_text:
            errors.append(f"2.{number}: missing link to its theory subsection")
        if f"[回看 {basic}](#{heading_slug(basic)})" not in theory_text:
            errors.append(f"3.{number}: missing link to its basic subsection")
    return errors


def verify(static_only: bool) -> dict:
    failures: list[str] = []
    chapters = sorted(p for p in BOOK.glob("[0-9][0-9]-*.md") if not p.name.startswith("00-"))
    if [int(path.name[:2]) for path in chapters] != list(range(1, 31)):
        failures.append("chapter numbers must be unique and continuous: 01-30")
    contents = read_lesson(BOOK / "教材目录.md", ROOT)
    # The optional theory column must point into the same chapter.
    indexed = re.findall(r"^\| (\d{2}) \| \[[^]]+\]\(([^)]+)\)", contents, re.M)
    if [number for number, _ in indexed] != [path.name[:2] for path in chapters]:
        failures.append("contents numbers, file links and chapter order disagree")
    python_blocks = json_blocks = links = anchor_links = frameworks = 0
    identifiers: list[str] = []
    labs: list[str] = []
    runnable: list[tuple[str, str]] = []
    pytest_examples: list[tuple[str, str]] = []
    for chapter_index, path in enumerate(chapters):
        text = read_lesson(path, ROOT)
        relocated = lesson_location(path, ROOT)
        title_number = re.match(r"^# 第(\d+)章", text)
        if not title_number or int(title_number[1]) != int(path.name[:2]):
            failures.append(f"{path.name}: title number disagrees with filename")
        if not relocated and chapter_index and f"[上一章]({chapters[chapter_index - 1].name})" not in text:
            failures.append(f"{path.name}: previous-chapter navigation")
        if not relocated and chapter_index + 1 < len(chapters) and f"[下一章]({chapters[chapter_index + 1].name})" not in text:
            failures.append(f"{path.name}: next-chapter navigation")
        expected = [(str(i), title) for i, title in enumerate(SECTIONS, 1)]
        if re.findall(r"^## (\d+)\. (.+)$", text, re.M) != expected:
            failures.append(f"{path.name}: eight-section structure")
        elif not relocated:
            failures.extend(f"{path.name}: {error}" for error in theory_pair_errors(text))
        if text.count("**本章从这里开始：**") != 1:
            failures.append(f"{path.name}: missing or duplicate opening")
        if text.count("### 本章累计任务：") != 1:
            failures.append(f"{path.name}: missing or duplicate cumulative task")
        if text.count("<details>") != 1 or text.count("</details>") != 1:
            failures.append(f"{path.name}: missing or duplicate self-check")
        failures.extend(f"{path.name}: {error}" for error in details_boundary_errors(text))
        if len(re.findall(r"^#### 案例推进：", text, re.M)) < 3:
            failures.append(f"{path.name}: incomplete worked learning sequence")
        numbers = re.findall(r"^### (\d+\.\d+) ", text, re.M)
        if len(numbers) != len(set(numbers)):
            failures.append(f"{path.name}: duplicate subsection number")
        basic_numbers = [int(value) for value in re.findall(r"^### 2\.(\d+) ", text, re.M)]
        if basic_numbers != list(range(1, len(basic_numbers) + 1)):
            failures.append(f"{path.name}: basic subsections must be continuous and ordered")
        labs.extend(re.findall(r"^### (L\d{2})：", text, re.M))
        basics = re.search(r"## 2\. 基础知识讲解\n(.*?)(?=## 3\.)", text, re.S)
        code_text = expand_theory_references(text, ROOT)
        for index, code in enumerate(re.findall(r"```python\n(.*?)```", code_text, re.S), 1):
            python_blocks += 1
            label = f"{path.name}:block-{index}"
            try:
                tree = ast.parse(code, filename=label)
            except SyntaxError as exc:
                failures.append(f"{label}: {exc}")
                continue
            marker = re.search(r"# (?:experiment|book-example|study-example|theory-example|framework-example|pytest-example): ([A-Z]\d{2}[A-Z]?)", code)
            if marker:
                identifier = marker.group(1)
                identifiers.append(identifier)
                label = f"{path.name}:{identifier}"
            else:
                identifier = ""
            if "# framework-example:" in code:
                frameworks += 1
            elif "# pytest-example:" in code:
                pytest_examples.append((label, code))
            elif identifier or (basics and code in basics.group(1)):
                runnable.append((label, code))
            else:
                frameworks += 1
            # Early language chapters must not depend on function/class definitions.
            if int(path.name[:2]) <= 3 and any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)) for node in ast.walk(tree)):
                failures.append(f"{label}: function/class used before the function chapter")
            chapter_number = int(path.name[:2])
            if chapter_number < 5 and any(isinstance(node, (ast.Try, ast.TryStar, ast.Raise, ast.With, ast.AsyncWith)) for node in ast.walk(tree)):
                failures.append(f"{label}: exception/context syntax used before chapter 5")
            if chapter_number < 6 and any(isinstance(node, ast.ClassDef) for node in ast.walk(tree)):
                failures.append(f"{label}: class definition used before chapter 6")
            if chapter_number < 11 and any(isinstance(node, (ast.AsyncFunctionDef, ast.Await, ast.AsyncFor, ast.AsyncWith)) for node in ast.walk(tree)):
                failures.append(f"{label}: asynchronous syntax used before chapter 11")
        for code in re.findall(r"```json\n(.*?)```", text, re.S):
            json_blocks += 1
            try:
                json.loads(code)
            except ValueError as exc:
                failures.append(f"{path.name}: JSON {exc}")
    markdown_files = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md")),
                      *sorted((ROOT / "practice").rglob("*.md")),
                      *sorted((ROOT / "tests").rglob("*.md"))]
    for path in markdown_files:
        prose = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        prose = re.sub(r"`[^`\n]*`", "", prose)
        for target in re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", prose):
            if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
                continue
            file_name, _, fragment = unquote(target).partition("#")
            destination = (path.parent / file_name).resolve() if file_name else path
            links += 1
            if not destination.exists():
                failures.append(f"{path.name}: missing {target}")
            elif fragment and destination.suffix == ".md":
                anchor_links += 1
                if fragment not in anchors(destination.read_text(encoding="utf-8")):
                    failures.append(f"{path.name}: missing anchor {target}")
    if len(chapters) != 30:
        failures.append("expected 30 chapters")
    for prefix, expected in [("E", {f"E{i:02d}" for i in range(1, 25)}),
                             ("B", {f"B{i:02d}" for i in range(1, 13)} | {"B18", "B20", "B21", "B26"})]:
        if {key for key in identifiers if key.startswith(prefix)} != expected:
            failures.append(f"{prefix} examples incomplete")
    if sorted(labs) != [f"L{i:02d}" for i in range(1, 25)]:
        failures.append("L01-L24 missing or duplicated")
    if len(identifiers) != len(set(identifiers)):
        failures.append("duplicate code identifier")
    passed = pytest_passed = 0
    if not static_only and not failures:
        with TemporaryDirectory(prefix="textbook-check-", ignore_cleanup_errors=True) as directory:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT) + (
                os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            for label, code in runnable:
                try:
                    # S25C 跨进程导入 LangGraph/SQLite checkpointer，冷启动可能超过普通示例的 20 秒。
                    timeout = 60 if label.endswith(":S25C") else 20
                    result = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=directory,
                                            capture_output=True, text=True, encoding="utf-8", timeout=timeout,
                                            env=env)
                    if result.returncode:
                        failures.append(f"{label}: {result.stderr[-1400:]}")
                    else:
                        passed += 1
                except subprocess.TimeoutExpired:
                    failures.append(f"{label}: timeout")
            for index, (label, code) in enumerate(pytest_examples):
                test_file = Path(directory) / f"test_textbook_{index}.py"
                test_file.write_text(code, encoding="utf-8")
                result = subprocess.run([sys.executable, "-m", "pytest", str(test_file), "-q"], cwd=directory,
                                        capture_output=True, text=True, encoding="utf-8", timeout=30)
                if result.returncode:
                    failures.append(f"{label}: {result.stdout[-1000:]} {result.stderr[-1000:]}")
                else:
                    match = re.search(r"(\d+) passed", result.stdout)
                    pytest_passed += int(match.group(1)) if match else 0
    return {
        "python": sys.version.split()[0], "chapters":len(chapters), "python_blocks":python_blocks,
        "json_blocks":json_blocks, "local_links":links, "anchor_links":anchor_links,
        "offline_examples":len(runnable), "offline_passed":passed,
        "pytest_example_files":len(pytest_examples), "pytest_cases_passed":pytest_passed,
        "framework_syntax_only":frameworks, "static_only":static_only,
        "example_sha256":hashlib.sha256("\n".join(label+code for label,code in runnable+pytest_examples).encode()).hexdigest(),
        "failures":failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static-only", action="store_true")
    args = parser.parse_args()
    report = verify(args.static_only)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(report["failures"])


if __name__ == "__main__":
    raise SystemExit(main())
