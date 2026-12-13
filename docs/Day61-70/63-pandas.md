# 第 63 课　pandas 的 Series 和 DataFrame

Series 是带索引的一维数据，DataFrame 用行索引和列名组织二维表。不同列可以有不同类型。安装和导入方法见第 61 课，完整接口示例可查阅 [pandas 入门教程](https://pandas.pydata.org/docs/getting_started/intro_tutorials/index.html)。

## 索引对齐

```python
import pandas as pd

a = pd.Series([10, 20], index=["甲", "乙"])
b = pd.Series([3, 4], index=["乙", "甲"])
print((a + b).to_dict())   # {'乙': 23, '甲': 14}，关注键和值
```

两列相加先按标签对齐。甲对应 10 加 4。若一列没有某个标签，默认会出现缺失值。只有确认缺失代表零时，才适合 `a.add(b, fill_value=0)`。

## 创建表格与选择记录

```python
import pandas as pd

df = pd.DataFrame({
    "item": ["笔", "纸", "笔"],
    "qty": [2, 1, 3],
    "price": [3, 4, 3]
}, index=[10, 20, 30])
print(df.shape, df.columns.tolist())
print(df.loc[10:20, "item"].tolist())  # ['笔', '纸']
print(df.iloc[:2, 1].tolist())         # [2, 1]
df["amount"] = df["qty"] * df["price"]
print(df.loc[df["amount"] >= 6, ["item", "amount"]])
```

loc 根据标签选择，标签切片包含末端标签。iloc 根据位置选择，切片不含结束位置。`df["qty"]` 是一列 Series，`df[["qty"]]` 仍为二维表。筛选条件用 &、竖线和波浪号组合，每个比较式分别加括号。

## 加载文本表

```python
from io import StringIO
import pandas as pd

raw = StringIO("id,qty\n007,2\n019,3\n")
table = pd.read_csv(raw, dtype={"id": "string"})
print(table.to_dict("records"))
```

编号若自动推断为整数，前导零就会丢失。先看 head、dtypes 和 info 的结果，再决定后续转换。

## 更新一部分行

商店盘点后，发现索引为 20 的记录少写了一件。要把数量改成 2 并重新计算金额。先保留原表，再做修改。

```python
corrected = df.copy()
corrected.loc[20, "qty"] = 2
corrected["amount"] = corrected["qty"] * corrected["price"]
print(df.loc[20, "amount"], corrected.loc[20, "amount"])
print(corrected.sort_values(["qty", "amount"], ascending=[False, True]))
```

先输出 4 和 8。qty 更新时，之前算出的 amount 列不会像电子表格公式一样自行重算。重新计算后按数量降序排列，相同数量按金额升序，行标签依次为 30、10、20。索引仍跟随原记录。如果要一个从 0 开始的新行号，对排序结果调用 `reset_index(drop=True)`。

给一批符合条件的行赋值，也把筛选和列名同时交给 loc。例如 `corrected.loc[corrected["qty"] >= 3, "level"] = "批量"`。单独筛出一部分再给其中一列赋值，改动可能只发生在中间对象上。

## 练习

取出数量至少为 2 且单价不超过 3 的行，按金额从高到低排。应用于上面的 df，列出索引。

<details>
<summary>参考解答</summary>

`df.loc[(df["qty"] >= 2) & (df["price"] <= 3)].sort_values("amount", ascending=False)`。对应索引为 30、10，金额 9 和 6。

</details>
