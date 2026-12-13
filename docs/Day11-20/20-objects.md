# 第 20 课　面向对象程序设计实战

编写一个按商品明细计算总价的购物清单。要求单价和金额用整数分保存，同一清单中可以有多种商品，空清单应返回 0。

## 确定对象与职责

| 对象 | 保存什么 | 负责什么 |
| --- | --- | --- |
| Line | 品名、单价、数量 | 检查一行数据并计算小计 |
| Cart | 多条 Line | 增加明细，计算合计 |
| 输出函数 | 无长期状态 | 将分转换成带两位小数的文字 |

每个小计只与该行有关。修改显示格式不应改变计算结果。把本课程序保存为 `cart.py`。

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Line:
    name: str
    cents: int
    quantity: int

    def __post_init__(self):
        if type(self.cents) is not int or self.cents < 0:
            raise ValueError("单价应为非负整数分")
        if type(self.quantity) is not int or self.quantity < 1:
            raise ValueError("数量应为正整数")

    @property
    def subtotal(self):
        return self.cents * self.quantity

class Cart:
    def __init__(self):
        self.lines = []

    def add(self, line):
        self.lines.append(line)

    def total(self):
        return sum(line.subtotal for line in self.lines)

def yuan(cents):
    return f"{cents // 100}.{cents % 100:02d}"

if __name__ == "__main__":
    cart = Cart()
    cart.add(Line("铅笔", 125, 3))
    cart.add(Line("画本", 650, 1))
    print(yuan(cart.total()))  # 10.25
```

## 程序的执行过程

数据类自动生成的初始化方法给字段赋值后，调用 `__post_init__`。如果传入的数量是 0，raise 会中断正常流程，具体处理方法见下一课。第一条明细的小计为 375 分，第二条为 650 分。sum 逐项取出小计，最后将 1025 分转换成 10 元 25 分。

`sum(line.subtotal for line in self.lines)` 中的表达式逐个产生小计。空清单中没有任何项，sum 的初值 0 就是结果。

## 检验

在相同目录另建文件，运行以下代码。assert 后的表达式为假时，程序会报告 AssertionError。

```python
from cart import Cart, Line, yuan

a, b = Cart(), Cart()
assert a.total() == 0
a.add(Line("纸", 5, 3))
assert a.total() == 15
assert b.total() == 0
assert yuan(5) == "0.05"
```

## 练习

增加“满 10 元减 1 元”的规则。核对 999、1000、1001 分三种情况，原清单合计应保持不变。

<details>
<summary>参考解答</summary>

在 Cart 中加入方法，不修改任何明细。
```python
    def payable(self):
        amount = self.total()
        return amount - 100 if amount >= 1000 else amount
```

结果为 999、900、901 分。折扣发生在清单级别，不能在每一行分别减去 100 分。

</details>
