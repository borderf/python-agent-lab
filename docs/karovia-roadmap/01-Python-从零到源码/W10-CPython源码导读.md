# W10 · CPython 源码导读 🔬

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W10-CPython%E6%BA%90%E7%A0%81%E5%AF%BC%E8%AF%BB.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“原理深挖”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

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
### 原理深挖 1 · 语言承诺与实现策略：读源码前先分清两层规则

**问题**：上面说 `python` 其实是 CPython，还有 PyPy、Jython 等别的实现——那换一台机器、换一个解释器，我写的代码还算数吗？接下来要读 C 源码，源码里的哪些行为是"Python 承诺的"，哪些只是"CPython 恰好这么做的"？

**机制推导**：先分清两层规则。**语言承诺**写在语言参考和库文档里：列表有序、赋值是把名称绑定到对象、dict 自 3.7 起保持插入顺序——任何合规实现都必须做到，你的业务代码可以依赖它们。**实现策略**是某个解释器为兑现承诺选的具体办法：对象头怎么排列、列表按什么比例扩容、某条字节码叫什么名字——这些只属于特定版本的 CPython，换个版本甚至换个实现就可能不同。一个经典例子：dict 保序在 3.6 只是 CPython 的实现细节，3.7 才升级为语言承诺——边界本身也会移动，所以判断依据是文档，不是"我试出来是这样"。

由此得到读源码的第一步：记录 `platform.python_implementation()` 和 `sys.version_info`，再检出（checkout）对应版本 tag 的源码。拿旧文章里的结构体去解释新解释器的行为，等于用别人的地图走自己的路。其他实现也可以用完全不同的机制提供相同语义：PyPy 用 JIT 和不同的垃圾回收器，但你的 `for` 循环照样按语言规则跑。

第二步是把阅读目标收窄成一条**可检验的因果链**：某个公开操作（比如 `list.append`）进入哪个 C 函数、检查哪些条件、修改什么结构、怎样返回或失败。先选一个小操作追到底，比从整个仓库目录树漫无目的地读更容易验证理解——后面几节就是沿着 list、dict、执行循环各追一条链。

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

`total == 3` 是语言层面的加法与赋值规则，换实现也成立；`co_code` 里那串字节是 CPython 编译器的产物，内容随版本变化，不应被业务代码解析依赖。

**边界与常见误解**：常见误区是把 CPython 细节当语言承诺——小整数缓存、`is` 碰巧为真、某条字节码的存在，都不是可移植规则；反过来，也不能因为"字节码会变"就怀疑 `1 + 2 == 3` 会变。语言承诺极其稳定，变的几乎总是实现策略。阅读时给每条结论标注来源：来自文档的承诺，还是来自某个 tag 源码的观察。

**对应基础知识**：对应上文第 1 节的实现查看命令；编译流水线的各环节在原理深挖 2 展开，`dis` 观察中间表示见原理深挖 3。回指 W01 原理深挖 1 的"语言—解释器—运行中的程序"三层区分：本节把同一框架用到了源码阅读上。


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

**问题**：流程图画了五个阶段，但编译的产物到底存在哪里？同一个函数被调用十次，是编译十次吗？递归函数调用自己时，每一层的局部变量为什么不会互相覆盖？

**机制推导**：流水线的关键是分清**两种产物**。前半段（Parser → AST → Compiler）的产物是**代码对象**（code object）：一块不可变的编译结果，装着字节码、常量表、变量名表。它在 `def` 语句执行、模块被导入时生成一次；导入的模块还会把它缓存进 `.pyc`，下次源码没变就直接反序列化，跳过编译。后半段（Eval Loop）的产物是**帧**（frame）：每次调用现场创建的执行状态，记录执行到哪条指令、局部变量当前绑定什么、求值栈上有哪些中间值。代码对象是"乐谱"，帧是"每一次演奏"——乐谱只有一份，演奏可以同时开很多场。

