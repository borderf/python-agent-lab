"""Python 基础机制课的“问题驱动长讲”正文（替代分节拼贴成为展开主线，原文折叠保留）。"""

PY_NARRATIVES = {
    "01.02": r"""## 引子 · 四行导入记录，究竟要保留几行？

上一课能数出多少行有效。现在文件里没有空行，直接数得到 4。可是同事说“只收到两份制度”，另一个人又说“应该导入三个版本”。谁算错了？

| 行号 | 制度编号 | 版本 |
| --- | --- | --- |
| 1 | F2 | 1 |
| 2 | F1 | 1 |
| 3 | F2 | 1 |
| 4 | F2 | 2 |

先用手遮住版本列。我们要先保留输入顺序，再查哪些编号重复。等这两件事都能做到，再揭开版本列。每一层的代码都能单独运行。

## 第一层 · list 列表，按原顺序留住每一条

### 先创建列表，按位置读一项

拿一对方括号，把读到的编号依次放进去，逗号隔开。先别管重复，第一件事是能还原文件。

```python
ids = ["F2", "F1", "F2", "F2"]
print(len(ids))
print(ids[0], ids[1], ids[-1])
print(ids[1:3])
```

三行结果分别是 `4`、`F2 F1 F2`、`['F1', 'F2']`。第一条的下标是 0，所以要取文件第 2、3 行，就从下标 1 开始，在下标 3 之前停。`-1` 表示倒数第一项。

试把 `ids[1:3]` 换成 `ids[3:8]`，只会得到剩下的一项。单独取 `ids[4]` 则会报 `IndexError`。切片可以少拿几条，单独取一项必须有那个位置。

### 再增删和修改，观察谁变了

```python
ids = ["F2", "F1"]
ids.append("F2")
ids.append("F2")
print(ids)
ids[1] = "F3"
last = ids.pop()
print(last, ids)
```

第一次打印还原了四行。赋值只替换第二项，`pop()` 取出并删除最后一项。第二次打印得到 `F2 ['F2', 'F3', 'F2']`。下面重新从两条记录开始，试试把追加的结果存到另一个名字里。

```python
ids = ["F2", "F1"]
result = ids.append("F3")
print(ids, result)
```

列表多了 F3，`result` 却是 `None`。`append` 直接修改原列表，没有把列表再返回一次。若写成 `ids = ids.append("F3")`，下一次就无法用 ids 继续追加了。

### 按值找、按位置删，分别用在哪

```python
ids = ["F2", "F1"]
ids.extend(["F2", "F3"])
ids.insert(1, "F4")
print(ids.index("F2"), ids.count("F2"))
ids.remove("F2")
del ids[0]
print(ids)
```

`extend` 逐项追加，`insert` 在指定下标前插入。现在列表是 `["F2", "F4", "F1", "F2", "F3"]`，所以第一个 F2 的下标为 0，总共出现 2 次。`remove` 只删第一个匹配值，`del` 再按位置删除 F4，最后剩 `["F1", "F2", "F3"]`。试着把 `extend` 换成 `append`，看看 F2 和 F3 是作为两项追加，还是作为一整个列表追加。

### 先做对照 · 赋值后有几份列表

```python
ids = ["F2", "F1"]
alias = ids
snapshot = ids[:]
print(ids == snapshot, ids is snapshot)
alias.append("F3")
print(ids, snapshot)
```

`==` 比较内容，`is` 检查是否为同一个对象。第一行输出 `True False`。`alias` 和 ids 指向同一份列表，所以第二行只有左侧多出 F3。`snapshot` 是切片得到的另一份列表。

@@PRINCIPLE:2.1@@

### 补充 · 为什么取最后一个和删除第一个代价不同

在 CPython 里，列表把指向各项的引用依次放在大小相同的位置里。知道下标就能直接算出位置。删除第一个位置时，后面的引用却要依次往前移。

把长度叫作 n。用 `O(1)` 表示工作量不随 n 增长，`O(n)` 表示工作量随 n 线性增长。按下标读取是前一种，`pop(0)` 是后一种。尾部追加通常有预留空间，偶尔需要扩容搬移，因此连续追加时每次的**均摊**代价是 `O(1)`。如果一直从头部取任务，可以用 `collections.deque` 的 `popleft()`。

### 补充 · 把上一课的循环写成列表推导式

```python
raw = [" F2 ", "  ", " F1 "]
ids = []
for item in raw:
    if item.strip():
        ids.append(item.strip())

compact = [item.strip() for item in raw if item.strip()]
print(ids, compact, ids == compact)
```

先读推导式中间的 `for`，再读右边的 `if`，最后看左边把什么放进结果。两种写法都得到 `['F2', 'F1']`。如果还要记录无效行号，用普通循环更容易逐步检查。

**试一下。** 只知道编号 F1，没告诉你它在第几项，能直接算出位置吗？用 `"F1" in ids` 查找时，程序得逐项比较。下一步只关心某个编号出现过没有。

## 第二层 · set 集合，区分出现次数和不同编号数

### 先让同一个编号出现三次

```python
ids = ["F2", "F1", "F2", "F2"]
seen = set(ids)
print(len(ids), len(seen))
print("F2" in seen, "F3" in seen)
seen.add("F2")
print(len(seen))
seen.discard("F1")
print(sorted(seen))
```

依次得到 `4 2`、`True False`、`2` 和 `['F2']`。列表记下四次出现，集合只保留两个不同编号。重复添加 F2 不会增加大小。`discard` 移除指定值，即使它已经不存在也不会报错。`sorted` 只是为了按固定顺序显示。

### 边读边去重，还能保留首次出现的顺序吗

空集合写作 `set()`。用它记住见过的编号，再用一份列表记录首次出现的先后顺序。先遮住最后两行，预测第 3 行输入会不会改变结果。

```python
seen = set()
ordered = []
for code in ["F2", "F1", "F2", "F2"]:
    if code not in seen:
        seen.add(code)
        ordered.append(code)
    print(code, ordered)
```

第一轮留下 F2，第二轮追加 F1。后两轮列表不再变化。直接遍历集合无法保证这个顺序，按字母排序又会让 F1 跑到前面。

### 原理精讲 · 集合怎样判断“见过”

先用 `hash("F2")` 观察编号对应的整数，这个整数叫哈希值。集合借它缩小查找范围，再比较候选元素是否相等。不同值可能得到相同的哈希值，称为碰撞，这时还得继续查找和比较。哈希值无需手算，也不要把它当作永久编号。

对于这些短编号，集合成员查询平均是 `O(1)`。列表查一次最多比较 n 项，若对每条新记录都从头扫一遍，整批工作量可能达到 `O(n²)`。集合为快速判断多占了一份存储空间。

### 补充 · 比较两次导入

```python
old = {"F1", "F2"}
new = {"F2", "F3"}
print(sorted(new - old))
print(sorted(new & old))
print(sorted(new | old))
print(sorted(new ^ old))
```

差集给出新增的 F3，交集给出两批都有的 F2，并集给出全部编号，对称差集给出只在一批里出现的 F1 和 F3。若要求一个也没删，检查 `old <= new`。本例会得到 `False`。

现在揭开版本列。刚才第 4 行也被跳过了，但 F2 的第 2 版必须留下。集合按我们交给它的值去重，需要先把“同一条记录”的定义改好。

## 第三层 · tuple 元组，把编号与版本作为一个整体

### 创建、取值和解包

```python
row = ("F2", 2)
print(row[0], row[1])
code, version = row
print(code, version)
print(row == ("F2", 1))
print(len({("F2", 1), ("F2", 1), row}))
```

前两行都得到 `F2 2`。`code, version = row` 依次取出两个字段，叫解包。第三行是 `False`，最后得到 2。只改一个版本号，集合就可以区分两份记录了。

### 原理精讲 · 为什么不能给元组的一项重新赋值

列表允许用 `ids[1] = "F3"` 换掉一项。元组创建后，每个位置指向的对象就固定下来。试着单独运行 `row = ("F2", 2)` 和 `row[1] = 3`，会得到 `TypeError`。要表示新版本，可以创建 `(row[0], 3)`。

```python
row = ("F2", ["VPN"])
row[1].append("草稿")
print(row)
```

输出 `('F2', ['VPN', '草稿'])`。第二个位置仍指向原来的列表，改变的是列表里面的内容。`("F2", 2)` 可以放进集合，`("F2", ["VPN"])` 却不行，因为里面的列表不能计算哈希值。只有各项都可哈希，元组才能用来做集合元素。

**补充。** 只有一个字段时写 `("F2",)`。去掉逗号，`("F2")` 就只是一个字符串。若确实需要用一组无序标签作为集合元素，可以用 `frozenset(["VPN", "草稿"])` 创建不可修改的集合。

## 第四层 · dict 字典，从编号查到对应的版本

### 先存一对键和值，再试第二次写入

集合能回答“有没有 F2”。现在同事要问“F2 最新是第几版”。用字典把编号和版本对应起来，冒号左边是键，右边是值。

```python
latest = {"F2": 1}
latest["F1"] = 1
latest["F2"] = 2
print(latest["F2"], len(latest))
print("F3" in latest, latest.get("F3"))
for code, version in latest.items():
    print(code, version)
```

第一行是 `2 2`，修改已有键不会多出一项。第二行是 `False None`，`in` 检查键，`get` 在缺键时默认返回 `None`。直接取 `latest["F3"]` 会报 `KeyError`。`items()` 按键的插入顺序给出两对数据，更新 F2 没有把它排到最后。空字典写作 `{}`。

### 让旧版最后到达，检查“最新”的含义

```python
latest = {}
for code, version in [("F2", 2), ("F1", 1), ("F2", 1)]:
    if code not in latest or version > latest[code]:
        latest[code] = version
print(latest)
```

输出 `{'F2': 2, 'F1': 1}`。第一次遇到 F2 时，`or` 左边已经为真，程序无需读取还不存在的键。最后遇到 F2 时，已有版本更大，因此不覆盖。删掉判断再运行，看看“最后读到”和“版本最大”差在哪里。

### 需要保留所有版本时，一个键能对应多项吗

```python
history = {}
for code, version in [("F2", 1), ("F1", 1), ("F2", 2)]:
    versions = history.setdefault(code, [])
    versions.append(version)
print(history)
print(list(history.keys()), list(history.values()))
print({code: len(items) for code, items in history.items()})
```

第一次读到 F2 时，`setdefault` 把空列表放入字典并返回它。第二次读到 F2，返回的是已有列表。于是 F2 对应 `[1, 2]`，F1 对应 `[1]`。`keys` 和 `values` 分别列出键和值。最后一行是字典推导式，用每个列表的长度生成 `{'F2': 2, 'F1': 1}`。试把 `setdefault` 改成 `get`，看看只返回默认值却没有存回字典会发生什么。

### 原理精讲 · 字典为什么能用编号直接找值

字典和集合都用哈希表。查 `latest["F2"]` 时，先由键的哈希值定位候选位置，再核对键。遇到占用且不匹配的位置，CPython 会按规则继续探查。找到相等的键后就能读取对应的值。对这些短键，查找的平均代价为 `O(1)`。

@@DEPTH@@

**补充。** 如果只关心出现顺序而不需要版本，可以写 `list(dict.fromkeys(["F2", "F1", "F2"]))`。按顺序建立键，再把键转回列表，得到 `['F2', 'F1']`。如果要统计次数，用 `counts[code] = counts.get(code, 0) + 1`，初始的 counts 是空字典。

## 第五层 · 复制记录，给草稿加标签会影响原稿吗

### 先比较改一个字段和改一个列表

```python
a = {"owner": "IT", "tags": ["VPN"]}
b = a.copy()
b["owner"] = "客服"
b["tags"].append("草稿")
print(a)
print(b)
print(a is b, a["tags"] is b["tags"])
```

原稿的 owner 仍是 IT，标签却也多了“草稿”。最后一行打印 `False True`。先把两个字典画成两个方框，再决定需要画几份标签列表。

### 原理精讲 · 浅拷贝只复制外层

第一层的列表切片和这里的 `copy()` 都会创建一个新容器。替换 b 的 owner 只改了 b 的一项，调用 `append` 却是沿着两个字典共享的引用修改同一份列表。

@@CASE@@

### 补充 · 从一份干净的原稿重新验证

```python
a = {"owner": "IT", "tags": ["VPN"]}
b = a.copy()
b["tags"] = a["tags"].copy()
b["tags"].append("草稿")
assert a["tags"] == ["VPN"]
assert b["tags"] == ["VPN", "草稿"]
```

两条断言都通过时没有输出。如果先改坏原稿再复制，复制操作不会帮你恢复历史。多层嵌套且都要独立修改时，可以用 `from copy import deepcopy` 和 `b = deepcopy(a)`。只改一处时，复制那条路径就够了。

## 第六层 · 从一行文字中取出编号和版本

### 格式固定时先拆字符串

文件里若写的是 `"F2,2"`，用 `code, version = "F2,2".split(",")` 就能拆开，再用 `int(version)` 把文字转成整数。否则集合会把 `("F2", "2")` 和 `("F2", 2)` 当成两项。

### 位置不固定时，用正则表达式描述格式

```python
import re

logs = ["导入 F2-v1 成功", "跳过空行", "收到 F2-v2"]
rows = []
for line in logs:
    match = re.search(r"\b(F[0-9]+)-v([0-9]+)\b", line)
    if match:
        rows.append((match.group(1), int(match.group(2))))
print(rows)
```

得到 `[('F2', 1), ('F2', 2)]`。没有匹配的行会被跳过。`re.search` 找第一个匹配，`group(1)` 和 `group(2)` 分别拿到两对括号内匹配的文字。

### 原理精讲 · 匹配范围为什么会改变

`[0-9]` 表示一位数字，`+` 让它连续匹配一位或多位。`-v` 必须原样出现，`\b` 要求单词边界。在 `"收到 F2-v20"` 上分别保留和删除第二个 `+`。删掉后，第一位数字后面仍跟着数字，无法满足末尾边界，所以整段匹配失败。

**补充。** 一行里要找出全部编号时，用 `re.findall(r"F[0-9]+", "F2 F10")`，得到 `['F2', 'F10']`。若输入已是 JSON，用 JSON 解析器读取字段，不必猜引号和括号的层次。

## 收尾 · 回到开头的四行记录

| 想回答的问题 | 使用的结构 | 本例结果 |
| --- | --- | --- |
| 文件中依次出现了哪些编号 | 用 list 按顺序追加 | F2、F1、F2、F2 |
| 有多少个不同编号 | 用 set 保存编号 | 2 个 |
| 哪些版本需要导入 | 用 tuple 表示编号和版本，用 set 判重，首次出现时追加到 list | 第 1、2、4 行 |
| 每份制度目前的最高版本是多少 | 用 dict 从编号查版本 | F2 为 2，F1 为 1 |

现在合上示例。把第二层的输入换成四条带版本的元组，保持去重逻辑不变。先预测哪一轮开始与原来不同，再做本课验收。
""",

    "01.05": r"""## 引子：给 20 个函数加上“计时 + 失败重试”，难道复制粘贴 20 遍？

假设你写了 20 个函数：读配置、查工单、调模型、发通知……现在运维提了两个要求：每个函数都要记一下耗时（失败也要记）；只读网络请求超时时最多尝试 3 次（首次加两次重试），但每次重试前必须把上一轮打开的文件句柄关掉。

最笨的办法是把这 20 个函数体各包一层 `try/except` 和计时。三天后需求改成“重试间隔改成指数退避”，你得改 20 个地方，还一定会漏掉两三个。

要一次性解决这类问题，得先换一个看函数的眼光：**函数不是一段只能被执行的代码文本，它和整数、列表一样，是一个可以被传来传去的对象。** 这节课就从这句话出发，一路推出闭包、装饰器、异常和上下文管理器。你会发现它们不是四个孤立考点，而是同一件事的不同侧面：**怎样在不改原函数内部代码的前提下，安全地改变它的行为和资源边界。**

## 第一层：函数是一等公民——`def` 只是造了一个对象并给它贴了名字

执行 `def f(): ...` 时，Python 做两件事：在内存里创建一个函数对象（里面装着代码字节码、默认参数、定义时的作用域信息），然后把名字 `f` 绑定到这个对象上。既然它是对象，就能做对象能做的一切事：赋给另一个变量、放进列表或字典、当参数传给别的函数、当返回值返回。

```python
def add(a, b):
    return a + b

def sub(a, b):
    return a - b

ops = {"add": add, "sub": sub}     # 把函数放进字典，就是策略表
def run(fn, x, y):
    return fn(x, y)                # 把函数当参数传进去

print(run(ops["sub"], 10, 3))      # 7
alias = add                        # 名字 alias 和 add 指同一个函数对象
print(alias(2, 3), alias.__name__) # 5 add
```

最后那个 `ops = {"add": add, "sub": sub}` 看着不起眼，却是后端消除 `if/elif` 长链的标配。后面学到 `lru_cache`、命令分发、工具注册（第 63 课的 Agent 工具表就是这么做的），本质都是这张字典。

## 第二层：函数返回了，它的局部变量为什么还没死？——闭包

按一般直觉，函数一返回，里面的局部变量就该销毁了。看这段代码：

```python
def make_counter():
    count = 0                  # make_counter 的局部变量
    def inc(step=1):
        nonlocal count         # 声明：我要改的是外层那个 count，不是新建同名局部变量
        count += step
        return count
    return inc                 # 把内层函数返回出去

c1 = make_counter()
c2 = make_counter()
print(c1(), c1(), c2())        # 1 2 1
```

`make_counter()` 早就返回了，可是每次调 `c1()`，`count` 都接着上次的值往上加。为什么？

因为 Python 查找变量的规则是 **LEGB**：先找当前 Local（局部），找不到找 Enclosing（外层函数的局部），再找 Global（模块全局），最后找 Builtins（内置如 `len`）。当内层函数 `inc` 引用了外层变量 `count` 时，解释器知道这个变量在 `inc` 返回后还要用，就把它放进一个**单元格（cell）**里，挂在 `inc` 的 `__closure__` 上继续活着——这条“内层函数 + 它记住的外层变量”的组合，就叫**闭包（closure）**。

注意 `nonlocal count`：没有它，`count += 1` 会让 Python 认为你在 `inc` 里新建了一个局部变量，而右边又在读这个还没赋值的局部变量，直接抛 `UnboundLocalError`。`nonlocal` 和 `global` 都是“告诉编译器去外层找这个名字”的声明，区别只在 `nonlocal` 找外层函数、`global` 找模块顶层。

闭包最经典的坑是**晚绑定**：闭包记住的是**变量本身**，不是创建那一刻的值。看下面这个循环：

```python
# 错误版：三个 lambda 共用同一个循环变量 i
bad = [lambda: i for i in range(3)]
print("晚绑定结果：", [f() for f in bad])   # [2, 2, 2]，循环早就跑完，i 停在 2

# 修法 1：用默认参数把当前值在定义时就“拍快照”存下来
good = [lambda i=i: i for i in range(3)]
print("默认参数快照：", [f() for f in good])  # [0, 1, 2]

# 修法 2：套一层工厂函数，每次循环各开一个新闭包作用域
def make_fn(v):
    return lambda: v
good2 = [make_fn(i) for i in range(3)]
print("工厂函数：", [f() for f in good2])
```

为什么默认参数 `i=i` 有效？因为 **Python 默认参数在 `def` 执行那一刻只求值一次**，把当时的 `i`（0、1、2）存进了函数对象的 `__defaults__` 里，之后循环变量再怎么变都和它无关。（顺带记住这个机制的双刃剑：默认参数千万别写可变对象 `def f(x=[])`，否则所有调用共享同一个列表；写 `def f(x=None)` 进去再 `x = []` 才安全。）

@@PRINCIPLE:2.4@@

## 第三层：装饰器就是“包一层新函数，再把原名字指向它”

有了“函数是对象”和“闭包能记住状态”，装饰器其实一句话就说完了：

`@timer` 写在 `def work(): ...` 上面，**完全等价于** `work = timer(work)`。

```python
import time
from functools import wraps

def timer(fn):
    @wraps(fn)                       # 把原函数的 __name__、__doc__ 等元信息抄到 wrapper 上
    def wrapper(*args, **kwargs):    # *args / **kwargs 原样接住位置参数和关键字参数
        t0 = time.perf_counter()
        try:
            return fn(*args, **kwargs)   # 真正调用原函数，并把返回值交出去
        finally:
            # finally 保证成功返回和抛异常两条路都会记耗时
            print(f"[{fn.__name__}] 耗时 {(time.perf_counter() - t0)*1000:.2f} ms")
    return wrapper

@timer
def fetch_ticket(ticket_id, verbose=False):
    time.sleep(0.05)
    return {"id": ticket_id, "ok": True}

r = fetch_ticket("T-1", verbose=True)
print("函数名还是：", fetch_ticket.__name__, "| 返回值：", r)
```

拆开学两个细节：

- 为什么外层一定要 `return wrapper`？因为 `@timer` 期望右边是个函数对象，执行完 `work = timer(work)` 后，模块里的名字 `work` 已经指向新的 `wrapper` 了。原函数对象被闭包 `wrapper` 记住（变量 `fn`），并没有丢，只是以后外部调用都会先经过 `wrapper` 这道门卫。
- 为什么用 `@wraps(fn)`？不用它，`fetch_ticket.__name__` 会变成 `"wrapper"`，文档字符串也没了。测试框架按名字收集用例、FastAPI 读接口函数名和签名生成 OpenAPI 文档（第 20 课）时都会受影响。`wraps` 是专业装饰器的标配，不是装饰品。
- 为什么 `try ... finally` 而不是只在末尾 print？因为 `fn` 抛异常时，末尾的 `print` 根本走不到；`finally` 保证无论正常返回还是异常飞出，计时和日志都会执行（第 4 层还会把它升级成“失败也留下记录”的重试装饰器）。

## 第四层：装饰器本身带参数——三层函数是怎么嵌出来的

不带参数时 `@timer` 是一层调用；带参数时 `@retry(times=3, delay=0.2)` 看起来像多了一层，其实只是把“造装饰器的工厂”又往上提了一层：

执行顺序是：**先算 `retry(times=3, delay=0.2)`**（传进去的是配置参数）→ 它返回真正的装饰器 `decorator` → Python 再执行 `fetch = decorator(fetch)`（传进去的是函数 `fn`）。

记住这个口诀：“**带括号先算括号里的，拿到装饰器再贴函数**”，三层嵌套就永远不会写乱：

```python
import time
from functools import wraps

def retry(times=3, delay=0.1):
    if times < 1 or delay < 0:
        raise ValueError("至少尝试一次，等待时间不能为负")
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            last_err = None
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)      # 成功就立刻 return，不再重试
                except TimeoutError as e:           # 只重试超时这类瞬态故障；ValueError 等逻辑错误直接抛出
                    last_err = e
                    print(f"第 {attempt} 次失败：{type(e).__name__}: {e}")
                    if attempt < times:
                        time.sleep(delay * (2 ** (attempt - 1)))  # 指数退避：0.1, 0.2, 0.4...
            raise last_err                          # 次数用尽，把最后一次异常抛给调用方
        return wrapper
    return decorator

attempts = {"n": 0}

@retry(times=3, delay=0.05)
def unstable():
    attempts["n"] += 1
    if attempts["n"] < 3:
        raise TimeoutError("模拟网络超时")
    return "成功"

print("返回值：", unstable(), "| 实际尝试次数：", attempts["n"])
```

注意两个工程细节：

1. 这里只把示例约定的 TimeoutError 当成可恢复错误。ValueError 表示输入格式错误，继续使用同一个参数不会修好它。实际接入时要核对客户端库抛出的异常类型，避免用裸 except 捕获程序退出和中断信号。
2. 判断“能不能重试”要看错误性质：网络超时、临时连接断开、HTTP 429/503 值得退避重试；参数校验失败、权限不足、余额不够，重试 100 次也是同样的结果。而且**带副作用的写操作（建单、扣款）重试前必须保证幂等**（同一个请求重复执行不会重复建单），这一点到第 61、65 课会反复讲。

这段 `retry` 适用于同步函数。以后给 `async def` 写的模型客户端加重试时，先问一个问题，调用 `fn(...)` 的那一刻，请求真的发出去了吗？第 12 课会用一次超时演示为什么这里的 `try` 可能完全捕获不到它。
还有两种形态知道存在即可，不用硬背模板：

- **给类加装饰器**。类定义完成后执行 `MyClass = decorator(MyClass)`。装饰器收到的是类对象，例如可以把它登记到注册表，再原样返回。
- **带状态的装饰器用类实现**：不想写三层嵌套函数，就写一个类，在 `__init__` 里存配置和计数器，在 `__call__(self, *args, **kwargs)` 里写调用逻辑——实例能当函数调用，就是因为 Python 会去找它的 `__call__` 方法（这叫“协议”：不靠继承谁，靠实现特定魔术方法融入语法）。

再看三个容易混淆的用法。先判断传进去的是什么对象，再看返回的对象将由谁调用。

- `@lru_cache(maxsize=None)`（或 `@cache`）：缓存函数返回值，相同入参直接查缓存不重算。**前提是所有入参都可哈希**（第 7 课的知识立刻接上了：传 list 进去会报 `TypeError: unhashable type`），所以缓存一般只加在纯函数（同样输入永远同样输出、无副作用）上。
- `functools.partial(fn, timeout=3)` 先绑定部分参数，返回一个可调用对象。调用 `partial` 时函数体还没执行。它常用来生成带默认配置的回调。
- 第 9 课的 `staticmethod`、`classmethod`、`property` 是内置装饰器。给普通实例方法加 `lru_cache` 还要考虑 `self`，它参与缓存键的计算，缓存条目也会保留对实例的引用，直到条目被淘汰或清空。

@@PRINCIPLE:2.5@@

## 第五层：代码写一半抛异常了，打开的文件怎么办？——异常与 with

装饰器管的是“函数调用的前后”，可函数里面还有文件、数据库连接、网络会话、临时目录。它们的特点是：**借来的时候容易，还的时候经常忘。**

先看 Python 的异常处理骨架，执行顺序一定要能在脑子里过一遍：

```python
def parse_count(raw):
    try:
        n = int(raw)               # 可能抛 ValueError
    except ValueError as e:
        print("输入不是整数，按 0 处理：", e)
        n = 0
    else:
        print("只有 try 没抛异常时才走这里")  # else 是可选的
        n = n * 2
    finally:
        print("不管前面走哪条路，finally 一定执行（return 之前也会执行）")
    return n

print("结果：", parse_count("21"))
print("---")
print("结果：", parse_count("abc"))
```

自定义异常就继承 `Exception`，起一个业务能看懂的名字（如 `class PolicyNotFoundError(Exception): pass`）。抛自定义异常再带一句 `raise PolicyNotFoundError("制度 R7 不存在") from e` 可以把原始异常链起来，排查时既能看到业务结论，又不丢底层根因。

但 `try/finally` 写清理代码有个麻烦：每次开文件都得自己写 `try ... finally: f.close()`，嵌套三层资源缩进就很深。上下文管理器协议就是为“**无论中间发生什么，退出这块代码块时都自动清理资源**”而生的：

- 任何类实现 `__enter__(self)` 和 `__exit__(self, exc_type, exc_val, exc_tb)`，就能写 `with obj as x:`。
- 进入 `with` 时调 `__enter__()`，返回值赋给 `as` 后面的变量（`open()` 的 `__enter__` 返回文件对象本身，所以 `as f` 拿到的是文件对象，不是别的）。
- 离开 `with` 代码块时调 `__exit__`。正常结束、`return`、甚至中途 `raise` 都会调；清理完资源（比如 `f.close()`）后，如果不打算吞掉异常，`__exit__` 返回 `False`（或 None），异常继续往外抛给调用方。

如果不想为一个简单的清理逻辑专门写一个类，标准库 `@contextmanager` 允许你用**生成器的 `yield` 把函数劈成两半**：`yield` 之前是 `__enter__`（拿资源），`yield` 出来的值就是 `as` 拿到的值，`yield` 之后（放在 `try/finally` 里！）是 `__exit__`（还资源）。

```python
from contextlib import contextmanager

@contextmanager
def managed_section(name):
    print(f"1. 进入 {name}：申请资源")
    try:
        yield f"资源-{name}"       # 把资源交给 with ... as r
        print(f"4. 正常离开 {name}：yield 之后顺序执行")
    except Exception as e:
        # with 代码块里抛异常时，异常会从 yield 这一行被“扔回”生成器
        print(f"3. 捕获到 with 块内部异常：{type(e).__name__}，已清理现场，选择不吞掉继续抛出")
        raise                       # 除非你很确定该吞，否则务必 re-raise
    finally:
        print("   finally 兜底：资源确定释放")

with managed_section("连接A") as r:
    print("2. 在 with 块内使用：", r)
```

这段代码值得盯着看一遍 `1 → 2 → 3（若有异常）→ 4/finally` 的顺序。关键认知是：**`@contextmanager` 底层靠生成器的暂停与恢复工作**（第 11 课马上细讲 `yield`），`with` 块里一旦抛异常，Python 会把异常从 `yield` 那一行抛进生成器内部，所以你的清理代码必须写在 `try/finally` 里，不能只写在 `yield` 后面——否则出异常时清理代码被跳过，等于没清理！

@@PRINCIPLE:2.7@@

## 第六层：把所有机制合起来——重试、自动关闭与“写一半不能毁旧文件”

现在解决引子里最硬的那个需求：**导入一批配置，要写到 `config.json`；中途超时失败了要自动重试；每次重试必须重新打开文件，不能接着上次写到一半的游标继续；而且如果三次全失败，原来的好配置文件一个字节都不能被改坏。**

这里有三层智慧，一层比一层贴近真实工程：

1. **每次重试进入新的 `with open(...)`**：打开文件是在资源里拿一个全新的文件描述符和游标位置（位置 0），第一次异常离开 `with` 时文件已被 `__exit__` 关闭，下一次重试拿到的是干净的文件，而不是一个已经写到一半、游标在文件末尾的句柄。
2. **写副作用要防重复**：如果文件里每条记录有唯一 ID，重试前先确认上次是不是其实已经写进去了（幂等去重），不能闭着眼睛把整批再 append 一遍。
3. **用临时文件再替换**。在目标目录里创建独立的临时文件，写完并成功关闭，再用 `os.replace(tmp, target)` 替换目标路径。替换成功时，重新按文件名打开会看到完整的新内容。替换前中断仍保留旧内容。这只说明文件名切换的原子性，不能保证突然断电后的持久性，也无法自动解决多个写入者之间的覆盖。

把这三层和前面的装饰器组合起来：

```python
import json, os, tempfile, time
from contextlib import contextmanager
from functools import wraps
from pathlib import Path

def retry(times=3):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(times):
                try:
                    return fn(*args, **kwargs)
                except TimeoutError as e:
                    print(f"第 {i+1} 次尝试失败：{e}")
                    if i == times - 1:
                        raise
            return None
        return wrapper
    return deco

@contextmanager
def atomic_writer(target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    # 和目标文件放同一目录，保证 os.replace 在同一文件系统内是原子的
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            yield f                          # 调用方只管往 f 写
            f.flush()
            os.fsync(f.fileno())             # 尽量确保刷到磁盘再替换
        os.replace(tmp, target)              # with 正常退出后才原子替换
    finally:
        if tmp.exists():
            tmp.unlink()                     # 失败或已替换后清理临时文件（不存在则跳过）

@retry(times=3)
def import_config(payload, target):
    with atomic_writer(target) as f:         # 每次重试都会重新进入全新的 with 和全新临时文件
        if payload.get("broken"):
            raise TimeoutError("模拟写入中途失败")
        f.write(json.dumps(payload, ensure_ascii=False))
    return "导入成功"

folder = Path(tempfile.mkdtemp())
target = folder / "config.json"
import_config({"version": 1, "items": ["VPN"]}, target)
print("首次写入：", target.read_text(encoding="utf-8"))

try:
    import_config({"version": 2, "broken": True}, target)
except TimeoutError as e:
    print("三次重试耗尽，异常已正确抛出：", e)
print("失败后旧配置完好无损：", target.read_text(encoding="utf-8"))
```

跑这段代码你会看到：三次尝试各自打开了新的临时文件、各自失败关闭并清理，最终磁盘上的 `config.json` 仍然是 `{"version": 1, "items": ["VPN"]}`，连临时目录里都没留下 `.tmp` 垃圾。

@@CASE@@

@@DEPTH@@

## 收尾：三层结构各管一件事

以后看到一段装饰器或上下文管理器代码，按这三层归类就不会晕：

| 机制 | 一句话本质 | 管哪一层 | 最容易踩的坑 |
|---|---|---|---|
| 闭包 | 内层函数把外层变量装进 cell 带走 | 函数对象记住了什么状态 | 循环里晚绑定（用 `i=i` 或工厂函数快照）；改外层变量要 `nonlocal` |
| 装饰器 | `fn = deco(fn)`，用 wrapper 包住原调用 | 函数**调用前后**的通用逻辑（计时、日志、重试、缓存） | 忘 `return fn(...)` 导致原返回值变 None；忘 `@wraps` 丢元信息；重试写操作不幂等 |
| 上下文管理器（`with`） | 进入调 `__enter__`，退出必调 `__exit__` | **代码块级资源**的获取与释放 | 用 `@contextmanager` 时清理没放进 `finally`，异常时跳过清理；把打开文件的代码挪到重试循环外 |

**只记三句话：**

1. 函数是对象，装饰器只是把“原函数 → 包装后的函数”这个替换写成了 `@` 语法糖；带参数就是多了一层返回装饰器的工厂函数。
2. 闭包让函数带着环境走，但记住的是变量不是值；默认参数在定义时求值一次，既能救循环闭包，也能坑你（可变默认值）。
3. 资源清理靠 `with` 的 `__exit__` 兜底，多步重试每轮进新 `with`，覆写重要文件先写临时文件再 `os.replace`。
""",

    "01.06": r"""## 引子：内存只有 16GB，却要处理一份 10GB 的日志文件

同事丢给你一个 10GB 的服务日志文件，让你统计里面有多少个不同的工单号。你脱口而出：

```python
# 千万别在 10GB 大文件上这么写！这里用几行小文本模拟它的行为：
with open("sample.log", "w", encoding="utf-8") as f:
    f.write("line1\nline2\nline3\n")
with open("sample.log", encoding="utf-8") as f:
    lines = f.readlines()  # 关闭文件后，大列表仍然占着内存
print("一次性装进列表的行数：", len(lines))
```

如果换成 10GB 文本，Python 里光每行字符串对象本身的头部开销（几十字节）加上列表里每个元素 8 字节的指针，实际内存占用会膨胀到几十 GB——程序在跑到一半时被操作系统直接杀掉（OOM，Out Of Memory）。

可你明明发现：处理日志这件事**根本不需要把所有行同时放在内存里**。第 1 行读完统计完就可以扔掉了，只需要记住一个“我现在读到第几行了”的位置。问题在于：怎么让 Python 在 `for` 循环里**读一行、处理一行、扔掉一行**，而不是先把整个文件变成列表？

这个朴素的需求，会一步步逼出迭代器、生成器、`yield from` 和 `send`，最后你会发现：**第 12 课要学的 asyncio 协程，根子就埋在今天的 `yield` 里。**

## 第一层：`for` 怎样拿到下一个值，又怎样知道该停了

先把“读一行”和“记一个编号”拆开。前者可以读完就丢，后者为了精确去重要保留已见编号。即使文件按行读，如果每行的工单号都不同，集合仍会增长。接下来先解决第一份内存开销。

我们平时写 `for x in something:`，感觉像语言天然认识列表、字典、文件。其实 Python 解释器在背后只做三件事：

1. 对 `something` 调用内置函数 `iter(something)`，要求它交出一个**迭代器（iterator）**对象；拿不到就抛 `TypeError`。
2. 反复对这个迭代器调用 `next(it)`，每调用一次取出一个元素，执行循环体。
3. 某一次 `next(it)` 抛出 `StopIteration` 异常，解释器悄悄接住这个异常，结束 `for` 循环。

**这就是“协议”：Python 不看你是什么类，只看你会不会响应这两个方法。** 列表、字典、文件对象能进 `for`，就是因为它们实现了这套协议。

而最容易把人绕晕的两个术语——iterable（可迭代对象）和 iterator（迭代器）——区别只有一句话：

- **可迭代对象（iterable）**：能被 `iter()` 叫出一个迭代器的东西。列表、字符串、字典、文件、生成器都是。它像一本**书**（一个“货源”），每次翻书你可以从第一页重新看，也可以同时叫两个人各拿一本各看各的。
- **迭代器（iterator）**：**自己身上记着当前进度**、能被 `next()` 一次次往下推的对象。它像书里的**书签**（或者一个一次性流水线）：书签夹在第 3 页，下次 `next` 就从第 4 页走，走完到底就抛 `StopIteration`。迭代器自己也实现 `__iter__` 且返回 `self`，所以迭代器一定也是 iterable；但列表是 iterable，却不是 iterator（直接 `next([1, 2])` 会报 `TypeError`）。

```python
nums = [10, 20, 30]            # nums 是 iterable（货源），不是 iterator

it = iter(nums)                # 向货源要了一个迭代器（书签/流水线）
print("iter(it) is it：", iter(it) is it)   # True：迭代器自己就是自己的迭代器

print("手动 next：", next(it), next(it))     # 10 20
for x in it:                   # 接着同一个书签往后读！
    print("for 接住剩下的：", x)             # 30
try:
    next(it)                   # 已经到底了，再 next 就抛 StopIteration
except StopIteration:
    print("再次 next：StopIteration（书签不会自动倒回第 1 页）")

# 对照：对列表本身再 iter 一次，拿到的是全新书签
print("重新对列表 iter：", list(iter(nums)))  # [10, 20, 30]
```

上面这段里最容易被忽略的一句是 `for x in it:` 只输出了 `30`。因为 `it` 是迭代器，前面 `next(it)` 已经消费了 10 和 20；`for` 循环不会好心帮你倒带，它只是接着当前进度往后走。**生成器只能消费一次**，后半辈子都要记住这件事。

## 第二层：手写迭代器类——看看状态机长什么样

假设我们要一个从 `start` 数到 `stop` 的计数器。不用生成器，用类手写迭代器大概长这样：

```python
class CountDown:
    def __init__(self, n):
        self.current = n          # 状态 1：当前停在哪
        self.finished = False     # 状态 2（其实可由 current 推出来）

    def __iter__(self):
        return self               # 协议要求迭代器返回自己

    def __next__(self):
        if self.current <= 0:
            raise StopIteration   # 终止条件：抛特定异常，而不是 return None
        value = self.current      # 记住这一步：先存下要交出去的值
        self.current -= 1         # 推进内部状态
        return value              # 把值交出去

for x in CountDown(3):
    print(x, end=" ")            # 3 2 1
print()
```

手写完你会发现：整个类真正在干的活，用 3 句话就能说完——**当前数是多少（`current`）、什么条件算完（`<= 0`）、每次交出去之后怎么变（减 1）**。剩下的 20 行 `__init__`、`__iter__`、类名、缩进，全是 Python 逼你写的样板代码。要是状态再多一点（比如斐波那契数列要同时记住前两个数 `a` 和 `b`），类的字段和赋值顺序就会开始绕人。

## 第三层：生成器函数——`yield` 把“保存进度”这件事交给解释器

把上面那个类改写成一个带 `yield` 的普通函数，只需要 4 行：

```python
def countdown(n):
    print("—— 函数体开始执行 ——")
    while n > 0:
        yield n                   # 交出当前值，并“定格”在这里（包括局部变量 n 的值）
        n -= 1                    # 下次 next 时，从这一行继续往下走
    print("—— 函数体跑完了 ——")
```

运行下面这段，亲眼看看执行顺序：

```python
def countdown(n):
    print("启动！")
    while n > 0:
        yield n
        n -= 1

print("A. 调用 countdown(3)，返回值类型是：", type(countdown(3)))
# 注意：上面打印没有出现“启动！”！因为调用生成器函数根本不会执行函数体！

gen = countdown(3)
print("B. 对生成器对象第一次 next：")
print("拿到值：", next(gen))
print("C. 第二次 next：")
print("拿到值：", next(gen))
print("D. 剩余全部交给 list：", list(gen))    # [1]，接着 2 后面的进度继续
print("E. 再 next 一次：", end=" ")
try:
    next(gen)
except StopIteration:
    print("StopIteration，生成器是一次性的，不会重来")
```

是不是有点反直觉？`countdown(3)` 执行时连 `"启动！"` 都没打印，只返回了一个 `<generator object>`。

原理一句话就能讲透：**只要函数体里出现了 `yield`，这个函数就不再是普通函数，而是“生成器函数”。调用它时，Python 不运行里面的任何一行代码，而是把整份局部变量、参数和当前指令位置打包成一个生成器对象交给你。** 每次外部调用 `next(gen)`，生成器才唤醒，从上次定格的那一行接着跑，跑到下一个 `yield` 把值交出去并再次“冻住”——局部变量 `n` 一点没丢，函数调用栈虽然让出来了，状态却被完整保存在生成器对象里。

省内存的原因就在这里：处理 1000 万个数字的生成器，内存里自始至终只有**一个 `yield` 出来的当前值**和它的状态，而不是 1000 万个元素的列表。

生成器表达式是把这层意思压缩成一行：`squares = (x * x for x in range(10_000_000))`。注意圆括号 `( )` 和列表推导 `[ ]` 的差别：`[x*x for x in ...]` 立刻把所有结果算出来放进列表；`(x*x for x in ...)` 只是创建了一个生成器，你不 `next` 它一个平方都不算。

@@PRINCIPLE:2.8@@

## 第四层：不小心先吃掉了一个元素，还能接回去吗？

真实业务里经常遇到：你想先看看第一行是不是表头，用 `first = next(it)` 取出来检查了一下，然后想把整个文件（**包括 `first`**）交给后面的导入流程。直接循环 `it` 会漏掉 `first` 吗？

当然会——因为 `next(it)` 已经把生成器内部的指针推过了 `F1`。怎么把已经取出来的 `first` 无缝拼回迭代器前面？标准库 `itertools.chain` 就是干这个的：

```python
import itertools

def rows():
    for name in ("F1", "F2", "F3"):
        yield name

it = rows()
first = next(it)                 # 先偷看/消费了 F1，it 现在停在 F1 后面
print("单独拿出的 first：", first)
print("直接把 it 展开会漏掉 F1：", list(it))  # ['F2', 'F3']

# 重新造一个生成器，把 first 和剩余 it 接成一条流
it = rows()
first = next(it)
restored = itertools.chain([first], it)
print("用 chain 接回后：", list(restored))    # ['F1', 'F2', 'F3']
```

`itertools.chain(iter1, iter2, ...)` 本身也是一个惰性迭代器：它先耗尽 `iter1`，再去拉 `iter2`，不会提前把任何一个大列表读进内存。所以 `chain([first], it)` 只是临时在流水线最前面塞了一个单元素盒子，开销极小。

@@CASE@@

## 第五层：`yield from` 不只是“循环 yield”的缩写

如果一个生成器想委托给另一个可迭代对象，最直观的写法是：

```python
def flatten(sub_iterable):
    for x in sub_iterable:
        yield x
```

Python 3.3 专门为此引入了 `yield from sub_iterable`。在“只往外产出值”的简单场景里，两者看起来一模一样，那为什么要多发明一个语法？

因为生成器还有**往里发数据、往里抛异常、主动关闭**的能力（下一节就讲），而 `for x in sub: yield x` 只会把产出的值转发出去，**不会把外部的 `send(value)` 转交给子生成器，也不会把子生成器 `return value` 的返回值传回来**。

`yield from sub` 把这三件事全包了：

1. 外部发来的 `send(v)` 和 `throw(exc)` 直接转发给 `sub`，由 `sub` 内部决定怎么处理；
2. 子生成器执行到 `return result` 结束（内部转为 `StopIteration(result)`）时，`yield from` 把这个 `result` 作为整个表达式的值交出来：你可以写 `total = yield from sub_gen()` 接住子生成器的返回值；
3. 外部调 `.close()` 关闭外层生成器时，关闭信号也会顺着 `yield from` 传到子生成器，让子生成器里的清理代码有机会执行。

写一个小实验就能看清返回值怎么传：

```python
def sub():
    yield 1
    yield 2
    return "子生成器的最终返回值"     # 普通函数写 return 就退出，带 yield 的函数 return 会把值塞进 StopIteration

def outer():
    got = yield from sub()           # 1、2 被 yield from 原样吐给外部，return 的值赋给 got
    yield f"外层收到子结果：{got}"

print(list(outer()))                # [1, 2, '外层收到子结果：子生成器的最终返回值']
```

## 第六层：反向通信——`send()` 让生成器从“播放器”变成“收发室”

到目前为止，`next(gen)` 都是单向的：外部要，生成器给。如果外部想**一边给生成器喂数据，一边收生成器处理后的结果**呢？

秘密在于：`yield` 不仅可以出现在语句位置（`yield x`），还可以出现在**表达式的右边**（`received = yield "我准备好了"`）。它的意思是：“先把 `"我准备好了"` 交出去暂停；下次外部叫我时，**`next` 或 `send` 传进来的值，会变成 `yield` 这个表达式的结果**，赋给左边的 `received`。”

```python
def echo_once():
    print("等外部发第一句话…")
    msg = yield "已就绪"       # 先把 '已就绪' 交出去，然后停在这里等
    print("收到了外部发来的值：", msg)
    yield f"回声：{msg}"

g = echo_once()
print("第一次 next 启动：", next(g))
print("用 send 发数据进去：", g.send("VPN 报销"))
```

这里有一条铁律，违反必报错：**刚创建出来的生成器停在函数第一行（还没执行到任何 `yield`），第一次必须用 `next(g)` 或 `g.send(None)` 启动它，不能直接 `g.send("数据")`**（会直接抛 `TypeError: can't send non-None value to a just-started generator`）。只有等它停在了 `yield` 那一行，你再用 `send(值)` 把值送进去。

既然能往里 `send`，自然也能往里扔异常（`g.throw(ValueError("外部异常"))`）和礼貌地请它收尾（`g.close()`，会在生成器内部 `yield` 处触发 `GeneratorExit`，让你写在 `finally` 里的清理代码跑完）。

**现在把镜头拉到第 12 课**：早期的协程（Python 3.4 时代）就是拿这种“能暂停、能 `send` 收值、能 `throw` 异常”的生成器改造的——事件循环每次 `send(result)` 把网络 IO 的结果送回给暂停在 `yield` 处的协程。后来 Python 3.5 觉得用 `yield` 太像“产出一个值”，容易误解，才专门设计了原生协程 `async def` / `await`。所以 DeepSeek 或老教程里说“`await` 是 `yield from` 的语法糖”，**只是历史渊源上的说法，现代 Python 原生协程走的是 `__await__` 协议，不再基于生成器**——底层“暂停、挂起、恢复”的思想同源，但今天的代码要用 `async def` 和 `await` 来写。

## 第七层：itertools 精选与 10GB 日志实战——惰性流水线怎么搭

标准库 `itertools` 有二十多个函数，不要全背。真正高频、且最能体现“流水线思维”的就这 6 个（全部惰性，不占多余内存）：

- `itertools.islice(iterable, start, stop, step)`：从流里切一段（比如 `islice(it, 100)` 只取前 100 个，无限流也不怕）。注意：**`islice` 会消费原迭代器前 start 个元素**，如果直接拿原迭代器继续遍历，前面被跳过的部分已经没了。
- `itertools.chain(a, b, ...)`：多个流首尾相接（第四层用来接回 `first`）。
- `itertools.batched(iterable, n)`（Python 3.12+ 内置在 `itertools.batched`，3.11 及以下自己写 4 行）：把流按批切成小列表，比如每 100 条批量写数据库一次，比一条一插快几个数量级。
- `itertools.groupby(iterable, key=...)`：**只把相邻且 key 相同的元素聚成一组**！如果原始数据没按 key 排序，`groupby` 会把同一个 key 拆成好几段——用 `groupby` 前通常先 `sorted`（注意 `sorted` 会物化全部元素到内存，超大数据要先在外部排好序）。
- `itertools.count(start, step)` / `repeat`：无限计数流，配合 `zip` 给无限日志流行号编号，再用 `islice` 截断。
- `itertools.tee(it, n)`：把一个迭代器分叉成 n 个独立迭代器（内部用队列暂存领先分支已经读过的数据，分叉差距越大缓存越多，别当零成本魔法用）。

动手写一遍两个核心工具，你会发现它们的实现短得出乎意料：

```python
import itertools

def my_islice(iterable, n):
    '''最多取前 n 个元素，取够就停，不多消费原迭代器。'''
    it = iter(iterable)
    for _ in range(n):
        try:
            yield next(it)
        except StopIteration:
            return

def my_batched(iterable, size):
    '''每凑满 size 个就交出一批（用 list 做缓冲），流末尾不足一批也交出。'''
    batch = []
    for x in iterable:
        batch.append(x)
        if len(batch) == size:
            yield batch
            batch = []              # 新起一个列表，别把已经交出去的 batch 清空！
    if batch:
        yield batch

stream = itertools.count(1)         # 无限自然数流 1, 2, 3...
print("无限流取前 7 个再按 3 分批：", list(my_batched(my_islice(stream, 7), 3)))

# 手写 groupby 前的排序陷阱演示
data = [("A", 1), ("B", 2), ("A", 3)]
print("未排序直接 groupby：", [(k, list(g)) for k, g in itertools.groupby(data, key=lambda t: t[0])])
print("排序后 groupby：", [(k, list(g)) for k, g in itertools.groupby(sorted(data), key=lambda t: t[0])])
```

现在回到引子的 10GB 文件处理，先写出流式清洗的骨架，去重放到消费端去做：

```python
from pathlib import Path

def clean_lines(path: Path):
    '''流式读文件、去首尾空白并跳过空行；去重交给消费端。注意 with 的位置。'''
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield line
```

```python
# 把 with open 放在消费循环外面，保证提前 break 或 return 时文件也立刻关闭
from itertools import islice
from pathlib import Path

def read_clean_lines(f):
    for line in f:
        s = line.strip()
        if s:
            yield s

path = Path("sample_lines.txt")
path.write_text("F1\nF2\nF1\nF3\nF2\n", encoding="utf-8")

seen = set()
results = []
with open(path, encoding="utf-8") as f:      # 资源持有权放在消费这一层
    for line in islice(read_clean_lines(f), 3):  # 只取 3 条非空行，处理完立刻 break 出循环
        if line not in seen:
            seen.add(line)
            results.append(line)

print("处理结果：", results)
print("文件句柄是否已关闭（with 退出即关闭）：", f.closed)
path.unlink()
```

还有最后一个容易漏问的内存问题：文件行是流式读了，可 `seen` 这个 set 把见过的不重复行全存起来了！如果 10GB 日志里**有 5 亿行都是互不相同的 ID**，光 `seen` 这个集合照样能把 16GB 内存撑爆。

所以“流式处理省内存”有个前提：**被累积的状态（去重集合、计数器、聚合结果）本身要装得进内存**。如果去重键集合本身就超大，单机和流式都救不了，得换思路：外部分桶哈希去重（按 hash % 100 落到 100 个小临时文件，再分文件在内存里用 set 去重），或者用概率型数据结构布隆过滤器（Bloom Filter，省内存但允许极小概率误判“已存在”）。知道什么时候流式也够呛，比会背 `yield` 更值钱。

@@DEPTH@@

## 收尾：一张图记住数据是怎么流的

```text
iterable（可迭代对象：列表 / 文件 / 生成器）
    │  iter(obj)  拿一个“书签”
    ▼
iterator（迭代器：记着当前位置，只能往前走）
    │  next(it) / send(val)  推进一步
    ▼
遇到 yield 定格并交出值 ── 遇到 StopIteration 结束循环
```

**三条必须带走的话：**

1. **`for` 只看 `iter` 和 `next` 协议**：可迭代对象是货源（列表能反复 iter 出新迭代器），迭代器是有进度的一次性书签（耗尽就抛 `StopIteration`，不会自动倒带）；先 `next` 消费了一个元素想接回去，用 `itertools.chain([first], it)`。
2. **生成器把局部变量冻结在 `yield` 处**：调用生成器函数只造对象不执行；`yield from` 负责双向转发并接住子生成器返回值；`send` 第一次必须先 `next` 或 `send(None)` 启动到 `yield`。
3. **流式处理省的是“行缓冲”的内存，省不了“累积状态”的内存**：文件资源由消费端的 `with` 持有最稳妥，保证提前 `break` 也能立即关闭；去重集合本身过大时要分桶落盘。
""",

    "01.07": r"""## 引子：抓 100 个网页为什么要等 100 秒？

你写了一个爬虫，要抓 100 个网页：

```python
import time

urls = [f"https://example.com/page/{i}" for i in range(100)]

t0 = time.perf_counter()
for u in urls:
    # requests.get(u)  # 这里用 sleep 模拟“等服务器回复 50 毫秒”，保证离线可复现
    time.sleep(0.05)
print(f"串行抓 100 个页面耗时：{time.perf_counter() - t0:.2f} 秒")
```

100 次各等 50 毫秒，串行下来就是 5 秒（真每个请求等 1 秒，就是 100 秒）。但你盯着任务管理器看，会发现一个奇怪的现象：**这 5 秒里 CPU 几乎全程闲着。** 程序把请求发出去之后，服务器在那头处理，你的 CPU 什么也没干，只是在原地等网络回包。

这就是整个并发领域要解决的根本问题：

> **程序在等的时候，如何让 CPU 去干别的事？**

后面所有的技术——多线程、多进程、协程——都只是对这个问题的不同回答，而且每一层新技术都是因为上一层的答案在某个地方“不够用”才被逼出来的。这节课我们就沿着这条“不够用”的链条走一遍。为了离线可复现、不触发外部网站限流，我们的实验用 `sleep` 精确模拟网络等待（想测真实 HTTP，第 8 层会起一个跑在你自己电脑 `127.0.0.1` 上的微型本地服务器）。

## 第一层：把程序的时间拆开——你的钱到底花在“算”还是“等”

任何一段程序花的时间都能拆成两类：

- **计算**：CPU 在跑指令（算加减乘除、拼字符串、解析 JSON、加密哈希）。
- **等待**：CPU 在干等外部世界回话（等网络响应、等磁盘读写、等数据库返回、等用户点鼠标）。

按时间大头落在哪一类，所有任务只分两种：

| 任务类型 | 时间主要花在 | 典型例子 | 瓶颈在哪里 |
|---|---|---|---|
| **IO 密集** | 等待外部设备/网络 | 爬虫、读文件、查数据库、调模型 API | 外部世界的响应速度（慢、不可控） |
| **CPU 密集** | CPU 执行计算 | 图像缩放、视频转码、大矩阵乘法、密码哈希 | CPU 的计算能力（快、吃满核） |

回到爬虫：发请求这个动作本身只要几微秒，剩下 50 毫秒纯粹在等服务器。服务器处理那 50 毫秒里**根本不需要你的 CPU 参与**。既然我不需要参与，我为什么不能趁等第 1 个请求的间隙，把第 2、第 3……第 100 个请求全发出去？

**关键洞察：等待是可以重叠的。** 这是整节课最重要的一句话。

这里顺手分清两个常被混用的词：

- **并发（Concurrency）**：多个任务在一段时间内**交替推进**。单核 CPU 也能做到——就像一个人在三口锅之间来回照看，任一时刻手只在一口锅上，但三口锅的进度都在往前走。
- **并行（Parallelism）**：多个任务在**同一时刻**真正一起执行。这必须有多核（或多台机器），像一个厨房里三个厨师同时炒菜。

```text
并行（多核同时刻）：            并发（单核交替，把等待重叠起来）：
核心 1：████████████           线程/协程 A：请求A ──(等待网络)──▶ 收A
核心 2：████████████           任务 B：        请求B ──(等待网络)──▶ 收B
        ↑ 同一秒都在跑         任务 C：               请求C ──(等待网络)──▶ 收C
```

爬虫需要的是**并发**：等待网络不花 CPU，只要记住“我发过哪些请求、回来了要叫醒谁”。

## 第二层：操作系统给的武器——进程与线程

怎么让操作系统帮我们“等 A 的时候去发 B”？操作系统提供了两种现成的执行单位。

**进程（Process）**是操作系统分配资源的独立单位：每个进程有自己独立的内存空间、自己的 Python 解释器、自己的全局状态，各跑各的互不干扰。代价是重：启动一个进程要几十到几百毫秒，占几十 MB 内存，进程之间不能直接共享变量，通信要靠序列化传数据。

**线程（Thread）**是进程内部的执行单元：同一个进程里的多个线程**共享同一块内存**（全局变量大家都能直接读写），但各自有独立的调用栈。线程启动比进程快得多，通信直接改同一个变量就行，代价是改共享变量容易互相踩（后面讲）。

用线程改上面的爬虫，代码只多几行：

```python
import threading, time

def fetch(url, results, i):
    time.sleep(0.05)             # 模拟 requests.get(url) 的网络等待（等待时操作系统会让出 CPU）
    results[i] = f"html of {url}"

urls = [f"https://example.com/{i}" for i in range(100)]
results = [None] * len(urls)     # 预先分好每个线程写自己的槽位 results[i]，避免互相覆盖

t0 = time.perf_counter()
threads = [threading.Thread(target=fetch, args=(u, results, i)) for i, u in enumerate(urls)]
for t in threads:
    t.start()
for t in threads:
    t.join()                     # join = 等这个线程跑完再继续往下走

print(f"100 个线程并发耗时：{time.perf_counter() - t0:.2f} 秒，拿到结果 {sum(x is not None for x in results)} 个")
```

耗时从 5 秒掉到了 0.1 秒左右。原理就一句话：**线程 A 在等 IO 时会被操作系统挂起（让出 CPU），操作系统立刻把 CPU 切给正在就绪的线程 B 去发请求。** 等 100 个请求都发出去在外面飞，它们的网络等待就重叠在了一起。

线程听起来很美，但用之前必须闯过两个大坑：一个是 Python 特有的 GIL，一个是所有共享内存都逃不掉的竞态条件。

## 第三层：线程的两个敌人——GIL 与竞态条件

### 敌人一：GIL，一把全局锁

CPython（你日常用的官方 Python 解释器）内部有一把全局锁，规则很简单：**同一时刻，只允许一个线程执行 Python 字节码。**（Jython、IronPython 或 Python 3.13 之后可选的实验性自由线程构建没有或弱化了它，但本仓库锁定的 Python 3.12 标准版就是有 GIL 的。）

为什么 1990 年代要设计这把锁？因为 CPython 管理内存靠的是**引用计数**（第 15 课会细讲）：每个对象身上记着一个数字，多一个引用加 1，少一个引用减 1，减到 0 就回收内存。如果两个线程同时改同一个对象的计数器，数字就会算错、导致内存提前释放崩溃。与其给成千上万个对象各配一把锁（又慢又容易死锁），不如干脆加一把大锁：同一时刻只让一个线程执行 Python 代码，引用计数就天然不会乱。当年多核还不普及，这个“简单粗暴但快”的选择非常划算，后来想拆掉反而牵一发动全身。

关键是：**GIL 并不是一拿到就永远不放。** 它会在这几种时刻松开：

- **遇到 IO 阻塞**：`socket` 收发、磁盘读写、 `time.sleep` 在等外部设备时，底层 C 代码会主动释放 GIL，让别的线程趁机跑 Python 代码——**这就是上面爬虫多线程能加速的根本原因**。
- **时间片到期**：CPython 默认每隔约 5 毫秒（可用 `sys.getswitchinterval()` 查看和修改）主动检查切换一次，避免纯计算线程把别人饿死。

因此 GIL 对两类任务的影响天差地别：

```python
from concurrent.futures import ThreadPoolExecutor
import time

def cpu_task(n):
    return sum(i * i for i in range(n))   # 纯 Python 计算：全程需要执行字节码，一直占着 GIL

N = 5_000_000
t0 = time.perf_counter()
_ = [cpu_task(N) for _ in range(4)]
t1 = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as ex:
    _ = list(ex.map(cpu_task, [N] * 4))
t2 = time.perf_counter()
print(f"CPU 密集 4 个任务：串行 {t1-t0:.2f}s，4 线程 {t2-t1:.2f}s（线程通常不更快，甚至因切换略慢）")
```

先核对实验用的解释器。在本课默认开启 GIL 的 CPython 3.12 中，同一解释器里的多个线程需要轮流执行 Python 字节码。等待网络时，其他线程仍有机会做事。若大部分时间都在执行 Python 循环，增加线程通常无法让它们在多核上同时计算。部分 NumPy 和 PyTorch 运算可以在原生代码里释放 GIL，因此实际瓶颈要用同一批输入测量。

### 敌人二：竞态条件——`counter += 1` 不是一句话的事

多线程共享变量方便是方便，但一旦两个线程同时“读—改—写”同一个变量，结果就不可控了：

```text
假设 counter 当前是 5：
线程 A：读取 counter = 5
线程 B：读取 counter = 5
线程 A：在寄存器里加 1 得 6，写回 counter = 6
线程 B：在寄存器里加 1 得 6，写回 counter = 6   ← B 把 A 加的那一次覆盖了！
实际执行了两次 +1，counter 却只变成了 6。
```

这就是**竞态条件（race condition）**：结果取决于两个线程哪一步先跑、哪一步后跑，跑十次可能出十种结果，还极难复现。

这里的时间线描述的是允许在读取与写回之间暂停的操作。直接去掉下面计数器的锁，在某个 CPython 版本上反复得到正确值也很常见。`dis` 能展示执行指令，不能告诉你线程一定会在哪里切换。与其碰运气，先用一个同步屏障固定顺序，观察两次写入如何覆盖。

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

both_read = Barrier(2)
state = {"count": 5}

def update():
    old = state["count"]
    both_read.wait(timeout=5)  # 两个线程都读完才允许写
    state["count"] = old + 1

with ThreadPoolExecutor(max_workers=2) as pool:
    jobs = [pool.submit(update) for _ in range(2)]
    for job in jobs:
        job.result()
assert state["count"] == 6
```

两边都读到了 5，最终写入两次 6。屏障把可能发生的交错变成可以重复的演示。修复时要移除屏障，然后让所有写入者用同一把锁保护从读取到写回的整体。若把等待双方到齐的屏障放在互斥锁内，第二个线程进不来，双方就无法会合。

解决办法是给临界区加锁：

```python
import threading

lock = threading.Lock()
counter = 0

def add():
    global counter
    for _ in range(100_000):
        with lock:               # 等价于 lock.acquire() + try: ... finally: lock.release()
            counter += 1

threads = [threading.Thread(target=add) for _ in range(4)]
for t in threads: t.start()
for t in threads: t.join()
print("加锁后 counter =", counter, "（期望 400000）")
```

`with lock` 的语义就是：同一时刻只有拿到这把锁的那个线程能进 `with` 块，其他线程在 `acquire` 处阻塞排队；进去的那个线程无论正常跑完还是抛异常，离开 `with` 时锁一定释放。注意锁的粒度：`with lock` 包住的范围越小，别人排队的时间越短；但绝对不要在拿到锁之后去执行不可控的慢网络请求，否则大家全在锁外干瞪眼（还容易死锁：线程 1 拿着锁 A 等锁 B，线程 2 拿着锁 B 等锁 A）。

手写锁很烦，线程间传递数据时优先用标准库 `queue.Queue`——它的 `put()` 和 `get()` 内部已经替你加好了锁，而且队列满/空时能自动阻塞等待，这是线程间通信最省心的方式。

@@PRINCIPLE:2.9@@

## 第四层：手动管线程太乱，也不够轻——池化复用

上一节手动创建 `Thread` 写起来还行，但如果 URL 有 10,000 个呢？

- **线程太多本身吃不消**：每个线程都要独立的栈空间（栈的虚拟地址空间预留常见为 1MB–8MB，具体随平台和配置而变；注意这是虚拟地址预留，不是一创建就占满对应物理内存，但内核调度结构、句柄和线程上下文切换的开销是实打实的）。开一万个线程，光是切换上下文就会吃掉大量 CPU 时间，操作系统调度器也会疲于奔命。
- **手动管理太啰嗦**：什么时候 start、什么时候 join、某个线程里抛了异常主线程怎么知道？全得自己写。

**池化（Pool）的思路非常朴素**：提前开固定数量（比如 10 个）的线程，让它们常驻干活；把 10,000 个任务放进一个任务队列；这 10 个线程谁空了就领一个任务做，做完接着领下一个。线程只创建 10 次，任务跑 10,000 个。

标准库 `concurrent.futures.ThreadPoolExecutor` 把这个模式封装成了几行：

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

def fetch(url):
    time.sleep(0.05)
    return len(url)

urls = [f"https://example.com/page/{i}" for i in range(30)]

with ThreadPoolExecutor(max_workers=10) as ex:      # with 退出时自动关闭池并等任务收尾
    # 方式 1：map —— 结果列表顺序与输入 urls 顺序严格一致（哪怕第 1 个最慢，也先返回第 1 个）
    ordered = list(ex.map(fetch, urls))

    # 方式 2：submit —— 立刻返回一个 Future 对象，代表“一个还没做完的承诺”
    futs = [ex.submit(fetch, u) for u in urls]
    # 想看谁先做完就先处理谁，用 as_completed；想按提交顺序拿，用 f.result()
    first_done = next(as_completed(futs)).result()
    all_results = [f.result() for f in futs]

print("map 顺序一致且长度正确：", len(ordered) == 30, "| 总结果数：", len(all_results))
```

把 Future 的三个行为记清楚，排错时少掉一半头发：

- `f.done()` 只问“做完了吗”（True/False），不等。
- `f.result(timeout=...)` **阻塞等待**结果；如果任务内部抛了异常，异常不会在后台悄悄消失，而是会在你调用 `result()` 的这一刻重新抛出来——所以 `as_completed` 循环里一定要处理 `f.result()` 可能的异常。
- `f.cancel()` 只是“尝试取消还没开始排队的任务”；**已经在线程里跑起来的函数，Python 没法安全地强行杀死**，这一点后面讲协程取消时还会呼应。

`max_workers=10` 选多少合适？IO 密集且全是纯等待时设 10–50 很常见；但下游服务器或数据库本身有连接数上限（比如数据库连接池只允许 20 个连接），你的线程池开 500 个只会把下游打挂。**池子大小应该由下游能承受多少决定，而不是机器核数。**

## 第五层：绕过 GIL 干 CPU 密集的活——多进程

现在换成真正的计算密集型任务：`sum(i*i for i in range(n))`。线程池再好用也绕不过“同一时刻只有一个线程执行 Python 字节码”的 GIL。想让 4 个 CPU 核真的同时算，只有一个办法：**多开几个解释器进程，每个进程自带一把独立的 GIL。**

`ProcessPoolExecutor` 的接口和 `ThreadPoolExecutor` 一模一样，把类名换掉就行：

```python
from concurrent.futures import ProcessPoolExecutor
import time

def cpu_task(n):                       # 必须是模块顶层的函数，才能被 pickle 序列化传给子进程
    return sum(i * i for i in range(n))

if __name__ == "__main__":             # 守卫：为什么必须写？往下看！
    tasks = [3_000_000] * 4
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(cpu_task, tasks))
    dt = time.perf_counter() - t0
    print(f"4 进程跑完 4 个大任务，结果前两位：{str(res[0])[:6]}，耗时 {dt:.2f}s（随本机核数变化）")
```

多进程能真并行，但有三个实打实的代价，决定了它不是什么活都适合：

1. **启动贵**：Windows 和 macOS 默认用 `spawn` 方式创建子进程——子进程会**启动一个全新的 Python 解释器，重新 `import` 你的主模块**。如果不用 `if __name__ == "__main__":` 把“创建进程池”的代码包住，子进程 import 主模块时又会执行到创建进程池那一行，子进程再生子进程，无限递归直到资源耗尽。Linux 默认 `fork` 相对快些，但在多线程程序里 `fork` 还有继承锁状态的坑，所以写守卫是跨平台通用好习惯。另外注意：多进程代码**务必保存成 `.py` 文件再运行**，在 Windows 下用 `python -c "..."`、交互式 REPL 或部分 Jupyter 内核运行时，子进程 `spawn` 找不到可重新 import 的主模块文件，会直接报 `BrokenProcessPool` 错误。
2. **通信要序列化**：进程间内存完全隔离，传给子进程的参数和子进程返回的结果都要经过 `pickle` 序列化再反序列化。所以**函数和参数必须能 pickle**：模块顶层函数可以，`lambda`、定义在函数里面的局部闭包不行（`AttributeError: Can't pickle ...`）。
3. **内存独立**：改子进程里的全局变量，父进程根本看不到。

由此得出多进程的适用边界：**任务要够大（单个任务至少算几十到几百毫秒以上）、进出的数据要够小、计算要够多。** 如果任务只花 1 毫秒，传参序列化加进程通信就要 2 毫秒，开多进程纯属赔本。如果一个任务既要做网络等待又要做本地重计算，典型组合就是 `asyncio` 管网络，把重计算交给进程池（`await loop.run_in_executor(ProcessPoolExecutor(), heavy_fn, data)`）。

## 第六层：回到单线程——能不能不用操作系统切线程，自己“在等的时候主动让”？

线程池把 IO 密集问题解决了七八成，但当你面对 **1 万个长连接**（比如 1 万个用户同时连着你的聊天服务器，大部分时候都在安静等待消息）时，线程还有三个硬伤：

1. **还是偏重**：1 万个线程的内核对象、栈预留和调度成本仍然可观。
2. **切换要进内核**：操作系统切换线程需要保存/恢复寄存器、陷入内核态，单次微秒级，一万次累积起来很可观。
3. **共享变量还得加锁**：线程 A 改到一半被操作系统切走，数据一致性全靠锁守着，锁一多心智负担极重。

回头再看爬虫的本质：**既然我们早就知道代码会在哪一行开始“等网络”（`await` 的地方），为什么非要等操作系统来切，而不能让程序自己跑到那一行时主动喊一声“我要等了，你们谁好了谁先跑”，然后自己跳到别的任务去？**

这就是**协程（Coroutine）**的核心思想：**同一个线程里的多个任务，在明确的挂起点主动交出控制权，由一个叫“事件循环（Event Loop）”的调度者决定下一个唤醒谁。**

用煮面来对比这两种模型：

- **多线程**：10 个厨师各看一口锅。厨师站在锅前等水开时，是被厨房管理员（操作系统）强行叫走去帮别人忙；至于他回来能不能接着刚才的节奏，管理员说了算。
- **协程**：1 个厨师看 10 口锅。他点燃第 1 口锅，**不等水开**，立刻转去点第 2 口、第 3 口……10 口锅的火全点上了。哪个锅响了（IO 完成），他就转身去下哪个锅的面。**关键不是“有 10 个人”，而是“同一个人把等待时间主动让给了别人”。**

这个“1 个厨师”就是**事件循环**，它本质上是一个单线程的死循环，逻辑用伪代码写出来只有几步：

```text
while True:
    1. 问操作系统（如 epoll / IOCP / kqueue）：哪些之前登记的 IO 已经有结果了？把对应任务放进就绪队列
    2. 从就绪队列取一个协程任务出来跑
    3. 一直跑到这个协程遇到 await（挂起）——
         如果等的是 IO：登记“这个 socket 好了叫我”，把它移出运行状态
         如果等的是另一个协程/Task：把自己挂起，登记“等那个完成后再叫我”
    4. 回到第 1 步，立刻去跑就绪队列里的下一个协程（整个过程没有切线程，就在这一个线程里函数跳来跳去）
```

为了让抽象落地，先把 Python 3.5+ 原生协程的两个最基础规则吃透：

```python
import asyncio

async def hello():
    print("  协程体开始执行")
    await asyncio.sleep(0.01)     # await = 我在这里挂起，把控制权交还给事件循环
    print("  协程恢复执行")
    return 42

# 先创建协程对象，此时 hello 的函数体还没执行
c = hello()
print("调用 hello() 后 c 的类型：", type(c).__name__)   # coroutine

# 规则 2：要让协程真正跑起来，必须交给事件循环驱动（入口用 asyncio.run，内部用 await 或 create_task）
result = asyncio.run(c)  # 运行刚才创建的对象，避免留下未等待的协程
print("拿到返回值：", result)
```

`hello()` 创建对象，`asyncio.run(c)` 才开始驱动它。若在第二行又创建一个 `hello()` 交给事件循环，原来的 `c` 就没有被等待，回收时可能看到 `coroutine was never awaited`。再把 `await asyncio.sleep(0.01)` 换成等待一个立刻返回的协程。`await` 表示要拿到结果，只有在等待过程真的挂起时，当前任务才会把执行机会交回事件循环。

### 工程实践 · 为什么第 10 课的重试捕获不到异步超时

同步包装器执行 `return fn(...)` 时只拿到了协程对象。等调用方真正等待它，包装器里的 `try` 已经结束。把等待动作放进 `try`，再观察下面的只读查询会执行几次。

```python
import asyncio
from functools import wraps

def retry_once(fn):
    @wraps(fn)
    async def wrapper(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except TimeoutError:
            await asyncio.sleep(0.01)
            return await fn(*args, **kwargs)
    return wrapper

@retry_once
async def read_policy(attempts):
    attempts.append("F2")
    if len(attempts) == 1:
        raise TimeoutError("第一次查询超时")
    return "申请入口在服务门户"

attempts = []
print(asyncio.run(read_policy(attempts)))
assert attempts == ["F2", "F2"]
```

把条件改成 `len(attempts) <= 2`，第二次超时会传给调用方。这里最多尝试两次，等待用 `asyncio.sleep`，给其他任务留下运行机会。以后换成建单接口，先核对第 61 课的幂等条件。

把两个各等 0.5 秒的任务按两种写法放一起，立刻看清“顺序 await”和“并发等待”的差别：

```python
import asyncio, time

async def query(name, delay=0.5):
    await asyncio.sleep(delay)        # 挂起并让出事件循环，不卡别人
    return f"{name} 的结果"

async def sequential():
    t0 = time.perf_counter()
    a = await query("A")              # 等 A 完全结束（0.5s）才往下走
    b = await query("B")              # 再开始等 B（又 0.5s）
    return a, b, time.perf_counter() - t0

async def overlapped():
    t0 = time.perf_counter()
    # create_task：立刻把协程注册成 Task 交给事件循环调度，不等它做完就先返回任务句柄
    t_a = asyncio.create_task(query("A"))
    t_b = asyncio.create_task(query("B"))
    # 两个任务都在后台跑了，这时再 await 它们，相当于同时等两份结果
    a, b = await t_a, await t_b
    return a, b, time.perf_counter() - t0

async def main():
    print("顺序 await：", await sequential())     # 约 1.0 秒
    print("create_task 并发：", await overlapped()) # 约 0.5 秒

asyncio.run(main())
```

@@CASE@@

@@PRINCIPLE:2.10@@

## 第七层：同时发起任务、收集结果、限制并发与取消

先在纸上画三把椅子和十二张任务卡。拿到椅子的任务才开始工作，完成或被取消都要还椅子。每个任务若恰好耗时 100 毫秒，理想情况下分四批完成。现在把耗时缩到 10 毫秒，同时工作的上限仍是 3，每秒能开始的任务却多了。后面遇到信号量时，记得分开记录这两个数。

理解了 `create_task` 和 `await`，接下来才是写真实异步程序天天要用的一套工具。这部分也是最容易被“教程只教 `gather`”带沟里的一段。

### 1. `gather` 与 `TaskGroup`：任务失败了，其他任务怎么办？

`asyncio.gather(coro1, coro2, ...)` 会把传进去的协程包装成 Task 并发调度，等全部完成后按**输入顺序**（不是完成顺序）返回结果列表。它方便，但有一个非常危险的默认行为：**如果其中一个任务抛了异常，`gather` 会立刻把异常抛给你，但其余已经启动的任务默认不会被取消，它们还会留在后台继续跑！**

比如你用 `gather` 并发查库和扣库存，查库失败报错返回给用户了，后台那个扣库存任务却还在跑，过两秒把库存扣了——这就是“孤儿任务”。

Python 3.11+ 给出的标准解法是**结构化并发 `asyncio.TaskGroup`**（本仓库锁定 Python 3.12，直接放心用）：所有子任务都属于一个明确的 `async with` 代码块，**任何一个子任务失败，会自动取消同组其他还没完成的任务，最后一起抛出 `ExceptionGroup`**，绝不留后台孤儿。

```python
import asyncio

async def fast_ok():
    await asyncio.sleep(0.05)
    return "查库成功"

async def slow_fail():
    await asyncio.sleep(0.01)
    raise ValueError("参数校验失败")

async def structured_demo():
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(fast_ok())       # fast_ok 正在睡 0.05s
            tg.create_task(slow_fail())     # slow_fail 0.01s 就抛错
    except* ValueError as eg:               # Python 3.11+ 用 except* 捕获 ExceptionGroup 里的一组同类异常
        print(f"TaskGroup 捕获异常组：{len(eg.exceptions)} 个错误，同组其余任务已被自动取消")

async def main():
    await structured_demo()
    # 给异步任务设置整体超时（3.11+）：
    try:
        async with asyncio.timeout(0.08):
            await asyncio.sleep(1)          # 睡 1 秒超过 0.08 秒预算，会被自动取消并转为 TimeoutError
    except TimeoutError:
        print("asyncio.timeout 超时生效，超时时间到了以后任务被取消")

asyncio.run(main())
```

### 2. 致命禁忌：在协程里调用同步阻塞函数

单线程事件循环的命门是：**整个事件循环就跑在这一个线程上，大家轮流借用这一个 CPU。** 如果有任何一个协程在运行期间调用了不 `await` 的同步阻塞函数——比如 `time.sleep(3)`、`requests.get(...)`、大文件同步读写、或者一个跑了 5 秒的纯 Python 死循环——它不会让出控制权，事件循环就被死死卡住，**所有其他协程（包括正在等服务响应的、等着发心跳的）全部冻结！**

用煮面的话说：1 个厨师看着 10 口锅，结果他搬个凳子坐在第 1 口锅前死盯 3 分钟，另外 9 口锅全糊了他也不管。

对照两种写法：

```python
import asyncio, time

def sync_io():
    time.sleep(0.3)              # 同步阻塞：睡 0.3s 期间不释放当前线程

async def bad():
    # 直接调用 sync_io() 会卡死事件循环，这里只演示注释写法
    pass

async def good():
    # 正确姿势：只有同步库可用时（老数据库驱动、requests），扔给线程池跑，事件循环不卡。
    # 若本身有异步版（asyncio.sleep、httpx.AsyncClient），直接 await 它即可，不必再开线程。
    result = await asyncio.to_thread(sync_io)
    return result

async def main():
    t0 = time.perf_counter()
    # 同时启动 5 个都调 to_thread 的任务，总耗时约 0.3s 而不是 1.5s，证明事件循环没被卡住
    await asyncio.gather(*(good() for _ in range(5)))
    print(f"5 个同步阻塞任务用 to_thread 并发完成，耗时 {time.perf_counter() - t0:.2f} 秒（约 0.3 秒）")

asyncio.run(main())
```

记住：**`await` 不是“自动把任何函数变成异步”的咒语。** 只有对方本身是异步可等待对象（协程、Task、Future）时 `await` 才有意义；把同步函数 `time.sleep` 放协程里，写 `await time.sleep()` 会直接报 `TypeError`（`None` 不可 await），写 `time.sleep()` 不 await 则直接卡死所有人。同步库只能用 `asyncio.to_thread`（底层帮你开了个线程跑它）或 `run_in_executor` 兜底。

### 3. 限流与背压：Semaphore 限“在途数”，有界 Queue 连“排队积压”一起管住

真实爬虫如果 10 万个 URL 一次性全 `create_task` 撒出去，目标网站会把你封 IP，你自己机器的文件句柄和内存也会爆。于是大家第一反应是加信号量 `Semaphore`：

```python
import asyncio

sem = asyncio.Semaphore(3)          # 只有 3 张通行证

async def limited_fetch(i):
    async with sem:                 # 拿到通行证才能进；出来自动归还（含异常退出）
        print(f"任务 {i} 开始（当前正在跑的不超过 3 个）")
        await asyncio.sleep(0.1)
    return i

async def main():
    # 写法 A：1 万个协程各挂一个信号量——同时跑的不超过 3 个，但 1 万个任务对象本身已提前创建在内存里了！
    res = await asyncio.gather(*(limited_fetch(i) for i in range(12)))
    print("写法 A 完成个数：", len(res))

asyncio.run(main())
```

`async with sem` 就像一个只有 10 个座位的餐厅：`async with` 是进门拿号落座，里面的请求处理是吃饭，吃完出来自动腾座位。它能完美限制**同时发出的请求数**（在途并发），保护下游服务不被打爆。

但如果你连**排队等待的任务规模**都想控制住呢？比如你是生产者—消费者模型：上游读文件不断产生 URL，下游 5 个 worker 慢慢抓。如果上游读文件的速度比下游抓取快 100 倍，中间队列里积了 500 万个 URL，内存照样被撑爆——这叫**生产者跑得太快把消费者压垮**。

解法是**有界队列（`asyncio.Queue(maxsize=...)`）+ 固定数量的长期 worker**：队列满了，生产者会在 `await q.put(item)` 处自动挂起暂停生产——**上游真正慢下来，这在工程上叫“背压（Backpressure）”**。

```python
import asyncio

async def producer(q, total):
    for i in range(total):
        await q.put(i)              # 队列满（容量 10）时，生产者在这里挂起等待空位
    for _ in range(3):              # 给 3 个消费者各发一个 None 哨兵，告诉它们可以收工了
        await q.put(None)

async def consumer(q, wid):
    count = 0
    while True:
        item = await q.get()        # 队列空时挂起等待新任务
        if item is None:
            break                   # 收到哨兵退出循环（with 资源清理由外层负责）
        await asyncio.sleep(0.01)   # 模拟处理一条数据
        count += 1
    return count

async def main():
    q = asyncio.Queue(maxsize=10)   # 队列最多积压 10 个未处理任务，内存占用恒定可控
    await asyncio.gather(
        producer(q, 50),
        consumer(q, 1),
        consumer(q, 2),
        consumer(q, 3),
    )
    print("3 个 worker 协作消费完 50 个任务，队列剩余：", q.qsize())

asyncio.run(main())
```

@@DEPTH@@

### 4. 取消协程与定时周期任务

`task.cancel()` 发出取消请求，事件循环在任务下一次有机会运行时向它抛出 `asyncio.CancelledError`。长时间占用事件循环的同步代码会推迟取消。把已经取得的资源放进 try/finally 管理。如果显式捕获取消异常，通常要在清理后重新抛出，否则 TaskGroup 或超时控制可能无法正常工作。可核对 [Python 3.12 任务取消说明](https://docs.python.org/3.12/library/asyncio-task.html#task-cancellation)。

定时任务还有一种常见需求，主动通知它结束。下面的 Event 让正在等待的任务能被 stop.set() 唤醒。它仍然采用“干完一轮再等 interval”的方式，每轮工作耗时会累加。若需要固定频率，应该根据单调时钟计算下一次计划时间，并明确错过的轮次是跳过还是补跑。

```python
import asyncio

async def ticker(stop: asyncio.Event, interval=0.2):
    n = 0
    while not stop.is_set():
        n += 1
        print(f"第 {n} 次心跳")
        try:
            # 等 stop 事件被触发；最多等 interval 秒，超时正常说明该进入下一轮
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue                # 超时 = 间隔到了，继续干活；若 stop 先触发则 while 条件退出

async def main():
    stop = asyncio.Event()
    t = asyncio.create_task(ticker(stop, interval=0.2))
    await asyncio.sleep(0.45)
    stop.set()                      # 立刻唤醒正在等待的 ticker，不用等满 interval
    await t                         # 干净收尾，无遗留后台任务
    print("定时任务已干净停止")

asyncio.run(main())
```

## 第八层：用真实 socket 跑一次异步 HTTP（完全离线）

前面用 `asyncio.sleep` 模拟网络等待，有助于理解调度；但真实项目里你用的是 HTTP 库。这里我们在**你自己电脑的回环地址 `127.0.0.1`** 上起一个微型 HTTP 服务器（`asyncio.start_server`），每个请求故意延迟 50 毫秒再返回——全程不出网、不需要任何第三方库，然后并发请求 40 次看总耗时：

```python
import asyncio, time

async def handle_client(reader, writer):
    try:
        await reader.readuntil(b"\r\n\r\n")     # 读完 HTTP 请求头
        await asyncio.sleep(0.05)               # 模拟服务端处理耗时 50ms（异步等待，不卡其他连接！）
        body = b"hello"
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\n" + body)
        await writer.drain()
    finally:
        writer.close()
        await writer.wait_closed()

async def fetch_one(port, path):
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    try:
        writer.write(f"GET {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n".encode())
        await writer.drain()
        data = await reader.read()
        return data.split(b"\r\n\r\n", 1)[1]    # 取响应 body
    finally:
        writer.close()
        await writer.wait_closed()

async def main():
    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)  # 端口 0 = 系统自动分配空闲端口，避免端口冲突
    port = server.sockets[0].getsockname()[1]
    async with server:
        t0 = time.perf_counter()
        results = await asyncio.gather(*(fetch_one(port, f"/p/{i}") for i in range(40)))
        dt = time.perf_counter() - t0
    print(f"本地真实 socket 并发抓 40 个延迟 50ms 的响应：拿到 {len(results)} 个 body，耗时 {dt:.2f}s")

asyncio.run(main())
```

单线程只跑了约 0.06 秒，40 个“服务端处理要 50ms”的请求就全回来了——因为服务端的 `asyncio.sleep(0.05)` 和客户端的网络等待都挂起了，事件循环在 40 个连接之间飞速穿梭。

写真实业务代码时，你不会手搓 `open_connection`，而是用现成的异步 HTTP 客户端，**首选 `httpx.AsyncClient`**（本仓库虚拟环境已装，API 和同步 `httpx.Client` / `requests` 几乎一样，但连接池能跨请求复用，省去反复建 TCP/TLS 连接的开销）。标准写法是这样的（注意三个要点）：

```python
# 业务代码骨架示意（需要本地有目标服务时运行；这里演示标准写法，不发起外网请求）
import asyncio
import httpx

async def fetch_body(client: httpx.AsyncClient, sem: asyncio.Semaphore, url: str):
    async with sem:                                  # 1. 限流：最多同时 N 个请求在飞
        r = await client.get(url)                    # 2. await 整个请求发送与读取（超时通过 client 统一配置）
        r.raise_for_status()                         # 4xx/5xx 主动抛 httpx.HTTPStatusError，别默认当成功处理
        return r.text                                # httpx 读取文本默认已消费响应体，连接归还连接池

async def fetch_all(urls):
    sem = asyncio.Semaphore(20)
    # 复用同一个 Client（内部有连接池和 Keep-Alive），不要每次循环 new 一个 Client！
    limits = httpx.Limits(max_connections=50, max_keepalive_connections=20)
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0), limits=limits) as client:
        # 用 TaskGroup 做结构化并发：任一请求失败会自动取消同组其余请求，整组一起抛 ExceptionGroup
        async with asyncio.TaskGroup() as tg:
            tasks = [tg.create_task(fetch_body(client, sem, u)) for u in urls]
        return [t.result() for t in tasks]
```

如果你看别的教程用 `aiohttp`，推荐姿势是 `async with session.get(url) as resp:` 再 `await resp.text()`——响应读完会自动把连接归还连接池。`session.get()` 返回的对象本身可等待，直接 `await` 或丢给 `gather` 也能发出请求，但那样必须自己 `resp.release()`（或读完 body）归还连接，忘了就会泄漏连接。

## 第九层：一张决策树把所有工具收拢

遇到需求先画一条线问自己，不要先看手里会什么 API：

```text
任务的时间主要花在哪？
│
├── CPU 密集（纯 Python 算数学、图像像素处理、大量 JSON 解析）
│   └── 数据小、单次计算久（≥ 几十 ms） → ProcessPoolExecutor（多进程绕过 GIL）
│       ├── 函数写模块顶层 + 加 if __name__ == "__main__": 守卫
│       └── 单次计算才几 ms、数据又大 → 别跨进程搬数据！直接串行或用 C 扩展库
│
└── IO 密集（网络请求、数据库查询、文件 IO）
    ├── 并发不高（几十以内）或手里只有同步库（requests / pymysql）
    │   └── ThreadPoolExecutor（线程在等 IO 时释放 GIL，代码改动最小）
    │       └── 若已在 asyncio 服务里 → 用 asyncio.to_thread 调用同步函数，不卡事件循环
    │
    └── 并发高（成百上千）或要写高并发长连接服务
        └── asyncio + 异步客户端库（httpx.AsyncClient / asyncpg / aiomysql）
            ├── 同一组任务要强一致成败 → asyncio.TaskGroup（3.11+）+ asyncio.timeout
            ├── 保护下游不超限 → Semaphore 限制在途请求数
            └── 防上游生产过快撑爆内存 → asyncio.Queue(maxsize=N) + 固定数量 worker
```

再用一张表把四种执行方式放进同一个坐标系对比：

| 模型 | 调度者 | 切换发生在哪 | 能否让 Python CPU 密集并行（3.12） | 资源开销 | 最适合 |
|---|---|---|---|---|---|
| 同步单线程 | 代码顺序 | 不切换 | — | 最低 | 逻辑简单、并发少、脚本工具 |
| 多线程 | 操作系统 | 内核态（受 GIL 约束） | 不能（C 扩展释放 GIL 除外） | 中（栈与内核对象） | 低中并发 IO、调用大量同步库 |
| 多进程 | 操作系统 | 内核态（进程隔离） | 能（各自独立 GIL） | 高（独立解释器、IPC 序列化） | CPU 密集、批处理计算 |
| 协程（asyncio） | 用户态事件循环 | 用户态（在 `await` 处主动让出） | 不能（协程本身不是多核并行） | 极低（几 KB 状态） | 高并发 IO、长连接、流式响应 |

**这一课必须刻进肌肉记忆的三条：**

1. **先看时间花在“算”还是“等”**：等得多用线程或协程重叠等待；算得多（纯 Python）用多进程，别指望多线程突破 GIL。
2. **事件循环是单线程共享的高速公路，任何同步阻塞调用（`time.sleep`、同步 `requests`、大循环计算）都会堵死整条路**：要么换异步库 `await`，要么 `asyncio.to_thread` 绕道。
3. **并发代码的可靠性靠边界，不靠祈祷**：写共享变量用锁或队列，起并发组用 `TaskGroup` 防孤儿任务，对外请求必设超时，高并发用 `Semaphore` 限在途、有界 `Queue` 防积压，重试写操作必须保证幂等。
"""
}
