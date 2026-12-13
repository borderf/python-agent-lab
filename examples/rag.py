"""A generated draft side by side with its retrieved evidence."""
import os

import httpx

from examples.chat import draft
from weekend.assistant import retrieve

if __name__ == "__main__":
    model = os.getenv("WEEKEND_MODEL") or "qwen2.5:0.5b"
    question = input("只输入虚构活动问题：").strip()
    if not 1 <= len(question) <= 200:
        raise SystemExit("问题长度需为 1 到 200 字")
    notes = retrieve(question)
    for note in notes:
        print("候选", note["id"], note["text"])
    try:
        print("待核实的草稿", draft(question, notes, model))
    except (httpx.HTTPError, ValueError) as error:
        print("无法生成，请自行核对上面的原文。", type(error).__name__)
