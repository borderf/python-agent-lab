"""Preserve authored course additions when refreshing imported lessons."""

import re
import json
from pathlib import Path

SUPPLEMENT = re.compile(
    r"(?ms)^<!-- course-supplement: (.+?) -->\n(.*?)^<!-- /course-supplement -->\n?"
)
THEORY = re.compile(
    r"(?ms)^<!-- theory-begin: ([\w-]+) -->\n(.*?)^<!-- theory-end -->"
)


def lesson_location(path, root):
    manifest = root / ".vitepress/lesson-locations.json"
    if not manifest.is_file():
        return None
    relative = path.resolve().relative_to(root.resolve()).as_posix()
    return next((item for item in json.loads(manifest.read_text(encoding="utf-8"))
                 if item["old"] == relative), None)


def read_lesson(path, root):
    """Read canonical teaching content through an older chapter path."""
    location = lesson_location(path, root)
    if location is None:
        return path.read_text(encoding="utf-8")
    source = (root / location["source"]).read_text(encoding="utf-8")
    if location.get("id"):
        identifier = re.escape(location["id"])
        match = re.search(r"(?ms)^<!-- lesson-begin: " + identifier +
                          r" -->\n(.*?)^<!-- lesson-end -->", source)
        if match is None:
            raise ValueError(f"Missing integrated lesson {location['id']}")
        prefix = re.escape(location["prefix"]) + r" · "
        body = re.sub(r"(?m)^(#{4,6}) " + prefix,
                      lambda m: m[1][2:] + " ", match[1])
        return "# " + location["title"] + "\n\n" + body.lstrip()
    return re.sub(r"\A---\n.*?\n---\n", "", source, count=1, flags=re.S).lstrip()


def heading_sections(text, level):
    """Return heading text and section bounds, ignoring fenced examples."""
    matches = []
    offset = 0
    fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^\s{0,3}(" + chr(96) + r"{3,}|~{3,})", line)
        if marker:
            symbol = marker[1][0]
            if fence is None:
                fence = symbol
            elif fence == symbol:
                fence = None
        elif fence is None:
            match = re.match(r"^(#{1,6}) (.+?)\s*$", line)
            if match:
                matches.append((len(match[1]), match[2], offset, offset + len(line)))
        offset += len(line)
    sections = []
    for index, (depth, title, start, body_start) in enumerate(matches):
        if depth != level:
            continue
        end = next((s for d, _, s, _ in matches[index + 1:] if d <= level), len(text))
        sections.append((title, start, body_start, end))
    return sections


def preserve_supplements(imported, existing):
    # Reading guidance and complete case studies live outside individual sections.
    # Keep them distinct so a refresh cannot reinsert a case midway through a lesson.
    extras = {}
    for name in ("reading", "recap", "capstones"):
        pattern = re.compile(r"(?ms)^<!-- course-" + name + r" -->\n.*?^<!-- /course-" + name + r" -->\n?")
        found = pattern.findall(existing)
        if len(found) > 1:
            raise ValueError(f"Duplicate course {name} block")
        extras[name] = found[0].rstrip() if found else ""
        imported = pattern.sub("", imported)
    blocks = {match[1]: match[0].rstrip() for match in SUPPLEMENT.finditer(existing)}
    imported = SUPPLEMENT.sub("", imported)
    sections = heading_sections(imported, 2)
    titles = {title for title, _, _, _ in sections}
    missing = blocks.keys() - titles
    if missing:
        raise ValueError("Imported headings changed; reconcile course additions for " + ", ".join(sorted(missing)))
    result = imported
    for title, _, _, end in reversed(sections):
        if title in blocks:
            result = result[:end].rstrip() + "\n\n" + blocks[title] + "\n\n" + result[end:]
    if extras["reading"]:
        heading = re.search(r"(?m)^# .+\n", result)
        if heading is None:
            raise ValueError("A course reading guide needs a page heading")
        result = result[:heading.end()] + "\n" + extras["reading"] + "\n\n" + result[heading.end():].lstrip()
    for name in ("capstones", "recap"):
        if extras[name]:
            result = result.rstrip() + "\n\n" + extras[name] + "\n"
    return result


def expand_theory_references(text, root):
    """Read each moved theory block for verification at its original chapter position."""
    pattern = re.compile(r"<!-- theory-source: (docs/[^#\n]+)#([\w-]+) -->")
    result = text
    for match in reversed(list(pattern.finditer(text))):
        source = (root / match[1]).resolve()
        if not source.is_relative_to(root.resolve()):
            raise ValueError("Theory source leaves repository")
        blocks = {item[1]: item[2] for item in THEORY.finditer(source.read_text(encoding="utf-8"))}
        if match[2] not in blocks:
            raise ValueError(f"Missing merged theory block {match[0]}")
        # The reference owns the remainder of this subsection.
        boundary = re.search(r"(?m)^### |^## ", text[match.end():])
        end = match.end() + boundary.start() if boundary else len(text)
        result = result[:match.start()] + blocks[match[2]].rstrip() + "\n\n" + result[end:]
    return result
