# 第 12 课　集合及集合运算

集合（set）保存互不重复的可哈希元素。判断一个标识是否出现过、求两组对象的共同部分、查找新增和缺失内容，都很适合使用集合。

## 创建、增删与查找

```python
a = {2, 3, 3, 7}
print(len(a), 3 in a)  # 3 True
b = set("banana")
print(sorted(b))       # ['a', 'b', 'n']
a.add(8)
a.discard(100)
print(sorted(a))       # [2, 3, 7, 8]
```

空集合用 `set()` 创建，`{}` 表示空字典。discard 在元素不存在时什么也不做，remove 则会引发 KeyError。集合不提供按下标访问的接口。需要稳定输出时可对同类元素排序。

## 交、并、差与包含关系

```python
a = {"甲", "乙", "丙"}
b = {"乙", "丙", "丁"}
print(a & b)       # 两边都有
print(a | b)       # 至少一边有
print(a - b)       # 只有甲
print(a ^ b)       # 甲和丁
print({"甲"} <= a) # True
```

`a - b` 与 `b - a` 方向相反。`a | b` 产生新集合，`a.update(b)` 直接更新 a。集合推导式 `{x % 3 for x in range(10)}` 只留下三种余数。

## 哈希与相等

哈希值帮助集合缩小查找范围，出现冲突时还要判断元素是否相等。相等的可哈希对象必须有相同的哈希值。普通列表内容可以变，不能直接充当集合元素。只含可哈希对象的元组可以，包含列表的元组却不可以。若需要把一个集合作为另一个集合的元素，可用 `frozenset`。

```python
print(len({1, True, 1.0}))    # 1
print(frozenset([1, 2]) == frozenset([2, 1]))  # True
```

## 例题　按第一次出现的顺序去重

集合能记录某个编号出现过。要保留第一次出现的先后次序，可以再准备一个列表。每次读到编号，先判断是否已经见过。

```python
visits = [8, 3, 8, 5, 3, 6]
seen = set()
first = []
repeated = set()
for number in visits:
    if number in seen:
        repeated.add(number)
    else:
        first.append(number)
        seen.add(number)
print(first)              # [8, 3, 5, 6]
print(sorted(repeated))   # [3, 8]
```

前三步依次是保存 8、保存 3、把已经见过的 8 记为重复。直接写 `list(set(visits))` 也能消除重复，却无法依赖结果按第一次出现的顺序排列。

为什么不直接在 first 里查找？假如每个编号都不同，处理第 1000 个编号时，顺序查找可能要逐项对照前面 999 个编号。集合多用了一份存储，在常见的哈希分布下能用较少的比较完成查找。集合适合反复判断大量数据的成员关系。

## 练习

已报名的编号为 1、2、4、6，实际到场为 1、2、2、5。找出缺席者和临时参加者。为什么无法从到场集合中看出重复签到？

<details>
<summary>参考解答</summary>

```python
registered = {1, 2, 4, 6}
records = [1, 2, 2, 5]
present = set(records)
print(sorted(registered - present), sorted(present - registered))  # [4, 6] [5]
print(len(records) - len(present))  # 1 次重复
```

集合只保存不同的值。要统计每个编号出现多少次，使用下一课的字典。

</details>
