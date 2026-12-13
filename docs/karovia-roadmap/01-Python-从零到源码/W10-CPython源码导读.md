---
courseOwned: true
---

# CPython 指令入门

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 一行加法，在 CPython 里经历了什么？

同一个加号，为什么有时得到 5，有时得到 23？用 Python 自带的 `dis` 看看两次调用用的是不是同一段指令。

```python
import dis

def add(a, b):
    return a + b

dis.dis(add)
print(add(2, 3), add("2", "3"))
```

先找读取参数、执行加法、返回结果这三个动作。具体指令名随版本变化。两次调用共用函数代码，局部名字 `a` 和 `b` 却分别绑定到整数和字符串，结果是 `5` 和 `23`。

**为什么同一处加号可以做不同的事？** 执行器取出两个对象，依据它们的类型寻找合适的运算实现。整数相加和字符串拼接走不同路径。如果解释器为常见类型做了专门优化，类型条件变化时仍要遵守原来的语言规则。

读源码时可以从 `dis` 看到的运算出发，再查对应版本的指令实现和对象实现。先写下“两个输入、一个输出”，再读分支，容易分清哪些代码处理正常值，哪些处理失败。

### 用栈跟一次计算

可以把栈理解成只能从末尾放入和取出元素的一列数据。先忽略解释器用于管理调用的指令，只追踪这次加法需要的值。

| 动作 | `add(2, 3)` | `add("2", "3")` |
| --- | --- | --- |
| 读取 a | `[2]` | `["2"]` |
| 读取 b | `[2, 3]` | `["2", "3"]` |
| 取走两个值，放入结果 | `[5]` | `["23"]` |
| 把结果交给调用者 | `[]` | `[]` |

下面再看一个很容易做错的比较。

```python
def constant():
    return 2 + 3

dis.dis(constant)
```

在本课程使用的 CPython 3.12 中，这里能直接看到常量 5。编译器已经预先算出了两个常量的和。拿这段代码研究运行时如何执行加法，就可能连要看的加法指令都找不到。把其中一个数改成由参数传入，再比较两份输出。

**试一试**　把第二次调用换成 `add(2, "3")`，错误发生在定义函数还是调用函数时？

<details class="course-answer">
<summary>核对思路</summary>

调用时。语法合法，函数可以创建。执行加法时才遇到互不支持这种相加方式的对象，抛出 `TypeError`。

</details>

<details class="course-practice">
<summary>独立练习</summary>

对一个给参数加一的函数运行 `dis.dis`，再把加号换成减号。指出哪个操作发生变化，解释为什么常量表达式可能看不到那条指令。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 原理与实验</summary>

<!-- course-material -->

<a id="原理深挖-1--语言承诺与实现策略读源码前先分清两层规则"></a>

<a id="1-cpython-是什么"></a>

## 原理深挖 1 · 哪些行为可以依赖

<!-- course-supplement: 原理深挖 1 · 哪些行为可以依赖 -->
字典按插入顺序迭代是现代 Python 的语言约定。底层表格多大、怎样扩容，是某个解释器版本的实现选择。写业务逻辑可以依赖前者，解释性能时要注明观察的是哪个版本。

亲手区分"语义可移植"与"表示属于实现"。在 CPython 上运行：

```python
import platform, sys
assert platform.python_implementation().lower() == sys.implementation.name
code = compile("total = 1 + 2", "<demo>", "exec")
ns = {}
exec(code, ns)
assert ns["total"] == 3                 # 语言语义：任何实现都必须给出 3
assert isinstance(code.co_code, bytes)  # 原始字节码：CPython 的中间表示
print("语义可移植，表示属于实现")
```

```text
语义可移植，表示属于实现
```

`total == 3` 是语言层的加法与赋值规则，换实现也成立；`co_code` 那串字节是 CPython 编译器的产物，随版本变化，不应被业务代码解析依赖。

小整数缓存、`is` 碰巧为真、某条字节码的存在都不是可移植规则，但也不能因"字节码会变"就怀疑 `1 + 2 == 3`——语言承诺极其稳定，变的几乎总是实现策略。每条结论标注来源：来自文档的承诺，还是来自某个 tag 源码的观察。
<!-- /course-supplement -->

