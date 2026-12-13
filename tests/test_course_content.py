"""Merged explanations survive upstream refreshes and retain verifiable examples."""

import ast
import json
import re
import runpy
from pathlib import Path

import pytest

from scripts.course_content import (
    REFERENCE,
    SUPPLEMENT,
    expand_theory_references,
    heading_sections,
    preserve_supplements,
    read_lesson,
)

ROOT = Path(__file__).resolve().parents[1]


def test_lessons_match_the_catalog_and_keep_exercises_visible():
    course = ROOT / "docs/karovia-roadmap"
    catalog = (course / "index.md").read_text(encoding="utf-8")
    stages = json.loads((ROOT / ".vitepress/curriculum.json").read_text(encoding="utf-8"))
    for stage in stages:
        for entry in stage["steps"] + stage["extensions"]:
            path = course / entry["path"]
            page = path.read_text(encoding="utf-8")
            assert page.startswith("---\ncourseOwned: true\n"), path
            reference = REFERENCE.search(page)
            assert page.count('class="course-reference"') == int(reference is not None), path
            main, boundary, rest = page.partition("<!-- /course-reading -->")
            assert boundary and 'class="course-practice"' not in main, path
            assert entry["path"] in catalog and f'### {entry["question"]}\n' in main, path
            if "day" in entry:
                assert entry["topics"] in catalog, path
            if stage.get("series"):
                assert not reference and "<!-- course-material -->" in rest, path
            assert main.index("**试一试**") < main.index('class="course-answer"'), path
            assert "**机制推导**" not in rest, path
            for code in re.findall(r"^```python\n(.*?)^```", main, re.MULTILINE | re.DOTALL):
                ast.parse(code, filename=str(path))


def test_refresh_preserves_the_short_lesson_above_the_folded_reference():
    path = next((ROOT / "docs/karovia-roadmap/01-Python-从零到源码").glob("W01-*.md"))
    existing = path.read_text(encoding="utf-8")
    reference = REFERENCE.search(existing)
    imported = "# W01\n\n" + SUPPLEMENT.sub("", reference[1])
    imported = imported.replace("## 3. 变量和赋值", "## 3. 变量：贴标签的盒子 📦")
    refreshed = preserve_supplements(imported, existing)
    twice = preserve_supplements(refreshed, refreshed)
    assert twice.count('class="course-reference"') == twice.count('class="course-answer"') == 1
    assert twice.count("## 3. 变量和赋值") == 1
    assert twice.index("**试一试**") < twice.index("<!-- course-material -->") < twice.index("## 3. 变量和赋值")
    assert existing.split("<!-- /course-reading -->")[0].split("<!-- course-reading -->")[1] in twice


def test_import_refresh_preserves_each_integrated_section_once():
    count = 0
    for path in (ROOT / "docs/karovia-roadmap").rglob("W*.md"):
        existing = path.read_text(encoding="utf-8")
        blocks = list(SUPPLEMENT.finditer(existing))
        if not blocks:
            continue
        imported = SUPPLEMENT.sub("", existing)
        refreshed = preserve_supplements(imported, existing)
        for block in blocks:
            assert refreshed.count(block[0].strip()) == 1, path
        assert len(SUPPLEMENT.findall(refreshed)) == len(blocks), path
        count += len(blocks)
    assert count >= 219


def test_changed_upstream_heading_reports_the_unmatched_material():
    old = "## A\n\n<!-- course-supplement: A -->\nKeep this\n<!-- /course-supplement -->\n"
    with pytest.raises(ValueError, match="A"):
        preserve_supplements("## Changed\n\nNew source\n", old)


def test_refresh_keeps_cases_after_all_basics_without_duplicating_guidance():
    imported = "# Lesson\n\n## First\n\nUsage\n\n## Second\n\nMore usage\n"
    existing = """# Lesson

<!-- course-reading -->
Read the prerequisites first.
<!-- /course-reading -->

## First

<!-- course-supplement: First -->
Local mechanism.
<!-- /course-supplement -->

## Second

<!-- course-capstones -->
## Integrated case
All the basic concepts are available now.
<!-- /course-capstones -->

<!-- course-recap -->
What the learner should be able to explain.
<!-- /course-recap -->
"""
    once = preserve_supplements(imported, existing)
    twice = preserve_supplements(once, once)
    for name in ("reading", "capstones", "recap"):
        assert twice.count(f"<!-- course-{name} -->") == 1
    assert twice.index("## Second") < twice.index("## Integrated case")
    assert twice.index("## Integrated case") < twice.index("<!-- course-recap -->")
    assert "Local mechanism." in twice
    assert twice.count("Local mechanism.") == 1


def test_headings_inside_code_are_not_course_sections():
    fence = chr(96) * 3
    source = f"## Real\n\n{fence}md\n## Example\n{fence}\n\n## Next\n"
    assert [title for title, *_ in heading_sections(source, 2)] == ["Real", "Next"]
    readme = f"{fence}`markdown\n{source}{fence}`\n\n## Actual lesson\n"
    assert [title for title, *_ in heading_sections(readme, 2)] == ["Actual lesson"]


def test_textbook_verification_expands_the_moved_code_without_copying_it():
    chapter = next((ROOT / "docs/python-book").glob("04-*.md"))
    text = read_lesson(chapter, ROOT)
    expanded = expand_theory_references(text, ROOT)
    assert "# theory-example: P04C" not in text
    assert "# theory-example: P04C" in expanded
    assert len(re.findall(r"### 3\.", expanded)) == len(re.findall(r"### 3\.", text))


def test_import_skips_rewritten_lessons_at_original_paths(tmp_path, monkeypatch):
    scripts = ROOT / "scripts"
    monkeypatch.syspath_prepend(str(scripts))
    importer = runpy.run_path(str(scripts / "import_karovia_roadmap.py"))
    source = tmp_path / importer["VAULT"]
    target = tmp_path / "site"
    lesson = Path("01-Python-从零到源码/W01-语法基础.md")
    for folder in (source, target):
        (folder / lesson.parent).mkdir(parents=True)
    (source / "README.md").write_text("# Index\n", encoding="utf8")
    (source / lesson).write_text("# Old weekly plan\n", encoding="utf8")
    authored = (ROOT / "docs/karovia-roadmap" / lesson).read_text(encoding="utf8")
    (target / lesson).write_text(authored, encoding="utf8")
    refresh = importer["import_roadmap"]
    monkeypatch.setitem(refresh.__globals__, "DESTINATION", target)
    refresh(tmp_path, "a" * 40)
    assert (target / lesson).read_text(encoding="utf8") == authored
    assert (target / "README.md").read_text(encoding="utf8").startswith("# Index")
