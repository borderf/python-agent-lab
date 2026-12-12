"""Check that the short lessons work together as printed."""
import json
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "docs/karovia-roadmap"
STAGES = json.loads((ROOT / ".vitepress/curriculum.json").read_text(encoding="utf8"))


def examples(name, lang="python"):
    path, = BOOK.glob(f"*/{name}*.md")
    lesson = path.read_text(encoding="utf8").split("<!-- /course-reading -->")[0]
    return re.findall(rf"^```{lang}\n(.*?)^```", lesson, re.MULTILINE | re.DOTALL)


def run_example(source, namespace):
    # Exercise the checked-in lesson itself, including shared state between cells.
    exec(source, namespace)  # noqa: S102


def test_lesson_order_and_practice():
    catalog = (BOOK / "index.md").read_text(encoding="utf8")
    paths = []
    for stage in STAGES:
        previous = stage["prerequisite"]
        for entry in stage["steps"]:
            paths.append(entry["path"])
            assert entry["prerequisite"] == previous
            previous = entry["result"]
            lesson = (BOOK / entry["path"]).read_text(encoding="utf8")
            main = lesson.split("<!-- /course-reading -->")[0]
            assert re.search(r"\*\*(独立练习|阶段验收|独立交付)\*\*", main), entry
    assert re.findall(r"^\| \[.*?\]\(([^)]+\.md)\) \|", catalog, re.MULTILINE) == paths


def test_classifier_and_model_lessons():
    ns = {}
    run_example(examples("实作-问题分类器")[1], ns)
    for _ in range(2):
        assert [ns["route"](q) for q in ("运费多少", "退款进度", "运费退款", "")] == [
            "物流", "售后", "转人工", "转人工"
        ]
        ns["examples"].reverse()
    run_example(examples("基础-向量")[0], ns)
    assert ns["cosine"]([1, 0], [1, 1]) == pytest.approx(2 ** -0.5)
    assert ns["cosine"]([1, 0], [0, 0]) is None
    run_example(examples("基础-概率")[0], ns)
    assert ns["probabilities"]([2, 1]) == pytest.approx(ns["probabilities"]([12, 11]))
    run_example("\n".join(examples("基础-从误差")), ns)
    assert ns["loss"](ns["w"]) < ns["loss"](0)
    assert ns["prob"](ns["w"], 0) == 0.5


def test_first_web_app(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    module = ModuleType("router_demo")
    run_example(examples("实作-问题分类器")[1], vars(module))
    monkeypatch.setitem(sys.modules, module.__name__, module)
    html, = examples("实作-问题分流网页", "html")
    (tmp_path / "index.html").write_text(html, encoding="utf8", newline="\n")
    ns = {"__file__": str(tmp_path / "main.py"), "__name__": "main"}
    run_example(examples("实作-问题分流网页")[0], ns)
    with TestClient(ns["app"]) as client:
        assert client.get("/").text == html
        for q, team in [("退款进度", "售后"), ("地址", "转人工")]:
            assert client.get("/route", params={"q": q}).json() == {"team": team}
        assert client.get("/route", params={"q": "  "}).status_code == 422
