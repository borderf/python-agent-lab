# 第 09 课　列表方法、推导式与拷贝

方法是通过对象调用的函数。`a.append(5)` 中，a 是一个列表，点号后面是方法名，5 是传给方法的参数。

## 常用操作

| 方法 | 作用 | 使用时注意 |
| --- | --- | --- |
| `append(x)` | 追加一项 | 传入列表时整体作为一项 |
| `extend(xs)` | 逐项追加 | 字符串会按字符展开 |
| `insert(i,x)` | 在指定位置插入 | 后方元素要移动 |
| `remove(x)` | 删除第一个匹配值 | 不存在时引发 ValueError |
| `pop(i)` | 删除并返回该处的值 | 默认最后一项，空列表会报错 |
| `index(x)`、`count(x)` | 查位置、计次数 | 未找到时前者报错，后者返回 0 |
| `reverse()`、`sort()` | 原地翻转、排序 | 返回 None |
| `clear()` | 移除所有元素 | 原列表对象仍存在 |

```python
a = [3, 1]
a.append([2, 4])
print(a)         # [3, 1, [2, 4]]
a.pop()
a.extend([2, 4])
print(sorted(a), a)  # [1, 2, 3, 4] [3, 1, 2, 4]
result = a.sort(reverse=True)
print(result, a)     # None [4, 3, 2, 1]
```

## 列表推导式

```python
squares = []
for n in range(1, 8):
    if n % 2:
        squares.append(n ** 2)
print(squares)
print([n ** 2 for n in range(1, 8) if n % 2])
```

两种写法都得到 `[1, 9, 25, 49]`。读推导式时，先看数据从哪里来，再看保留条件，最后看左端的计算。要执行多步判断或报告错误时，普通循环更清楚。

## 对象引用与二维列表

```python
a = [[0] * 3] * 2
a[0][1] = 7
print(a)   # [[0, 7, 0], [0, 7, 0]]
b = [[0] * 3 for _ in range(2)]
b[0][1] = 7
print(b)   # [[0, 7, 0], [0, 0, 0]]
```

第一种写法只创建了一份内层列表，外层的两个位置都引用它。第二种每轮重新创建一行。`copy = b.copy()` 只复制外层，这叫浅拷贝。对整数矩阵可用 `[row.copy() for row in b]` 逐行复制。相等比较 `==` 比较值，`is` 检查是否同一个对象。

## 边遍历边删除会怎样

图书馆要清除库存为零的记录。先在一小段数字上试验。

```python
stock = [0, 0, 3, 0, 8]
for value in stock:
    if value == 0:
        stock.remove(value)
print(stock)  # [0, 3, 8]
```

删掉第一个 0 后，第二个 0 移到了下标 0。下一轮读取下标 1 时却读到了 3，紧跟着的 0 被跳过。可以先生成一份满足条件的新列表。

```python
stock = [0, 0, 3, 0, 8]
other = stock
stock[:] = [n for n in stock if n > 0]
print(stock, other, stock is other)
```

结果是 `[3, 8] [3, 8] True`。切片赋值替换了原列表的内容，因此 other 也能看到变化。若写成 `stock = [n for n in stock if n > 0]`，只有 stock 指向新列表。先想清其他地方应不应该看到这次修改，再选择写法。

## 练习

生成三行三列的列表，主对角线全为 1，其余位置为 0。另写一份独立副本，改动后验证原件。

<details>
<summary>参考解答</summary>

```python
matrix = [[int(i == j) for j in range(3)] for i in range(3)]
other = [r.copy() for r in matrix]
other[0][0] = 8
print(matrix[0][0], other[0][0])  # 1 8
```

</details>
