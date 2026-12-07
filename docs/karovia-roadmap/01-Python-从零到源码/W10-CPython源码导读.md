# W10 · CPython 源码导读 🔬

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“原理深挖”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 本周目标：打开 CPython 的"引擎盖"。理解 list 为什么扩容是 1.125 倍、dict 怎么保持插入顺序、GIL 的代码长什么样、引用计数 + 分代 GC 怎么协作。最终写一篇 2000 字博客，解释 list 扩容策略。

---

## 原理主线（先读这里）

本章 11 个原理深挖按 5 个阶段递进：先分清规则归属，再沿编译—执行链路进入容器源码，最后落到并发、内存与论证输出。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 语言与实现分层 | 哪些规则可移植，哪些只属于 CPython？ | [语言承诺与实现策略：读源码前先分清两层规则](#原理深挖-1--语言承诺与实现策略读源码前先分清两层规则) |
| 2 编译与执行 | 代码怎样变成字节码，又怎样跑起来？ | [编译流水线：代码对象共享，执行帧独立](#原理深挖-2--编译流水线代码对象共享执行帧独立) → [栈式虚拟机：dis 是观察窗口，不是稳定接口](#原理深挖-3--栈式虚拟机dis-是观察窗口不是稳定接口) → [执行循环与自适应特化：一条指令的两条路](#原理深挖-8--执行循环与自适应特化一条指令的两条路) |
| 3 源码入口与容器实现 | 从哪进入 C 世界？list/dict 内部长什么样？ | [从行为入口向下追：方法表、C 函数与分支验证](#原理深挖-4--从行为入口向下追方法表c-函数与分支验证) → [PyListObject：长度、容量与指针数组的三层分离](#原理深挖-5--pylistobject长度容量与指针数组的三层分离) → [几何增长与均摊 O(1)：1.125 倍的取舍](#原理深挖-6--几何增长与均摊-o11125-倍的取舍) → [dict：开放寻址定位，双层结构保序](#原理深挖-7--dict开放寻址定位双层结构保序) |
| 4 GIL 与内存管理 | 有 GIL 为什么还要锁？对象何时真正释放？ | [GIL：调度粒度是字节码，不是你的业务操作](#原理深挖-9--gil调度粒度是字节码不是你的业务操作) → [引用计数与循环 GC：两套机制各管一类死亡](#原理深挖-10--引用计数与循环-gc两套机制各管一类死亡) |
| 5 证据链输出 | 怎样把结论写成可复核的论证？ | [写博客的证据链：模型推导、源码条件与实验观察互证](#原理深挖-11--写博客的证据链模型推导源码条件与实验观察互证) |

阶段 2 的帧与求值栈是阶段 3 容器操作、阶段 4 GIL 调度粒度的共同前提；阶段 5 把阶段 2、3 的模型与源码结论放进同一条证据链。时间紧沿主线读，查具体问题直接跳对应深挖。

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
### 原理深挖 1 · 语言承诺与实现策略：读源码前先分清两层规则

**问题**：换一个解释器、换一台机器，我写的代码还算数吗？接下来读 C 源码，哪些行为是"Python 承诺的"，哪些只是"CPython 恰好这么做的"？

**机制推导**：规则分两层。**语言承诺**写在语言参考与库文档里：列表有序、赋值是名称绑定到对象、dict 自 3.7 起保持插入顺序，任何合规实现都必须做到，业务代码可以依赖；**实现策略**是解释器兑现承诺的具体办法：对象头排列、扩容比例、字节码名字，只属于特定版本的 CPython。dict 保序在 3.6 只是实现细节、3.7 才升为承诺——边界会移动，判断依据是文档，不是"我试出来是这样"。所以先记录 `platform.python_implementation()` 与 `sys.version_info`，检出对应版本 tag 的源码；PyPy 用 JIT 和不同的垃圾回收器，你的 `for` 循环照样按语言规则跑。再把目标收窄成一条**可检验的因果链**：`list.append` 进入哪个 C 函数、检查什么条件、修改什么结构、怎样返回或失败——后面几节就沿 list、dict、执行循环各追一条链。

**对照实验**：亲手区分"语义可移植"与"表示属于实现"。在 CPython 上运行：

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

**边界与常见误解**：小整数缓存、`is` 碰巧为真、某条字节码的存在都不是可移植规则，但也不能因"字节码会变"就怀疑 `1 + 2 == 3`——语言承诺极其稳定，变的几乎总是实现策略。每条结论标注来源：来自文档的承诺，还是来自某个 tag 源码的观察。

**对应基础知识**：对应上文第 1 节的实现查看命令；编译流水线见原理深挖 2，`dis` 观察中间表示见原理深挖 3。回指 W01 原理深挖 1 的"语言—解释器—运行中的程序"三层区分。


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
### 原理深挖 2 · 编译流水线：代码对象共享，执行帧独立

**问题**：编译产物存在哪里？函数调用十次是编译十次吗？递归调用自己时，每层局部变量为什么不互相覆盖？

**机制推导**：流水线有两种产物。前半段（Parser → AST → Compiler）产出**代码对象**：不可变，装字节码、常量表、变量名表，`def` 执行、模块导入时生成一次，还缓存进 `.pyc`，源码没变就跳过编译。后半段（Eval Loop）产出**帧**：每次调用现场创建，记录执行到哪条指令、局部变量绑定、求值栈中间值——代码对象是"乐谱"，帧是"每一次演奏"。`f(3)` 与 `f(2)` 共享代码对象但各有帧，局部变量槽互不相干；帧用 `f_back` 连成**调用栈**，返回即弹帧，求值栈每帧私有。对象住在堆上、靠引用计数管理——闭包、生成器暂停后被引用的对象依然活着，"变量都在栈里"解释不了。优化也不能改变可观察语义：3.11+ 自适应解释器改写字节码走快路，但 `a + b` 调用什么协议、抛什么异常必须与语言规则一致。

**对照实验**：验证"代码共享、帧独立"。`sys._getframe` 是 CPython 专有的检查接口，正好用来观察帧。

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

**边界与常见误解**：帧的内存布局（如 3.11 的 `_PyInterpreterFrame`）与 `.pyc` 魔数都是实现细节，`sys._getframe` 是 CPython 专有接口，不要写进业务代码。函数返回后其中创建的对象未必死了——只要还有引用就活着，与帧是否弹出无关。

**对应基础知识**：对应上文第 2 节流程图的后两段；`dis` 观察字节码见原理深挖 3，执行循环如何消费指令见原理深挖 8。回指 W01 原理深挖 1 的"编译只发生一次，执行可以发生多次"与深入推导 python-01-31 中帧与三种"栈"的区分。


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
### 原理深挖 3 · 栈式虚拟机：dis 是观察窗口，不是稳定接口

**问题**：为什么 `a + b` 拆成三条指令？LOAD_FAST 比 LOAD_GLOBAL 快在哪一步？`dis` 打出来的就是解释器真正执行的那份吗？

**机制推导**：CPython 是**栈式虚拟机**：指令不写明寄存器，约定从当前帧的求值栈取操作数。编译器按后序遍历表达式树发射"取左、取右、运算"，`BINARY_OP` 弹两个值、压回结果——省掉寄存器分配，代价是指令多、访存频繁。`LOAD_FAST` 快在局部变量编译期就定了槽位编号，运行时按数组下标直取；`LOAD_GLOBAL` 要查全局字典再查内置字典（3.11+ 加内联缓存缓解）。但 `dis` 只是**当前版本、当前时刻的中间表示**：指令集随版本重构（3.10 `BINARY_ADD` → 3.11 `BINARY_OP`）；3.11+ 特化把跑热的指令原地替换，`adaptive=True` 才显示真实指令，`show_caches=True` 显示缓存槽；练习 10.1"推导式更快"也随版本变——3.12 起推导式内联进外层函数（PEP 709）。反汇编还不能证明原子性：指令间线程可能切换（原理深挖 9），一条指令内部可能调用用户 `__add__` 执行任意代码。[dis 的实现边界](https://docs.python.org/3.12/library/dis.html)

**对照实验**：钉住"取值—运算—压回"结构，手动模拟栈式执行；指令名断言兼容新旧版本，不写死偏移和缓存。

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

**边界与常见误解**：别把某版 `dis` 截图当"Python 执行规则"跨版本引用，比较优化要对齐版本、预热次数与 `adaptive`/`show_caches` 选项。一条字节码也不是不可分割的动作——可能触发任意用户代码，也可能在指令边界被调度打断。

**对应基础知识**：对应上文第 3 节指令表与练习 10.1；指令分派与特化见原理深挖 8，帧与求值栈见原理深挖 2。回指 W01 执行模型"编译产生中间表示、执行消费中间表示"的分工。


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
### 原理深挖 4 · 从行为入口向下追：方法表、C 函数与分支验证

**问题**：几十万行 C 代码从哪读起？`list.append` 从哪里"进入"C 世界？为什么先读 `listobject.c` 而不是 `ceval.c`？

**机制推导**：每个内置类型是一个 `PyTypeObject`，挂着**方法表**（一组 `PyMethodDef`），把方法名映射到 C 函数指针。`list.append` 的链：方法表 → `list_append`（`Objects/listobject.c`）→ 容量检查 → 必要时 `list_resize` → 写槽位、增引用计数、长度加一。沿链每步记录：输入、成功后维持的不变量（如 `allocated >= ob_size`）、失败时是否已改状态。目录表只说"哪类东西在哪"：`Include/` 声明结构体、`Objects/` 实现类型、`Python/` 是运行时、`Modules/` 与 `Lib/` 是 C 和纯 Python 标准库；方法表才说"行为从哪进"。3.11+ 执行分支由 `bytecodes.c` 生成、Argument Clinic 生成参数解析，拼不同版本片段会得到不存在的链。最后用两类样本验证：容量充足直接写槽位，不足先扩容——能解释在哪分流、成本差在哪，才算理解机制。

**对照实验**：确认 `append` 是绑定到具体对象的 C 函数，并观察首次追加引发的存储分配。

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

**边界与常见误解**：别线性通读仓库，也别从 `ceval.c`、`dictobject.c` 起步——`listobject.c` 宏少链短，适合第一次读 C。绑定方法每次属性访问都新建对象，`items.append is items.append` 为假不是 bug；新版本变化单列对照笔记，不覆盖旧环境验证过的事实。

**对应基础知识**：对应上文第 4 节目录表与入门路线；`PyListObject` 结构见原理深挖 5，`list_resize` 公式与分支见原理深挖 6。"类型决定操作"回指 W04 对象章与 W01 原理深挖 4。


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
### 原理深挖 5 · PyListObject：长度、容量与指针数组的三层分离

**问题**：`[1, "a", 3.14]` 为什么能混装类型？追加一百个元素后 `id(lst)` 居然不变——内存不是"长大"了吗？`sys.getsizeof(lst)` 称出来的到底是谁的体重？

**机制推导**：三个字段是三个概念：`ob_size` 是**长度**，`len()` 读它；`allocated` 是**容量**，槽数组预留的位置数；`ob_item` 数组装的是**指向 PyObject 的指针**。指针一律宽，类型信息在被指对象自己的头里，混装不神秘；多个槽还能存同一指针，`[child, child]` 改一处两处可见——W01 名称—对象模型的容器版。追加时容量充足只写空槽、长度加一；不足才 `realloc` 槽数组、搬旧指针。搬的是**槽数组**，外壳没动，所以 `id(lst)` 始终不变：身份不变只承诺外壳没换，不承诺存储没换，`getsizeof` 跳变也推不出身份变了。`getsizeof` 称**浅层大小**：外壳加槽数组，不含被指对象——`[big]` 装百万元素列表和装小整数差不多大；浅拷贝 `lst[:]` 也只复制指针层。NumPy 快在这层对照：连续原始 double，没有每元素的对象头与指针间接层。

**对照实验**：把外壳身份稳定、内部存储增长、浅层大小不含子对象、浅拷贝共享逐一钉住。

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

**边界与常见误解**：估算总内存不能逐对象相加 `getsizeof`——共享子对象会重复计算，要用 `tracemalloc` 或 `id` 集合去重；数值随版本与位数变，只有"浅层、不含子对象"稳定。list 装指针不装值，`a = [x]; x = 9` 不改 `a[0]`——改绑名称不等于改槽位。

**对应基础知识**：对应上文第 5 节结构体与内存图；扩容公式见原理深挖 6，槽位写入的引用计数见原理深挖 10。名称与对象指向回指 W01 原理深挖 3，对象头与类型指针回指 W04 对象章。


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
### 原理深挖 6 · 几何增长与均摊 O(1)：1.125 倍的取舍

**问题**：扩容单次 O(n)，连续 append n 次岂不是 O(n²)？为什么选 1.125 倍这么"抠"的比例，而不是 C++ vector 的 2 倍？

**机制推导**：均摊分析看**搬移总量**：容量按固定比例 r > 1 增长，长到 n 个元素各次搬移约 n、n/r、n/r²……几何级数收敛到 n·r/(r−1)，与 n 同阶，除以 n 次追加即均摊 O(1)。常数因子 r = 2 约 2、r = 1.125 约 9——**比例越小越省内存，搬移常数越大**。真实程序有海量小列表，2 倍增长平均浪费近一半容量，多搬几次指针换内存节省更划算：工程权衡，不是数学必然。公式 `(newsize + newsize//8 + 6) & ~3` 里，`newsize//8` 提供约 1.125 的比例，`+6` 让小列表首次拿到 4 个槽，`& ~3` 对齐到 4 的倍数配合分配器——"1.125 倍"是渐近描述，小长度时取整与常数项占主导。且只有末尾追加式增长走过度分配，切片赋值、`insert` 按需精确分配。测量分开两条曲线：**逻辑长度**每次加一，**分配容量**只在跳变点变；`getsizeof` 跳变是槽数组重分配，不是元素对象创建，字节数依赖版本与位数。[3.12 列表实现](https://github.com/python/cpython/blob/3.12/Objects/listobject.c)

**对照实验**：先用纯 Python 复算公式钉住上文的表，再观察真实跳变次数远少于追加次数。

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

**边界与常见误解**：均摊 O(1) 不是每次 O(1)，触发扩容的那次仍是线性搬移，延迟敏感场景要意识到尖峰；`insert(0, x)` 每次搬全部指针，是真 O(n)。别用 `getsizeof` 总字节除以长度估元素占用——里面是外壳、预留槽和指针；比例常数是各自实现的选择。

**对应基础知识**：对应上文第 6 节公式、扩容表与均摊提示；长度/容量/指针区分见原理深挖 5，模型—源码—实验互证见原理深挖 11。复杂度语言回指 W02 数据结构章的操作成本表。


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
### 原理深挖 7 · dict：开放寻址定位，双层结构保序

**问题**：哈希值毫无顺序，dict 遍历为何恰是插入顺序？撞进同一槽的键为何都找得回？list 不能当 key 破坏了什么前提？

**机制推导**：CPython 用**开放寻址**：哈希定首选槽，被占就用**伪随机探测**（`perturb` 参与算下一候选）找空位；查找沿同一探测序列，先比哈希再比相等性——冲突键都能找回，靠"探测序列可复现 + `__eq__` 最终裁决"。哈希契约：相等的键必须哈希相等，否则走错探测序列；所有键同哈希时退化线性扫描，O(1) 只是平均情形。双层结构拆职责：稀疏 `dk_indices` 是哈希索引，只存条目编号；紧凑 `dk_entries` 按**插入顺序**追加 (hash, key, value)。查找走索引、遍历扫条目，冲突只动索引不动条目。三条行为：更新值不移位置；删除标"墓碑"（DUMMY）而非清空——清空会截断后续冲突键的探测链让它们失踪；删除后重插是**新条目**排末尾。键须稳定：list 不可哈希，内容可变则哈希会变、探测序列失效；练习 10.2 的 `tuple(key)` 每次是不同快照。字符串哈希默认随机化（防碰撞攻击），跨进程值不同，但顺序来自条目层、与哈希无关。[3.12 字典实现](https://github.com/python/cpython/blob/3.12/Objects/dictobject.c)

**对照实验**：钉住保序三条行为，再故意制造哈希冲突验证"探测 + 相等性"找回机制。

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

**边界与常见误解**：插入顺序是 3.7+ 语言承诺，双层布局是实现细节（属性字典另有 split-key 形态）；自定义键须正确实现 `__hash__` 与 `__eq__` 且入字典后不改相关状态，只重写 `__eq__` 会自动变不可哈希。字符串哈希跨进程不稳定，别持久化 `hash()` 结果。

**对应基础知识**：对应上文第 7 节双层结构图、哈希回顾与练习 10.2；`__hash__`/`__eq__` 回指 W04 对象章运算符重载；键值共享引用见原理深挖 5，查找路径见原理深挖 8。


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
### 原理深挖 8 · 执行循环与自适应特化：一条指令的两条路

**问题**：巨型 switch 怎么把字节码"跑起来"？3.11 起 `int + int` 跑多了自动变快，解释器改了什么？自定义对象的 `+` 也走快路吗？

**机制推导**：执行循环按"取指—分派—执行—续行"运转：操作码经 switch（或计算跳转）分派到分支，从帧取操作数、调 C 层对象接口、结果压回求值栈；出错沿帧链展开找处理器。`BINARY_OP` 通用分支调 `PyNumber_Add`，按**类型协议**找 `nb_add` 槽位，即 `__add__`/`__radd__`——一条指令内部可执行任意用户代码。PEP 659（3.11）加第二条路：**内联缓存 + 自适应特化**。位置缓存记录最近类型，命中够多就把 `BINARY_OP` 原地换成 `BINARY_OP_ADD_INT` 专用指令：类型守卫通过就直接 C 整数加法、跳过协议查找，类型变了**去特化**退回通用路径——缓存的是"适用条件下的路径"，语义分毫未动。执行分支大量由 `bytecodes.c` 生成为 `executor_cases.c.h`，不能只盯 `ceval.c`。观察：先 `dis` 看初始指令，预热后加 `adaptive=True` 看真实路径——整数加法快不代表 `Money.__add__` 快，后者每次走协议执行 Python 函数体。

**对照实验**：预热后观察特化指令出现，再验证同一字节码对用户对象走协议路径。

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

**边界与常见误解**：特化**按调用位置**生效，不是全局宣布 int 加法变快，别的函数要自己预热；去特化有回退计数，类型反复横跳可能一直走通用路径。"指令快"推不出"操作原子或无副作用"——协议方法可以做任何事。

**对应基础知识**：对应上文第 8 节 switch 简化代码与 3.11 提速说明；`dis` 观察选项见原理深挖 3，指令边界与线程切换见原理深挖 9，帧与求值栈见原理深挖 2。类型协议回指 W04 对象章。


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
### 原理深挖 9 · GIL：调度粒度是字节码，不是你的业务操作

**问题**：GIL 同一时刻只让一个线程跑 Python，为什么 `counter += 1` 还丢更新？IO 密集多线程为何有效？"每 100 条字节码让出"还准确吗？

**机制推导**：GIL 保护**解释器内部状态**——引用计数、对象结构不能被两线程同时改；它协调"哪条字节码在跑"，不管"哪段业务在跑"。`counter += 1` 编译成取值、相加、存回多条指令，切换发生在指令边界：两线程都读 100、各算 101、先后写回，两次增量只生效一次——GIL 串行化了指令，管不了跨指令的"读—改—写"不变量，仍需 `threading.Lock` 圈住完整临界区。让出时机：3.2 起改为**按时间片**——默认每 5 毫秒（`sys.getswitchinterval()`）请求切换，等待线程超时可抢占。阻塞 IO 与许多 C 扩展主动释放 GIL，IO 密集多线程因此有效；CPU 密集的纯 Python 线程抢同一把锁，多核跑不满。PEP 703 自由线程构建（3.13+ 实验性）移除 GIL 后，连"单条字节码期间没人动我对象"的偶然串行化也消失，改用每对象锁——正确性不该靠 GIL 副作用，同步边界须显式覆盖业务不变量；跨进程靠数据层条件或事务。[自由线程构建](https://docs.python.org/3.15/howto/free-threading-python.html)

**对照实验**：调整切换时间片，再用锁保护完整"读改写"，验证四线程增量一次不丢。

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

**边界与常见误解**："锁外读、锁内写回旧值"不是正确同步，读写须同一临界区，单条字节码不等于业务原子。`sys.setswitchinterval` 只影响调度频率不提供原子性；自由线程是构建选项，两种构建竞争行为不同，性能与正确性分开论证。

**对应基础知识**：对应上文第 9 节 `take_gil` 代码与 PEP 703 新闻；GIL 保护计数见原理深挖 10，指令边界前提见原理深挖 8。线程、锁与 IO/CPU 密集区分回指 W07 并发章。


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
### 原理深挖 10 · 引用计数与循环 GC：两套机制各管一类死亡

**问题**：`del a` 之后内存就释放了吗？两个列表互相引用、名称全删后计数降不到零，算泄漏吗？GC 回收后进程内存为什么往往不降？

**机制推导**：主力是**引用计数**：对象头里 `ob_refcnt`，赋值、传参、入容器加一，删名称、重绑定、移出容器减一，归零**立刻**释放——确定性，但属 CPython 实现细节（PyPy 没有引用计数）。`del a` 只移除一条绑定，其他名称、容器、闭包持有时对象照样活；`getrefcount` 多出的 1 是传参临时引用，观察增量比绝对值可靠。结构性盲区是**循环**：`a`、`b` 互引，外部名称删光后互相贡献计数降不到零，但已不可达、是垃圾。**循环收集器**补洞：只跟踪容器类对象（int、str 不跟踪），周期性沿对象图抵消内部互引，剩计数为零的组整组回收。分代（新对象 gen 0、幸存升级）基于"多数对象早死"，阈值随版本变，3.13 起增量式。第三个区分：**对象释放 ≠ 进程内存下降**——pymalloc 按 arena 管理小对象，释放后空间留给后续复用，RSS 不立刻回落。排查"泄漏"分三类：仍可达的业务缓存（GC 不收，改持有关系）、分配器保留空间、文件句柄等外部资源；`del` 后 RSS 不变就断定 GC 失效是误诊。

**对照实验**：先钉引用计数的增量，再关掉自动 GC，亲手证明"计数管不了循环、循环 GC 能收"。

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

**边界与常见误解**：`gc.disable()` 不是关掉内存管理，无限增长的缓存永远可达，要从生命周期设计修复。`__del__` 对象在循环中 3.4 起已可回收（复活等边角仍在），析构别依赖精确时机；`getrefcount` 绝对值与分代阈值都是实现细节。

**对应基础知识**：对应上文第 10 节 `ob_refcnt` 结构与计数、循环示例；槽位增减计数见原理深挖 5，GIL 保护计数见原理深挖 9。名称删除只是解绑回指 W01 原理深挖 3，`__del__` 与生命周期回指 W04 对象章。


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
### 原理深挖 11 · 写博客的证据链：模型推导、源码条件与实验观察互证

**问题**："均摊 O(1)"怎么写才算论证而非口号？实测某次 append 突然慢十倍，能直接归因扩容吗？

**机制推导**：分析要**三条互相咬合的证据**：模型答"为什么"——几何增长使搬移总量收敛，均摊常数约 r/(r−1)；源码答"怎么做"——贴所读版本 tag 的 `list_resize` 公式、取整与分流条件，解释 1.125 与 +6 的作用；实验答"确实如此"——记录哪些长度触发 `getsizeof` 跳变、间隔是否按几何级数拉开。模型预言跳变稀疏、源码给出跳变点、实验核对两者，只贴曲线或抄公式都无法复核。测量有方法论：用单调时钟 `time.perf_counter`，准备、IO 与计算分开计时，预热、多轮、报告分布而非单次数字；尖峰可能来自调度、页错误，须与容量跳变对齐、多次复现才能归因。还要区分"总追加时间"与"单次追加时间"——均摊针对前者；优化受占比约束，只占 10% 的段快一倍整体只省 5%。最后是**适用范围的诚实**：末尾追加均摊 O(1) 不代表头插、中间删除也是常数，浅层大小不含元素对象。

**对照实验**：用纯 Python 模型数出搬移总量与 n 同阶，再实测同规模下末尾追加与头部插入的成本差。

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

**边界与常见误解**：单次计时截图不能当结论，尖峰须多次复现并与容量跳变对齐；`getsizeof` 依赖平台位数，引用源码务必带版本 tag。"均摊"是总工作量除以次数，不是单次操作的延迟承诺。

**对应基础知识**：对应上文第 11 节推荐结构、布局图与验收清单；均摊推导见原理深挖 6，长度/容量/浅层大小区分见原理深挖 5；计时分离与优化占比见 [深入推导 python-08-35](#深入推导-python-08-35)。实验可复现性回指 W09 工程化章。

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
