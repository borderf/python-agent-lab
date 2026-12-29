# 15 CPython源码导读

> Python 与工程化　·　深入　·　本课焦点：把源码观察变成可验证的结论　·　首轮约 1 小时，精读约 3 小时

## 引子 · 两段代码都让列表多一项，旁观者看到的一样吗？

先令 `x = [1]`、`y = x`。一轮执行 `x.append(2)`，另一轮从头执行 `x = x + [2]`。先打印 y，再读字节码。

**学到什么程度**　读源码要能解释一次实测现象。对象头字段、操作码编号和具体扩容系数无需背诵。

**本课主线**　这门课是理解 Python“为什么这么表现”的钥匙，但不要求通读 C 源码。抓住一条主线就够了：源码先编成字节码，字节码在循环里操作对象，对象靠引用计数活着、靠扩容和哈希维持速度，而引用计数必须加锁保护——这一条链就是 GIL、内存管理和容器性能的共同根因。

## 第 1 步 · 先把旁观者的视角固定下来

```python
import dis

def observe(append):
    x = [1]
    y = x
    if append:
        x.append(2)
    else:
        x = x + [2]
    return x, y, x is y

print(observe(True))
print(observe(False))
dis.dis(observe)
```

### 案例推演 · 先预测结果，再看演示

第一轮 y 也变成了 `[1, 2]`。第二轮加法生成新列表，赋值只把 x 指过去，y 仍指向旧列表。现在带着“有没有把结果重新存回局部名字 x”去找指令，就不用从第一条操作码开始背。

## 第 2 步 · 在执行路径里找那次写回

第一组结果里，两个列表都含 2。第二组里，只有 x 含 2。给两组结果各画一条从 y 出发的箭头，确认它们都指向最初创建的列表。

先看源代码如何变成指令，再对照上面的分支。只找针对 x 的存储，跳过创建列表时两条路径共有的第一次赋值。

### CPython 是什么？

你天天用的 `python`，其实是 **CPython** —— 用 C 语言写的 Python 解释器，由 Guido 等核心开发者维护。还有 PyPy（用 Python 写的、带 JIT）、Jython（跑在 JVM 上）、MicroPython 等等。本章只讲 CPython，因为它是事实标准。

> 💡 在终端敲：
> ```
> python3 -c "import platform; print(platform.python_implementation())"
> # CPython
> ```

### 整体架构：从 .py 到机器执行

这条流水线解释了 CPython 怎么跑你的代码：`.py` 先切词法单元再组成抽象语法树 AST（缩进或括号错在这一步就报 SyntaxError，后面一行都不会跑）；然后编译成字节码并缓存成 `__pycache__` 里的 `.pyc` 省得下次重编译；最后由 CPython 虚拟机循环逐条执行字节码，去操作 C 语言实现的 `PyListObject` 等对象。它执行的是字节码而非直接编译成 CPU 机器码，这正是底层能看到指针和引用计数的原因。

```
你的 .py 源码
   │
   ▼
[Parser]  Parser/  把字符流切成 tokens、构建语法树
   │
   ▼
[AST]   抽象语法树（Abstract Syntax Tree）
   │
   ▼
[Compiler]  Python/compile.c  把 AST 编译成字节码
   │
   ▼
[Bytecode]  .pyc 文件里就是它
   │
   ▼
[Eval Loop]  Python/ceval.c  一条一条字节码执行（巨型 switch）
   │
   ▼
[C-level Object Ops]  PyListObject / PyDictObject / ...
```

**类比**：CPython 就是一台**专门为 Python 设计的虚拟机**。Java 有 JVM，Python 有 CPython VM。

### 用 `dis` 看字节码：理解从这里开始

```python
import dis

def add(a, b):
    return a + b

dis.dis(add)
```

**输出**：
```
  2           0 RESUME                   0
  3           2 LOAD_FAST                0 (a)
              4 LOAD_FAST                1 (b)
              6 BINARY_OP                0 (+)
             10 RETURN_VALUE
```

| 字节码 | 含义 |
|-------|------|
| `RESUME` | 函数开始（3.11+ 引入） |
| `LOAD_FAST` | 把局部变量压入栈顶 |
| `BINARY_OP 0 (+)` | 弹出两个值、相加、压回栈 |
| `RETURN_VALUE` | 弹出栈顶作为返回值 |
| `CALL` | 调用函数 |
| `STORE_FAST` | 把栈顶存到局部变量 |
| `LOAD_GLOBAL` | 加载全局变量（比 LOAD_FAST 慢） |

> 💡 **划重点**：CPython 是**栈式虚拟机**——所有运算都在一个"操作数栈"上做：压栈、弹栈、运算、压栈。这是为什么 `LOAD_FAST` 比 `LOAD_GLOBAL` 快——前者直接数组下标，后者要查 dict。

