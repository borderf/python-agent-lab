---
companionSource: docs/karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md
---

# Python W06 原理伴读

[基础课](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md) · [伴读目录](index.md) · [Python 进阶目录](../python-book/教材目录.md)

小节编号与基础课相同。每节先沿用法推导内部过程，再改变一个条件检查结论。示例按仓库 Python 3.12 验证；提到 3.14 的部分单独给出对应官方说明。

## 1. 一切从 `for` 循环说起 🚶

**for 如何把协议改写为取值循环**

概念上先做 iterator = iter(data)，再不断 next(iterator)，遇到 StopIteration 结束。数据集合可以在多次 iter 时各建新游标，同一迭代器的游标则持续向前。

两次 for 复用生成器，第二次通常已经没有内容。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#1-一切从-for-循环说起-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#31-可重复遍历和继续上次读取的区别)

## 2. iterable vs iterator：两个长得很像的家伙 🪞

**对象能力与游标状态为何分离**

iterable 表示能提供迭代器，iterator 表示能提供下一个值且自身 iter 返回自己。列表能创建多个独立游标；文件通常自身也带读取位置。

先取两项预览会改变后续的起点，接口应说明是否消耗传入来源。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#2-iterable-vs-iterator两个长得很像的家伙-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#31-可重复遍历和继续上次读取的区别)

## 3. 自己造一个迭代器 🛠️

**迭代器的终止规则怎样维持**

__next__ 取当前项、推进位置、返回值，到末尾抛 StopIteration。终止后后续调用应持续终止。

若 __iter__ 每次悄悄重置同一游标，嵌套遍历会互相干扰；容器应返回新迭代器，游标只管理自己的进度。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#3-自己造一个迭代器-) · [进阶推导与实验](../python-book/06-类、数据模型与协议.md#34-特殊方法如何把语言操作交给对象)

## 4. 生成器函数：写迭代器的"傻瓜模式" 🎁

**yield 怎样保存暂停状态**

调用生成器函数只创建对象，next 才运行到 yield，保存局部变量与执行位置。第三行解析失败发生在第三次取值。

try 应覆盖消费范围。提前 break 后生成器可能仍暂停，应让资源所有者明确关闭它。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#4-生成器函数写迭代器的傻瓜模式-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#32-生成器暂停时保留了什么)

## 5. 生成器表达式：一行写完一个生成器 ⚡

**生成器表达式为何既省内存又会晚失败**

它按需算每项，创建时最左侧 for 的可迭代表达式已求值，后面的过滤和结果表达式在消费时推进。将 int 转换放结果中，非法值会到相应项才失败。

只省去了完整输出列表，输入或去重集合仍可能占大量内存。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#5-生成器表达式一行写完一个生成器-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#32-生成器暂停时保留了什么)

## 6. yield from：委托给"子生成器" 🪜

**yield from 传递的不止是元素**

它把 next、send、throw 和 close 等委托给子迭代器，并取得子生成器 return 携带的最终值。普通 for yield 可以传元素，却未必保留双向控制。

先用两次产出和一个 return 值观察外层拿到了什么，再考虑异常和退出传播。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#6-yield-from委托给子生成器-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#32-生成器暂停时保留了什么)

## 7. 协程基础：`send()` / `throw()` / `close()` 📡

**send 的值落在什么位置**

value = yield item 先向外给 item，恢复时 send(x) 使暂停的 yield 表达式取值 x。未启动生成器不能先 send 非 None，因为没有暂停点接收。

throw 把异常注入暂停点，close 注入 GeneratorExit；生成器协作通信与 asyncio 的任务调度要分别理解。

先预测以下程序的输出，再运行核对。

```python
def receiver():
    value = yield "ready"
    yield value * 2
    return "finished"

stream = receiver()
assert next(stream) == "ready"
assert stream.send(3) == 6
try:
    next(stream)
except StopIteration as result:
    print(result.value)
else:
    raise AssertionError("expected to finish")
```

预期输出如下。

```text
finished
```

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#7-协程基础send--throw--close-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#32-生成器暂停时保留了什么)

## 8. itertools：标准库的瑞士军刀 🔧

**组合迭代器怎样放大保留量**

chain 按来源顺序串接，islice 只消费所需部分，groupby 只把相邻相同键分组，因此需要先明确是否排序。tee 让多个游标共享缓冲，最慢游标落后越多，缓冲可能越大。

惰性不自动保证有界存储。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#8-itertools标准库的瑞士军刀-) · [进阶推导与实验](../python-book/08-标准库、时间、算法工具与数据库.md#31-统计工具各自保留哪些事实)

## 9. 实战：手写 itertools 核心函数 🏗️

**手写工具时要检查哪些协议边界**

实现 take(n) 先测试 n=0 不应多消耗，n 大于来源长度应自然结束。zip 的默认行为在最短来源结束时停止，若等长是契约可用 strict=True 检查。

用带事件的输入迭代器数 next 次数，才能发现看似输出正确却多读一项的实现。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#9-实战手写-itertools-核心函数-) · [进阶推导与实验](../python-book/05-迭代、生成器、异常与资源管理.md#31-可重复遍历和继续上次读取的区别)

## 10. 实战：1GB 大文件按行去重 🐘

**大文件去重的内存仍随不同键增长**

逐行读取减少原文缓冲，但 seen 集合必须记住已出现的唯一键。全是不同内容时，内存仍随文件规模增长。

可用外部排序或分区落盘降低峰值，代价是磁盘 I/O 和输出顺序处理。定义先见保留、编码和坏行策略，再测不同键比例。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md#10-实战1gb-大文件按行去重-) · [进阶推导与实验](../python-book/03-容器、推导式与数据转换.md#32-建立索引后为什么还要检查旧值)
