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
    arithmetic, variables, conversion, progress = examples("实作-数字与文字")
    run_example(arithmetic, {})
    assert capsys.readouterr().out.splitlines() == ["6", "33"]
    run_example(variables, {})
    assert capsys.readouterr().out.splitlines() == ["<class 'int'> <class 'str'>", "6 33"]
    run_example(progress, {})
    assert capsys.readouterr().out.strip() == "还剩 102 页，已读 15.0%"
    run_example(conversion, {"input": lambda _: "3"})
    assert capsys.readouterr().out.strip() == "4"
    with pytest.raises(ValueError):
        run_example(conversion, {"input": lambda _: "abc"})
    for snippet in examples("实作-字符串与切片"):
        run_example(snippet, {})
    assert capsys.readouterr().out.splitlines() == [
        "n", "txt", "notes", "['notes.backup', 'html']", "html", "notes.txt", "说明.txt"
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
    raw, checked, totals = examples("实作-文件与报错")
    numbers = tmp_path / "numbers.txt"
    numbers.write_text("10\nabc\n30\n", encoding="utf8")
    with pytest.raises(ValueError):
        run_example(raw, {})
    assert capsys.readouterr().out == "10\n"
    run_example(totals, {})
    assert capsys.readouterr().out.strip() == "(40, [2])"
    run_example(checked, {})
    assert capsys.readouterr().out.splitlines() == ["10", "请检查第 2 行", "30"]
    numbers.write_text("10\n20\n\n", encoding="utf8")
    run_example(checked, {})
    assert capsys.readouterr().out.splitlines() == ["10", "20", "请检查第 3 行"]


def test_zero_and_missing_scores(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    run_example(examples("W01-SQL")[0], {})
    assert capsys.readouterr().out.strip() == "[('A', 80), ('B', 0), ('C', None)]"
    save, read, rollback = examples("进阶08-标准库")
    run_example(rollback, {})
    assert capsys.readouterr().out.splitlines() == ["同一个学号出现了两次", "[]"]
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


def run_topic(name):
    snippets = examples(f"专题-{name}")
    assert snippets, name
    ns = {"input": lambda prompt: "小林"}
    run_example("\n".join(snippets), ns)
    return ns


@pytest.mark.parametrize(("name", "expected"), [
    ("第一个程序", "你好，小林"),
    ("表达式与运算符", "01:01:12"),
    ("分支循环实战", "0 3021"),
    ("元组与拆包", "85.67"),
    ("集合与去重", "['小林', '小周', '小陈']"),
    ("作用域和参数", "['星空']"),
    ("类的组合与继承", "[1, 2, 2, 2]"),
    ("样本与评估", "4 / 5"),
    ("词元与嵌入", "[1, 3]"),
    ("SQL单表查询", "[(0, 1, 56.0), (1, 2, 86.0)]"),
])
def test_topic_output(name, expected, capsys):
    run_topic(name)
    assert expected in capsys.readouterr().out.splitlines()


def test_reading_log_examples(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    ns = run_topic("函数应用实战")
    assert ns["runs"] == [3, 1, 4]
    assert ns["longest_run"]("") == 0
    assert ns["summary"]([]) is None
    assert ns["summary"]([0]) == (0, 0, 0.0)
    run_topic("JSON读写")
    record, = json.loads((tmp_path / "reading.json").read_text(encoding="utf8"))
    assert ns["longest_run"](record["days"]) == 3
    csv_text, = examples("专题-CSV与统计", "text")
    (tmp_path / "reading.csv").write_text(csv_text, encoding="utf8")
    run_topic("CSV与统计")
    assert capsys.readouterr().out.splitlines()[-3:] == ["小林 5 晨读,晚读", "小周 3 周末休息", "4.0"]


def test_from_features_to_unseen_sentences():
    linear = run_topic("向量与矩阵")
    assert linear["scores"]([2, 1]) == [3, 0]
    with pytest.raises(ValueError):
        linear["scores"]([1])
    model = run_topic("训练分类器")
    assert model["weights"][0] > 0 > model["weights"][1]
    assert {x for x, _ in model["train"]}.isdisjoint(x for x, _ in model["check"])
    assert model["correct"] == 3
    assert model["predict"](model["features"]("听音乐")) == 0.5


def test_tool_loop_stops_with_trace():
    run = run_topic("工具循环实战")["run"]
    answer, trace = run("B1")
    assert answer == "小林"
    assert [item[0] for item in trace] == ["book", "author"]
    assert run("B2")[0] == "资料不足"
    assert run("B1", limit=1) == ("次数用完", trace[:1])


def test_question_api_topic(capsys):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    ns = run_topic("问答接口实战")
    assert "401" in capsys.readouterr().out.splitlines()
    with ns["TestClient"](ns["app"]) as client:
        reply = client.post("/api/questions", headers=ns["headers"],
                            json={"question": "年假", "as_of": "2026-07-01"})
        assert reply.status_code == 200
        assert reply.json()["needs_review"]
        assert reply.json()["citations"] == []


@pytest.mark.parametrize(("anchor", "expected"), [
    ("float", ["0.30000000000000004", "False", "True", "0.3 0.30000000000000004"]),
    ("lookup", ["4 6", "40 780", "400 79800"]),
    ("gradient", ["1 -0.2", "0 0.8"]),
])
def test_principle_examples(anchor, expected, capsys):
    page = (BOOK / "原理选读.md").read_text(encoding="utf8")
    section = page.split(f'<a id="{anchor}"></a>')[1].split('<a id=')[0]
    run_example(section.split("```python\n")[1].split("```")[0], {})
    assert capsys.readouterr().out.splitlines() == expected