#### 动手练习 10.1
看下面三段代码的字节码，比较谁更快：

```python
def f1():
    return [x*2 for x in range(10)]

def f2():
    result = []
    for x in range(10):
        result.append(x*2)
    return result
```

<details>
<summary>👀 参考答案</summary>

```python
import dis
dis.dis(f1)
dis.dis(f2)
```

留意推导式中的 `LIST_APPEND` 和显式循环中调用 `append` 的路径。字节码会随 Python 版本变化。先断言两个函数的结果相等，再用 `timeit.repeat` 比较相同输入下的耗时。单凭指令条数无法推导固定的提速比例。
</details>

### 机制串讲 · 读 CPython 源码的正确姿势：用工具验证现象，不通读源码

CPython 执行 Python 文件分两步：编译器先把源码编译成字节码（存进 `__pycache__` 的 `.pyc`），虚拟机里的求值循环（ceval.c）再一条条取出字节码指令执行。用 `dis.dis()` 反汇编一个函数，你会看到 `count += 1` 对应加载变量、加载常量、做加法、写回变量好几条指令——上一课说的“线程在 `+=` 中途切换导致丢更新”，以及“GIL 锁的是字节码执行循环”，在字节码层面看得一清二楚。这就是为什么读源码不必从五十万行 C 代码里硬啃，用 dis 和小实验反推结构往往更快。

把视角放到内存上：CPython 里每个对象（哪怕是 int、list）外面都包一层统一的 C 结构头，里面存类型指针和引用计数，所以 Python 的整数比 C 的整数大得多、也慢得多——这叫装箱开销，也是 NumPy 这类库快的原因（数据在 C 层连续存放、循环在 C 层跑，不进 Python 求值循环）。后面 list 的底层数组、dict 的哈希表、引用计数与 GIL，全都是围绕这层“带引用计数的对象头”展开的。

### ceval.c：字节码执行循环

`Python/ceval.c` 有 5000+ 行，核心是一个巨型 switch：

```c
// 简化版
for (;;) {
    opcode = NEXTOP();
    switch (opcode) {
        case LOAD_FAST: {
            value = GETLOCAL(oparg);
            PUSH(value);
            DISPATCH();
        }
        case BINARY_OP: {
            right = POP();
            left = POP();
            res = PyNumber_Add(left, right);
            PUSH(res);
            DISPATCH();
        }
        case RETURN_VALUE:
            return POP();
        // ... 100+ 种 opcode
    }
}
```

3.11 引入 **specializing adaptive interpreter**——遇到稳定的类型（比如总是 int + int），自动把 `BINARY_OP` 替换成更快的专用版本。这是 3.11 比 3.10 快 25% 的核心原因。

### GIL：在源码里长这样

`Python/ceval_gil.c`：

```c
static int
take_gil(PyThreadState *tstate)
{
    MUTEX_LOCK(gil->mutex);
    while (_Py_atomic_load_relaxed(&gil->locked)) {
        // 自旋 + 条件变量等
        COND_TIMED_WAIT(gil->cond, gil->mutex, INTERVAL);
    }
    _Py_atomic_store_relaxed(&gil->locked, 1);
    MUTEX_UNLOCK(gil->mutex);
    return 1;
}
```

自 Python 3.2 起按时间切换：持有 GIL 的线程默认约每 5 毫秒（`sys.getswitchinterval()` 的默认值，可调）响应 eval breaker 的切换请求，调 `drop_gil` 让出；遇到阻塞 IO 时也会主动释放 GIL。

> 🚀 **重大新闻**：PEP 703（3.13+ 实验性 `--disable-gil` 编译选项）正在推进**移除 GIL**。未来几年 Python 多线程会真正能跑满多核。

## 第 3 步 · 对象没换，存放元素的空间够用吗

对象身份保持稳定，内部存放引用的数组仍可能搬家。用 `id(x)` 和 `x.__sizeof__()` 分别追踪它们，记录后者跳变的位置。大小变化本身无法证明数据一定搬到了另一个地址。

### PyListObject：list 在 C 里长啥样

`Include/cpython/listobject.h`：

```c
typedef struct {
    PyObject_VAR_HEAD          // 引用计数 + 类型指针 + 长度
    PyObject **ob_item;        // 实际元素指针数组（一组指向 PyObject 的指针）
    Py_ssize_t allocated;      // 已分配的空间（>= 实际长度）
} PyListObject;
```

**关键洞察**：list **不是**直接装值，而是装**指向 PyObject 的指针**。一个 `[1, "a", 3.14]` 在内存里是：

