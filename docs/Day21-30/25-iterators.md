# 第 25 课　迭代器与生成器

能由 for 逐项访问的对象叫可迭代对象。执行 iter 可以从中获得迭代器。迭代器记住读取进度，每调用一次 next 就取下一项。

```python
names = ["甲", "乙"]
it = iter(names)
print(next(it))         # 甲
print(next(it))         # 乙
print(next(it, "结束"))  # 结束
print(list(it))         # []
print(list(names))      # ['甲', '乙']
```

末尾若不提供默认值，next 会引发 StopIteration。for 自动处理这个结束信号。对列表再次执行 iter 可获得新的读取位置，遍历完的迭代器本身不会重置。

## 用 yield 定义生成器

```python
def steps(limit):
    n = 1
    while n <= limit:
        yield n
        n *= 2

g = steps(10)
print(next(g))    # 1
print(list(g))    # [2, 4, 8]
```

含 yield 的生成器函数在调用时先创建生成器对象。第一次取值才开始执行函数体。yield 交出当前结果并保留局部变量，下一次取值从它后面继续。return 结束整个生成器。

## 生成器表达式

```python
squares = (x * x for x in range(1, 5))
print(sum(squares))   # 30
print(sum(squares))   # 0
```

与列表推导式相比，生成器不预先保存所有输出项。对大文件逐行转换再求和，通常能减少中间存储。若下一步必须反复访问结果，可以主动转成列表。

## 同一份输入能读几次

```python
data = (int(s) for s in ["3", "7", "2"])
print(sum(data))
print(list(data))
```

输出为 12 和空列表。sum 为了求和已经把 data 取完。若还要知道平均值，可以在同一轮同时记录总数和个数。

```python
def stats(lines):
    total = count = 0
    for line in lines:
        value = int(line)
        total += value
        count += 1
    return total, total / count if count else None

print(stats(iter(["3", "7", "2"])))
print(stats(iter([])))
```

这一版对空输入返回 `(0, None)`，可以区分没有样本与样本平均值恰好为零。把传入的对象换成每行一个整数的文本文件也能工作。此处只保留两个累计量，不需要提前知道文件共有多少行。但要精确列出所有数的排序结果，仍需要存储数据或使用外部排序。

## 练习

编写相邻差值生成器。输入 `[4, 9, 6]` 得到 5、-3，空输入或只有一项时不产生结果。

<details>
<summary>参考解答</summary>

```python
def changes(values):
    it = iter(values)
    try:
        last = next(it)
    except StopIteration:
        return
    for current in it:
        yield current - last
        last = current

print(list(changes([4, 9, 6])))
```

只保留上一次读到的值，即使输入是不能按位置访问的迭代器也能使用。

</details>
