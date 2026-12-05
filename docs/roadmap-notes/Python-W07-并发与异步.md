---
companionSource: docs/karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md
---

# Python W07 原理伴读

[基础课](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md) · [伴读目录](index.md) · [Python 进阶目录](../python-book/教材目录.md)

小节编号与基础课相同。每节先沿用法推导内部过程，再改变一个条件检查结论。示例按仓库 Python 3.12 验证；提到 3.14 的部分单独给出对应官方说明。

## 1. 并发 vs 并行：不是一回事 ⚖️

**并发何时能缩短总等待**

两个各等 1 秒的独立请求串行约 2 秒，并发理想约 1 秒。若共享一个只有一许可的下游池，仍会排队。

CPU 工作并行还需要实际多个执行资源。画开始、排队、运行、结束四个时点，才能判断慢在调度还是服务。

先预测以下程序的输出，再运行核对。

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Event

started, release = Event(), Event()
def work():
    started.set()
    release.wait()
    return 7

with ThreadPoolExecutor(max_workers=1) as pool:
    future = pool.submit(work)
    try:
        assert started.wait(5)
        assert future.cancel() is False
    finally:
        release.set()
    assert future.result(5) == 7
print("finished after release")
```

预期输出如下。

```text
finished after release
```

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#1-并发-vs-并行不是一回事-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#34-等待比例任务数量和内存为什么一起看)

## 2. GIL：Python 多线程的"紧箍咒" 🔒

**GIL 的结论为什么要带构建条件**

常规 CPython 构建中同一时刻只有一个线程持有 GIL 执行 Python 代码，I/O 和部分原生扩展会释放它。Python 3.13 起提供自由线程构建，当前文档还要求核对构建支持与进程实际是否开启 GIL，部分扩展可能重新启用。

复合更新仍需锁，解释器策略不替业务提供事务。[自由线程官方说明](https://docs.python.org/3.14/howto/free-threading-python.html)

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#2-gilpython-多线程的紧箍咒-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#34-等待比例任务数量和内存为什么一起看)

## 3. threading：一行代码起一个线程 🧵

**锁如何保护检查与修改的整体**

if stock > 0 后 stock -= 1 分成读、判断、写，多线程交错可能让两者都依据同一旧库存。把整个不变量检查与更新放同一锁内。

线程安全 Queue 负责单项入队出队，业务上的检查加取出仍需使用正确原子操作，别先 empty 再 get 猜结果。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#3-threading一行代码起一个线程-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#34-等待比例任务数量和内存为什么一起看)

## 4. multiprocessing：绕过 GIL 的方法 🚀

**进程隔离为何增加传输成本**

每个进程通常有自己的地址空间，列表不是自动共享。提交到进程池要编码参数、传输和重建结果，小任务可能被这些固定开销主导。

启动方式与平台有关，入口使用 main 保护，工作函数应可被子进程导入。把 CPU 计算与传输分别测量。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#4-multiprocessing绕过-gil-的方法-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#34-等待比例任务数量和内存为什么一起看)

## 5. concurrent.futures：高级 API（推荐） 🎯

**Future 取消为什么可能无效**

Future 表示未来结果，pending 时可能取消，工作已 running 后 cancel 通常不能中断线程。停止等待也不等于停止执行。

需要函数检查停止信号或让底层 I/O 有超时。进程强制退出又可能留下部分写入，恢复契约需要单独设计。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#5-concurrentfutures高级-api推荐-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#35-超时发出取消后怎么证明资源已归还)

## 6. asyncio：Python 异步的银弹 🌟

**事件循环怎样决定什么时候切换**

async def 调用只得协程，create_task 安排任务，await 等待尚未就绪结果时才能让出。time.sleep 在循环线程里会阻塞所有任务，asyncio.sleep 会安排稍后恢复。

给已完成对象 await 可能立即继续，不能用关键字数量推断切换次数。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#6-asynciopython-异步的银弹-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#31-协程从哪个时刻开始执行)

## 7. 异步 HTTP：aiohttp / httpx ⚡

**HTTP 并发为什么还需要总预算**

每个请求有连接、读体和重试，10 个各 5 秒超时不代表整体只能等 5 秒。先定截止时刻再将剩余时间传给每次尝试。

复用客户端池，限制在途数，取消时释放响应。写请求超时还需根据动作键核对上游是否完成。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#7-异步-httpaiohttp--httpx-) · [进阶推导与实验](../python-book/14-外部数据模型、HTTP与可靠调用.md#33-重试预算为何要扣除已经消耗的时间)

## 8. 实战：同步 vs 多线程 vs 异步爬豆瓣 Top 250 🥊

**三种方案怎样做公平比较**

同一份任务、相同并发限制、相同重试和错误处理，再比较经过时间、CPU、错误率与资源峰值。若异步版跳过失败而同步版重试，耗时差异不能归因给调度。

先验证结果集合和异常分布一致，再测吞吐。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#8-实战同步-vs-多线程-vs-异步爬豆瓣-top-250-) · [进阶推导与实验](../python-book/08-标准库、时间、算法工具与数据库.md#35-一次测量究竟包含了哪段工作)

## 9. asyncio.Queue 生产者消费者 🏭

**队列容量怎样提供背压**

4 个工作者各持一项，队列容量 8，则队列和执行中合计最多 12 项，另计生产者正在准备的一项。若先创建十万个任务再等信号量，等待任务内存已产生。

消费者及时 task_done，退出时别遗留生产者永久阻塞。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#9-asyncioqueue-生产者消费者-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#34-等待比例任务数量和内存为什么一起看)

## 10. 定时任务：asyncio 周期调度 ⏰

**周期任务怎样累计漂移**

每次任务执行 0.3 秒后再 sleep(1)，两次启动间约 1.3 秒。若按固定时钟计划下一次 deadline，需决定错过一轮是跳过还是补跑，并防重叠。

用单调时钟算间隔，墙钟用于显示业务时间，系统校时不应改变等待预算。

[回看基础课本节](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md#10-定时任务asyncio-周期调度-) · [进阶推导与实验](../python-book/11-异步、线程进程与性能边界.md#35-超时发出取消后怎么证明资源已归还)