```
PyListObject
├── ob_size = 3
├── allocated = 4              ← 多分配 1 个空位，下次 append 不用扩容
└── ob_item ──► [ ptr1, ptr2, ptr3, _ ]
                  │     │     │
                  ▼     ▼     ▼
                PyLong "1"  PyUnicode "a"  PyFloat 3.14
```

这解释了：
- 为什么 list 能装混合类型？因为存的是**指针**。
- 为什么 list 越大越占内存？因为每个元素都要单独分配一个 PyObject。
- 为什么 NumPy 数组比 list 快？因为它是**连续的原始 double**，没指针、没 PyObject 头。

### list 扩容策略：为什么是 1.125 倍

`Objects/listobject.c` 的 `list_resize`：

```c
new_allocated = ((size_t)newsize + (newsize >> 3) + 6) & ~(size_t)3;
```

翻译成 Python：

```python
new_allocated = (newsize + newsize // 8 + 6) & ~3      # ~3 = 对齐到 4 的倍数
```

**展开**：每次扩容 `≈ newsize * 1.125 + 6`，再向上对齐到 4 的倍数。

| 当前长度 | 扩容后空间 |
|---------|----------|
| 0 → 1 | 4 |
| 4 → 5 | 8 |
| 8 → 9 | 16 |
| 16 → 17 | 24 |
| 32 → 33 | 40 |

**对比**：Java ArrayList 是 1.5 倍，C++ vector 是 2 倍。Python 选 1.125 倍是**省内存优先**——大量小列表加起来浪费空间会很可观。

> 💡 **均摊复杂度**：虽然单次扩容是 O(n)（要 memcpy），但每个元素被 copy 的总次数有上界，**均摊到每次 append 仍是 O(1)**。

#### 实际测试

`sys.getsizeof(lst)` 量的是列表容器本身占的字节（头部 + 指针槽位数组），**不包含**里面整数对象的大小。CPython 会预先多申请一些槽位（`allocated`），只有容量不够时才重新扩容，所以代码用 `if cur != prev` 只在跳变时打印：你会看到 `len` 在 1、5、9、17、25……附近突变，每次字节增量正好是新增指针槽数 × 8 字节。这正说明“多申请一点、偶尔搬一次家”的策略把 `append` 摊成了平均 O(1)。

```python
import sys
lst = []
prev = sys.getsizeof(lst)
for i in range(40):
    lst.append(i)
    cur = sys.getsizeof(lst)
    if cur != prev:
        print(f"len={len(lst)} size={cur} bytes")
        prev = cur
```

### PyDictObject：哈希表 + 保序

`Objects/dictobject.c` 是 CPython 最复杂、最优雅的代码之一。

#### 哈希表基础回顾

哈希冲突就是两个不同的键散列到了同一个槽位。表里两种策略思路不同：链地址法给每个桶挂一条链表串冲突元素（Java HashMap 用），开放寻址只在同一张数组里继续找下一个空槽（CPython 用）。下面的 `perturb` 伪随机探测是一个跳跃步长公式：比简单的 `+1` 顺序往后挪更不容易挤成一团（避免聚簇），又能保证把整张表的槽位探一遍。

| 冲突解决方式 | 例子 | CPython 用 |
|------------|------|-----------|
| **链地址法**（每个槽是个链表） | Java HashMap | ❌ |
| **开放寻址**（撞了就找下一个空位） | Python | ✅ |

CPython 用**伪随机探测**（`perturb` 变量），让冲突分布更均匀。

#### dict 保持插入顺序（3.7 起的语言保证）

自 Python 3.7 起，dict 保持插入顺序是语言保证（3.6 中只是 CPython 的实现细节）。秘密在于**两层结构**：

```c
struct _dictkeysobject {
    Py_ssize_t dk_size;            // 哈希索引表
    Py_ssize_t dk_indices[];       // 紧凑索引：[0, 1, 2, ...]
    PyDictKeyEntry dk_entries[];   // 真正的 (key, hash, value) 数组，按插入顺序
};
```

**类比**：图书馆 = 书架 + 目录卡片。
- `dk_entries` = 书架（按入库时间摆放）
- `dk_indices` = 卡片（按字母索引指向书架位置）

冲突时只动卡片，不动书架，所以插入顺序保持。

#### 性能关键：hash 函数

```python
print(hash("abc"))                # 整数
print(hash((1, 2, 3)))             # tuple 可哈希
# print(hash([1, 2]))              # 报错：list 不可哈希
```

> 💡 **划重点**：字典键需要可哈希，且相等的键必须有相同的哈希值。`list` 不可哈希，`tuple` 的每一项都可哈希时才可作键。试比较 `hash((1, 2))` 和 `hash(([1], 2))`。

#### 动手练习 10.2
解释为什么这段代码会出 bug：

