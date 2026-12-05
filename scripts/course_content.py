"""Preserve authored course additions when refreshing imported lessons."""

import re

SUPPLEMENT = re.compile(
    r"(?ms)^<!-- course-supplement: (.+?) -->\n(.*?)^<!-- /course-supplement -->\n?"
)
THEORY = re.compile(
    r"(?ms)^<!-- theory-begin: ([\w-]+) -->\n(.*?)^<!-- theory-end -->"
)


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
    blocks = {match[1]: match[0].rstrip() for match in SUPPLEMENT.finditer(existing)}
    if not blocks:
        return imported
    sections = heading_sections(imported, 2)
    titles = {title for title, _, _, _ in sections}
    missing = blocks.keys() - titles
    if missing:
        raise ValueError("Imported headings changed; reconcile course additions for " + ", ".join(sorted(missing)))
    result = imported
    for title, _, _, end in reversed(sections):
        if title in blocks:
            result = result[:end].rstrip() + "\n\n" + blocks[title] + "\n\n" + result[end:]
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
