"""Query a fictional study-room handbook offline or use a local generation service."""
import argparse
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


RULES = {
    "S1": "预约时段每人每天最多两小时。",
    "S2": "预约取消须在开始前十分钟完成。",
    "S3": "入场时请出示预约码和学生证。",
    "S4": "自习室开放时间为每天九点到二十点。",
}


def search(question, rules=RULES, threshold=0.18):
    if not question.strip() or not rules:
        return []
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 3))
    matrix = vectorizer.fit_transform(rules.values())
    scores = cosine_similarity(vectorizer.transform([question]), matrix)[0]
    ranking = sorted(zip(rules, scores), key=lambda pair: -pair[1])
    return [{"id": key, "text": rules[key]} for key, score in ranking[:2]
            if score >= threshold]


def answer(question, writer=None):
    notes = search(question)
    if not notes:
        return "缺少依据，请联系值班台。"
    evidence = "\n".join(f"[{row['id']}] {row['text']}" for row in notes)
    if writer is None:
        return "相关原文\n" + evidence

    from httpx import HTTPError
    try:
        draft = writer(question, notes).strip()
    except (HTTPError, ValueError):
        return "生成失败，显示原文\n" + evidence
    refs = set(re.findall(r"\[(S[0-9]+)\]", draft))
    if refs and refs.issubset({row["id"] for row in notes}):
        return "待核对的草稿\n" + draft + "\n相关原文\n" + evidence
    return "未能核对编号，显示原文\n" + evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--model")
    args = parser.parse_args()
    writer = None
    if args.model:
        from examples.chat import draft

        def writer(question, notes):
            return draft(question + " 引用编号用方括号包围，如 [S1]。", notes, args.model)

    print(answer(args.question, writer))