```python
key = [1, 2, 3]
d = {tuple(key): "v"}
key.append(4)
print(d.get(tuple(key)))   # None
```

<details>
<summary>👀 参考答案</summary>

两次调用 `tuple(key)` 得到的元组分别是 `(1, 2, 3)` 和 `(1, 2, 3, 4)`。原字典仍以第一个元组为键。两个元组不相等，即使哈希碰巧相同也不会匹配。再试 `d[(1, 2, 3)]` 验证原值还在。
</details>

### 原理推演 · 偶尔搬一次数据，怎么还能说追加平均很快？

用一个教学模型，假设容量每次翻倍。从容量 1 追加到 8 个元素，扩容时需要搬 1、2、4 个引用，合计 7 次。加上每个元素本身的写入，总工作量仍与元素个数同阶。某一次触发扩容可能很慢，均摊 O(1) 描述的是整段操作。CPython 具体增长规则随实现而异，翻倍只用于解释这个结论。

## 第 4 步 · 旧对象什么时候才能释放

第二条路径已经改写 x，为什么旧列表还在？沿着 y 这条引用追下去，再考虑 y 也离开作用域时会发生什么。

### 内存管理：引用计数 + 分代 GC

#### 引用计数（主力）

每个 PyObject 都有 `ob_refcnt` 字段：

左边 C 结构体是 Python 对象的公共头部：`ob_refcnt` 记有几个地方指着它，`ob_type` 指它的类型。`sys.getrefcount(a)` 返回值比你直觉多 1，因为传参时临时多引用了一次，所以初始打印 2。`b = a` 没有复制列表，只是多贴了一个名字标签（计数变 3），`del b` 删掉标签减回 2；一旦计数降到 0，CPython 立刻释放内存，不用等后台回收器。

```c
typedef struct _object {
    Py_ssize_t ob_refcnt;          // 引用计数
    PyTypeObject *ob_type;
} PyObject;
```

```python
import sys
a = []
print(sys.getrefcount(a))    # 2（a 自己 + getrefcount 临时引用）
b = a
print(sys.getrefcount(a))    # 3
del b
print(sys.getrefcount(a))    # 2
```

**原则**：refcnt = 0 立刻释放。

#### 分代 GC（处理循环引用）

这段代码正好演示纯引用计数的死穴：`a` 装着 `b`、`b` 又装着 `a`，执行 `del a, b` 删掉外部名字后，两个列表因为还互相指着，引用计数都停在 1 永远归不了零——变成内存泄漏。分代 GC 专门追可达性找出这类“外部没人用、内部抱团互指”的垃圾回收。三代划分靠“多数对象死得早”的经验：新对象进 gen0 高频扫，活下来的升 gen1、gen2。`gc.get_count()` 打印的是 GC 内部计数器，不是当前存活对象总数。

```python
a = []; b = []
a.append(b); b.append(a)     # a 和 b 互相引用，refcnt 永远 ≥ 1
del a, b                     # refcnt 降不到 0，永远不释放？
```

GC 模块定期扫描，找到这种**循环垃圾**回收掉。分**三代**（gen 0/1/2），新对象在 gen 0，活下来的升 gen。

```python
import gc
print(gc.get_count())        # (gen0_count, gen1, gen2)
gc.collect()                  # 手动触发
```

### 机制串讲 · 扩容、哈希、引用计数、GIL 串成一条因果链

容器扩容时，预留空间可以减少搬动元素的次数。list 底层是连续指针数组，预留一些空位（扩容系数约 1.125 倍）才能让 append 摊还下来接近 O(1)——如果每加一个元素就重新申请刚好大小的内存，n 次 append 就是 O(n²) 的拷贝。dict 用开放寻址的哈希表换平均 O(1) 查找，并用额外索引数组保住插入顺序；这些结构都不可避免地消耗比理论数据更多的内存。

内存回收这一头，引用计数让对象引用归零时立刻释放内存，简单且及时；但它解不开循环引用（A 引用 B、B 又引用 A，计数永远不为 0），所以再配一个定期扫描容器的分代 GC 处理循环垃圾。而这一切为什么和 GIL 绑在一起？因为引用计数是改对象头上的同一个计数变量，如果没有全局锁保证改计数不被多线程打断，对象可能被提前释放或被重复释放造成段错误——去掉 GIL 难就难在不能只删一把锁，得给所有对象换上昂贵的原子计数或新的内存管理方案。理解到这一层，GIL 就不再是“Python 作者随手加的脑残设定”。

把结论写成三句，分别记录 Python 层能观察到的行为、这个解释器的实现、换版本需要复测的部分。

### 实战：写一篇博客《Python list 的扩容策略与时间复杂度》

**任务**：2000 字 + 内存布局图。

