# 第 18 课　类、实例与方法

对象可以同时保存数据和操作这些数据的方法。类规定这一类对象有哪些共同的行为。根据类创建出的具体对象叫实例。

## 定义类

```python
class Counter:
    unit = "次"

    def __init__(self, start=0):
        self.value = start

    def add(self, step=1):
        self.value += step
        return self.value

a = Counter()
b = Counter(10)
print(a.add(), b.add(2))       # 1 12
print(a.value, b.value, a.unit) # 1 12 次
```

创建实例时，初始化方法 `__init__` 收到新实例和构造时传入的参数。self 是第一个参数的习惯名称。`a.add(3)` 可以理解为 `Counter.add(a, 3)`。两个对象共用方法，操作的却是各自的 value。

## 类属性与实例属性

unit 写在类体内，所有没有单独指定 unit 的实例都能读到它。给 `a.unit` 赋值，只会在 a 上创建同名属性。列表这类可变数据如果放在类体里，所有通过类访问它的实例可能共享修改。

```python
class Notebook:
    def __init__(self):
        self.notes = []

one, two = Notebook(), Notebook()
one.notes.append("复习")
print(one.notes, two.notes)  # ['复习'] []
```

## 数据类

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: float
    y: float

    def length(self):
        return (self.x ** 2 + self.y ** 2) ** 0.5

print(Point(3, 4).length())  # 5.0
```

dataclass 根据字段生成初始化、显示和相等比较等方法。类型注解用于说明预期类型，通常不会在运行时自动检查。frozen 限制字段重新赋值，内部引用的对象仍可能可变。

## 方法为什么能记住实例

先看一本借阅簿。每次登记要保存书名，归还后又要从簿上移除。两位读者的记录要互不影响。

```python
class Ledger:
    def __init__(self, reader):
        self.reader = reader
        self.titles = []

    def borrow(self, title):
        if title not in self.titles:
            self.titles.append(title)

    def show(self):
        return self.reader, len(self.titles)

lin = Ledger("小林")
yu = Ledger("小余")
register = lin.borrow
register("诗选")
register("诗选")
yu.borrow("游记")
print(lin.show(), yu.show())
print(lin.titles, yu.titles)
```

`register = lin.borrow` 取到一个已经和 lin 关联的方法，叫绑定方法。调用 register 时只写书名，Python 自动提供 lin。两次借同名书只登记一次，因此两边的数量都是 1，所借的书却不一样。

如果把 `self.titles = []` 从初始化方法里移到类体，改为 `titles = []`，再次运行会怎样？两位读者通过类找到同一份列表，一个人的操作会改变另一个人的结果。每个实例独有的可变状态应在创建实例时单独建立。

## 练习

给 Point 增加一个方法，计算到另一个点的距离。验证两点相同以及相距 5 的情况。

<details>
<summary>参考解答</summary>

```python
    def distance(self, other):
        dx = self.x - other.x
        dy = self.y - other.y
        return (dx * dx + dy * dy) ** 0.5
```

将方法放在类内。`Point(1, 2).distance(Point(4, 6))` 得到 5.0，自己到自己的距离为 0。

</details>
