# 第 62 课　NumPy 数组、索引与广播

NumPy 的 ndarray 用统一的数据类型和形状描述一组数值。数组运算可以一次处理整列或整张表。普通 Python 列表的加号表示拼接，数值数组的加号通常表示逐项相加。

## 创建数组

```python
import numpy as np

a = np.array([[2, 3, 5], [7, 11, 13]])
print(a.ndim, a.shape, a.size)  # 2 (2, 3) 6
print(a.dtype)
print(np.arange(6).reshape(2, 3))
print(np.zeros((2, 2), dtype=int))
```

ndim 是轴数，shape 给出每个轴的长度，size 是元素总数。reshape 改变形状，元素总数保持不变。`reshape(3, -1)` 中的 -1 表示这一维由其他信息推算。

## 选择数据和汇总

```python
import numpy as np

a = np.array([[2, 3, 5], [7, 11, 13]])
print(a[1, 0], a[:, 1].tolist())  # 7 [3, 11]
print(a[a > 5].tolist())          # [7, 11, 13]
print(a.sum(axis=0).tolist())     # [9, 14, 18]
print(a.sum(axis=1).tolist())     # [10, 31]
```

axis=0 表示沿第一个轴把两行合在一起，留下每列的结果。基本切片通常得到视图，修改时可能影响原数组。布尔筛选和整数数组索引产生副本。要独立修改可显式调用 copy。

## 广播机制

```python
import numpy as np

a = np.array([[2, 3, 5], [7, 11, 13]])
print(a + np.array([1, 2, 3]))
print(a * np.array([[10], [100]]))
```

形状 (2,3) 和 (3,) 从末尾对齐，后者给每行加上同一组三个数。形状 (2,1) 则给每行提供一个倍率。一般来说，两个轴长度相同或有一方为 1 就能兼容，缺少的前导轴按 1 看待。详见 [NumPy 广播规则](https://numpy.org/doc/stable/user/basics.broadcasting.html)。

## 逐项相乘与矩阵乘法

两个门店各卖三种商品。第一家分别卖出 1、2、3 件，第二家卖出 4、5、6 件。三种商品的单价依次是 2、3、4 元。

```python
import numpy as np

qty = np.array([[1, 2, 3], [4, 5, 6]])
price = np.array([2, 3, 4])
print(qty * price)
print((qty * price).sum(axis=1))
print(qty @ price)
```

星号产生二维的各项金额，第一行为 2、6、12，第二行为 8、15、24。按行求和得到 20 和 47。@ 在这里让每一行与价格向量做一次点积，直接得到两个总数。要把同样的销量按原价和活动价各算一遍，可以把两份价格分别放到两列。

```python
rates = np.array([[2, 1], [3, 2], [4, 3]])
print(qty @ rates)
```

销量形状为 (2,3)，价格形状为 (3,2)，中间两个 3 都代表商品种类数。相乘后形状为 (2,2)，行表示门店，列表示两种定价方案，结果为 `[[20, 14], [47, 32]]`。矩阵能做乘法还要确认两份表里的商品顺序一致，单靠形状无法发现次序错误。

## 练习

让每一行减去本行的平均值。为什么 `a - a.mean(axis=1)` 对这个例子会报错？

<details>
<summary>参考解答</summary>

均值原本形状为 (2,)，末尾的 2 和 3 不兼容。用 `centered = a - a.mean(axis=1, keepdims=True)` 保持 (2,1)，再用 `np.allclose(centered.sum(axis=1), 0)` 验证。浮点数适合按容差比较。

</details>