#### 推荐结构
1. **引子**（200 字）：从一段 `for i in range(N): lst.append(i)` 开始，问读者"这是 O(n) 还是 O(n²)？"
2. **list 内存布局**（400 字）：画 PyListObject 三字段图，说明指针数组。
3. **扩容公式与曲线**（500 字）：贴 `list_resize` 公式，给出 0→1→4→8→16…的表，画扩容曲线。
4. **均摊分析**（400 字）：证明每次 append 均摊 O(1)。
5. **对比 Java/C++**（300 字）：1.5 倍 / 2 倍 / 1.125 倍的取舍。
6. **实测代码**（200 字）：用 `sys.getsizeof` 实测画图。

#### 内存布局图（ASCII 即可）

看这张内存布局图抓住最核心一点：`ob_item` 数组里放的不是 42、`"x"`、`3.14` 本身，而是指向它们各自内存地址的指针（`allocated=4` 的第 4 个槽位还空着）。所以 `ob_size = 3`（逻辑元素个数，`len()` 直接读它故 O(1)）和 `allocated = 4`（物理容量）可以不相等；也因为槽里存指针，列表才能混装 `PyLong`、`PyUnicode`、`PyFloat` 三种不同类型的对象，扩容搬指针时原对象纹丝不动。

```
┌─────────────────────────────────────┐
│ PyListObject                        │
├─────────────────────────────────────┤
│ ob_refcnt = 1                       │
│ ob_type   = &PyList_Type            │
│ ob_size   = 3   (实际元素数)         │
│ allocated = 4   (已分配空间)         │
│ ob_item ─────► [p0, p1, p2, _ ]    │
└─────────────────────────────────────┘
                    │   │   │
                    ▼   ▼   ▼
                   42  "x" 3.14
                 (PyLong/PyUnicode/PyFloat)
```

#### 验收清单
- [ ] 字数 ≥ 2000
- [ ] 至少 1 张内存布局图
- [ ] 至少 1 段 `sys.getsizeof` 实测代码 + 输出
- [ ] 引用了 `Objects/listobject.c` 的真实公式
- [ ] 解释了"为什么是 1.125 倍"

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 方法与工具 · 如何安排一次独立的源码阅读

<details>
<summary>展开阅读这份选读材料（内文已平铺）</summary>

> "Talk is cheap. Show me the code." —— Linus Torvalds

写代码的能力上限，不取决于你看了多少教程，而取决于你**读过多少高质量的代码**。教程只会教你"正确写法"，源码会让你看到"真实写法"——包括那些为了性能、为了兼容、为了团队协作而做的丑陋但必要的妥协。这一章教你怎么把开源项目当老师。

**为什么读源码是最快的进步路径**

| 读源码 | 看教程 |
|---|---|
| 真实工程问题 | 玩具问题 |
| 模块化、错误处理、测试 | 单文件、happy path |
| 强迫你查文档、查 issue | 被动接收 |
| 看见架构演进的痕迹 | 看一个静态切片 |
| 学到命名、注释、PR 规范 | 学不到协作 |

**经验法则**：你写过的代码 / 你读过的代码 应该在 1:5 到 1:10 之间。

**选哪种项目读**

新手最容易踩的坑：**第一次读源码就挑 React、Linux、TensorFlow**——结果是放弃。

**理想第一个源码项目的标准：**

- ✅ **代码量 < 5000 行**（核心逻辑能在一周内通读）
- ✅ **GitHub > 100 star**（说明经过社区检验）
- ✅ **最近 6 个月有 commit**（在维护中）
- ✅ **有 README + 几个例子**（不是从零猜功能）
- ✅ **你用过这个工具**（带着"它怎么实现的"好奇心）
- ❌ 避免框架巨兽（React/Vue/Django）
- ❌ 避免 C/C++ 偏底层项目（除非这就是你的方向）

**7 步法读任何开源项目**


**Step 1: 读 README 和文档**


10-30 分钟。回答 3 个问题：

- 它解决什么问题？
- 它的核心 API 长什么样？
- 它和最像的竞品差在哪？

把答案写到 `项目笔记/项目名-阅读笔记.md` 顶部。


**Step 2: 跑通 demo / 测试**


**亲手跑起来再读代码**，否则你读的是死字。

```bash
git clone <repo>
cd <repo>
# 按 README 装依赖
npm install   # 或 pip install -e .
# 跑测试
npm test      # 或 pytest
# 跑 example
node examples/basic.js
```

跑不起来？这本身就是第一次实战——查 issue、查 PR，记下解决过程。


**Step 3: 看 package.json / pyproject.toml**


知道作者站在哪些巨人肩膀上：

