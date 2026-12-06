"""Merged explanations survive upstream refreshes and retain verifiable examples."""

from pathlib import Path
import re

import pytest

from scripts.course_content import (
    SUPPLEMENT, expand_theory_references, heading_sections, preserve_supplements, read_lesson,
)

ROOT = Path(__file__).resolve().parents[1]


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


def test_headings_inside_code_are_not_course_sections():
    fence = chr(96) * 3
    source = f"## Real\n\n{fence}md\n## Example\n{fence}\n\n## Next\n"
    assert [title for title, *_ in heading_sections(source, 2)] == ["Real", "Next"]


def test_textbook_verification_expands_the_moved_code_without_copying_it():
    chapter = next((ROOT / "docs/python-book").glob("04-*.md"))
    text = read_lesson(chapter, ROOT)
    expanded = expand_theory_references(text, ROOT)
    assert "# theory-example: P04C" not in text
    assert "# theory-example: P04C" in expanded
    assert len(re.findall(r"### 3\.", expanded)) == len(re.findall(r"### 3\.", text))
