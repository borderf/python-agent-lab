"""A tiny logistic regression experiment. Python standard library only."""
from math import exp, log

TRAIN = [("报名", 1), ("报名还有名额吗", 1), ("还剩名额吗", 1),
         ("铅笔自带吗", 0), ("如何准备材料", 0), ("下雨怎么办", 0)]
TEST = [("报名要排队吗", 1), ("名额没了吗", 1), ("纸张有吗", 0), ("还有位置吗", 1)]


def features(text):
    return [int("报名" in text), int("名额" in text), 1]


def probability(x, weights):
    score = sum(a * b for a, b in zip(x, weights, strict=True))
    return 1 / (1 + exp(-score))


def train(rounds=80, rate=0.8):
    w = [0.0, 0.0, 0.0]
    history = []
    for _ in range(rounds):
        grad = [0.0] * len(w)
        loss = 0.0
        for text, y in TRAIN:
            x = features(text)
            p = probability(x, w)
            loss -= log(p if y else 1 - p)
            for i, value in enumerate(x):
                grad[i] += (p - y) * value
        history.append(loss / len(TRAIN))
        for i in range(len(w)):
            w[i] -= rate * grad[i] / len(TRAIN)
    return w, history


if __name__ == "__main__":
    weights, losses = train()
    print("平均损失", round(losses[0], 3), "→", round(losses[-1], 3))
    for text, y in TEST:
        p = probability(features(text), weights)
        print(text, round(p, 3), int(p >= 0.5), y)