```bash
# JS
cat package.json | jq '.dependencies'
# Python
cat pyproject.toml | grep -A 20 dependencies
```

每个不认识的依赖花 30 秒看一下 README，建立"工具地图"。


**Step 4: 找 entry point**


- JS：`package.json` 的 `"main"` / `"exports"` 字段
- Python：`pyproject.toml` 的 `[project.scripts]` 或 `__init__.py`
- Go：`main.go` 或 `cmd/<name>/main.go`
- CLI 工具：`bin/` 目录

从入口往下追，是"流读"的起点。


**Step 5: 画依赖关系图**


用 Excalidraw 或 Mermaid，画出主要模块之间的调用关系。**画图是被动阅读的强力解药**——你画不出来就是没读懂。

```mermaid
graph LR
    CLI --> Parser
    Parser --> AST
    AST --> Optimizer
    Optimizer --> CodeGen
    CodeGen --> Output
```


**Step 6: 选一个最小功能流跟下去**


不要试图读完所有代码——**没人这么读**。挑一个具体功能，比如：

- 在 hono 里跟 "处理一个 GET /hello 请求" 全过程
- 在 zustand 里跟 "调用 setState 后组件如何重渲染"
- 在 datasette 里跟 "用户访问 /db/table 看到表格数据"

从用户行为开始，一步步追到底层。**这是工业读法的精髓**——按"用户故事"切片读。


**Step 7: 加中文注释 + 写一篇博客**


最后一步是"教"：

1. fork 项目，建一个 `notes-zh/` 分支。
2. 在关键函数加中文注释（不污染原代码可放在副本里）。
3. 写一篇 3000-5000 字博客：项目定位 → 架构图 → 一个完整请求流 → 学到什么。
4. 发出去。

**写博客是终极测试**——写不出来说明没读懂。

**用 IDE 读源码的技巧**

| 操作 | VS Code 快捷键 | 用途 |
|---|---|---|
| Go to Definition | `F12` / `Cmd+Click` | 跳到函数定义 |
| Peek Definition | `Alt+F12` | 不跳转，弹窗预览 |
| Find All References | `Shift+F12` | 看一个符号被谁用 |
| Go Back | `Ctrl+-` | 跳回上一个位置 |
| Symbol in Workspace | `Cmd+T` | 全工程搜符号 |
| Symbol in File | `Cmd+Shift+O` | 当前文件大纲 |
| Bracket Match | `Ctrl+Shift+\` | 跳到匹配括号 |

**必装插件：**

- **GitLens**：每行代码旁显示最后修改人 + commit message + 时间。读到诡异代码就 `git blame`，常常发现是修复某个 issue。
- **Error Lens**：错误内联显示。
- **Better Comments**：让你的中文注释更醒目。

**用工具量化项目**

```bash
# 装 cloc
brew install cloc
cloc <repo>            # 按语言统计代码量

# 找最大的文件
find . -name "*.ts" | xargs wc -l | sort -rn | head -20

# 看项目历史
git log --oneline | wc -l            # commit 总数
git shortlog -sn | head -10           # 贡献者排名
git log --since="6 months ago" --oneline | wc -l   # 最近活跃度
```

**git log 看演进**：找一个核心文件，看它的历史：

```bash
git log -p --follow src/core/index.ts | less
```

你会看到这个文件 3 年来怎么从 50 行长到 800 行——**这是最好的架构演进教材**。

**分模块读 vs 流读**

| 流读（推荐入门） | 模块读（推荐第二遍） |
|---|---|
| 沿一个用户故事追到底 | 一次只读一个目录 |
| 看到点而非面 | 看到面而非点 |
| 适合搞懂"它怎么工作" | 适合搞懂"它怎么组织" |

**第一次流读，第二次模块读**——两遍下来项目基本通透。

**看 PR 学协作 / 看 Issue 学痛点**

GitHub 不只是代码托管，是**完整的工程教科书**。


**找标星 PR**


```
https://github.com/<owner>/<repo>/pulls?q=is:pr+sort:reactions-+1
```

按 reaction 排序，能看到社区最认可的 PR。读 PR 比读 commit 高维——你能看到：

- **PR 描述**：作者怎么解释这个改动（学技术写作）
- **Review 评论**：维护者怎么挑刺（学代码 review）
- **多次提交**：作者怎么响应 review 改代码（学迭代）


**看 Top Issue**


按 👍 排序找痛点 issue：

```
https://github.com/<owner>/<repo>/issues?q=is:issue+sort:reactions-+1
```

这告诉你**用户最想要什么 / 最痛苦什么**，是产品思维训练。

**标注阅读法**

读源码不是看小说，要做痕迹：

1. **comment 源码**：fork 后在关键处加 `// [me] 这里是 xxx 的核心`。
2. **折叠无关代码**：VS Code 区域折叠 (`#region` / `Cmd+K Cmd+0`)，让屏幕上只剩主线。
3. **高亮关键函数**：用 `Bookmarks` 插件给关键行打书签，可在多处跳转。
4. **画"侦探板"**：Excalidraw 上贴函数截图、画箭头，模拟侦探破案的墙。

