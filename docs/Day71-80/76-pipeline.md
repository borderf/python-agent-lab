# 第 76 课　数据泄漏、流水线与交叉验证

训练模型时，验证数据应该模拟未来才会看到的新样本。若特征处理提前利用了验证数据，得到的分数就可能失真。这类现象叫数据泄漏。

## 一次可以手算的泄漏

已知训练数据为 1、2、3，验证数据为 100。全表平均值为 26.5，训练集平均值为 2。若用全表均值给训练行补空值，100 在训练前就影响了结果。即使没读取验证标签，预处理仍借用了验证集的信息。

```python
import numpy as np
from sklearn.preprocessing import StandardScaler

train = np.array([[1.], [2.], [3.]])
valid = np.array([[100.]])
scaler = StandardScaler().fit(train)
print(scaler.mean_)                   # [2.]
print(scaler.transform(valid).round(2))  # [[120.02]]
print(scaler.mean_)                   # 仍为 [2.]
```

fit 从数据估计参数，transform 用已确定的参数执行变换。验证集只做 transform。不能为每个集合重新确定一套尺度。

## 交叉验证

把训练数据分为若干份，每次留一份验证，其余训练，轮流直到每份当过一次验证集。预处理也要在每轮重新拟合。可以把填充、缩放和预测器放进同一条流水线。

```python
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier

x, y = load_iris(return_X_y=True)
x_train, x_test, y_train, y_test = train_test_split(
    x, y, test_size=0.2, random_state=7, stratify=y)
model = make_pipeline(SimpleImputer(strategy="median"),
                      StandardScaler(), KNeighborsClassifier(5))
scores = cross_val_score(model, x_train, y_train, cv=4)
print(scores, scores.mean())
model.fit(x_train, y_train)
print(model.score(x_test, y_test))
```

示例数据随库提供。150 个样本中 30 个留作最终测试，120 个用于四折验证，每折实际用 90 行训练、30 行验证。stratify 让划分时各类别比例接近原数据。完整背景见 [常见数据泄漏及预防](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage)。

## 练习

同一个人的多条消费记录应该怎样划分才能检验对新用户的效果？若要预测下个月销量又该怎么分？

<details>
<summary>参考解答</summary>

前者按用户分组，把同一个人的全部行放进同一边。后者按时间切分，用历史预测未来。交叉验证的划分单位必须和实际使用时遇到的新情况一致。

</details>
