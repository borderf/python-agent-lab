---
companionSource: docs/karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md
---

# Python W10 原理伴读

[基础课](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md) · [伴读目录](index.md) · [Python 进阶目录](../python-book/教材目录.md)

小节编号与基础课相同。每节先沿用法推导内部过程，再改变一个条件检查结论。示例按仓库 Python 3.12 验证；提到 3.14 的部分单独给出对应官方说明。

## 1. CPython 是什么？🐍

**语言语义与 CPython 实现怎样分开**

列表保持顺序是语言层面的行为，槽数组布局与扩容公式是某版本解释器的实现。先记录 platform.python_implementation 和 sys.version，再选择同一 tag 源码。

其他 Python 实现可以用不同内部结构实现相同可观察规则。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#1-cpython-是什么) · [进阶推导与实验](../python-book/01-认识执行过程、对象与控制流.md#31-一条赋值先求右边再改变绑定)

## 2. 整体架构：从 .py 到机器执行 🛤️

**源码如何转成执行状态**

解析器构造语法树，编译器生成代码对象，执行时建立帧保存局部绑定和执行位置。代码对象可复用，不同调用各有状态。

字节码求值栈保存操作数，调用栈描述未结束的调用，两者不应与对象存储画成同一物理区域。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#2-整体架构从-py-到机器执行-) · [进阶推导与实验](../python-book/01-认识执行过程、对象与控制流.md#31-一条赋值先求右边再改变绑定)

## 3. 用 `dis` 看字节码：理解从这里开始 🔍

**dis 输出为什么不能跨版本背诵**

add(a,b) 可按「读取局部 → 运算 → 返回」观察。优化器和自适应特化会改变实际指令，指令偏移和名字也跨版本变化。

先预测语义再读当前输出，使用 show_caches 和 adaptive 时记录参数。字节码是 CPython 实现细节。[dis 官方说明](https://docs.python.org/3.14/library/dis.html)

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#3-用-dis-看字节码理解从这里开始-) · [进阶推导与实验](../python-book/01-认识执行过程、对象与控制流.md#31-一条赋值先求右边再改变绑定)

## 4. 下载源码 + 目录速览 🗺️

**按同一版本追踪源码入口**

从公开行为找入口，例如 list.append，再追对应实现、分配和引用管理。选同一稳定 tag，避免把旧头文件和新执行器拼在一起。

仓库练习以 3.12 环境验证，阅读 3.14 代码时分别标记布局与行为差异。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#4-下载源码--目录速览-) · [进阶推导与实验](../python-book/01-认识执行过程、对象与控制流.md#31-一条赋值先求右边再改变绑定)

## 5. PyListObject：list 在 C 里长啥样 📚

**列表槽位为什么允许元素类型不同**

CPython 的列表保存对象引用数组，槽位指向的对象各自带类型信息。复制外层会复制这些引用，元素本身继续共享。

长度表示已用槽，容量表示已分配空间，追加可能只填空位，也可能分配搬移引用。对象身份与底层槽地址要分别观察。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#5-pylistobjectlist-在-c-里长啥样-) · [进阶推导与实验](../python-book/03-容器、推导式与数据转换.md#31-位置推进时为什么会漏掉重复项)

## 6. list 扩容策略：为什么是 1.125 倍 📈

**几何扩容怎样得到摊销常数**

假设容量按约 1.125 倍增长，多次增长搬移的旧元素量形成几何级数，合计与最终元素数同阶，因此连续末尾追加摊销 O(1)。单次恰遇扩容仍是 O(n)。

实际公式还含取整与批量增长条件，1.125 不是每次精确的常数。[CPython 3.12 列表实现](https://github.com/python/cpython/blob/3.12/Objects/listobject.c)

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#6-list-扩容策略为什么是-1125-倍-) · [进阶推导与实验](../python-book/08-标准库、时间、算法工具与数据库.md#35-一次测量究竟包含了哪段工作)

## 7. PyDictObject：哈希表 + 保序 🔑

**字典查找位置和迭代顺序如何共存**

稀疏索引用于按哈希定位候选，紧凑条目组织已插入数据，碰撞后还要比较相等。删除再插入会改变该键的迭代位置，给已有键换值通常保持原位置。

数据布局解释空间取舍，插入顺序本身在现代 Python 有语言保证。[CPython 3.12 字典实现](https://github.com/python/cpython/blob/3.12/Objects/dictobject.c)

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#7-pydictobject哈希表--保序-) · [进阶推导与实验](../python-book/03-容器、推导式与数据转换.md#32-建立索引后为什么还要检查旧值)

## 8. ceval.c：字节码执行循环 🔄

**执行器的分派怎样关联语言操作**

指令将对象交给加法或属性等操作，实际结果取决于类型协议与优化路径。现代执行器包含生成代码和特化逻辑，不能只按一个固定 switch 文件推断所有实现。

用小函数的 dis 与同版本源码相互定位，记录冷态和热态可能不同。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#8-cevalc字节码执行循环-) · [进阶推导与实验](../python-book/06-类、数据模型与协议.md#34-特殊方法如何把语言操作交给对象)

## 9. GIL：在源码里长这样 🔐

**GIL 下的保护为何不能推出业务原子性**

库存检查和扣减跨多个操作，即使解释器持锁执行各片段，也可能在中间切换。I/O、扩展模块及自由线程构建改变并发条件。

用锁保护业务不变量，记录构建与 GIL 运行状态，不把某次没有重现竞争当保证。[自由线程构建](https://docs.python.org/3.14/howto/free-threading-python.html)

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#9-gil在源码里长这样-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#34-等待比例任务数量和内存为什么一起看)

## 10. 内存管理：引用计数 + 分代 GC 🧹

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

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#10-内存管理引用计数--分代-gc-) · [进阶推导与实验](../python-book/04-函数、作用域、闭包与装饰器.md#31-定义调用与返回分属哪些时刻)

## 11. 实战：写一篇博客《Python list 的扩容策略与时间复杂度》📝

**如何证明扩容而不误读内存曲线**

先记录解释器与体系结构，逐项 append 并观察浅层大小的台阶，区分元素对象与容器槽空间。再计多次重复的总耗时，避免单次调度噪声。

sizeof 曲线可支持当前实现观察，摊销复杂度需由累计搬移量推导，不能只靠一张计时截图。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md#11-实战写一篇博客python-list-的扩容策略与时间复杂度) · [进阶推导与实验](../python-book/08-标准库、时间、算法工具与数据库.md#35-一次测量究竟包含了哪段工作)