**推荐 5 个适合"第一次读"的项目（按难度递增）**


**karpathy/micrograd（150 行，）**


> Andrej Karpathy 用 150 行 Python 实现了一个能跑反向传播的微型框架。

读完你会理解 PyTorch 的 autograd 在干什么。配套有作者亲讲的视频。**没有比它更适合作为第一个源码项目的了。**


**pmndrs/zustand（约 1k 行，）**


> 极简的 React 状态管理库，比 Redux 简单一个数量级。

适合学 React 的人，能看到"hooks + 订阅模式"的优雅实现。


**honojs/hono（中型，）**


> 跑在 Edge / Bun / Deno / Node 的超快 Web 框架。

适合学过 Express 的人，看现代 Web 框架怎么写——TypeScript 类型体操、Trie 路由、中间件流式组合。


**encode/starlette（中型，）**


> FastAPI 的底层 ASGI 框架，作者也是 Django REST Framework 的 Tom Christie。

读完会理解 FastAPI 的 "魔法" 是怎么变出来的，对 Python async / 协议层有质的飞跃。


**simonw/datasette（中型偏大，）**


> Simon Willison（Django 联合创建者）的个人项目：把任何 SQLite 一键变成可探索的 Web 应用。

适合作为"目标项目"——独立开发者代码组织、插件系统、文档写作的全方位教材。可以一直读半年。

**推荐工具**

