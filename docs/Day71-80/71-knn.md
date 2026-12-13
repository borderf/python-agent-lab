# 第 71 课　k 近邻分类

k 近邻算法把待分类的样本与已有样本逐个比较，取距离最小的 k 个邻居，通过投票确定类别。这里用二维坐标说明计算过程。

## 距离和邻居

两个点坐标之差为 dx 和 dy，欧氏距离是 `√(dx² + dy²)`。只需要比较距离的先后时，也可以直接比较平方和。

| 样本 | 类别 | 到 (2, 2) 的距离平方 |
| --- | --- | ---: |
| (1, 2) | A | 1 |
| (2, 4) | A | 4 |
| (3, 3) | B | 2 |
| (6, 2) | B | 16 |

最近的三个依次是 A、B、A，A 得两票。当 k 取 4 时票数相同，需要规定如何处理并列。

```python
from collections import Counter
from math import dist

points = [(1, 2), (2, 4), (3, 3), (6, 2)]
labels = ["A", "A", "B", "B"]
q = (2, 2)
neighbors = sorted(zip(points, labels), key=lambda row: dist(row[0], q))
votes = Counter(label for point, label in neighbors[:3])
print(votes, votes.most_common(1)[0][0])
```

## 用库核对

```python
from sklearn.neighbors import KNeighborsClassifier

classifier = KNeighborsClassifier(n_neighbors=3)
classifier.fit([[1, 2], [2, 4], [3, 3], [6, 2]], ["A", "A", "B", "B"])
print(classifier.predict([[2, 2]]))  # ['A']
```

k 太小容易受个别样本影响，k 太大可能忽略局部差别。可在训练集里用交叉验证选 k，最后才评估留出的测试集。

## 特征的单位

假设两列分别以米、小时为单位。只把米换成毫米，第一列数值放大一千倍，可能完全改变最近的邻居。常用的标准化先减去训练列均值，再除以训练列标准差。在新数据上继续使用同一组均值和标准差。

## 练习

定位点 (2, 3) 到四个样本的距离平方各是多少？k 为 1 和 3 时会遇到什么区别？

<details>
<summary>参考解答</summary>

依次为 2、1、1、17。k 为 1 时两种类别的最近点等距，需要明确边界并列规则。k 为 3 时两票 A 胜出。奇数 k 可以避免二分类简单多数票打平，却不能消除距离并列。

</details>
