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

**语言语义与 CPython 实现怎样分开**

列表保持顺序是语言层面的行为，槽数组布局与扩容公式是某版本解释器的实现。先记录 platform.python_implementation 和 sys.version，再选择同一 tag 源码。

其他 Python 实现可以用不同内部结构实现相同可观察规则。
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

**源码如何转成执行状态**

解析器构造语法树，编译器生成代码对象，执行时建立帧保存局部绑定和执行位置。代码对象可复用，不同调用各有状态。

字节码求值栈保存操作数，调用栈描述未结束的调用，两者不应与对象存储画成同一物理区域。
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

**dis 输出为什么不能跨版本背诵**

add(a,b) 可按「读取局部 → 运算 → 返回」观察。优化器和自适应特化会改变实际指令，指令偏移和名字也跨版本变化。

先预测语义再读当前输出，使用 show_caches 和 adaptive 时记录参数。字节码是 CPython 实现细节。[dis 官方说明](https://docs.python.org/3.14/library/dis.html)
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

**按同一版本追踪源码入口**

从公开行为找入口，例如 list.append，再追对应实现、分配和引用管理。选同一稳定 tag，避免把旧头文件和新执行器拼在一起。

仓库练习以 3.12 环境验证，阅读 3.14 代码时分别标记布局与行为差异。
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

**列表槽位为什么允许元素类型不同**

CPython 的列表保存对象引用数组，槽位指向的对象各自带类型信息。复制外层会复制这些引用，元素本身继续共享。

长度表示已用槽，容量表示已分配空间，追加可能只填空位，也可能分配搬移引用。对象身份与底层槽地址要分别观察。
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

**几何扩容怎样得到摊销常数**

假设容量按约 1.125 倍增长，多次增长搬移的旧元素量形成几何级数，合计与最终元素数同阶，因此连续末尾追加摊销 O(1)。单次恰遇扩容仍是 O(n)。

实际公式还含取整与批量增长条件，1.125 不是每次精确的常数。[CPython 3.12 列表实现](https://github.com/python/cpython/blob/3.12/Objects/listobject.c)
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

**字典查找位置和迭代顺序如何共存**

稀疏索引用于按哈希定位候选，紧凑条目组织已插入数据，碰撞后还要比较相等。删除再插入会改变该键的迭代位置，给已有键换值通常保持原位置。

数据布局解释空间取舍，插入顺序本身在现代 Python 有语言保证。[CPython 3.12 字典实现](https://github.com/python/cpython/blob/3.12/Objects/dictobject.c)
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

**执行器的分派怎样关联语言操作**

指令将对象交给加法或属性等操作，实际结果取决于类型协议与优化路径。现代执行器包含生成代码和特化逻辑，不能只按一个固定 switch 文件推断所有实现。

用小函数的 dis 与同版本源码相互定位，记录冷态和热态可能不同。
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

**GIL 下的保护为何不能推出业务原子性**

库存检查和扣减跨多个操作，即使解释器持锁执行各片段，也可能在中间切换。I/O、扩展模块及自由线程构建改变并发条件。

用锁保护业务不变量，记录构建与 GIL 运行状态，不把某次没有重现竞争当保证。[自由线程构建](https://docs.python.org/3.14/howto/free-threading-python.html)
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

**引用计数与循环收集各发现什么**

del name 删除绑定，别名、容器或闭包仍可持有对象。两个容器互相引用而外界都不可达时，局部引用计数不会降零，循环收集补充发现这类图。

回收对象不保证进程 RSS 立即下降，分配器可能保留内存。GC 策略跨小版本变化，按当前文档和源码核对。[gc 文档](https://docs.python.org/3.14/library/gc.html)

先预测以下程序的输出，再运行核对。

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

> **下一站**：[03-HTML-CSS总纲](../03-HTML-CSS-%E7%8E%B0%E4%BB%A3Web/03-HTML-CSS%E6%80%BB%E7%BA%B2.md) —— 把后端能力延伸到浏览器，让世界看到你写的东西。

🐍 **Python，到此为止。但你只是刚刚开始。**
