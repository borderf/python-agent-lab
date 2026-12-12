"""Check generated site destinations and heading anchors before publication."""
import json
import posixpath
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1] / ".vitepress" / "dist"
BASE = "/python-agent-lab/"


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.links = []
        self.lesson_links = []
        self._in_lesson_nav = False
        self.h2 = []
        self.h4 = []
        self._in_h4 = False
        self._h4_parts = []
        self._in_h2 = False
        self._h2_parts = []
        self._vp_doc_depth = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "div":
            if self._vp_doc_depth:
                self._vp_doc_depth += 1
            elif "vp-doc" in attributes.get("class", "").split():
                self._vp_doc_depth = 1
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "nav":
            self._in_lesson_nav = "reading-next" in attributes.get("class", "").split()
        if tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
            if self._in_lesson_nav:
                self.lesson_links.append(unquote(attributes["href"]))
        if tag == "h2" and self._vp_doc_depth:
            self._in_h2 = True
            self._h2_parts = []
        if tag == "h4" and self._vp_doc_depth:
            self._in_h4 = True
            self._h4_parts = []

    def handle_data(self, data):
        if self._in_h2:
            self._h2_parts.append(data)
        if self._in_h4:
            self._h4_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "nav":
            self._in_lesson_nav = False
        if tag == "h2" and self._in_h2:
            self.h2.append("".join(self._h2_parts).strip())
            self._in_h2 = False
        if tag == "h4" and self._in_h4:
            self.h4.append("".join(self._h4_parts).strip())
            self._in_h4 = False
        if tag == "div" and self._vp_doc_depth:
            self._vp_doc_depth -= 1


def verify(root=ROOT, base=BASE):
    root = root.resolve()
    pages = {file.resolve(): Page(file.read_text(encoding="utf-8")) for file in root.rglob("*.html")}
    failures = []
    count = 0
    chapter_sections_checked = 0
    if not pages:
        failures.append("No built HTML pages; run npm run docs:build first")
    manifest = Path(__file__).resolve().parents[1] / ".vitepress/lesson-locations.json"
    for lesson in json.loads(manifest.read_text(encoding="utf-8")):
        if not re.fullmatch(r"docs/(?:python-book|typescript-book|ai-foundations|architecture-book|product-founder-book)/(?!00-)\d{2}-[^/]+\.md", lesson["old"]):
            continue
        canonical = root / re.sub(r"\.md$", ".html", lesson["source"])
        chapter_sections_checked += 1
        if canonical not in pages:
            failures.append(f"Missing canonical chapter: {lesson['source']}")
            continue
        page = pages[canonical]
        sections = [heading for heading in page.h4 if heading.startswith(lesson["prefix"] + " · ")] if lesson["id"] else page.h2
        if len(sections) != 8:
            failures.append(f"{lesson['old']}: expected 8 canonical rendered sections, found {len(sections)}")
    curriculum = json.loads(manifest.with_name("curriculum.json").read_text(encoding="utf-8"))
    route = ["docs/karovia-roadmap/" + entry["path"].removesuffix(".md") + ".html"
             for stage in curriculum if not stage["optional"] for entry in stage["steps"]]
    for index, source in enumerate(route):
        neighbors = [base + route[i] for i in (index - 1, index + 1) if 0 <= i < len(route)]
        lesson_page = pages.get(root / source)
        if lesson_page is None or lesson_page.lesson_links != neighbors:
            failures.append(f"{source}: missing or incorrect previous/next lesson links")

    # The sidebar repeats the same destinations on every page.
    destinations = {}
    for file, page in pages.items():
        for href in page.links:
            target = urlsplit(href)
            if target.scheme or target.netloc:
                continue
            path = unquote(target.path)
            if path.startswith("/"):
                if not path.startswith(base):
                    failures.append(f"{file.relative_to(root)}: outside site base: {href}")
                    continue
                relative = path[len(base):]
            else:
                parent = file.parent.relative_to(root).as_posix()
                relative = posixpath.join(parent, path) if path else file.relative_to(root).as_posix()
            if relative not in destinations:
                destinations[relative] = (root / relative).resolve()
            destination = destinations[relative]
            if not destination.is_relative_to(root):
                failures.append(f"{file.relative_to(root)}: outside build: {href}")
                continue
            if destination not in pages and destination.is_dir():
                destination /= "index.html"
            if destination not in pages and not destination.is_file():
                failures.append(f"{file.relative_to(root)}: missing destination: {href}")
                continue
            count += 1
            fragment = unquote(target.fragment)
            if fragment and destination in pages and fragment not in pages[destination].ids:
                failures.append(f"{file.relative_to(root)}: missing anchor: {href}")
    return {"pages": len(pages), "lessons_checked": len(route), "chapter_sections_checked": chapter_sections_checked,
            "internal_links": count, "failures": failures}


if __name__ == "__main__":
    result = verify()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(bool(result["failures"]))
