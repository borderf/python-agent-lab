# 第 23 课　JSON 与 CSV

JSON 用对象和数组表达层次结构，适合保存配置或交换消息。CSV 用记录和字段表达二维表格，适合导出数据。两者都可以保存为文本。

## Python 类型与 JSON 类型

| Python | JSON |
| --- | --- |
| dict（字符串键） | object |
| list、tuple | array |
| str | string |
| int、有限 float | number |
| True、False、None | true、false、null |

```python
import json

data = {"name": "月亮", "tags": ("天文", "摄影"), "visible": True}
raw = json.dumps(data, ensure_ascii=False, indent=2)
print(raw)
restored = json.loads(raw)
print(type(restored["tags"]))    # list
```

序列化把内存中的对象变成可存储或传输的表示。反序列化从文本重建对象。这里元组变成了列表，所以往返转换未必恢复全部类型信息。`dump` 和 `load` 直接操作文件对象，`dumps` 和 `loads` 操作字符串。

## CSV 中的分隔符

```python
import csv
from io import StringIO

buf = StringIO(newline="")
writer = csv.writer(buf)
writer.writerow(["title", "price"])
writer.writerow(["One, Two", 39])
print(buf.getvalue())
buf.seek(0)
row = next(csv.DictReader(buf))
print(row["title"], int(row["price"]) + 1)  # One, Two 40
```

第二行是 `"One, Two",39`。字段内本来就含有逗号，直接 split 会拆成三段。CSV 解析器会辨认引号保护的内容。默认读回的价格是字符串，计算前先转换。处理磁盘文件可使用 `open("books.csv", encoding="utf-8", newline="")`。

## 数据合法性

文本能读出、格式能解析、字段满足业务要求是三个层次。`[{"price":"免费"}]` 是合法 JSON，价格却无法直接参与数值比较。若约定价格是非负整数，还需检查类型和取值。尤其要注意 True 在 Python 中也是 int 的实例，严格整数可用 `type(value) is int` 判断。

## 练习

诊断三段输入 `[`、`{}` 和 `[{"price":-1}]`。若要求最外层为商品列表，每个商品含非负整数价格，应在哪一步拒绝？

<details>
<summary>参考解答</summary>

第一个在 loads 时引发 JSONDecodeError。第二个解析成功，但外层类型为 dict。第三个外层类型正确，要在逐条检查价格时拒绝，报告第 1 行价格非法。

</details>
