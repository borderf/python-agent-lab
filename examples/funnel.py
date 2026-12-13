"""Synthetic sessions only, in chronological order."""
TRACES = [
    ["view", "filter", "reserve", "reserve"],
    ["view", "filter", "ask"],
    ["view", "reserve"],
    ["view", "filter", "full"],
    ["view", "filter", "reserve", "cancel"],
    ["view", "filter", "reserve"],
    ["view", "filter", "error"],
    ["view"],
]


def reached(trace, steps):
    cursor = iter(trace)
    return all(step in cursor for step in steps)


def summarize(traces):
    path = ["view", "filter", "reserve"]
    counts = [sum(reached(t, path[:i]) for t in traces) for i in range(1, 4)]
    return counts


if __name__ == "__main__":
    counts = summarize(TRACES)
    print("访问、筛选、筛选后成功", counts)
    print("所有报名成功会话", sum("reserve" in t for t in TRACES))
    print("报名后取消的会话", sum(reached(t, ["reserve", "cancel"]) for t in TRACES))