这直接回答递归问题：`f(3)` 调用 `f(2)` 时，两者共享同一个代码对象，但各有一个帧，各自的局部变量槽互不相干；帧之间用 `f_back` 指针连成**调用栈**，返回就是弹出当前帧、回到上一层。求值栈也是每帧私有的临时空间，指令执行完中间值就弹掉了。而对象本身住在堆上、靠引用计数管理生命周期——所以闭包、生成器暂停后，被引用的对象依然活着。把这三层统一画成"变量都在栈里"，就无法解释这些现象。

执行阶段还有一条约束：优化不能改变可观察语义。3.11+ 的自适应解释器会在运行中改写字节码走更快的路径，但 `a + b` 该调用什么协议、该抛什么异常，必须和语言规则一致——否则优化就成了改业务结果。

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

同一个 `add` 既能加整数又能拼字符串，说明字节码只描述"取操作数、做加法"，具体语义由对象决定；递归深度差恰好等于帧数差，说明每次调用确实新建了独立状态。

**边界与常见误解**：帧的具体内存布局（如 3.11 的 `_PyInterpreterFrame`）、`.pyc` 的魔数与格式都是实现细节，随版本变化；语言只承诺作用域和调用语义。`sys._getframe` 在别的实现上可能不存在，不要写进业务代码。也不要认为"函数返回后其中创建的对象都死了"——只要还有引用，对象就活着，这与帧是否弹出无关。

**对应基础知识**：对应上文第 2 节流程图的后两段；用 `dis` 直接观察代码对象里的字节码见原理深挖 3，执行循环如何消费这些指令见原理深挖 8。回指 W01 原理深挖 1 的"编译只发生一次，执行可以发生多次"，以及 W01 深入推导 python-01-31 中帧与三种"栈"的区分。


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

**问题**：为什么一条 `a + b` 要拆成"两次 LOAD_FAST 再加一条 BINARY_OP"三条指令？上文说 LOAD_FAST 比 LOAD_GLOBAL 快，快在哪一步？`dis` 打出来的指令，就是解释器真正执行的那份吗？

**机制推导**：CPython 是**栈式虚拟机**：指令不写明"操作数在哪个寄存器"，而是约定从当前帧的求值栈上取。编译 `a + b` 时，编译器按后序遍历表达式树：先发射取左操作数的指令、再取右操作数、最后发射运算指令——`BINARY_OP` 弹出栈顶两个值、把结果压回去。这样编译器不必做寄存器分配，指令集也简单，代价是指令条数多、访存频繁。`LOAD_FAST` 快是因为局部变量在编译期就确定了槽位编号，运行时按数组下标直取；`LOAD_GLOBAL` 要查全局字典、查不到再查内置字典（3.11+ 给它加了内联缓存来缓解），路径天然更长。

但 `dis` 展示的只是**当前版本、当前时刻的中间表示**。三个因素让它不稳定：其一，指令集随版本重构，3.10 的 `BINARY_ADD` 到 3.11 变成了带参数的 `BINARY_OP`；其二，3.11+ 的自适应特化会在函数跑热之后把指令原地替换成专用版本，默认反汇编看到的可能是特化前的样子，`dis.dis(f, adaptive=True)` 才显示当前真实指令，`show_caches=True` 还能显示内联缓存槽；其三，练习 10.1 里"推导式更快"的结论也随版本变化——3.12 起推导式被内联进外层函数（PEP 709），字节码形态又不一样了。

