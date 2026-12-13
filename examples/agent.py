"""A bounded, read-only decision loop for lesson 33."""
from tempfile import TemporaryDirectory
from pathlib import Path

from weekend import store


def decide(observations):
    if "events" not in observations:
        return "list_events"
    if "matches" not in observations:
        return "filter_free_inside"
    return "finish"


def run(path, policy=decide, limit=3):
    seen = {}
    trace = []
    for _ in range(limit):
        action = policy(seen)
        trace.append(action)
        if action == "list_events" and "events" not in seen:
            seen["events"] = store.events(path, "")
        elif action == "filter_free_inside" and "events" in seen and "matches" not in seen:
            seen["matches"] = [r["title"] for r in seen["events"]
                               if r["indoors"] and r["price"] == 0 and r["seats"] > 0]
        elif action == "finish" and "matches" in seen:
            return trace, "、".join(seen["matches"]) or "没有符合条件的余位。"
        else:
            return trace, "动作无效，已停止。"
    return trace, "已达到步数上限。"


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        path = Path(folder) / "lab.db"
        store.prepare(path)
        print(run(path))
        print(run(path, limit=1))
        print(run(path, policy=lambda seen: "book"))
