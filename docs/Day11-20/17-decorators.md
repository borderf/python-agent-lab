# 第 17 课　闭包与装饰器

函数定义在另一个函数内部时，内层函数可以继续使用外层函数的局部变量。即使外层调用已经结束，返回的内层函数仍能访问这些绑定。

## 闭包

```python
def multiplier(factor):
    def apply(n):
        return n * factor
    return apply

double = multiplier(2)
triple = multiplier(3)
print(double(8), triple(8))  # 16 24
```

multiplier 的两次调用分别产生两个环境，factor 分别为 2 和 3。返回的是 apply 本身，因此之后还能给它一个 n。这种函数和它引用的外层绑定共同构成闭包。

## 装饰器的执行过程

```python
from functools import wraps

def counted(func):
    calls = 0

    @wraps(func)
    def wrapper(*args, **kwargs):
        nonlocal calls
        calls += 1
        print("调用次数", calls)
        return func(*args, **kwargs)

    return wrapper

@counted
def square(x):
    return x * x

print(square(3))
print(square(x=4))
```

定义 square 后立即执行的装饰过程，相当于 `square = counted(square)`。之后每次调用 square 时，先进入 wrapper，再由它调用原函数。两次返回值为 9、16，计数依次为 1、2。

`nonlocal calls` 使赋值作用到外层函数的 calls。`wraps` 保留被包装函数的名字和文档等信息。若忘写内层的 return，包装后的调用会返回 None。若忘写外层的 return，square 这个名字本身就会变成 None。

## 外层名字在什么时候取值

下面准备三个无参数函数，分别希望返回两倍、三倍和四倍的 10。先猜第一行会不会得到 20、30、40。

```python
def make_rules():
    rules = []
    for factor in (2, 3, 4):
        rules.append(lambda: 10 * factor)
    return rules

print([rule() for rule in make_rules()])
```

三个函数都读同一个外层变量。建立函数时只保存访问该变量的方式，真正调用时循环已结束，factor 为 4，结果是 `[40, 40, 40]`。若要在每轮保留当时的值，可以利用默认参数在定义函数时就求值的特点。

```python
def make_fixed_rules():
    return [lambda n=factor: 10 * n for factor in (2, 3, 4)]

print([rule() for rule in make_fixed_rules()])
```

这次得到 `[20, 30, 40]`。也可以像本课开头的 multiplier 一样，每轮单独调用一次外层函数，让每个函数有各自的环境。后面在循环里给一组界面按钮指定操作时，也要留意函数到底在什么时候执行。

## 练习

把计数改为只统计正常返回的调用。若目标函数执行中抛出异常，应不增加次数。

<details>
<summary>参考解答</summary>

在 wrapper 中先写 `result = func(*args, **kwargs)`，接着增加 calls 并打印，最后 `return result`。异常会让调用提前离开这段代码。这个演示只处理串行调用，多线程共享计数还要考虑同步。

</details>
