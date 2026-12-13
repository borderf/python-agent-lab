"""Local retrieval, an optional model and read-only live data tools."""
import httpx

from .model import choose

NOTES = [
    {"id": "F1", "text": "河岸观鸟遇到下雨就取消，出发前请再看公告。"},
    {"id": "F2", "text": "蓝晒工作坊提供材料和围裙，费用已含材料费。"},
    {"id": "F3", "text": "室内速写需要自带铅笔，现场提供纸张。"},
    {"id": "F4", "text": "取消报名请用原浏览器打开活动页，点“取消报名”释放名额。"},
]
ALIASES = {"雨天": "下雨", "退订": "取消报名", "画笔": "铅笔"}


def grams(text):
    for source, target in ALIASES.items():
        text = text.replace(source, target)
    return {text[i:i + 2] for i in range(len(text) - 1)}


def retrieve(question, limit=2):
    tokens = grams(question)
    scored = [(len(tokens & grams(note["text"])), note) for note in NOTES]
    ranked = sorted(scored, key=lambda pair: -pair[0])
    return [note for score, note in ranked if score > 0][:limit]


def answer(question, rows, model="", *, improved=True):
    unknown = {"mode": "未找到", "text": "资料里没有答案，请向主办方确认。"}
    if improved and any(word in question for word in ("停车", "车位")):
        return unknown
    if any(word in question for word in ("余位", "名额", "还有位置")):
        hits = [r for r in rows if r["title"] in question]
        if len(hits) != 1:
            return {"mode": "追问", "text": "请用一个完整的活动名称来查余位。"}
        row = hits[0]
        return {"mode": "实时查询", "text": f"{row['title']}还剩 {row['seats']} 个名额。",
                "source": row["id"]}
    if question in ("推荐免费室内活动", "免费室内"):
        titles = [r["title"] for r in rows
                  if r["indoors"] and r["price"] == 0 and r["seats"] > 0]
        return {"mode": "条件筛选", "text": "、".join(titles) or "没有符合条件的余位。"}

    notes = retrieve(question)
    if not notes:
        return unknown
    mode = "相关原文"
    selected = notes[0]
    if model:
        try:
            code = choose(model, question, notes)
            if code == "none":
                return unknown
            selected = next(note for note in notes if note["id"] == code)
            mode = "模型选文"
        except (httpx.HTTPError, ValueError):
            mode = "模型不可用，展示相关原文"
    return {"mode": mode, "text": selected["text"], "source": selected["id"]}