- **[sourcegraph.com](https://sourcegraph.com)**：浏览器里全功能阅读 GitHub 代码（跳转、引用、跨仓库搜索）。
- **GitHub Copilot Chat**：选中一段代码 → "解释这段代码"，AI 当陪读。
- **Cursor**：把整个项目当作 context 提问 "这个项目是怎么处理鉴权的？"
- **[gitingest.com](https://gitingest.com)**：把整个 repo 打包成单文件文本，扔给 LLM。
- **DeepWiki**：自动给 GitHub 项目生成 wiki，先看 wiki 再读源码。

**本月实战**

挑战：**精读 1 个 1000-3000 行项目，输出 5000 字阅读笔记**。

里程碑：

- 第 1 周：选项目 + 跑通 demo + 画整体架构图
- 第 2 周：跟 1 个最小功能流到底，做注释
- 第 3 周：再跟 1 个功能流，对比异同
- 第 4 周：写 5000 字博客发出去

**完成后的副作用**：你会发现自己写代码时开始有"组织感"——知道怎么分文件、怎么命名、什么时候抽象。这是教程教不出来的。

**模板：源码阅读笔记 (source-reading-template.md)**

```markdown
---
title: 源码阅读 - <项目名>
tags: [type/source-reading, topic/xxx]
项目地址:
代码量:
star 数:
阅读开始:
阅读结束:
---

# 一、定位（README 提炼）
- 解决什么问题：
- 核心 API：
- 主要竞品对比：

# 二、架构图
![[arch.excalidraw]]

# 三、目录结构
- src/
  - core/   #
  - utils/  #

# 四、最小功能流跟读
## 用户故事：xxx
1. 入口在 xxx.ts 第 N 行
2. ...

# 五、亮点设计
-

# 六、可商榷的地方
-

# 七、我学到了什么 / 偷了什么
-
```

</details>

<details>
<summary>速查 · 下载源码 + 目录速览（用到再查）</summary>

```bash
git clone --depth 1 https://github.com/python/cpython.git
cd cpython
```

| 目录 | 内容 | 重要程度 |
|------|------|---------|
| `Include/` | 公开头文件 `.h`，定义 PyObject、PyListObject 等 | ⭐⭐⭐ |
| `Objects/` | 内置类型实现：list/dict/tuple/str/int 都在这里 | ⭐⭐⭐⭐⭐ |
| `Python/` | 解释器核心：ceval.c（执行循环）、import.c | ⭐⭐⭐⭐ |
| `Modules/` | 标准库 C 实现：os / itertools / _hashlib | ⭐⭐⭐ |
| `Lib/` | 纯 Python 写的标准库：collections / functools | ⭐⭐⭐⭐ |
| `Parser/` | 词法 + 语法分析 | ⭐⭐ |
| `Doc/` | 文档源码 | ⭐ |

> 💡 **入门最佳路线**：先读 `Objects/listobject.c` —— 里面没复杂宏，是最适合"第一次读 C 源码"的文件。

</details>

<details>
<summary>速查 · 常见误区（用到再查）</summary>

| 误区 | 真相 |
|------|------|
| "GIL 让多线程毫无用处" | IO 密集场景多线程仍然有用 |
| "dict 是 O(1) 永远成立" | 极端 hash 冲突会退化到 O(n) |
| "list 越大越慢插末尾" | 末尾 append 均摊 O(1)，跟大小无关 |
| "del x 立即释放内存" | 仅 refcnt-1，归 0 才释放 |
| "Python 没编译" | 有！.pyc 就是字节码，只是没编译到机器码 |

</details>

<details>
<summary>速查 · 本课小结（用到再查）</summary>

恭喜你！你已经走过：

```
W01 语法 → W02 数据结构 → W03 函数 → W04 OOP → W05 装饰器
       → W06 生成器 → W07 并发 → W08 类型 → W09 工程化 → W10 源码
```

10 周下来，你不再是"用 Python 写脚本的人"，而是"理解 Python 怎么跑"的人。

🐍 **Python，到此为止。但你只是刚刚开始。**

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**延伸阅读**

- 《CPython Internals》Anthony Shaw —— **强烈推荐**，系统讲源码
- 《Python 源码剖析》陈儒 —— 中文经典（基于 2.5，思想仍受用）
- CPython 官方开发文档：https://devguide.python.org/
- Brandt Bucher - "Specializing the Python Interpreter"：https://www.youtube.com/watch?v=shQtrn1v7sQ
- PEP 659（自适应解释器）：https://peps.python.org/pep-0659/
- PEP 703（无 GIL）：https://peps.python.org/pep-0703/

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 为什么 dict 查找平均 O(1)**

为什么 Python 3.7 起 dict 能保持插入顺序，而它仍然不是按顺序查找？

**自测 2 · int 不是 C 的 int**

解释为什么 `a = 256; b = 256; a is b` 为 True，而 257 的结果不保证。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 为什么 dict 查找平均 O(1)**

- 直觉：哈希函数把键映射到桶下标，冲突时按探测序列找下一个空位；装载因子过高会扩容重排。
- 卡点：最坏情况仍可能 O(n)；自定义对象做键时 hash 不稳定会找不到。

**2. int 不是 C 的 int**

- 直觉：PyLongObject 用多个数字位存任意精度整数；小整数 [-5, 256] 在启动时缓存复用。
- 卡点：用 `is` 比较整数在小整数上碰巧成立；大整数每次新建对象。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- CPython 执行链路：源码 → 词法/语法分析生成 AST → 编译为字节码（`co_code`）→ 解释器求值循环执行；函数对象持有代码对象、全局命名空间与闭包单元。
- 引用计数是主要回收机制（对象头记录引用数，归零立即释放），循环引用靠分代 GC 兜底；`sys.getrefcount` 与 `gc` 模块可观察，但不要在生产依赖其内部细节。
- GIL 保护 CPython 解释器内部状态：同一进程同一时刻只有一个线程执行字节码，I/O 与部分 C 扩展会释放 GIL；这正是 CPU 密集用多进程、I/O 密集用线程/异步的根因。3.13+ 的 free-threading 构建仍需按实验特性对待。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课检查清单**

- [ ] 能画出 CPython 的 5 阶段流程图
- [ ] 用 `dis` 读过至少 3 个函数的字节码
- [ ] 在本机克隆了 cpython 仓库
- [ ] 读完了 `Objects/listobject.c`（至少看懂 `list_resize`）
- [ ] 知道 dict 怎么保持插入顺序（双层结构）
- [ ] 能解释引用计数 vs 分代 GC 的分工
- [ ] 知道 GIL 在 `ceval_gil.c`
- [ ] 写完了 list 扩容博客 ≥ 2000 字

</details>

## 本课验收

用 `dis.dis` 比较列表追加与重新绑定。写清解释器版本、观察到的差异和不能跨版本推断的部分。再跑一次六个基础练习的测试。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

分别定义 `def f(x): x.append(2)` 和 `def g(x): x = x + [2]`，执行 `import sys, dis; print(sys.version); dis.dis(f); dis.dis(g)`。在常见 CPython 版本中，后一段能看到写回 x 的 STORE_FAST。别用指令条数推断耗时。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_basics -v
```

---

原作者 Karovia · [W10-CPython源码导读](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md)、[07-反向工程别人的代码](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/07-%E5%8F%8D%E5%90%91%E5%B7%A5%E7%A8%8B%E5%88%AB%E4%BA%BA%E7%9A%84%E4%BB%A3%E7%A0%81.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./14-工程化与发布.md)　·　[主线目录](./index.md)　·　[下一课 · 16 HTTP与REST →](./16-HTTP与REST.md)
