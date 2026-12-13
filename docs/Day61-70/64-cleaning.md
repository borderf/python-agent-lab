# 第 64 课　数据清洗、合并与分组

数据清洗要保留原始记录和处理依据。重复行、缺失值、异常值属于不同问题。重复的业务编号可能意味着数据被重复导入，也可能表示同一订单的多条商品明细。

## 缺失与重复

```python
import pandas as pd

df = pd.DataFrame({
    "line": [1, 2, 2, 3, 4], "item": ["a", "b", "b", "a", "c"],
    "qty": ["2", "1", "1", "坏值", "0"]
})
df["number"] = pd.to_numeric(df["qty"], errors="coerce")
print(df.loc[df["number"].isna(), "line"].tolist())  # [3]
print(df.duplicated().sum())  # 1
clean = df.drop_duplicates().dropna(subset=["number"]).copy()
print(clean["line"].tolist())  # [1, 2, 4]
```

转换失败时把结果标成缺失，同时保留 qty 方便核查。本例已确认相同的 line 表示重复写入，且暂时隔离无法解析的行。数量 0 则是明确的数值。其他数据集不能直接照搬删除策略。

## 合并和聚合

接着运行以下程序。

```python
prices = pd.DataFrame({"item": ["a", "b"], "price": [3, 4]})
joined = clean.merge(prices, on="item", how="left", validate="many_to_one")
print(joined.loc[joined["price"].isna(), "item"].tolist())  # ['c']
joined["amount"] = joined["number"] * joined["price"]
print(joined.groupby("item")["amount"].sum(min_count=1))
```

左连接保留没有价格的 c。validate 限制右表每种商品只能出现一次，避免同一条明细被复制。sum 指定最少需要一个有效值，全部缺失的组保留缺失。已知金额合计是 10，报表应同时说明还有缺价记录。

## 交叉统计

按单个字段分组用 groupby。若还有日期列，可用 `pd.pivot_table(df, index="date", columns="item", values="number", aggfunc="sum")` 形成行是日期、列是商品的表。汇总前后要核对明细总数与金额。

## 按天统计与缺失日期

每天都要交一份销量。如果某天没有记录，可能是关门，也可能是数据没送到。只按已有行计算相邻变化，会把相隔两天的数当成连续两天。

```python
import pandas as pd

days = pd.to_datetime(["2026-04-01", "2026-04-03", "2026-04-04"])
qty = pd.Series([20, 0, 6], index=days).asfreq("D")
previous = qty.shift(1)
growth = (qty - previous) / previous.where(previous != 0)
print(pd.DataFrame({"qty": qty, "previous": previous, "growth": growth}))
```

asfreq 按天补齐索引，2 日的数量为空。shift 把上一行的值移到当前行供比较，3 日没有可靠的前一天数据，4 日的基数为零。两天都算不出正常的增长率，但原因不同。4 日可直接报告“比前一天多 6 件”。换一批有连续有效记录的数据，才会看到正常比率。

## 练习

在 prices 里为 a 再增加一条记录。去掉 validate 后，合并结果中 a 会出现几次？应先解决哪个问题？

<details>
<summary>参考解答</summary>

a 的一行交易会匹配两条价格。若不同价格来自不同日期，需要将日期或有效期也作为匹配条件。若确实重复录入，先纠正价格表。直接在合并后去重会掩盖不同价格之间的冲突。

</details>