<a id="原理深挖-2--编译流水线代码对象共享执行帧独立"></a>

<a id="2-整体架构从-py-到机器执行-"></a>

## 原理深挖 2 · 同一个函数调用两次，变量为什么不会混在一起

<!-- course-supplement: 原理深挖 2 · 同一个函数调用两次，变量为什么不会混在一起 -->
函数的代码对象记录要执行哪些指令。每次调用又有自己的执行帧，保存参数、局部变量和当前位置。递归时可以同时有多层调用使用同一份代码，各层却有不同的局部值。

验证"代码共享、帧独立"。`sys._getframe` 是 CPython 专有的检查接口，正好用来观察帧。

```python
import sys

def add(a, b):
    return a + b

assert add(1, 2) == 3 and add("x", "y") == "xy"  # 同一份字节码，不同对象协议

def walk(n):
    if n == 0:
        count, f = 0, sys._getframe()   # 沿 f_back 数当前调用栈上的帧
        while f is not None:
            count, f = count + 1, f.f_back
        return count
    return walk(n - 1)

assert walk(4) - walk(2) == 2           # 每多一层递归，恰好多一个帧
print("代码共享，帧独立")
```

```text
代码共享，帧独立
```

同一个 `add` 既能加整数又能拼字符串，说明字节码只描述"取操作数、做加法"，语义由对象决定；递归深度差恰等于帧数差，说明每次调用新建了独立状态。

帧的内存布局（如 3.11 的 `_PyInterpreterFrame`）与 `.pyc` 魔数都是实现细节，`sys._getframe` 是 CPython 专有接口，不要写进业务代码。函数返回后其中创建的对象未必死了——只要还有引用就活着，与帧是否弹出无关。
<!-- /course-supplement -->

<a id="原理深挖-3--栈式虚拟机dis-是观察窗口不是稳定接口"></a>

<a id="3-用-dis-看字节码理解从这里开始-"></a>

## 原理深挖 3 · 怎样读字节码

<!-- course-supplement: 原理深挖 3 · 怎样读字节码 -->
看 `return a + b`，先找把 a 和 b 放进运算栈的指令，再找取出两个值并把和放回去的指令，最后返回栈顶结果。读 `dis` 输出时追踪每一步栈里有什么，比背某个版本的指令编号更有用。

