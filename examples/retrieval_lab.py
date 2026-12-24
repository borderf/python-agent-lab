"""Offline ranking ablation. The second ranker is a concept fixture, not a trained model."""
from argparse import ArgumentParser
from collections import Counter
from math import ceil
from time import perf_counter

from math import sqrt, isfinite


def cosine(a, b):
    dot = sum(x*y for x, y in zip(a, b, strict=True))
    norm = sqrt(sum(x*x for x in a) * sum(y*y for y in b))
    if not norm or not isfinite(norm) or not isfinite(dot):
        raise ValueError("向量无效")
    return dot / norm


def grams(text):
    return {text[i:i+2] for i in range(len(text)-1)}


NOTES = [
    {"id": "F1", "text": "员工忘记密码，请到统一身份中心重置密码。"},
    {"id": "F2", "text": "VPN 申请入口在服务门户，需直属主管审批。"},
    {"id": "F3", "text": "新电脑领用请在资产平台登记，凭工号领取。"},
    {"id": "F4", "text": "邮箱扩容需提交容量截图和用途说明。"},
]
CORPUS = [
    *[dict(row, scope="public", active=True) for row in NOTES],
    dict(id="B1", text="VPN 申请入口，乙部门专用通道。", scope="org-b", active=True),
    dict(id="OLD", text="新电脑领用请找前台。", scope="public", active=False),
]
CONCEPTS = [
    ("密码", "口令"), ("VPN", "远程接入"),
    ("电脑", "笔记本"), ("邮箱", "邮件"),
]
CASES = [
    ("忘记密码", "F1"), ("VPN 申请入口", "F2"),
    ("新电脑领用", "F3"), ("邮箱扩容", "F4"),
    ("口令丢了", "F1"), ("远程接入找谁批", "F2"),
    ("笔记本去哪拿", "F3"), ("邮件空间不足", "F4"),
    ("VPN 报销标准", None), ("停车场在哪", None),
]


def visible(scope):
    return [d for d in CORPUS if d["active"] and d["scope"] in ("public", scope)]


def concepts(text):
    return [int(any(word in text for word in group)) for group in CONCEPTS]


def fuse(*rankings, k=60):
    scores = Counter()
    for ranking in rankings:
        for rank, key in enumerate(dict.fromkeys(ranking), 1):
            scores[key] += 1 / (k + rank)
    return sorted(scores, key=lambda key: (-scores[key], key))


def rank(query, docs, embed=None):
    def sort(scores):
        return [key for score, key in sorted(scores, key=lambda x: (-x[0], x[1])) if score > 0]

    lexical = sort([(len(grams(query) & grams(d["text"])), d["id"]) for d in docs])
    inputs = [query] + [d["text"] for d in docs]
    q, *vectors = embed(inputs) if embed else map(concepts, inputs)
    dense = sort([(cosine(q, v) if any(q) and any(v) else 0, d["id"])
                  for d, v in zip(docs, vectors, strict=True)])
    return {"lexical": lexical, "vector": dense, "rrf": fuse(lexical, dense)}


def ollama(inputs):
    import httpx
    response = httpx.post("http://127.0.0.1:11434/api/embed", trust_env=False, timeout=45,
                          json={"model": "embeddinggemma", "input": inputs, "truncate": False})
    response.raise_for_status()
    return response.json()["embeddings"]


def evaluate(embed=None):
    rows, times = [], []
    for query, gold in CASES:
        start = perf_counter()
        ranked = rank(query, visible("org-a"), embed)
        times.append((perf_counter() - start) * 1000)
        rows.append((query, gold, ranked))
    for name in ("lexical", "vector", "rrf"):
        answerable = [(gold, r[name][:2]) for _, gold, r in rows if gold]
        hits = sum(gold in ids for gold, ids in answerable)
        rr = sum(1 / (ids.index(gold) + 1) for gold, ids in answerable if gold in ids)
        negatives = [r[name] for _, gold, r in rows if gold is None]
        print(name, f"Hit@2={hits}/{len(answerable)} MRR@2={rr/len(answerable):.3f}",
              f"无答案仍有候选={sum(bool(ids) for ids in negatives)}/{len(negatives)}")
    print("三路合计 p95(ms)", round(sorted(times)[ceil(.95 * len(times)) - 1], 3))
    return rows


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--ollama", action="store_true", help="use local embeddinggemma")
    live = parser.parse_args().ollama
    print("embeddinggemma" if live else "手工概念向量")
    for question, expected, result in evaluate(ollama if live else None):
        print(question, expected, result)
