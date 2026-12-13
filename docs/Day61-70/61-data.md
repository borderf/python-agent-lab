# 第 61 课　数据来源与数据分析的基本过程

数据分析通常包括明确问题、获取数据、检查质量、整理、汇总和解释结果。拿到一张表，首先应当确定一行表示什么。

## 记录与字段

| order_id | item | quantity | price |
| --- | --- | ---: | ---: |
| A | 笔 | 2 | 3 |
| A | 纸 | 1 | 4 |
| B | 笔 | 3 | 3 |

这里一行是一条商品明细。共有三条明细、两笔订单、六件商品。按订单汇总，A 为 10 元，B 为 9 元。若把总价除以行数，会把平均每条明细的金额误当作客单价。

常见来源有 CSV 文件、数据库查询、结构化接口和 HTML 文档。使用外部数据前要确认来源和允许的用途。用本地样本可以避免外部页面变化影响结果。

## 从 HTML 里提取字段

```python
from html.parser import HTMLParser

class BookParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            code = dict(attrs).get("data-id")
            if code is not None:
                self.ids.append(code)

p = BookParser()
p.feed('<article data-id="07">甲</article><article data-id="11">乙</article>')
p.close()
print(p.ids)   # ['07', '11']
```

解析器每遇到一个开始标签，就调用 handle_starttag。保留编号的字符串形式可以避免前导零丢失。若内容由浏览器脚本后续填入，下载的原始 HTML 可能没有那些记录。在自己的程序中，优先直接使用约定好的数据接口。

## 数据实验环境

先完成第 30 课。在仓库根目录，用同一环境的解释器运行以下命令。

```sh
python -m pip install -r requirements-data.txt
python -c "import numpy, pandas, sklearn, matplotlib; print(numpy.__version__)"
```

这些额外依赖服务于本章和下一章。示例中所需的小数据集都可以从代码直接得到。把每课示例保存在新的脚本中，从头运行，避免沿用上一次残留的变量。

## 练习

用 Python 计算开头数据的总金额和客单价。如果相同的商品出现在两笔不同订单里，应去重吗？

<details>
<summary>参考解答</summary>

```python
rows = [("A", "笔", 2, 3), ("A", "纸", 1, 4), ("B", "笔", 3, 3)]
amount = sum(q * price for _, _, q, price in rows)
orders = len({order for order, *_ in rows})
print(amount, amount / orders)   # 19 9.5
```

按订单号去重用来确定分母。两笔买笔的事实都应保留。

</details>
