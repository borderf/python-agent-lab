# W10 · CPython 源码导读 🔬

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 本周目标：打开 CPython 的"引擎盖"。理解 list 为什么扩容是 1.125 倍、dict 怎么保持插入顺序、GIL 的代码长什么样、引用计数 + 分代 GC 怎么协作。最终写一篇 2000 字博客，解释 list 扩容策略。

---

## 1. CPython 是什么？🐍

你天天用的 `python`，其实是 **CPython** —— 用 C 语言写的 Python 解释器，由 Guido 等核心开发者维护。还有 PyPy（用 Python 写的、带 JIT）、Jython（跑在 JVM 上）、MicroPython 等等。本章只讲 CPython，因为它是事实标准。

> 💡 在终端敲：
> ```
> python3 -c "import platform; print(platform.python_implementation())"
> # CPython
> ```

---

<!-- course-supplement: 1. CPython 是什么？🐍 -->
### 本节原理 1

**阅读解释器源码前先把可观察语义与实现策略分开。** 列表有顺序、赋值绑定对象、字典保持插入顺序，是使用语言时可依赖的规则；对象头如何排列、容量如何增长、某条字节码叫什么，则可能随 CPython 版本和构建变化。

首先记录解释器实现、版本和构建信息，再选择对应 tag 的源码。不要拿旧文章中的结构体，解释新解释器某次运行的全部行为；其他 Python 实现也可以用不同机制提供相同语言语义。

源码阅读的目标是建立一条可检验的因果链：某个公开操作进入哪个实现、检查哪些条件、修改什么结构、怎样返回或失败。先选一个小操作，比从整个仓库目录树开始漫无目的地读更容易验证理解。


<!-- /course-supplement -->

## 2. 整体架构：从 .py 到机器执行 🛤️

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

---

<!-- course-supplement: 2. 整体架构：从 .py 到机器执行 🛤️ -->
### 本节原理 2

**从源码到执行可以分成表示转换与运行状态两部分。** 解析将文本组织成语法结构，编译产生代码对象；执行时用帧等状态记录当前位置、局部绑定和求值过程。同一个函数代码可以被多次调用，但每次调用的状态不能混为一份。

概念上的字节码求值栈用于保存中间操作数，调用栈表示哪些调用尚未结束；对象本身的存储又是另一层。把这些统一画成“变量都在栈里”，会错误解释别名、闭包和生成器暂停后对象为何仍存在。

可以对一个只含加法与返回的函数跟踪：取得两个局部对象、按对象协议做运算、返回结果并结束当前调用。真实执行器可能使用特化与缓存，但优化必须保持相应可观察语义，不能因此把源码含义改成另一种业务结果。


<!-- /course-supplement -->

## 3. 用 `dis` 看字节码：理解从这里开始 🔍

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

### 🎯 动手练习 10.1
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

f1 用 `LIST_APPEND`（专门优化的字节码），f2 用 `LOAD_METHOD` + `CALL`。**f1 显著更快**，这是为什么列表推导比 for 循环快 30%。
</details>

---

<!-- course-supplement: 3. 用 `dis` 看字节码：理解从这里开始 🔍 -->
### 本节原理 3

**dis 展示当前 CPython 的中间执行表示，不是稳定跨版本接口。** 一条加法表达式通常可以观察到取值、运算与结果使用，但具体指令、偏移和缓存槽可能变化。热运行后，自适应特化还可能让实际路径不同于初始反汇编视图。

分析时先写出语言层面的预期，再记录解释器版本以及 `show_caches`、`adaptive` 等观察选项。若比较优化前后，应对齐输入、预热和显示模式，避免把展示差异误认为语义差异。

