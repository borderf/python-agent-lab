# 第 65 课　数据可视化与图表选择

选择图表前要先明确需要比较的量。不同图形保留的数据关系不同。

| 分析目的 | 常用图形 | 读图时检查 |
| --- | --- | --- |
| 比较类别数量 | 条形图 | 数量轴是否从零开始 |
| 观察时间变化 | 折线图 | 时间间隔是否一致 |
| 观察两变量关系 | 散点图 | 点重叠、分组和极端值 |
| 观察分布 | 直方图 | 区间宽度和频数 |
| 比较多组离散程度 | 箱线图 | 中位数、四分位与异常点 |

## 图形和坐标区域

Matplotlib 中 Figure 表示整张图，Axes 表示可以绘制数据的坐标区域。以下示例把同一份四周数据分别画成折线图和柱状图。

```python
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

weeks = [1, 2, 3, 4]
orders = [12, 16, 15, 21]
fig, (left, right) = plt.subplots(1, 2, figsize=(8, 3), layout="constrained")
left.plot(weeks, orders, marker="o")
right.bar(weeks, orders, color="#18755f")
for ax in (left, right):
    ax.set(xticks=weeks, xlabel="Week", ylabel="Orders", ylim=(0, 25))
path = Path("weekly-orders.png")
fig.savefig(path, dpi=140)
plt.close(fig)
print(path.resolve())
```

运行后打开输出文件。折线的斜率表现变化，柱子的高度适合比较每周总量。两图纵轴范围相同。标签使用英文以减少本地缺少中文字体的影响。保存时会覆盖同名练习文件。

## 比例和基数

两周订单分别为 12 和 16，增长 4 单，相对增长约 33.3%。若同期访问分别为 100 和 200 次，下单比例却从 12% 变为 8%。应该把订单数和下单比例分别标注，避免把不同单位放到同一纵轴。

## 坐标轴和面积

用两根柱子表示 98 单和 100 单。如果纵轴从 97 开始，两根柱的可见长度分别是 1 和 3，看起来像相差三倍。数量只增长了约 2.04%。用长度表示总量的柱形图通常从零开始。折线图如果放大局部波动，要清楚标出刻度和单位。

圆的面积与半径的平方成正比。若数量是原来的四倍，半径应是两倍才能让面积变为四倍。把半径直接变成四倍，面积会变成十六倍。比较接近的两个数时，使用共用起点的条形图，读者更容易看出差异。需要精确数值时可以同时给出数据表。

## 练习

第 3 周的数据没有采集到，应当把它画成 0 吗？用折线图保留时间位置并显示缺口。

<details>
<summary>参考解答</summary>

使用 `orders = [12, 16, float("nan"), 21]`。缺失表示没有观测，零表示确实没有订单。省略周次后再把两端连成一条线，会让人误以为知道中间的变化。

</details>
