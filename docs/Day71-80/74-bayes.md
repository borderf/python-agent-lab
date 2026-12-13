# 第 74 课　朴素贝叶斯与文本分类

根据第 68 课的条件概率，看到某个词后，可以改变对类别的估计。朴素贝叶斯额外作了一个简化，在给定类别的条件下，将各项特征看作相互独立。这样可以把多项似然相乘。

## 手算一个词频模型

只考虑“余位”和“材料”两个词。甲类有三条记录，共出现“余位”4 次、“材料”1 次。乙类也有三条记录，共出现“余位”0 次、“材料”5 次。两类先验都是 1/2。

直接用频率估计时，乙类遇到“余位”就会得到零分。加一平滑给每个词加一次虚拟计数，分母也要加词表大小。甲类“余位”的条件概率为 5/7，乙类为 1/7。

```python
counts = {"甲": [4, 1], "乙": [0, 5]}
scores = {}
for label, (seats, materials) in counts.items():
    denominator = seats + materials + 2
    scores[label] = 0.5 * (seats + 1) / denominator
total = sum(scores.values())
print({k: round(v / total, 3) for k, v in scores.items()})
```

得到甲约 0.833、乙约 0.167。归一化之前两类的分数可以直接比较，公共分母不影响名次。

## 多个词

“余位 材料”各出现一次时，甲的分数为 `0.5 × 5/7 × 2/7`，乙为 `0.5 × 1/7 × 6/7`。长文本连乘很多小数可能下溢，常把乘法转为对数相加。

```python
from sklearn.naive_bayes import MultinomialNB
x = [[2, 0], [1, 1], [1, 0], [0, 2], [0, 1], [0, 2]]
m = MultinomialNB(alpha=1).fit(x, [0, 0, 0, 1, 1, 1])
print(m.predict_proba([[1, 0], [1, 1]]).round(3))
```

列顺序必须与训练时相同。实际文字中许多词经常一起出现，条件独立只是近似。进一步阅读 [朴素贝叶斯模型](https://scikit-learn.org/stable/modules/naive_bayes.html)。

## 练习

对“材料”一词单独分类，分别算出两类归一化结果。若只比较先验会怎样？

<details>
<summary>参考解答</summary>

两个分数之比是 2 比 6，归一化后甲为 0.25，乙为 0.75。只看先验则二者相同。

</details>
