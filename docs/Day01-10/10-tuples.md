# 第 10 课　元组、打包与解包

元组（tuple）是不可变序列。坐标的横、纵分量，日期的年、月、日等固定数量、各有含义的值，可以用元组组织。

## 创建与访问

```python
point = 3, 4
print(point[0], point[-1], len(point))
print(tuple([1, 2, 3]))             # (1, 2, 3)
print(type((7)), type((7,)))        # int 和 tuple
print(() + point, point[::-1])      # (3, 4) (4, 3)
```

单元素元组要写逗号。括号也可以仅用于改变运算顺序。和列表一样，元组能遍历、切片、查找和计数，但不能直接替换其中的元素。

## 打包与解包

```python
record = "A12", 86, 91, 78
name, *scores = record
print(name, scores)         # A12 [86, 91, 78]
first, *middle, last = range(5)
print(first, middle, last)  # 0 [1, 2, 3] 4
x, y = 3, 4
x, y = y, x
print(x, y)                 # 4 3
```

把多个值组合在一起叫打包。将各项分配给多个名字叫解包。没有星号时，名字个数和元素个数必须相等。带星号的名字接收剩下的元素，结果是列表，可能为空。

## 不可变的范围

```python
item = ("书目", ["甲"])
item[1].append("乙")
print(item)   # ('书目', ['甲', '乙'])
```

元组中第二个位置始终指向同一份列表，列表内部的内容仍可修改。`item[1] = []` 则试图更换元组中的引用，会报 TypeError。选择容器时先看数据是否需要增删替换。对固定元组字面量的计时可能利用了编译器已有的常量，不能用来判断所有构造方式的快慢。

## 把两组数据配成对

假定姓名和分数分别保存在两个列表中，同一位置的两项属于同一个人。内置函数 zip 可以同时从多个序列里取值。每次产生一个元组，for 后的两个名字分别接收这两项。

```python
names = ["张玥", "林峰", "张原"]
scores = [86, 71, 93]
pairs = list(zip(names, scores, strict=True))
print(pairs)
for name, score in pairs:
    if score >= 80:
        print(name, score)
```

依次打印完整的三条记录和张玥、张原的成绩。试着去掉最后一个分数。默认的 zip 会在最短的一组耗尽时结束，最后一位同学就消失了。这里需要一一对应，使用 `strict=True` 让不相等的长度暴露出来。若要处理长度本来就不同的两组资料，先决定多出来的项应该丢弃、补空还是单独报告。

已知 pairs，要再拆回两组，可以写 `names2, scores2 = zip(*pairs)`。星号在函数调用处把三条记录分别作为参数传给 zip，得到的两个结果都是元组。空列表没有可拆的两列，应先处理。

## 练习

有三条记录 `[("甲", 3), ("乙", 7), ("丙", 5)]`。直接在 for 后面解包，计算总数，并输出数量最大的记录。

<details>
<summary>参考解答</summary>

```python
rows = [("甲", 3), ("乙", 7), ("丙", 5)]
total = 0
best = rows[0]
for name, amount in rows:
    total += amount
    if amount > best[1]:
        best = name, amount
print(total, best)  # 15 ('乙', 7)
```

初始化使用了第一项，因此要求 rows 非空。

</details>