反汇编也不能独立证明业务原子性：多个指令之间可能存在调度，某条指令还可能调用其他对象的代码或原生扩展。用它帮助定位实现，再结合类型协议、线程条件与源码推理。[dis 的实现边界](https://docs.python.org/3.12/library/dis.html)


<!-- /course-supplement -->

## 4. 下载源码 + 目录速览 🗺️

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

---

<!-- course-supplement: 4. 下载源码 + 目录速览 🗺️ -->
### 本节原理 4

**源码定位应从行为入口向下追，而不是按文件名猜全部流程。** 观察 `list.append` 时，先找到方法注册和对应入口，再追容量检查、存储更新、引用管理与错误返回。每一步记录输入、成功后的不变量和失败时是否已经修改状态。

选择与运行环境一致的源码版本，必要时记录构建选项。头文件、生成代码与执行器实现之间可能存在关系，不能把不同版本的片段拼成看似完整的一条链。阅读新版时将变化单列为对照，而不是覆盖旧环境的事实。

找到实现后，用一个能触发普通路径、一个能触发边界路径的小样本验证。例如普通追加和容量不足时的追加，可能进入不同分支。能够解释两者何时分流，才算从名字定位走到了机制理解。


<!-- /course-supplement -->

## 5. PyListObject：list 在 C 里长啥样 📚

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

---

<!-- course-supplement: 5. PyListObject：list 在 C 里长啥样 📚 -->
### 本节原理 5

**PyListObject 的关键区分是长度、容量与对象引用。** 长度表示当前逻辑上可访问的元素数，容量表示为槽位预留的空间；槽位中保存对象引用，所以元素可以具有不同类型，也能由多个槽位共同引用。

追加且容量足够时，可以在空槽写入引用并增加长度；容量不足时要先申请或调整存储。底层槽数组搬移不必改变列表对象本身的身份，因此 `id(items)` 不变不能证明其内部存储从未变化。

外层复制主要复制引用，子对象仍可能共享。列表的浅层大小也不等于所有子对象占用的总和，共享子对象更不能在总内存估算里机械重复计算。用对象关系图配合容量变化记录，比只看一个 `getsizeof` 数字更完整。


<!-- /course-supplement -->

## 6. list 扩容策略：为什么是 1.125 倍 📈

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

### 实际测试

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

---

<!-- course-supplement: 6. list 扩容策略：为什么是 1.125 倍 📈 -->
### 本节原理 6

**额外预留容量以少量空间换取更少搬移。** 假设容量按固定比例大于一增长，扩容时搬移的元素数形成几何级数，总量与最终规模同阶；连续 `n` 次末尾追加的总工作量因而通常为 `O(n)`，单次追加的摊销成本为 `O(1)`。

摊销不表示每次都同样快：恰好触发扩容的一次仍可能需要搬移线性数量的引用。CPython 的真实策略还包含取整和批量增长条件，约 `1.125` 的比例不应理解为每一步都严格乘这个常数。切片插入与批量扩展也可能走不同条件。

测量时分别记录逻辑长度与分配大小的跳变，并保留版本和平台；不能从 `getsizeof` 的全部字节直接除以长度，就认定每个元素对象的真实占用。复杂度来自增长策略推导，具体字节数来自特定实现。[3.12 列表实现](https://github.com/python/cpython/blob/3.12/Objects/listobject.c)


<!-- /course-supplement -->

## 7. PyDictObject：哈希表 + 保序 🔑

`Objects/dictobject.c` 是 CPython 最复杂、最优雅的代码之一。

### 哈希表基础回顾

| 冲突解决方式 | 例子 | CPython 用 |
|------------|------|-----------|
| **链地址法**（每个槽是个链表） | Java HashMap | ❌ |
| **开放寻址**（撞了就找下一个空位） | Python | ✅ |

CPython 用**伪随机探测**（`perturb` 变量），让冲突分布更均匀。

### PEP 468：dict 保持插入顺序

Python 3.7+ dict 默认有序。秘密在于**两层结构**：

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

### 性能关键：hash 函数

```python
print(hash("abc"))                # 整数
print(hash((1, 2, 3)))             # tuple 可哈希
# print(hash([1, 2]))              # 报错：list 不可哈希
```

> 💡 **划重点**：可变对象不可哈希——因为内容一改，hash 就变了，dict 就找不回来了。这是为什么 list 不能当 key、tuple 可以。

### 🎯 动手练习 10.2
解释为什么这段代码会出 bug：

```python
key = [1, 2, 3]
d = {tuple(key): "v"}
key.append(4)
print(d.get(tuple(key)))   # None
```

<details>
<summary>👀 参考答案</summary>

`tuple(key)` 第一次是 `(1,2,3)`，第二次是 `(1,2,3,4)`，hash 不同，自然找不到。**dict 的 key 在存进去那一刻就被"拍照"了，后续改 key 没用**。
</details>

---

<!-- course-supplement: 7. PyDictObject：哈希表 + 保序 🔑 -->
### 本节原理 7

**字典需要同时支持按键定位和按插入顺序遍历。** 可以概念化为稀疏索引帮助按哈希定位候选，条目区域保存键值及其插入组织；碰撞时继续探测并核对相等性。索引位置不等于业务遍历次序，因此保序并不要求按所有键逐个扫描查找。

更新已有键的值通常不改变该键位置，删除后重新插入则取得新的插入位置。删除还可能留下影响探测的内部状态，不能把槽位简单清空并假设后面的碰撞键仍能被找到。

实际布局还涉及不同字典形态与优化，按同版本源码核对；语言层面的插入顺序保证与内部布局是两种承诺。键的哈希和相等规则必须稳定，否则结构再高效也无法弥补被破坏的查找假设。[3.12 字典实现](https://github.com/python/cpython/blob/3.12/Objects/dictobject.c)


<!-- /course-supplement -->

## 8. ceval.c：字节码执行循环 🔄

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

---

<!-- course-supplement: 8. ceval.c：字节码执行循环 🔄 -->
### 本节原理 8

**执行循环把一条指令的分派连接到对象操作与下一执行位置。** 例如加法指令取得操作数后，可能采用针对已知类型的快速路径，也可能按类型协议寻找适用实现；完成后再把结果交给后续指令。异常则转入错误处理与退出路径，不能继续假装得到正常结果。

现代 CPython 的实现可能包含生成的执行器代码、内联缓存和自适应特化，不能只在一个固定的 `ceval.c` 中寻找整套机制。热点优化缓存的是适用条件下的判断与路径，并不授权跳过语言语义。

可以用小函数先获得反汇编，再追当前版本相应实现，并比较不同输入类型或预热前后的路径。观察到整数加法快，不代表用户自定义对象的加法具有同样成本或副作用。


<!-- /course-supplement -->

## 9. GIL：在源码里长这样 🔐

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

每跑约 100 条字节码或遇到 IO，会调 `drop_gil` 让出。

> 🚀 **重大新闻**：PEP 703（3.13+ 实验性 `--without-gil` 编译选项）正在推进**移除 GIL**。未来几年 Python 多线程会真正能跑满多核。

---

<!-- course-supplement: 9. GIL：在源码里长这样 🔐 -->
### 本节原理 9

**GIL 的内部协调与应用数据一致性属于不同层次。** 常规构建用它协调解释器中部分线程执行，但库存的“读取、判断、修改”和转账的多对象更新仍跨越多个动作。线程可在相关边界交错，扩展代码与 IO 也可能改变持锁状态。

在锁外读取余额，再在锁内写入一个旧值，仍不能保护正确性；同步边界必须包含维持业务不变量所需的整个读改写过程。跨进程或跨服务时，进程内锁又不能覆盖其他写入者，需要数据层条件或事务。

自由线程构建进一步说明，不能把偶然受到 GIL 串行化的行为当成应用契约。阅读源码时记录构建与进程实际状态，性能实验分开报告；对正确性的要求则尽量使用明确、可移植的同步语义。[自由线程构建](https://docs.python.org/3.15/howto/free-threading-python.html)


<!-- /course-supplement -->

## 10. 内存管理：引用计数 + 分代 GC 🧹

### 引用计数（主力）

每个 PyObject 都有 `ob_refcnt` 字段：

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

### 分代 GC（处理循环引用）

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

---

<!-- course-supplement: 10. 内存管理：引用计数 + 分代 GC 🧹 -->
### 本节原理 10

**引用计数回答还有多少引用，循环收集补充处理不可达的循环结构。** 删除名称只是移除一条绑定，列表、闭包或缓存仍可持有对象；只有相关引用都不再需要时，才具备回收条件。两个容器互相引用、外部已无法到达时，单看局部引用计数可能仍不为零。

循环收集根据对象关系发现这类不可达结构，具体代际策略与阈值随版本变化。程序中无限增长的缓存即使永远可达，也不会因开启 GC 自动变成可回收垃圾，必须从生命周期与持有关系修复。

对象释放与进程 RSS 下降也不同：分配器可能保留释放的内存以供复用，系统观察到的进程占用不会立即归零。分析泄漏先区分仍被引用的业务对象、可复用的分配器空间和外部资源；不要仅凭 `del` 后 RSS 不变就断定 GC 失效。

```python
class Record:
    pass

item = Record()
alias = item
del item
assert isinstance(alias, Record)
print("the alias still reaches the object")
```

预期输出如下。

```text
the alias still reaches the object
```


<!-- /course-supplement -->

## 11. 实战：写一篇博客《Python list 的扩容策略与时间复杂度》📝

**任务**：2000 字 + 内存布局图。

### 推荐结构
1. **引子**（200 字）：从一段 `for i in range(N): lst.append(i)` 开始，问读者"这是 O(n) 还是 O(n²)？"
2. **list 内存布局**（400 字）：画 PyListObject 三字段图，说明指针数组。
3. **扩容公式与曲线**（500 字）：贴 `list_resize` 公式，给出 0→1→4→8→16…的表，画扩容曲线。
4. **均摊分析**（400 字）：证明每次 append 均摊 O(1)。
5. **对比 Java/C++**（300 字）：1.5 倍 / 2 倍 / 1.125 倍的取舍。
6. **实测代码**（200 字）：用 `sys.getsizeof` 实测画图。

### 内存布局图（ASCII 即可）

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

### 🎯 验收清单
- [ ] 字数 ≥ 2000
- [ ] 至少 1 张内存布局图
- [ ] 至少 1 段 `sys.getsizeof` 实测代码 + 输出
- [ ] 引用了 `Objects/listobject.c` 的真实公式
- [ ] 解释了"为什么是 1.125 倍"

---

<!-- course-supplement: 11. 实战：写一篇博客《Python list 的扩容策略与时间复杂度》📝 -->
### 本节原理 11

**扩容分析应同时给出模型推导、源码条件与实验观察。** 模型说明几何增长为何带来摊销常数；源码说明当前版本采用的真实公式、取整与批量规则；实验记录哪些长度触发分配大小改变。三者应互相解释，而不是只贴一张曲线。

一次耗时尖峰还可能来自系统调度、内存页或其他后台任务，不能无条件认定就是扩容。需要将容量变化与多次耗时观察对应，并区分总追加时间与单次追加时间。保留解释器、平台与测量方法，使结论可复核。

文章最后应明确适用范围：末尾追加的摊销成本不代表中间插入、头部删除也为常数；列表浅层大小不包含所有元素对象。能指出这些边界，才说明掌握了推导，而不是记住“列表追加很快”的结论。

#### 深入推导 python-08-35

<!-- theory-begin: python-08-35 -->
先拆开读文件、解析、计算和写报告。测 Top-K 若将文件读取混在计时里，磁盘抖动可能盖过算法差异。先用同一份已加载输入比较计算，再测整个 CLI。选单调计时器测经过时间，并说明样本大小、预热次数和重复结果。

即便算法时间减半，若它只占整批耗时 10%，总耗时理想情况下只从 100 降到 95。测到这两个数字才能判断优化是否改善实际任务。
<!-- theory-end -->
<!-- /course-supplement -->

## ✅ 本周检查清单

- [ ] 能画出 CPython 的 5 阶段流程图
- [ ] 用 `dis` 读过至少 3 个函数的字节码
- [ ] 在本机克隆了 cpython 仓库
- [ ] 读完了 `Objects/listobject.c`（至少看懂 `list_resize`）
- [ ] 知道 dict 怎么保持插入顺序（双层结构）
- [ ] 能解释引用计数 vs 分代 GC 的分工
- [ ] 知道 GIL 在 `ceval_gil.c`
- [ ] 写完了 list 扩容博客 ≥ 2000 字

## 🐛 常见误区

| 误区 | 真相 |
|------|------|
| "GIL 让多线程毫无用处" | IO 密集场景多线程仍然有用 |
| "dict 是 O(1) 永远成立" | 极端 hash 冲突会退化到 O(n) |
| "list 越大越慢插末尾" | 末尾 append 均摊 O(1)，跟大小无关 |
| "del x 立即释放内存" | 仅 refcnt-1，归 0 才释放 |
| "Python 没编译" | 有！.pyc 就是字节码，只是没编译到机器码 |

## 📚 延伸阅读

- 《CPython Internals》Anthony Shaw —— **强烈推荐**，系统讲源码
- 《Python 源码剖析》陈儒 —— 中文经典（基于 2.5，思想仍受用）
- CPython 官方开发文档：https://devguide.python.org/
- Brandt Bucher - "Specializing the Python Interpreter"：https://www.youtube.com/watch?v=shQtrn1v7sQ
- PEP 659（自适应解释器）：https://peps.python.org/pep-0659/
- PEP 703（无 GIL）：https://peps.python.org/pep-0703/

---

## 🎓 第 01 章总结

恭喜你！你已经走过：

```
W01 语法 → W02 数据结构 → W03 函数 → W04 OOP → W05 装饰器
       → W06 生成器 → W07 并发 → W08 类型 → W09 工程化 → W10 源码
```

10 周下来，你不再是"用 Python 写脚本的人"，而是"理解 Python 怎么跑"的人。

> **下一站**：[03-HTML-CSS总纲](../03-HTML-CSS-现代Web/03-HTML-CSS总纲.md) —— 把后端能力延伸到浏览器，让世界看到你写的东西。

🐍 **Python，到此为止。但你只是刚刚开始。**
