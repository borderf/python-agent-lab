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
            assert re.search(r"<summary>独立练习</summary>|\*\*(阶段验收|独立交付)\*\*", main), entry
            assert main.count("<details") == main.count("</details>"), entry
    assert re.findall(r"^\| \[.*?\]\(([^)]+\.md)\) \|", catalog, re.MULTILINE) == paths


def test_numbers_and_strings(capsys):
    arithmetic, conversion = examples("实作-数字与文字")
    run_example(arithmetic, {})
    assert capsys.readouterr().out.splitlines() == ["6", "33"]
    run_example(conversion, {"input": lambda _: "3"})
    assert capsys.readouterr().out.strip() == "4"
    with pytest.raises(ValueError):
        run_example(conversion, {"input": lambda _: "abc"})
    for snippet in examples("实作-字符串与切片"):
        run_example(snippet, {})
    assert capsys.readouterr().out.splitlines() == [
        "n", "txt", "notes", "['notes.backup', 'html']", "html"
    ]


def test_loops_and_collections():
    ns = {}
    run_example(examples("实作-循环与累计")[1], ns)
    run_example(examples("实作-列表与记录")[0], ns)
    assert ns["squares"] == [1, 4, 9]
    assert ns["total"] == sum(ns["squares"])
    run_example(examples("W02-数据结构")[0], ns)
    assert ns["counts"] == {"b": 1, "a": 3, "n": 2}


def test_read_numbers_lesson(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    raw, checked = examples("实作-文件与报错")
    numbers = tmp_path / "numbers.txt"
    numbers.write_text("10\nabc\n30\n", encoding="utf8")
    with pytest.raises(ValueError):
        run_example(raw, {})
    assert capsys.readouterr().out == "10\n"
    run_example(checked, {})
    assert capsys.readouterr().out.splitlines() == ["10", "请检查第 2 行", "30"]
    numbers.write_text("10\n20\n\n", encoding="utf8")
    run_example(checked, {})
    assert capsys.readouterr().out.splitlines() == ["10", "20", "请检查第 3 行"]


def test_zero_and_missing_scores(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    run_example(examples("W01-SQL")[0], {})
    assert capsys.readouterr().out.strip() == "[('A', 80), ('B', 0), ('C', None)]"
    save, read = examples("进阶08-标准库")
    run_example(save, {})
    run_example(read, {})
    assert capsys.readouterr().out.strip() == "(0,)"


def test_classifier_and_model_lessons():
    ns = {}
    run_example(examples("实作-问题分类器")[1], ns)
    for _ in range(2):
        assert [ns["route"](q) for q in ("听音乐", "看电影", "音乐电影", "")] == [
            "音乐", "电影", "不确定", "不确定"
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
        for q, team in [("看电影", "电影"), ("你好", "不确定")]:
            assert client.get("/route", params={"q": q}).json() == {"team": team}
        assert client.get("/route", params={"q": "  "}).status_code == 422
