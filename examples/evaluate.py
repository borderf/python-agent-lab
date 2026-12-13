from weekend.assistant import answer
from weekend.store import events, prepare
from pathlib import Path
from tempfile import TemporaryDirectory

CASES = [
    ("观鸟下雨怎么办", "F1"),
    ("蓝晒提供材料吗", "F2"),
    ("速写带画笔吗", "F3"),
    ("如何退订", "F4"),
    ("有停车场吗", None),
    ("蓝晒可以停车吗", None),
    ("蓝晒工作坊有名额吗", "blue"),
    ("还有位置吗", None),
]


def report(rows, model="", *, improved=False):
    matched = 0
    for text, expected in CASES:
        reply = answer(text, rows, model, improved=improved)
        actual = reply.get("source")
        passed = actual == expected
        matched += passed
        print("OK" if passed else "X", text, "期望", expected, "得到", actual, reply["mode"])
    return matched


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder) / "demo.db"
        prepare(path)
        for improved in [False, True]:
            print("修订版" if improved else "基线版")
            score = report(events(path, ""), improved=improved)
            print("来源相符", score, "/", len(CASES))
