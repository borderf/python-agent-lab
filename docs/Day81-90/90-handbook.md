# 第 90 课　AI 实战　自习室手册问答

这次换一份资料，从读者的问题开始，做一个能给出原文出处的小程序。四条虚构规则涉及预约时长、取消、入场和开放时间。手册没有实时座位数，也没有停车说明。

## 运行程序

在第 61 课装好数据分析依赖的环境中，进入仓库根目录。先不启动任何模型。

```bash
python -m examples.handbook "预约取消怎么办"
python -m examples.handbook "能停车吗"
python -m examples.handbook "可以退订吗"
```

第一问显示 `[S2] 预约取消须在开始前十分钟完成。` 后两问都提示缺少依据。“停车”确实没有规定，“退订”却漏掉了已有的答案。两次表现相同，原因和修正方法不同。

## 读懂检索函数

打开 `examples/handbook.py`，把 RULES 中的编号和正文抄在两列。search 把正文转成向量，算出每条规则和问题之间的相似度，把编号同分数配对并排序。

```python
from examples.handbook import RULES
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

v = TfidfVectorizer(analyzer="char", ngram_range=(2, 3))
matrix = v.fit_transform(RULES.values())
for q in ["预约取消怎么办", "能停车吗", "可以退订吗"]:
    scores = cosine_similarity(v.transform([q]), matrix)[0]
    print(q, dict(zip(RULES, scores.round(3).tolist())))
```

这里把相邻的两个和三个字符作为特征。“预约取消”能给 S2 贡献多个特征，“退订”与“取消”没有共同特征。程序只保留分数至少 0.18 的前两条。阈值是这份教学数据上的试验值，替换手册就要重新验证。只有四条规则，所以每次重新计算矩阵也方便。文档增多后，可以在更新资料时提前构建索引。

## 接上生成步骤

程序的 answer 接受一个可选函数 writer。这样即使没有模型，也能把写好的回答送进来源检查逻辑。

```python
from examples.handbook import answer

q = "预约取消怎么办"
print(answer(q, lambda q, rows: "提前十分钟取消。[S2]"))
print(answer(q, lambda q, rows: "随时可以取消。[S8]"))
print(answer(q, lambda q, rows: "随时可以取消。[S2]"))
```

第二句的编号不在候选里，程序只展示原文。第三句的编号确实存在，却与原文矛盾。因此第一、三句都标成待核对的草稿，并把原文列在下面。当前代码只检查形如 `[S2]` 的数字编号，缺少这种引用也会退回原文。

已完成第 81 课并装好项目和数据两组依赖时，可试 `python -m examples.handbook "预约取消怎么办" --model qwen2.5:0.5b`。先检查检索，再检查生成，分别记录结果。

## 练习

支持“可以退订吗”，同时保留“能停车吗”的拒答。加一个测试，验证没有证据时生成函数根本不会被调用。还有哪一种问题会误命中？

<details>
<summary>参考解答</summary>

先在 search 计算向量前用 `question = question.replace("退订", "预约取消")` 做一个仅适用于此手册的改动。回到根目录运行以下检查。

```python
from examples.handbook import answer, search

def fail(question, notes):
    raise AssertionError("不应调用生成")

assert search("可以退订吗")[0]["id"] == "S2"
assert "缺少依据" in answer("能停车吗", fail)
```

“退订短信通知”也会被改写，容易找到不相关的取消规定。把这个反例加入留出集。可把改写限制在明确涉及预约的句子，或者在“退订”有多种意思时先请人确认。

</details>
