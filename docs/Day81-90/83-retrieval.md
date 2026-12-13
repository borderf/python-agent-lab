# 第 83 课　全文检索与语义检索

“蓝晒需要自己带材料吗？”最可靠的起点是主办方写过的说明。先把资料找出来展示给人，观察哪条证据被选中。证据错了，再流畅的改写也救不回来。

## 一条资料负责回答一件事

打开 `weekend/assistant.py`。为每段文字指定唯一编号，引用时带编号，修改文字后仍能回到同一条资料。

```python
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
```

如果把全部活动塞进一个段落，查“观鸟”会把铅笔和围裙也带进来。若只切出“费用已含材料费”几个字，又丢掉了活动名称。这里让一个片段同时保留对象、条件和结论。真实资料还需要记录更新时间、可见范围和原文位置，过期内容应从检索范围中移除。

## 从四条说明到候选清单

**检索**是给定一个问题，从已有资料里找出可能有用的片段。为了找出“速写带画笔吗”这句话的依据，可以分三步。

1. **统一写法。** 资料里写的是“铅笔”。本项目允许把问题里的“画笔”替换成“铅笔”。这条约定只服务于当前几场活动，遇到水彩课就可能需要重新考虑。
2. **计算相关程度。** 分别给每条资料打分。这里看文字的重合程度，后面也可以看向量的接近程度。
3. **排序和截取。** 把最可能有用的几条放前面。常见的 `Top K` 表示取排名最靠前的 K 项。本例 K 取 2，并且排除零分项，所以也可能只返回一条。

留下的这些片段统称**候选**。资料库里即使有答案，只要那一段没被选出来，下一步就可能看不到它。

**每次把四条都交给助手，能解决所有找不到答案的问题吗？**

如果正确资料排在第三名，多取两条可能有帮助。如果四条资料都没说停车，全部交出去也补不上这个事实。前者要改检索，后者要补充可靠资料或明确说明未知。

## 让每一个分数都能手算

把“蓝晒材料”按相邻两个字滑动，得到“蓝晒”“晒材”“材料”。这叫字符二元组。花括号构造集合，重复出现的“材料”只算一次。和 F2 的集合求交，重叠的是“蓝晒”“材料”，得 2 分。其他资料没有重叠。下面在仓库根目录的 `find_lab.py` 中观察。

```python
from weekend.assistant import NOTES, grams, retrieve

for question in ["蓝晒材料", "如何退订", "蓝晒可以停车吗", "雨"]:
    print("问题", question)
    for item in NOTES:
        common = grams(question) & grams(item["text"])
        print(item["id"], len(common), sorted(common))
    print("候选", [item["id"] for item in retrieve(question)])
```

sorted 按分数的负值排序，所以分数大的在前。同分时保留资料原来的顺序。limit=2 表示最多返回两条，零分全部排除。单字“雨”组成不了二元组，会得到空结果。别名能把“退订”变成“取消报名”，但别名替换也有误伤风险。

## 排名高和能回答是两件事

“蓝晒可以停车吗”的最高分来自 F2。交集只有“蓝晒”，没有停车信息。单纯把最低分改成 2 也有问题，例如只问“围裙”时，恰好能找到关键的唯一一条，却会被过滤。检索的目标是把可能有用的候选排在前面，回答还需要下一步判断。

## 选做，把字面匹配换成模型向量

如果完成了第 81 课，可以在终端执行 `ollama pull embeddinggemma` 下载独立的嵌入模型。下载会占用额外的磁盘空间。仓库根目录运行 `python -m examples.semantic`。它对三个问题分别显示二元组检索结果和向量排名，不更改默认网站。

打开 `examples/semantic.py` 找到 search。第 67 课我们自己制定三列特征，这一次让[嵌入接口](https://docs.ollama.com/api/embed)给每份文字计算一串数字。

```python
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
```

同一批输入里，第一条是问题，其余按 F1 至 F4 的次序排。返回后取第一行向量，逐个和剩下的向量算余弦。把问题留在候选表里会产生一个几乎总是满分的“自我匹配”，所以这里从下标 1 开始配对。这个实验只有四条资料，方便每次从头算。扩大到几千条时，通常提前存好每段原文的向量、来源编号和模型版本，提问时只算新问题。换模型后旧索引要重新核对或重建。

先猜“作画要自己准备什么工具”更容易被哪一种方法找回，再对照真实排名。最后一问“蓝晒可以停车吗”根本缺乏证据，向量方法仍然会列出最接近的两条。排名第一无法代替拒答判断。记录有没有找回正确资料、前两条里是否混入不相关段落，以及第一次运行的等待时间。

## 练习

给资料添加一条“蓝晒工作坊在艺术馆二层集合”。先写出三个你希望它能回答的问题，再观察新增前后的前两名。问“蓝晒工作坊在哪里”和“蓝晒工作坊地点”，哪一句会产生并列？如何设计更好的资料？

<details>
<summary>参考解答</summary>

```python
from weekend.assistant import NOTES, retrieve

NOTES.append({"id": "F5", "text": "蓝晒工作坊在艺术馆二层集合。"})
for q in ["蓝晒在哪集合", "艺术馆几层", "蓝晒工作坊在哪里"]:
    print(q, [x["id"] for x in retrieve(q)])
```

在最后一问中，“坊在”会给 F5 多加一分。去掉“在”，问“蓝晒工作坊哪里集合”仍有“集合”这个线索。只问“蓝晒工作坊地点”则两条仅共用名称，F2 可能排在前面。把“集合地点”写入 F5 能提供额外线索。不要仅凭一眼猜测并列，打印交集验证。修改只在这个脚本进程内生效。

</details>
