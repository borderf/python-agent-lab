# 第 14 课　函数的定义、参数与返回值

函数把一段可以重复使用的代码组织在一起。函数的调用者只要知道需要提供什么、可以得到什么，就能使用这段代码。

## 一次函数调用从哪里开始，到哪里结束

**函数**是一段有名字、可以反复执行的代码。以单价乘以数量为例。在新文件 `fee.py` 中运行这个例子，先看最后一行想显示什么。

```python
def ticket_cost(price, people):
    return price * people

cost = ticket_cost(39, 2)
print(cost + 16)
```

读到 `def` 时，Python 记住这段做法。执行到 `ticket_cost(39, 2)` 才真正进入函数。按位置配对，函数内部的参数 price 得到 39，people 得到 2。`return` 结束这次调用，把 78 送回原来的位置。此时给 cost 赋值的那一行相当于 `cost = 78`，最后打印 94。

函数内部可以有自己的名字。外面即使有一个同名变量，调用时也会按你交进去的值来计算。

**如果只把 return 换成 print，为什么能看到 78，却算不出含车费的总额？**

`print` 把 78 显示在屏幕上。函数执行到结尾没有明确返回值时，调用的结果是 `None`，表示这里没有提供一个可用的金额。执行 `None + 16` 会报 TypeError。想继续计算，就得把 78 返回给调用者。

## 位置参数与关键字参数

```python
def cost(price, count=1, *, delivery=0):
    return price * count + delivery

print(cost(6))                      # 6
print(cost(6, 3))                   # 18
print(cost(count=3, price=6))       # 18
print(cost(6, 3, delivery=2))       # 20
```

定义里写的名称叫形参，调用时传入的值叫实参。位置参数按次序匹配，关键字参数按名称匹配。同一个参数不能得到两次赋值。单独星号后的参数只能通过关键字传入，斜线 `/` 前的参数只能按位置传入。

## 接收不定数量的参数

```python
def inspect_args(*numbers, **options):
    print(numbers)
    print(options)

inspect_args(1, 2, 3, unit="kg", digits=2)
```

numbers 得到元组 `(1, 2, 3)`，options 得到字典 `{'unit': 'kg', 'digits': 2}`。调用时也能反向展开，`cost(*[6, 3], **{"delivery": 2})` 返回 20。

## 默认参数的计算时间

```python
def collect(value, items=None):
    if items is None:
        items = []
    items.append(value)
    return items

print(collect(1), collect(2))   # [1] [2]
```

默认值在执行 def 语句时计算一次。若直接写 `items=[]`，以后省略这个参数的调用会共用同一列表。需要每次独立时，在函数体里创建列表。

## 函数收到列表后会怎样

参数也会绑定到对象。函数内部通过参数修改列表，调用者能看到修改。若只是让参数换成另一个列表，调用方原来的名字仍然指向原对象。

```python
def add_one(values):
    values.append(1)

def plus_one(values):
    values = values + [1]
    return values

data = [7]
first = add_one(data)
second = plus_one(data)
print(first, data, second)
```

输出 `None [7, 1] [7, 1, 1]`。第一个函数到结尾没有显式返回值，调用结果为 None。第二个函数使用加号创建了新列表，传回调用者。要让使用者知道哪个函数会修改输入，可以在函数体开头的说明字符串中写明。

## 参数位置的限制

`def quote(price, /, count=1, *, tax=0):` 中，斜杠前的 price 只能按位置传，星号后的 tax 只能按关键字传，count 两种方式都行。先把单价乘数量，再把税额加上。

```python
def quote(price, /, count=1, *, tax=0):
    """计算含税总额，价格和税额的单位都是分。"""
    return price * count + tax

print(quote(120, 2, tax=10))
print(quote.__doc__)
```

试算结果为 250。`quote(120, 2, 10)` 没给 tax 写名字，会得到 TypeError。参数较多时，关键字能让调用处直接说明每个数字的用途。

## 练习

编写函数，返回一组数的最小值和最大值。空输入返回 None。测试包含负数和只有一个数的情况。

<details>
<summary>参考解答</summary>

```python
def bounds(*values):
    if not values:
        return None
    return min(values), max(values)

print(bounds(), bounds(-3, 7, 0), bounds(5))  # None (-3, 7) (5, 5)
```

逗号将两个值打包成一个元组，调用者可以再解包。

</details>
