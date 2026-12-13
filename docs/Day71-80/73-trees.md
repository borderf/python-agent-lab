# 第 73 课　决策树、随机森林与提升方法

决策树通过一系列条件把数据划分到不同的叶节点。一个分类叶节点可以使用落入该节点的样本中数量最多的类别作为预测值。

## 如何选择切分点

设四个样本按长度依次为 1、2、3、4，类别为 0、0、1、1。一个节点中各类占比为 p，基尼不纯度等于 1 减去各类占比的平方和。全部同类时不纯度为 0。

```python
from collections import Counter

def gini(y):
    return 1 - sum((v / len(y)) ** 2 for v in Counter(y).values())

y = [0, 0, 1, 1]
for i in range(1, len(y)):
    after = (i * gini(y[:i]) + (len(y) - i) * gini(y[i:])) / len(y)
    print(i + 0.5, round(gini(y) - after, 3))
```

原来的不纯度是 0.5。三个阈值带来的下降分别约为 0.167、0.5、0.167。用 2.5 划分时两边都只有一个类别，因此这个阈值最好。

## 控制复杂度

```python
from sklearn.tree import DecisionTreeClassifier, export_text
x = [[1], [2], [3], [4]]
tree = DecisionTreeClassifier(max_depth=1, random_state=7)
tree.fit(x, [0, 0, 1, 1])
print(export_text(tree, feature_names=["length"]))
print(tree.predict([[2], [4]]))  # [0 1]
```

深度足够大时，树可以把训练样本分得很细，甚至把随机误差也记下来。限制最大深度、规定叶子最少样本数、剪去改善很小的分支，都能控制复杂度。

## 集成学习

随机森林通常在有放回抽取的样本上训练多棵树，每次切分只考虑随机选取的一部分特征。综合多棵树的预测可以降低单棵树对局部数据变化的敏感程度。梯度提升则按轮次添加模型，利用前一轮的损失梯度改进预测。可对照 [scikit-learn 集成学习说明](https://scikit-learn.org/stable/modules/ensemble.html)。

## 练习

如果一列恰好是每条记录唯一的编号，编号又按类别先后生成，模型在训练集上分得很准意味着什么？

<details>
<summary>参考解答</summary>

编号可能只反映采集顺序。把类别顺序打乱或用下一批数据验证，规律可能消失。应先检查这个特征在预测当时是否可用、含义能否稳定延续。

</details>
