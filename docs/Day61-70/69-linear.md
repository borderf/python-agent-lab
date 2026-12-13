# 第 69 课　线性回归与预测误差

回归模型预测一个连续数值，例如估计输入长度与处理时间之间的关系。最简单的一元线性模型用 `ŷ = w × x + b` 表示。w 是斜率，b 是截距，ŷ 表示预测值。

## 最小二乘法

给定三组观测 (1, 3)、(2, 5)、(3, 7)。观察到 x 增加 1，y 增加 2，得到直线 `y = 2x + 1`。当数据不完全落在直线上时，可以寻找使预测误差平方和最小的一条直线。

```python
from statistics import mean

xs, ys = [1, 2, 3], [3, 5, 7]
mx, my = mean(xs), mean(ys)
top = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
bottom = sum((x - mx) ** 2 for x in xs)
w = top / bottom
b = my - w * mx
print(w, b, w * 4 + b)  # 2.0 1.0 9.0
```

分子衡量 x 与 y 共同变化的方向和幅度，分母衡量 x 本身的变化。所有 x 都相同，分母为零，无法单独估计斜率。拟合出的直线通过均值点 (mx, my)，所以截距可以由斜率算出。

## 样本之外的误差

```python
actual = [8, 13]
predicted = [9, 11]
errors = [p - y for p, y in zip(predicted, actual)]
mae = sum(abs(e) for e in errors) / len(errors)
mse = sum(e ** 2 for e in errors) / len(errors)
print(mae, mse, round(mse ** 0.5, 3))   # 1.5 2.5 1.581
```

MAE 是绝对误差的平均值。MSE 是平方误差的平均值，RMSE 为其平方根。较大的误差在平方后影响更显著。比较模型要用同一批未参与拟合的输入。训练时三点完全拟合，也不能保证直线在更远处仍然成立。

## 用库核对

```python
from sklearn.linear_model import LinearRegression

reg = LinearRegression().fit([[1], [2], [3]], [3, 5, 7])
print(reg.predict([[4], [5]]).round(2))   # [9. 11.]
```

输入矩阵每一行代表一个样本，每一列代表一个特征，所以即使只有一列也写成二维结构。

## 练习

若误差分别为 0 和 4，与误差均为 2 相比，哪组 MAE 较小？哪组 MSE 较小？

<details>
<summary>参考解答</summary>

两组 MAE 都是 2。前者 MSE 是 8，后者是 4。若一次大偏差影响特别严重，平方损失会更明显地反映它。

</details>
