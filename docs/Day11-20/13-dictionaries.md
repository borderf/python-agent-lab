# 第 13 课　字典与键值映射

字典（dict）把一个键和一个值关联起来。列表通过位置访问，字典通过键访问。键必须可哈希且在同一字典里唯一，值可以是任意对象。

## 创建和更新

```python
book = {"title": "远山", "pages": 96}
book["pages"] += 8
book["author"] = "林川"
print(book["pages"])                 # 104
print(book.get("year", "未提供"))      # 未提供
print("远山" in book)                 # False
print("远山" in book.values())        # True
```

`book[key]` 读取不存在的键会引发 KeyError。get 可以给缺失键提供默认值。若键存在但值为 None，get 仍返回 None。判断字段有没有提供，直接用 `key in book`。

## 遍历与删除

```python
prices = dict(apple=4, pear=3)
prices.update(pear=5, plum=7)
for name, price in prices.items():
    print(name, price)
print(prices.pop("plum"))  # 7
print(prices.pop("kiwi", 0))  # 0
```

Python 3.12 字典按键的插入顺序迭代。更新已有键的值不会把它移到末尾。`keys()`、`values()`、`items()` 提供键、值和键值对的动态视图。遍历时要增删键，可以先取 `list(prices)` 作为快照。

## 例题　词频和分组

```python
words = "red blue red green blue red".split()
counts = {}
for w in words:
    counts[w] = counts.get(w, 0) + 1
print(counts)  # {'red': 3, 'blue': 2, 'green': 1}
print({k: v for k, v in counts.items() if v >= 2})
```

第一次碰到 red 时，get 返回 0，赋值后计数为 1。第二次就能取回这个 1。若每个键下需要保存多条记录，可以用 setdefault 在键缺失时建立一个新列表。

```python
groups = {}
for word in ["map", "moon", "sea"]:
    groups.setdefault(word[0], []).append(word)
print(groups)  # {'m': ['map', 'moon'], 's': ['sea']}
```

## 字典推导式与合并

有一份商品目录和当天的临时调价表，要求临时价格优先，并列出调价后不足 10 元的商品。

```python
normal = {"笔": 6, "本": 10, "尺": 4}
daily = {"本": 8, "盒": 12}
today = normal | daily
cheap = {k: v for k, v in today.items() if v < 10}
print(normal["本"], today["本"])
print(cheap)
```

合并产生一个新字典，同名键采用右侧的值，原价仍为 10。推导式中冒号左边确定键，右边确定值，得到 `{"笔": 6, "本": 8, "尺": 4}`。若直接执行 `normal.update(daily)`，原表也会被改变。

## 从编号查记录

```python
books = [{"id": 7, "name": "诗选"}, {"id": 9, "name": "游记"}]
by_id = {book["id"]: book for book in books}
print(by_id[9]["name"])
print(9 in by_id, "游记" in by_id)
```

按键找 9 就拿到第二条记录，再按 name 取出书名。in 检查键，因此输出 True、False。编号重复时后一条会覆盖前一条。要求唯一时可以比较 `len(by_id)` 和 `len(books)`，不相等就要回头检查原始数据。

## 练习

将 `[("甲", 80), ("乙", 91), ("甲", 96)]` 汇总为每个人的最高分。直接用 dict 转换有什么隐患？

<details>
<summary>参考解答</summary>

```python
best = {}
for name, score in [("甲", 80), ("乙", 91), ("甲", 96)]:
    best[name] = max(best.get(name, score), score)
print(best)
```

直接转换时后一个同名键覆盖前一个。交换两条甲的顺序就能发现错误。这里选择最大值，与输入顺序无关。

</details>
