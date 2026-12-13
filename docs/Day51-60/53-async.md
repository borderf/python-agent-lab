# 第 53 课　线程、进程与异步编程

程序执行的时间可以粗分为计算时间和等待时间。连续进行大量数值计算主要占用处理器，读写文件、访问远端服务常包含较多等待。并发允许几个任务的执行时间相互重叠，并行指同一时刻确实在执行多个任务。

## 线程池

```python
from concurrent.futures import ThreadPoolExecutor
from time import sleep, perf_counter

def work(n):
    sleep(0.1)
    return n * n

start = perf_counter()
with ThreadPoolExecutor(max_workers=3) as pool:
    result = list(pool.map(work, [1, 2, 3]))
print(result, round(perf_counter() - start, 2))
```

三次等待在串行时至少需要约 0.3 秒。线程池有三个工作者时可以重叠等待，结果仍按输入顺序得到 1、4、9。实际用时受调度和机器负载影响。多个线程共享进程内的数据，跨多步的“读、计算、写”可能发生竞争。

## 进程池

独立进程拥有各自的地址空间。下面示例保存成 `pool_demo.py` 后运行。子进程需要能导入工作函数，启动逻辑放进主模块判断，可避免导入时再次创建进程。

```python
from concurrent.futures import ProcessPoolExecutor

def square(n):
    return n * n

if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        print(list(pool.map(square, [1, 2, 3])))
```

默认 CPython 3.12 中，普通 Python 字节码在同一解释器中受到全局解释器锁的限制。多进程可用于较重的纯 Python 计算，但要付出启动和数据传输成本。上面的三个乘法只是演示接口。

## 协程和事件循环

```python
import asyncio

async def wait_and_square(n):
    await asyncio.sleep(0.1)
    return n * n

async def main():
    tasks = [wait_and_square(i) for i in range(1, 4)]
    print(await asyncio.gather(*tasks))

if __name__ == "__main__":
    asyncio.run(main())
```

调用 async 函数得到协程对象，gather 安排多个协程运行，await 等待结果。协程等待时把执行机会交还事件循环。在同一线程直接调用阻塞式 sleep，会让其他协程也得不到运行机会。

## 练习

将线程池的 max_workers 改成 1，再把协程中的 gather 改成逐个 await，哪一项结果会改变？

<details>
<summary>参考解答</summary>

平方值不变，但等待时间接近三次之和。`[await wait_and_square(i) for i in range(1, 4)]` 会在前一项完成后才调用下一项。并发取决于任务何时开始和等待。

</details>
