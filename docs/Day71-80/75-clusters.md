# 第 75 课　K 均值聚类

分类学习已有标签，聚类尝试从未标注的数据中找到分组。K 均值要求预先指定组数 k，反复执行分配与更新，使每个样本与本组中心之间的平方距离总和减小或保持不变。

## 一维数据的计算过程

给定 1、2、4、8、9，初始中心为 1 和 8。距离前者更近的三个点是 1、2、4，其余两个点归第二组。均值更新后两个中心分别为 7/3 和 8.5。

```python
from statistics import mean

values = [1, 2, 4, 8, 9]
centers = [1.0, 8.0]
for _ in range(20):
    groups = [[] for _ in centers]
    for x in values:
        group = min(range(len(centers)), key=lambda i: (x - centers[i]) ** 2)
        groups[group].append(x)
    updated = [mean(g) if g else old for g, old in zip(groups, centers)]
    if updated == centers:
        break
    centers = updated
print(groups, centers)
```

本例遇到空组时暂时保留旧中心。实际程序还会规定最大轮次和收敛容差。对于固定的一组点，均值能使组内平方距离和最小，这就是更新中心时采用均值的原因。

## 使用库实现

```python
from sklearn.cluster import KMeans
m = KMeans(n_clusters=2, n_init=10, random_state=7)
m.fit([[1], [2], [4], [8], [9]])
print(sorted(m.cluster_centers_.ravel().round(3)))  # 2.333 和 8.5
```

不同初始中心可能得到不同局部结果。重复初始化可以比较多次结果。聚类编号没有大小含义。分到同一组也不能证明这些样本确实属于某个业务类别。参见 [聚类算法比较](https://scikit-learn.org/stable/modules/clustering.html)。

## 练习

若把 k 增大到 5，每个点独占一组，平方距离和有多大？为什么仍然不能说这是最有用的分组？

<details>
<summary>参考解答</summary>

目标值是 0，但分组没有压缩任何信息。选 k 时还要考虑分组稳定性、每组的用途以及业务方能否采取不同动作。

</details>