还有一条重要边界：反汇编不能证明原子性。两条指令之间线程可能被切换（见原理深挖 9），一条指令内部也可能调用用户对象的 `__add__` 执行任意 Python 代码。`dis` 帮你定位实现，正确性要结合协议和同步条件推理。[dis 的实现边界](https://docs.python.org/3.12/library/dis.html)

**对照实验**：钉住"取值—运算—压回"的结构，再手动模拟一遍栈式执行。指令名断言兼容新旧版本，不写死偏移和缓存。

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

断言只检查"存在取值指令和加法指令"这类稳定结构；具体偏移、条数、缓存槽随版本变化，不要把它们写进测试或文档的硬性预期。

**边界与常见误解**：不要把某个版本的 `dis` 输出截图当成"Python 的执行规则"跨版本引用；比较优化前后时，要对齐解释器版本、预热次数和 `adaptive`/`show_caches` 选项，否则会把展示差异误认成语义差异。另一个误区是"一条字节码就是一个不可分割的动作"——它可能触发任意用户代码，也可能在指令边界被线程调度打断。

**对应基础知识**：对应上文第 3 节的指令表与动手练习 10.1；指令如何被执行循环分派、特化如何发生见原理深挖 8；帧与求值栈的关系见原理深挖 2。回指 W01 执行模型中"编译产生中间表示、执行消费中间表示"的分工。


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

**问题**：克隆下来的仓库几十万行 C 代码，从哪个文件第一行开始读？`list.append` 这一行 Python，究竟从哪里"进入" C 世界？为什么推荐先读 `listobject.c` 而不是 `ceval.c`？

**机制推导**：CPython 里每个内置类型都是一个 `PyTypeObject` 结构体，其中挂着**方法表**——一组 `PyMethodDef`，把方法名字符串映射到 C 函数指针。`list.append` 的查找链是：类型对象的方法表 → `list_append`（`Objects/listobject.c`）→ 容量检查 → 必要时 `list_resize` → 把新元素的指针写进槽位、增加引用计数、长度加一。读源码就是沿这条链走，每一步记录三件事：输入是什么、成功后维持了什么不变量（如 `allocated >= ob_size`）、失败时是否已经修改了状态。这比按文件名猜流程可靠得多——目录表告诉你"哪类东西在哪"，方法表才告诉你"这个行为从哪进"。

目录分工对应流水线的不同阶段：`Include/` 是结构体声明（长什么样），`Objects/` 是类型实现（怎么操作），`Python/` 是运行时（怎么执行、怎么导入），`Modules/` 与 `Lib/` 分别是 C 和纯 Python 写的标准库。还要注意版本一致性：3.11+ 的执行器分支由 `bytecodes.c` 生成、Argument Clinic 生成参数解析代码，头文件、生成代码与手写实现之间有依赖关系，把不同版本的片段拼在一起会得到一条看似完整、实际不存在的链。

找到实现后，用两类小样本验证理解：一个走普通路径（容量充足时追加，直接写槽位），一个走边界路径（容量不足时追加，先扩容再写入）。能解释两者在哪个条件处分流、各自的成本差在哪，才算从"定位到了名字"走到"理解了机制"。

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

`inspect.isbuiltin` 为真说明 `inspect.getsource(bound)` 注定失败——Python 层只能看到行为，机制必须去 C 源码里找；`__self__` 则解释了为什么 `bound()` 不需要再传列表本身。

**边界与常见误解**：不要线性通读整个仓库，也不要从最复杂的 `ceval.c` 或 `dictobject.c` 开始——`listobject.c` 宏少、链路短，适合第一次读 C。绑定方法 `items.append` 每次属性访问都会新建一个方法对象，`items.append is items.append` 为假，这不是 bug。阅读新版本时把变化单列为对照笔记，不要覆盖旧环境里验证过的事实。

**对应基础知识**：对应上文第 4 节的目录表与入门路线；`PyListObject` 结构见原理深挖 5，`list_resize` 的公式与分支见原理深挖 6。方法表背后"类型决定操作"的思想回指 W04 对象章与 W01 原理深挖 4。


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

**问题**：`[1, "a", 3.14]` 为什么能混装类型？往上文那个列表里追加一百个元素后，`id(lst)` 居然不变——内存不是"长大"了吗？`sys.getsizeof(lst)` 称出来的到底是谁的体重？

**机制推导**：结构体的三个字段对应三个不同的概念。`ob_size` 是**长度**：逻辑上可访问的元素数，`len()` 读它；`allocated` 是**容量**：槽数组预留了多少位置；`ob_item` 指向的数组里装的不是值，而是**指向 PyObject 的指针**。混装类型因此毫不神秘——指针一律宽，指向整数、字符串还是浮点都行，类型信息在被指对象自己的头里。多个槽位还可以存同一个指针：`[child, child]` 的两个位置引用同一个对象，改一处两处可见，这正是 W01 名称—对象模型的容器版。

追加时若容量充足，只需在空槽写入指针、长度加一，不碰存储；容量不足才重新分配槽数组（`realloc`），把旧指针搬过去。注意搬的是**槽数组**，`PyListObject` 这个"外壳"对象本身没动——所以 `id(lst)` 从头到尾不变。"身份不变"只承诺外壳没换，不承诺内部存储没换；反过来，看到 `getsizeof` 跳变也不能推出对象身份变了。

`getsizeof` 称的是**浅层大小**：外壳加槽数组，不含被指对象。一个装着百万元素列表的 `[big]`，浅层大小和装一个小整数差不多——两个指针一样宽。浅拷贝 `lst[:]` 同理只复制指针层，子对象仍共享。NumPy 快的对照也在这层：它的数组是连续的原始 double，没有每元素一个的对象头，也没有指针间接层。

**对照实验**：把"外壳身份稳定、内部存储增长、浅层大小不含子对象、浅拷贝共享子对象"逐一钉住。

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

四个断言各钉一条性质：身份与存储分离、浅层大小与总占用分离、槽位共享、浅拷贝共享。任何一条被破坏，都说明你把某个实现细节当成了别的概念。

**边界与常见误解**：估算总内存不能把 `getsizeof` 逐对象相加——共享子对象会被重复计算，需要沿对象图去重（`tracemalloc` 或递归遍历配合 `id` 集合）。`getsizeof` 的具体数值含外壳与对齐，随版本和位数变化，只有"浅层、不含子对象"这条性质稳定。另一个误区是"list 装值"：它装指针，所以 `a = [x]; x = 9` 不会改变 `a[0]`——改绑名称不等于改槽位里的指针。

**对应基础知识**：对应上文第 5 节的结构体与内存图；扩容何时发生、按什么公式见原理深挖 6；槽位写入为何要增减引用计数见原理深挖 10。名称与对象的指向关系回指 W01 原理深挖 3，对象头与类型指针回指 W04 对象章。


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

**问题**：扩容一次要把全部旧指针搬一遍，单次是 O(n)——那连续 append n 次岂不是 O(n²)？为什么 CPython 选 1.125 倍这么"抠"的比例，而不是 C++ vector 常见的 2 倍？

**机制推导**：均摊分析的关键是**搬移总量**，不是单次成本。设容量每次按固定比例 r > 1 增长，那么长到 n 个元素的过程中，各次扩容搬移的量约为 n、n/r、n/r²……这是一个几何级数，总和收敛到 n·r/(r−1)——与 n 同阶。除以 n 次追加，每次平均承担常数次搬移，这就是均摊 O(1)。注意常数因子：r = 2 时约为 2，r = 1.125 时约为 9——**比例越小越省内存，但搬移常数越大**。CPython 的取舍依据是：真实程序里存在海量小列表，2 倍增长意味着平均浪费近一半容量，乘以百万个列表就很可观；多搬几次指针换来的内存节省更划算。这是工程权衡，不是数学必然。

再看真实公式 `(newsize + newsize//8 + 6) & ~3`：`newsize//8` 提供约 1.125 的比例，`+6` 让小列表第一次就拿到 4 个槽（避免 1→2→3 频繁扩容），`& ~3` 向上对齐到 4 的倍数配合分配器。所以"1.125 倍"是渐近描述，小长度时取整和常数项占主导，不能拿它逐步硬算。源码里还有分流条件：只有"末尾追加式"的增长才走过度分配路径，切片赋值、`insert` 等按需精确分配——不同操作走不同分支。

测量时要把两条曲线分开：**逻辑长度**每次加一，**分配容量**只在跳变点变化。`sys.getsizeof` 的跳变反映的是槽数组重分配，不是元素对象的创建；具体字节数依赖版本与平台位数，结论要注明环境。[3.12 列表实现](https://github.com/python/cpython/blob/3.12/Objects/listobject.c)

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

`jumps` 的具体取值随版本策略变化，断言只钉稳定性质：首跳在 1、跳变稀疏、间隔递增。这正是"几何增长"在观测上的指纹。

**边界与常见误解**：均摊 O(1) 不等于每次 O(1)——恰好触发扩容的那一次仍是线性搬移，延迟敏感场景要意识到尖峰存在。它也不覆盖其他位置：`insert(0, x)` 每次都搬全部指针，是真正的 O(n)。别用 `getsizeof` 总字节除以长度去估"每个元素占多少"——那里面是外壳、预留槽和指针，不是元素对象本身。比例常数本身是实现细节，Java 的 1.5、C++ 实现的 2 都是各自的选择。

**对应基础知识**：对应上文第 6 节的公式、扩容表与均摊提示；长度/容量/指针的区分见原理深挖 5；把模型、源码、实验三方互证写进博客见原理深挖 11。复杂度分析的语言回指 W02 数据结构章的操作成本表。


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

**问题**：哈希表按哈希值定位，哈希值看起来毫无顺序——那 dict 的遍历顺序为什么恰好是插入顺序？两个键撞进同一个槽后，为什么两个都还能找回来？list 不能当 key，到底破坏了什么前提？

**机制推导**：先解决"撞了怎么办"。CPython 用**开放寻址**：键的哈希决定首选槽位，被占就用**伪随机探测**（`perturb` 变量参与计算下一个候选）继续找，直到空位。查找沿同一条探测序列走，每到一个候选槽先比哈希、再比相等性——所以冲突的键都能找回，靠的是"探测序列可复现 + `__eq__` 最终裁决"。这也解释了哈希契约：相等的键必须有相等的哈希，否则查找会走错探测序列；极端情况下所有键同哈希，查找退化成线性扫描，O(1) 只是平均情形。

再解决"怎么保序"。双层结构把两个职责拆开：稀疏的 `dk_indices` 是哈希索引，只存"条目编号"；紧凑的 `dk_entries` 按**插入顺序**追加存放 (hash, key, value)。查找走索引层，遍历直接扫条目层——冲突时只动索引，不动条目，顺序自然保持。由此推出三条行为：更新已有键的值不改条目位置；删除会把索引槽标成"墓碑"（DUMMY）而非清空——直接清空会截断后面冲突键的探测链，让它们失踪；删除后重新插入是**新条目**，排到末尾。

最后是键的稳定性前提。list 不可哈希，因为内容可变意味着哈希会变，存进去之后探测序列就失效了——练习 10.2 的 bug 本质相同：`tuple(key)` 每次生成的是不同快照。注意字符串哈希默认带随机化（防哈希碰撞攻击），跨进程哈希值不同，但插入顺序不受影响——顺序来自条目层，与哈希值无关。[3.12 字典实现](https://github.com/python/cpython/blob/3.12/Objects/dictobject.c)

**对照实验**：钉住保序的三条行为，再故意制造哈希冲突验证"探测 + 相等性"找回机制。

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

`SameHash` 是最有说服力的一步：哈希完全相同的两个键依然各归各位，证明哈希只负责"缩小候选范围"，最终认键靠相等性。

**边界与常见误解**：插入顺序是 3.7+ 的语言承诺，双层布局是实现细节——实例属性字典还有 split-key 等优化形态，别把某版布局当通用模型。自定义键必须同时正确实现 `__hash__` 与 `__eq__`，且入字典后不再改变参与两者的状态；只重写 `__eq__` 会让类自动变不可哈希。字符串哈希值跨进程不稳定，不要持久化 `hash()` 的结果。

**对应基础知识**：对应上文第 7 节的双层结构图、哈希回顾与练习 10.2；`__hash__`/`__eq__` 协议回指 W04 对象章的运算符重载；键值共享引用与浅拷贝的讨论见原理深挖 5。dict 查找路径如何被执行循环调用见原理深挖 8。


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

**问题**：巨型 switch 是怎么把一条字节码"跑起来"的？上文说 3.11 起 `int + int` 跑多了会自动变快——解释器到底改了什么？自定义对象的 `+` 也走同一条快路吗？

**机制推导**：执行循环的骨架是"取指—分派—执行—续行"：读出操作码，switch（或计算跳转）分派到对应分支，分支从帧里取操作数、调用 C 层对象接口、把结果压回求值栈，然后进入下一条指令；出错则转入异常展开路径，沿帧链找处理器，而不是继续假装拿到了正常结果。`BINARY_OP` 的通用分支调用 `PyNumber_Add`，它按**类型协议**找 `nb_add` 槽位，对应 Python 层的 `__add__`/`__radd__`——所以"一条指令"内部可能执行任意用户代码，成本与副作用完全取决于对象。

3.11 的 PEP 659 给热路径加了第二条路：**内联缓存 + 自适应特化**。每个可特化指令位置带一块缓存，记录最近见到的类型；同一路径命中足够多次后，解释器把 `BINARY_OP` 原地替换成 `BINARY_OP_ADD_INT` 这样的专用指令——先做类型守卫（两个操作数都是 int 吗），通过就直接做 C 整数加法，跳过协议查找；类型变了就**去特化**退回通用路径。缓存的是"适用条件下的判断与路径"，语义分毫未动。这也是为什么 3.11+ 不能只盯着 `ceval.c`：执行分支大量由 `bytecodes.c` 生成为 `executor_cases.c.h`，机制分散在生成代码与运行时之间。

由此可以推出观察方法：先 `dis` 拿到初始指令，预热后加 `adaptive=True` 再看真实路径；换一种输入类型对比，能直观看到"快路只属于稳定类型"。整数加法快，不代表你的 `Money.__add__` 快——后者每次都要走协议、执行 Python 函数体。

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

具体专用指令名（如 `BINARY_OP_ADD_INT`）随版本变化，断言只钉"出现 `BINARY_OP_` 前缀的变体"这一结构；`Money` 一步证明特化没有改变语言语义。

**边界与常见误解**：特化是**按调用位置**的，不是"全局宣布 int 加法变快"——另一个函数里的加法要自己预热。去特化有回退计数，类型反复横跳的代码可能一直走通用路径。不要把"某条指令很快"推广成"该操作原子或无副作用"：用户对象的协议方法可以做任何事。观察输出随版本变化，关注结构而非具体指令名。

**对应基础知识**：对应上文第 8 节的 switch 简化代码与 3.11 提速说明；`dis` 的观察选项见原理深挖 3，指令边界与线程切换的关系见原理深挖 9。类型协议与运算符重载回指 W04 对象章，帧与求值栈见原理深挖 2。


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

**问题**：既然 GIL 保证同一时刻只有一个线程执行 Python，为什么多线程 `counter += 1` 还会丢更新？IO 密集型任务多线程又为什么有效？上文"每约 100 条字节码让出"的说法今天还准确吗？

**机制推导**：GIL 是一把保护**解释器内部状态**的锁——引用计数、对象结构不能被两个线程同时改，否则解释器自己会崩。它协调的层次是"哪条字节码在跑"，不是"哪段业务逻辑在跑"。`counter += 1` 编译成取值、相加、存回多条指令，线程切换发生在指令边界：两个线程都读到 100、各自算出 101、先后写回，两次增量只生效一次。GIL 忠实地串行化了指令，却管不了跨指令的"读—改—写"不变量——这就是为什么仍需要 `threading.Lock` 把整个读改写圈进临界区。

让出时机也值得校准：老模型是"每 100 条字节码检查一次"，3.2 起改为**按时间片**——默认每 5 毫秒（`sys.getswitchinterval()`）请求切换一次，等待线程超时后可发起抢占。此外，阻塞 IO 和许多 C 扩展会主动释放 GIL，让其他线程继续跑 Python——所以 IO 密集场景多线程真正有效：一个线程等网络时，别的线程在用 CPU。CPU 密集的纯 Python 线程则始终抢同一把锁，多核跑不满。

PEP 703 的自由线程构建（3.13+ 实验性）进一步说明问题：GIL 一旦移除，连"单条字节码期间没人动我的对象"这种偶然串行化都消失，改用每对象锁等机制。正确性从来不该建立在 GIL 的副作用上——同步边界必须显式覆盖维持业务不变量所需的完整过程；跨进程时进程内锁更是鞭长莫及，要靠数据层条件或事务。[自由线程构建](https://docs.python.org/3.15/howto/free-threading-python.html)

**对照实验**：观察并调整切换时间片，再用锁把"读改写"整体保护起来，验证四线程增量一次不丢。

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

把 `with lock:` 去掉再跑，结果可能小于 40000 且每次不同——丢更新是否出现取决于调度，但"没有锁就没有保证"是确定的。

**边界与常见误解**："在锁外读余额、锁内写回旧值"不是正确同步——读和写必须在同一个临界区。单条字节码也不等于业务原子：一次 `CALL` 能执行任意用户代码。`sys.setswitchinterval` 只影响调度频率，不提供任何原子性承诺。自由线程是构建选项，同一份代码在两种构建下竞争行为不同，性能与正确性要分开论证。

**对应基础知识**：对应上文第 9 节的 `take_gil` 代码与 PEP 703 新闻；GIL 保护引用计数的原因见原理深挖 10，切换发生在指令边界的前提见原理深挖 8。线程、锁与 IO/CPU 密集的区分回指 W07 并发章。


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

**问题**：`del a` 之后内存就释放了吗？两个列表互相引用，`del` 掉两个名称后引用计数都降不到零——这算不算泄漏？GC 回收之后，为什么任务管理器里的进程内存往往不降？

**机制推导**：CPython 的主力回收机制是**引用计数**：每个对象头里有 `ob_refcnt`，赋值、传参、存入容器都会加一，名称删除、重新绑定、容器移除都会减一，归零就**立刻**释放——这是确定性的，也是 CPython 的实现细节（PyPy 就没有引用计数，释放时机完全不同）。`del a` 只是移除一条绑定、计数减一，别的名称、容器、闭包还持有时对象照样活着；`sys.getrefcount(a)` 读数比直觉多 1，是因为传参本身又制造了一条临时引用，所以观察增量比观察绝对值可靠。

引用计数有一个结构性盲区：**循环**。`a` 引用 `b`、`b` 引用 `a`，外部名称全删掉后，两个对象仍互相贡献计数，永远降不到零——但它们已经不可达，是垃圾。**循环收集器**补这个洞：它只跟踪容器类对象（int、str 这类不可能参与循环的不跟踪），周期性沿对象图把"内部互相引用"的部分抵消掉，剩下计数为零的组就是不可达循环，整组回收。分代策略（新对象在 gen 0，幸存升级）基于"多数对象早死"的经验，具体代数与阈值随版本变化——3.13 起还改成了增量式，别把某版策略当永恒模型。

第三个区分是**对象释放 ≠ 进程内存下降**。CPython 的小对象分配器（pymalloc）按 arena 管理内存，对象释放后空间常保留给后续分配复用，操作系统看到的 RSS 不会立刻回落。排查"泄漏"要分三类：仍被引用、永远可达的业务缓存（GC 永远不会收它，得改持有关系）；分配器保留的可复用空间；以及文件句柄等外部资源。只凭 `del` 后 RSS 不变就断定 GC 失效，是常见的误诊。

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

`gc.disable()` 只关循环收集，引用计数照常工作——所以第一段增量断言不受影响；`gone` 从空到非空的那一步，正是循环收集器出手的证据。

**边界与常见误解**：`gc.disable()` 不是"关掉内存管理"；无限增长的缓存永远可达，开再多 GC 也不会回收，要从生命周期设计修复。定义了 `__del__` 的对象在循环中曾有回收限制（3.4 起已可回收，但复活等边角仍存在），析构副作用不要依赖精确时机。`getrefcount` 的绝对值、分代阈值都是实现细节，跨实现不成立。

**对应基础知识**：对应上文第 10 节的 `ob_refcnt` 结构、计数示例与循环示例；容器槽位为何增减计数见原理深挖 5，GIL 为何必须保护计数见原理深挖 9。名称删除只是解绑的规则回指 W01 原理深挖 3，`__del__` 与对象生命周期回指 W04 对象章。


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

**问题**：博客要求 2000 字加实测——"均摊 O(1)"这个结论怎么写才算论证，而不是抄来的口号？实测里某次 append 突然慢了十倍，能直接归因于扩容吗？

**机制推导**：一篇有说服力的分析需要**三条互相咬合的证据**。数学模型说明"为什么"：几何增长使搬移总量构成收敛的几何级数，均摊常数约为 r/(r−1)；源码说明"实际怎么做"：贴出所读版本 tag 的 `list_resize` 公式、取整与分流条件，解释 1.125 与 +6 各自的作用；实验说明"确实如此"：记录哪些长度触发 `getsizeof` 跳变、跳变间隔是否按几何级数拉开。三者应互相解释——模型预言跳变稀疏，源码给出精确跳变点，实验核对两者；只贴一张曲线或只抄一个公式，读者都无法复核。

测量本身有方法论。计时用单调时钟 `time.perf_counter`，把输入准备、IO 与计算分开计时；预热、重复多轮、报告分布而不是单次数字。一次耗时尖峰可能来自系统调度、内存页错误或其他后台任务，不能无条件认定是扩容——要把容量跳变点与多次耗时观察对应起来。还要区分"总追加时间"与"单次追加时间"：均摊结论针对前者。优化收益也受占比约束：某段只占总耗时 10%，即便快一倍，整体也只省 5%——先测占比再谈优化。

最后是**适用范围的诚实**：末尾追加均摊 O(1)，不代表头部插入、中间删除也是常数——它们每次都搬移线性数量的指针；列表浅层大小不含元素对象。能主动指出这些边界，才说明掌握了推导，而不是记住了"列表追加很快"。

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

模型部分是纯算术，任何版本结果一致；计时部分只断言稳定排序（头插显著更慢），不写死毫秒数——具体耗时随机器与负载变化，博客里应报告环境与多轮分布。

**边界与常见误解**：单次计时截图不能当结论，尖峰要多次复现并与容量跳变对齐才能归因；`getsizeof` 字节数依赖平台位数，跨机器对比要注明。博客引用源码务必带版本 tag，别把 2.x 时代的书里的公式安到 3.12 上。"均摊"是总工作量除以次数，不是对任何一次操作的延迟承诺。

**对应基础知识**：对应上文第 11 节的推荐结构、布局图与验收清单；公式与均摊推导见原理深挖 6，长度/容量/浅层大小的区分见原理深挖 5；计时与计算分离、优化占比的测量原则见 [深入推导 python-08-35](#深入推导-python-08-35)。实验设计与可复现性回指 W09 工程化章。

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
