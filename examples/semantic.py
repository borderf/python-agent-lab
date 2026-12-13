"""Optional comparison of local dense embeddings and Chinese bigram search."""
from math import isfinite, sqrt

import httpx

from weekend.assistant import NOTES, retrieve


def cosine(a, b):
    numerator = sum(x * y for x, y in zip(a, b, strict=True))
    denominator = sqrt(sum(x * x for x in a) * sum(y * y for y in b))
    if not denominator or not isfinite(denominator) or not isfinite(numerator):
        raise ValueError("向量无效")
    return numerator / denominator


def search(text):
    inputs = [text] + [item["text"] for item in NOTES]
    reply = httpx.post(
        "http://127.0.0.1:11434/api/embed",
        json={"model": "embeddinggemma", "input": inputs, "truncate": False},
        timeout=45, trust_env=False,
    )
    reply.raise_for_status()
    body = reply.json()
    vectors = body.get("embeddings") if isinstance(body, dict) else None
    if not isinstance(vectors, list) or len(vectors) != len(inputs):
        raise ValueError("返回的向量数与输入数不同")
    pairs = [(cosine(vectors[0], v), note["id"])
             for v, note in zip(vectors[1:], NOTES, strict=True)]
    return sorted(pairs, reverse=True)[:2]


if __name__ == "__main__":
    for query in ["作画要自己准备什么工具", "如何退订", "蓝晒可以停车吗"]:
        print(query, "字面", [n["id"] for n in retrieve(query)])
        try:
            print("向量", search(query))
        except (httpx.HTTPError, TypeError, ValueError) as error:
            raise SystemExit(f"检查本地嵌入模型及服务，{type(error).__name__}") from error