[dis 的实现边界](https://docs.python.org/3.12/library/dis.html)

验证"取值—运算—压回"结构，手动模拟栈式执行。指令名断言兼容新旧版本，不写死偏移和缓存。

```python
import dis

def add(a, b):
    return a + b

names = [ins.opname for ins in dis.get_instructions(add)]
assert any(n.startswith("LOAD_FAST") for n in names)          # 取局部变量
assert any(n.startswith(("BINARY_OP", "BINARY_ADD")) for n in names)  # 3.11 前后名字不同

stack = []                # 手动模拟求值栈执行 2 + 3
stack.append(2)           # LOAD_FAST a
stack.append(3)           # LOAD_FAST b
right, left = stack.pop(), stack.pop()   # BINARY_OP：弹两个
stack.append(left + right)               # 结果压回
assert stack == [5] and add(2, 3) == stack[0]
print("压栈、弹栈、运算、压回")
```

```text
压栈、弹栈、运算、压回
```

断言只钉"存在取值指令和加法指令"这类稳定结构；偏移、条数、缓存槽随版本变化，别写进测试或文档的硬性预期。

不要把某版 `dis` 截图当"Python 执行规则"跨版本引用，比较优化要对齐版本、预热次数与 `adaptive`/`show_caches` 选项。一条字节码也不是不可分割的动作——可能触发任意用户代码，也可能在指令边界被调度打断。
<!-- /course-supplement -->

<a id="原理深挖-4--从行为入口向下追方法表c-函数与分支验证"></a>

<a id="4-下载源码--目录速览-"></a>

## 原理深挖 4 · 怎样从一个方法找到实现

<!-- course-supplement: 原理深挖 4 · 怎样从一个方法找到实现 -->
以 `items.append(x)` 为例，先确认 items 是内置列表，再在对应版本的 CPython 源码里找列表的方法入口，沿调用找到容量检查与写入。准备有空位和需要扩容的两组输入，分别核对执行路径。

确认 `append` 是绑定到具体对象的 C 函数，并观察首次追加引发的存储分配。

```python
import inspect, sys

items = []
bound = items.append
assert bound.__self__ is items      # 绑定方法记住了它所属的那个列表
assert inspect.isbuiltin(bound)     # 实现是 C 函数，没有 Python 源码可读
before = sys.getsizeof(items)
for i in range(4):
    items.append(i)
assert items == [0, 1, 2, 3]
assert sys.getsizeof(items) > before   # 空列表首次追加触发了槽数组分配
print("入口在 C：追内部要去 Objects/listobject.c")
```

```text
入口在 C：追内部要去 Objects/listobject.c
```

`inspect.isbuiltin` 为真说明 `inspect.getsource(bound)` 注定失败——Python 层只见行为，机制要去 C 源码找；`__self__` 解释了 `bound()` 为何不用再传列表。

别线性通读仓库，也别从 `ceval.c`、`dictobject.c` 起步——`listobject.c` 宏少链短，适合第一次读 C。绑定方法每次属性访问都新建对象，`items.append is items.append` 为假不是 bug。新版本变化单列对照笔记，不覆盖旧环境验证过的事实。
<!-- /course-supplement -->

<a id="原理深挖-5--pylistobject长度容量与指针数组的三层分离"></a>

<a id="5-pylistobjectlist-在-c-里长啥样-"></a>

## 原理深挖 5 · 长度和容量为什么不同

<!-- course-supplement: 原理深挖 5 · 长度和容量为什么不同 -->
列表有三个元素时，`len` 只报告 3。CPython 可能已经为更多引用留好位置。下一次追加若有空位，只写一个引用并更新长度。扩容时搬动的主要是这些引用，元素对象本身不用跟着复制。

把外壳身份稳定、内部存储增长、浅层大小不含子对象、浅拷贝共享逐一验证。

```python
import sys

items = [1, "a", 3.14]
outer_id, size0 = id(items), sys.getsizeof(items)
for i in range(100):
    items.append(i)
assert id(items) == outer_id            # 外壳身份不变
assert sys.getsizeof(items) > size0     # 槽数组确实长大了

child = []
holder = [child]
s = sys.getsizeof(holder)
child.extend(range(1000))
assert sys.getsizeof(holder) == s       # 浅层大小不包含子对象的内容

box = [child, child]
assert box[0] is box[1]                 # 两个槽位引用同一对象
copy = box[:]
assert copy is not box and copy[0] is child   # 浅拷贝只复制指针层
```

四个断言各钉一条性质：身份与存储分离、浅层大小与总占用分离、槽位共享、浅拷贝共享；哪条被破坏，都是混淆了概念。

估算总内存不能逐对象相加 `getsizeof`——共享子对象会重复计算，要用 `tracemalloc` 或 `id` 集合去重。数值随版本与位数变，只有"浅层、不含子对象"稳定。list 装指针不装值，`a = [x]; x = 9` 不改 `a[0]`——改绑名称不等于改槽位。
<!-- /course-supplement -->

<a id="原理深挖-6--几何增长与均摊-o11125-倍的取舍"></a>

<a id="6-list-扩容策略为什么是-1125-倍-"></a>

## 原理深挖 6 · 一次扩容很慢，为什么追加仍然快

<!-- course-supplement: 原理深挖 6 · 一次扩容很慢，为什么追加仍然快 -->
假设每次把容量翻倍，连续追加 n 项，过去搬过的引用数大致是 `1 + 2 + 4 + …`，总和小于 `2n`。把它分到 n 次追加，每次平均只多做常数次工作。

CPython 的实际增长比例更小，还会取整并考虑批量增加的数量。比例小能少留空位，代价是更常扩容。

[3.12 列表实现](https://github.com/python/cpython/blob/3.12/Objects/listobject.c)

先用纯 Python 复算公式验证上文的表，再观察真实跳变次数远少于追加次数。

```python
import sys, struct

def predicted(newsize):
    return (newsize + newsize // 8 + 6) & ~3

assert [predicted(n) for n in (1, 5, 9, 17, 33)] == [4, 8, 16, 24, 40]

lst = []
jumps, prev = [], sys.getsizeof(lst)
for i in range(64):
    lst.append(i)
    cur = sys.getsizeof(lst)
    if cur != prev:
        jumps.append(len(lst))   # 记录触发重分配时的逻辑长度
        prev = cur
assert jumps[0] == 1                       # 首次追加触发首次分配
assert len(jumps) <= 12                    # 64 次追加只扩容个位数次
assert all(b > a for a, b in zip(jumps, jumps[1:]))
ptr = struct.calcsize("P")                 # 本机指针宽度
cap = (sys.getsizeof(lst) - sys.getsizeof([])) // ptr
assert cap >= len(lst)                     # 容量不小于长度
print("扩容次数远少于追加次数：均摊 O(1) 的实验证据")
```

```text
扩容次数远少于追加次数：均摊 O(1) 的实验证据
```

`jumps` 取值随版本策略变，断言只钉稳定性质：首跳在 1、跳变稀疏、间隔递增——"几何增长"的观测指纹。

均摊 O(1) 不是每次 O(1)，触发扩容的那次仍是线性搬移，延迟敏感场景要意识到尖峰。`insert(0, x)` 每次搬全部指针，是真 O(n)。别用 `getsizeof` 总字节除以长度估元素占用——里面是外壳、预留槽和指针。比例常数是各自实现的选择。
<!-- /course-supplement -->

<a id="原理深挖-7--dict开放寻址定位双层结构保序"></a>

<a id="7-pydictobject哈希表--保序-"></a>

## 原理深挖 7 · 字典怎样兼顾查找和顺序

<!-- course-supplement: 原理深挖 7 · 字典怎样兼顾查找和顺序 -->
CPython 的常见字典实现把查找索引和条目分开。按键查找时，先用哈希值找到索引位置，再去核对条目。位置被别的键占用时，按规则探查其他位置。

遍历时则按条目记录的顺序读取。更新旧键不会移动它，删除再插入会把它放到末尾。

[3.12 字典实现](https://github.com/python/cpython/blob/3.12/Objects/dictobject.c)

验证保序三条行为，再故意制造哈希冲突验证"探测 + 相等性"找回机制。

```python
d = {"b": 1, "a": 2, "c": 3}
assert list(d) == ["b", "a", "c"]    # 遍历顺序 = 插入顺序（3.7+ 语言承诺）
d["b"] = 99
assert list(d) == ["b", "a", "c"]    # 更新值不移动位置
del d["b"]
d["b"] = 1
assert list(d) == ["a", "c", "b"]    # 删除后重插，排到末尾

class SameHash:
    def __init__(self, n):
        self.n = n
    def __hash__(self):
        return 42                    # 故意让所有键同哈希，制造冲突
    def __eq__(self, other):
        return self.n == other.n

x, y = SameHash(1), SameHash(2)
d2 = {x: "X", y: "Y"}
assert d2[x] == "X" and d2[y] == "Y" # 冲突后靠探测 + __eq__ 区分
try:
    {[1]: "v"}
except TypeError:
    print("list 不可哈希，不能作键")
```

```text
list 不可哈希，不能作键
```

`SameHash` 证明：哈希相同的两个键各归各位——哈希只缩小候选范围，认键靠相等性。

插入顺序是 3.7+ 语言承诺，双层布局是实现细节（属性字典另有 split-key 形态）。自定义键须正确实现 `__hash__` 与 `__eq__` 且入字典后不改相关状态，只重写 `__eq__` 会自动变不可哈希。字符串哈希跨进程不稳定，别持久化 `hash()` 结果。
<!-- /course-supplement -->

<a id="原理深挖-8--执行循环与自适应特化一条指令的两条路"></a>

<a id="8-cevalc字节码执行循环-"></a>

## 原理深挖 8 · 同一行代码为什么越跑越快

<!-- course-supplement: 原理深挖 8 · 同一行代码为什么越跑越快 -->
一处加法反复遇到整数时，支持自适应优化的 CPython 可以选用针对整数的较短路径。下次遇到字符串，类型检查不再满足，就得回到适用的处理方式。比较预热前后的反汇编，要使用同一版本、相同的观察选项。

预热后观察特化指令出现，再验证同一字节码对用户对象走协议路径。

```python
import dis, sys

def add(a, b):
    return a + b

for _ in range(1000):
    add(1, 2)                     # 预热：让该位置见到稳定的 int + int

base = [i.opname for i in dis.get_instructions(add)]
assert any(n.startswith(("BINARY_OP", "BINARY_ADD")) for n in base)
if sys.version_info >= (3, 11):
    spec = [i.opname for i in dis.get_instructions(add, adaptive=True)]
    assert any(n.startswith("BINARY_OP_") for n in spec)  # 出现专用变体

class Money:
    def __init__(self, v):
        self.v = v
    def __add__(self, other):
        return Money(self.v + other.v)

assert add(Money(1), Money(2)).v == 3   # 同一份字节码，走 __add__ 协议
print("热路径特化，协议路径兜底")
```

```text
热路径特化，协议路径兜底
```

专用指令名随版本变化，断言只钉"出现 `BINARY_OP_` 前缀变体"；`Money` 证明特化没改变语言语义。

特化**按调用位置**生效，不是全局宣布 int 加法变快，别的函数要自己预热。去特化有回退计数，类型反复横跳可能一直走通用路径。"指令快"推不出"操作原子或无副作用"——协议方法可以做任何事。
<!-- /course-supplement -->

<a id="原理深挖-9--gil调度粒度是字节码不是你的业务操作"></a>

<a id="9-gil在源码里长这样-"></a>

## 原理深挖 9 · 一行代码就不会被打断吗

<!-- course-supplement: 原理深挖 9 · 一行代码就不会被打断吗 -->
`balance = balance - n` 要读取、计算、写回。是否以及在哪里切换线程，与解释器版本和具体操作有关。不能拿一次没有发生切换的实验当成保证。共享余额需要显式同步，跨进程还要依靠共享存储的更新规则。

[自由线程构建](https://docs.python.org/3.15/howto/free-threading-python.html)

调整切换时间片，再用锁保护完整"读改写"，验证四线程增量一次不丢。

```python
import sys, threading

old = sys.getswitchinterval()
assert old > 0
sys.setswitchinterval(0.001)          # 切换更频繁：竞争更容易暴露
assert sys.getswitchinterval() == 0.001

counter = 0
lock = threading.Lock()

def worker():
    global counter
    for _ in range(10000):
        with lock:                    # 临界区覆盖完整读—改—写
            counter += 1

threads = [threading.Thread(target=worker) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
sys.setswitchinterval(old)
assert counter == 40000
print("锁覆盖完整读改写，4 万次增量一次不丢")
```

```text
锁覆盖完整读改写，4 万次增量一次不丢
```

去掉 `with lock:` 再跑，结果可能小于 40000 且每次不同——丢更新取决于调度，"没有锁就没有保证"是确定的。

"锁外读、锁内写回旧值"不是正确同步，读写须同一临界区，单条字节码不等于业务原子。`sys.setswitchinterval` 只影响调度频率不提供原子性。自由线程是构建选项，两种构建竞争行为不同，性能与正确性分开论证。
<!-- /course-supplement -->

<a id="原理深挖-10--引用计数与循环-gc两套机制各管一类死亡"></a>

<a id="10-内存管理引用计数--分代-gc-"></a>

## 原理深挖 10 · 互相引用的对象怎样被回收

<!-- course-supplement: 原理深挖 10 · 互相引用的对象怎样被回收 -->
在使用常规引用计数的 CPython 中，普通对象最后一个强引用消失后，通常很快便能释放。若两个列表互相引用，即使外部名字都删掉了，计数仍可能大于零。循环垃圾回收器会检查受跟踪的对象，找出外面已经无法到达的一组对象。

先钉引用计数的增量，再关掉自动 GC，亲手证明"计数管不了循环、循环 GC 能收"。

```python
import sys, gc, weakref

a = []
n0 = sys.getrefcount(a)      # 含传参的临时引用，作为基线
b = a
assert sys.getrefcount(a) == n0 + 1
del b
assert sys.getrefcount(a) == n0

class Node:
    pass

gone = []
gc.collect()
gc.disable()                 # 暂停自动循环收集，让因果可复现
x, y = Node(), Node()
x.peer, y.peer = y, x        # 构造互相引用的循环
weakref.finalize(x, lambda: gone.append("x"))   # x 被回收时留个记号
del x, y                     # 外部引用清零，但循环内计数仍非零
assert gone == []            # 引用计数无能为力：对象还"活着"
gc.enable()
gc.collect()                 # 循环收集器发现不可达循环，整组回收
assert gone == ["x"]
print("计数管普通引用，循环 GC 管不可达循环")
```

```text
计数管普通引用，循环 GC 管不可达循环
```

`gc.disable()` 只关循环收集，引用计数照常——增量断言不受影响；`gone` 从空到非空，正是循环收集器出手的证据。

`gc.disable()` 不是关掉内存管理，无限增长的缓存永远可达，要从生命周期设计修复。`__del__` 对象在循环中 3.4 起已可回收（复活等边角仍在），析构别依赖精确时机。`getrefcount` 绝对值与分代阈值都是实现细节。
<!-- /course-supplement -->

<a id="原理深挖-11--写博客的证据链模型推导源码条件与实验观察互证"></a>

<a id="11-实战写一篇博客python-list-的扩容策略与时间复杂度"></a>

## 原理深挖 11 · 怎样解释某一次追加特别慢

<!-- course-supplement: 原理深挖 11 · 怎样解释某一次追加特别慢 -->
先记录每次追加前后的列表大小和耗时。耗时突增恰好伴随容量变化，说明扩容值得检查。再重复几轮，并对照该版本的增长规则。若没有扩容也出现尖峰，就要继续查调度或其他干扰。

用纯 Python 模型数出搬移总量与 n 同阶，再实测同规模下末尾追加与头部插入的成本差。

```python
from time import perf_counter

def predicted(newsize):
    return (newsize + newsize // 8 + 6) & ~3

N = 1000
copies, cap = 0, 0
for n in range(1, N + 1):
    if n > cap:
        copies += cap        # 扩容时搬移旧引用
        cap = predicted(n)
assert copies < 10 * N       # 总搬移与 n 同阶：均摊常数的模型证据

M = 20000
t0 = perf_counter()
a = []
for i in range(M):
    a.append(i)
t_append = perf_counter() - t0
t0 = perf_counter()
b = []
for i in range(M):
    b.insert(0, i)           # 每次都搬全部指针：O(n) 每次
t_insert = perf_counter() - t0
assert a == list(reversed(b))
assert t_insert > t_append
print("同规模、同元素：末尾追加远快于头部插入")
```

```text
同规模、同元素：末尾追加远快于头部插入
```

模型是纯算术，任何版本一致；计时只断言稳定排序（头插显著更慢），不写死毫秒数——博客应报告环境与多轮分布。

单次计时截图不能当结论，尖峰须多次复现并与容量跳变对齐。`getsizeof` 依赖平台位数，引用源码务必带版本 tag。"均摊"是总工作量除以次数，不是单次操作的延迟承诺。


<a id="深入推导-python-08-35"></a>

#### 深入推导：一次测量究竟包含了哪段工作
<!-- theory-begin: python-08-35 -->
先拆开读文件、解析、计算和写报告。测 Top-K 若将文件读取混在计时里，磁盘抖动可能盖过算法差异。先用同一份已加载输入比较计算，再测整个 CLI。选单调计时器测经过时间，并说明样本大小、预热次数和重复结果。

即便算法时间减半，若它只占整批耗时 10%，总耗时理想情况下只从 100 降到 95。测到这两个数字才能判断优化是否改善实际任务。
<!-- theory-end -->
<!-- /course-supplement -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
