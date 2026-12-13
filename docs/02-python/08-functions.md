# 08　把筛选规则写成可以反复调用的函数

朋友想查免费活动，你想看 50 元以内的室内课。如果每次都复制一段循环，下次调整“预算包含上限”的规则时就很容易漏改。把每次变化的部分当作输入，把共同的处理过程起个名字。

## 先约定输入和输出

在 `weekend-lab` 新建 `filters.py`，文件名避开 python、json 等工具名。

```python
def select_events(rows, budget, *, inside_only=False):
    """按预算和室内偏好筛选，保留原顺序。"""
    result = []
    for row in rows:
        if row["price"] > budget:
            continue
        if inside_only and not row["indoors"]:
            continue
        result.append(row)
    return result
```

def 后面是函数名。rows、budget 是调用者要交进来的参数。星号后面的参数在调用时要写名字，省略 inside_only 就用 False。这样读到 `inside_only=True` 时直接知道打开了什么。

定义函数时 Python 先记住做法。单独运行这个文件终端没有输出，属于正常现象。把下面的代码放进同目录的 `try_filter.py`。

```python
from filters import select_events

rows = [
    {"title": "观鸟", "price": 0, "indoors": False},
    {"title": "蓝晒", "price": 39, "indoors": True},
]
cheap = select_events(rows, 0)
inside = select_events(rows, 50, inside_only=True)
print(cheap)
print(inside)
print(select_events([], 100))
```

运行 `python try_filter.py`，三次分别得到只含观鸟、只含蓝晒和空列表。一个 py 文件可以作为模块供别的文件导入。导入时顶层语句会执行，别在 filters 顶层放一个等待用户输入的 input。

## 三个值得主动制造的错误

1. 把 return 缩进到循环里面。第二次调用会碰到什么？第一项被跳过后才会到达第二项。如果输入空列表，循环一次也不执行，函数结果变成 None。再传两场都符合条件的活动，就只能收到第一场。
2. 把 return 换成 print。能看到屏幕输出，但 cheap 里是 None。想把结果继续计数、排序或转成网页，必须把值返回给调用者。
3. 写 `select_events(rows, 50, True)`。会看到 TypeError，第三个位置没有留给匿名参数。恢复关键字写法。

result 每次调用都新建，函数外部不能直接读取它，这叫局部作用域。不要把空列表写成参数默认值再往里追加，那样下一次可能读到上一次留下的内容。

## 练习

另写一个函数，从筛选结果中选最短的一场。给样例补上 minutes 字段。没有结果时返回 None，两场一样长时保留排在前面的一场。

<details>
<summary>做完再看参考解法</summary>

```python
def shortest(rows):
    best = None
    for row in rows:
        if best is None or row["minutes"] < best["minutes"]:
            best = row
    return best

print(shortest([]))
print(shortest([{"minutes": 60, "id": "a"}, {"minutes": 60, "id": "b"}]))
```

第一次返回 None，第二次返回 a。`or` 左侧已经成立时右侧不会执行，第一次就不会在 None 上读 minutes。把小于换成小于等于会改变同长时的取舍。

</details>
