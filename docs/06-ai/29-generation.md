# 29　从分类走向生成，算一次注意力

上一课模型回答的是“属于哪一类”。如果把词表里的每个片段都看成一类，让模型猜下一个片段，把猜到的片段接回原文，再猜一次，就能得到一段文字。这个循环能解释许多使用大语言模型时的现象。

## 先做一个能续写的玩具

把下面代码保存为 `next_word.py` 运行。为了方便手算，先让每个汉字当一个单元。

```python
from collections import Counter, defaultdict

counts = defaultdict(Counter)
for sentence in ["带铅笔", "带铅笔", "带材料", "铅笔盒"]:
    for a, b in zip(sentence, sentence[1:]):
        counts[a][b] += 1

print(counts["带"])
text = "带"
for _ in range(5):
    options = counts[text[-1]]
    if not options:
        break
    text += options.most_common(1)[0][0]
print(text)
```

第一行“铅”两次、“材”一次。每一步都取最常见的下一字，结果“带铅笔盒”。没有任何一句训练原文完整说过要带铅笔盒。程序在“笔”后面接上了另一句的结尾。生成流畅的句子可能改变事实，在产品里要为事实另找依据。

## 从一个字扩展到上下文

实际模型的 token 可能是一个字、词的一部分或其他片段。分词器把文本变成编号，嵌入层再把编号变成向量。Transformer 通过多层注意力和前馈网络处理上下文，还要表达先后位置。前馈网络可以理解为多次加权求和、中间穿插非线性函数，使多层计算能表达比单次加权更复杂的关系。可以结合[语言模型图解](https://developers.google.com/machine-learning/crash-course/llm/transformers)阅读。

以“速写要带什么”为例，假设当前位置想知道“带什么”，它的查询向量会和可见位置上的键向量做匹配。得到分数后用 softmax 转成总和为 1 的权重，再加权汇总各位置的值向量。下面把匹配分数直接假定成 2、1、0，让值先简化成单个数。

```python
from math import exp

def softmax(scores, temperature=1):
    parts = [exp((s - max(scores)) / temperature) for s in scores]
    return [v / sum(parts) for v in parts]

weights = softmax([2, 1, 0])
values = [10, 20, 30]
print([round(w, 3) for w in weights])
print(round(sum(w * v for w, v in zip(weights, values)), 2))
```

得到约 [0.665, 0.245, 0.090] 和 14.25。这里减去最大值能避免指数太大，权重比例不变。真实自注意力会对多维向量和多个位置做类似计算，生成式模型在训练时还会遮住未来位置，防止提前看到要预测的答案。小程序只演示其中两个运算。

## 练习

把分数当作三个候选词的输出分数，分别用温度 0.5 和 2 运行。比较第一名占比。一个模型总选第一名，就一定正确吗？

<details>
<summary>做完再看参考解法</summary>

```python
for t in [0.5, 2]:
    print(t, [round(x, 3) for x in softmax([2, 1, 0], t)])
```

第一名占比约 0.867 和 0.506。低温使分布更集中，高温给其他选项更多机会。这段公式要求温度为正。接口里的 0 通常对应选择最大项的策略，不能直接代入这里做除法。开头的玩具每次都取第一名，同样能多出一个“盒”字。

</details>
