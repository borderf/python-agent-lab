# 02　Python 对象模型、装饰器与异步事件循环

> 先修位置：主线第 1–2 阶段。支撑原课 01 W02–W07、W09，以及本站装饰器重试、FastAPI 异步视图、模型并发请求与工具超时取消。

Python 代码写不顺、并发偶发 bug，多半来自把三个不同层面的概念混在一起：**变量绑定、可调用对象封装、执行调度**。这篇把底层机制一次拆开。

## 1. 重新赋值与原地修改

再试一个只差一行的对照。先运行下面的代码，再把第三行换成 `b = b + ["F1"]`。

```python
a = ["F2"]
b = a
b.append("F1")
print(a, b, a is b)
```

第一轮中两个名字仍指向同一份列表，最后一项是 True。第二轮先拼出另一份列表，再把 b 指向它。a 仍然只有 F2，最后一项变成 False。给名字重新赋值与修改对象，是两个可以分开观察的动作。

## 2. 默认列表何时创建

函数默认参数在**函数定义时**只求值一次。所以 `def f(item, bucket=[])` 的 `bucket` 是所有调用共享的同一个列表。正确写法是 `bucket=None` 再在函数体内创建。

```python
def append_clean(x, bucket=None):
    if bucket is None:
        bucket = []
    bucket.append(x)
    return bucket

assert append_clean(1) == [1]
assert append_clean(2) == [2]   # 没有泄漏上一次的 1
```

## 8. 自定义对象作为集合元素或字典键

用实例作字典键或集合元素时，`__hash__` 提供哈希值，`__eq__` 决定两个对象是否相等。因此作为键的对象必须保证：**只要两次比较 `==` 相等，它们的 `hash` 必须相等；键放入后哈希相关字段不可变**。自定义类若重写了 `__eq__` 却不写 `__hash__`，Python 3 会把 `__hash__` 设为 `None`，实例直接变成不可哈希——这是保护，不是 bug。

## 4. 闭包捕获的是变量绑定，不是值快照

```python
funcs = [lambda: i for i in range(3)]
assert [f() for f in funcs] == [2, 2, 2]  # 循环结束 i 停在 2

fixed = [lambda i=i: i for i in range(3)]
assert [f() for f in fixed] == [0, 1, 2]  # 默认参数在定义 lambda 时绑定当前值
```

## 5. 装饰器就是函数包装函数

`@decorator` 等价于 `func = decorator(func)`。写装饰器有三条硬性纪律：

1. 用 `@functools.wraps(fn)` 把原函数的 `__name__`、`__doc__` 等元数据复制到 wrapper 上（FastAPI 路由、依赖注入和测试断言都依赖函数名/元数据）。
2. wrapper 签名用 `*args, **kwargs` 透传，除非明确只服务固定签名；**返回值必须透传原函数结果**（本站旧版 `timer` 没坏返回值，但没计时；写装饰器时最常见的错是漏写 `return fn(...)`）。
3. 重试装饰器必须区分**可重试异常**与**不可重试异常**（如参数校验 `ValueError` 重试三次仍是错，白白放大延迟和成本），且捕获 `Exception` 而不是 `BaseException`，让 `KeyboardInterrupt`/`SystemExit` 正常退出。

类装饰器（如 `CountCall`）原理是实例化一个实现了 `__call__` 的对象。函数被装饰后，`greet = CountCall(greet)` 把模块里的名字指向该实例。本站 `src/python_agent_lab/basics/basic_decorator.py` 里的 `CountCall` 把方法签名写成 `def __call__(self, *args: Any, **kwds: Any) -> Any`，注解里用了 `Any`，文件顶部就必须 `from typing import Any`——Python 在模块加载执行函数定义语句时，若未开启延迟注解，就会立即求值注解里的名字。

## 6. 为什么方法会自动收到 self

```python
class Importer:
    def label(self, doc_id):
        return f"导入 {doc_id}"

worker = Importer()
fn = vars(Importer)["label"]             # 取出类里保存的原函数
bound = fn.__get__(worker, Importer)     # 绑定到具体实例
assert bound.__self__ is worker
assert bound("F2") == worker.label("F2") == fn(worker, "F2")
```

这里的函数实现了描述符协议中的 `__get__`。读取 `worker.label` 时，Python 把实例和函数绑定在一起。调用者只传文档编号，实例自动成为第一个实参。普通函数装饰器返回的包装函数也有这种行为。若改成返回一个只实现 `__call__` 的对象，包装后的方法可能缺少实例参数。排查时先看类字典里存了什么，再看从实例取到的对象是否绑定了 `__self__`。

## 7. 上下文管理器与异常协议

`with obj:` 调用 `obj.__enter__()`，离开块（无论正常结束还是抛异常）都会调用 `obj.__exit__(exc_type, exc, tb)`。`__exit__` 返回真值会**吞掉异常**，返回 `None`/假值则异常继续抛出。用 `@contextmanager` 写生成器版时，`yield` 之前的代码在 `__enter__` 执行，之后的代码在 `__exit__` 执行；要保证异常时也清理，必须放在 `try ... finally` 里（原课 `bad_timer` 就是专门演示漏掉 `try/finally` 的反例）。

## 8. 生成器：把栈帧冻起来的状态机

调用普通函数会执行到 `return`；调用含 `yield` 的函数**只是创建一个生成器对象，函数体一行都还没跑**（这点常考也常错）。

每次 `next(gen)`：
1. 从上次暂停的 `yield` 下一行恢复执行；
2. 执行到下一个 `yield value` 时，把 `value` 交给调用方并**保存局部变量和执行位置**；
3. 若函数执行到底，抛出 `StopIteration(value)`，其中 `value` 是 `return` 的值。

`yield from sub()` 不只是 `for x in sub(): yield x` 的缩写：它还把外部 `.send()`、`.throw()`、`.close()` 直接委托给子生成器，并接收子生成器 `return` 的值。

生成器表达式的**外层最左迭代对象在创建时就求值，内部变量在消费时才求值**。这就是 `x = 10; g = (x for _ in range(3)); x = 20` 会产出 `[20, 20, 20]` 的原因——生成器里读的是变量 `x` 当前的值，不是创建时的 10。

## 9. GIL 与并发模型：别被“Python 慢”一句话带偏

**GIL（全局解释器锁）**：在本教程固定的标准 CPython 3.12 构建中，同一进程同一时刻只允许一个线程执行 Python 字节码。保护的是解释器内部对象引用计数与内存管理的一致性。

由此得出三个直接结论：
- **CPU 密集型纯 Python 计算**：多线程不能真正并行加速，甚至会因切换开销更慢；用 `multiprocessing` / 进程池绕过单进程 GIL。
- **I/O 密集型任务**（网络请求、数据库查询）：线程在发起阻塞 I/O 时会释放 GIL，所以 `ThreadPoolExecutor` 对同步阻塞 HTTP 调用仍然有效。
- **版本边界**：Python 3.13/3.14 提供实验到逐步成熟的 free-threading 构建选项，但本教程锁定 Python 3.12，不要混用 free-threading 的假设；即便没有 GIL，共享可变状态仍需显式锁，竞态照样存在。

## 10. asyncio 事件循环：单线程里的协作式多任务

**在纸上调度两次任务**

下面的例子用一个尚未就绪的事件模拟等待。先自己写出打印顺序，再执行。

```python
import asyncio

async def read_notice(ready):
    print("A 开始")
    await ready.wait()
    print("A 继续")

async def main():
    ready = asyncio.Event()
    task = asyncio.create_task(read_notice(ready))
    await asyncio.sleep(0)
    print("B 发信号")
    ready.set()
    print("B 继续")
    await task

asyncio.run(main())
```

在默认调度下，A 先开始并等待。B 发出信号后会先打印“B 继续”，到 `await task` 才把运行机会交出去。唤醒任务让它有资格继续，当前协程仍然要先让出控制。再把 `ready.set()` 移到创建任务之前，A 读到已置位的事件时就能直接继续。

先用三个部分理解事件循环。就绪队列保存可以运行的回调，定时器记录到期时间，I/O 通知让等待网络的任务重新就绪。`Task` 包装协程，事件循环每次推进一个任务，直到它挂起、完成或抛出异常。

`await` 等待一个可等待对象的结果。**能否切换任务，取决于等待时是否真的挂起。** 已经完成的 Future 可以立即返回。`asyncio.sleep(0)` 则会主动让出执行机会。可以先预测下面三行的顺序，再去掉 `sleep(0)` 做对照。

```python
import asyncio

async def demo():
    loop = asyncio.get_running_loop()
    ready = loop.create_future()
    ready.set_result("A")
    loop.call_soon(print, "B")
    print(await ready)
    await asyncio.sleep(0)
    print("C")

asyncio.run(demo())
```

原样输出 A、B、C。去掉 `sleep(0)` 后输出 A、C、B。B 虽然已进入就绪队列，仍要等当前任务交回控制权。参见 [Python 3.12 协程与任务](https://docs.python.org/3.12/library/asyncio-task.html#sleeping)。

因此三个铁律：
1. **在协程里调用阻塞同步库（如 `time.sleep(10)`、同步 `requests.get`）会卡住整个事件循环**，所有其他协程一起停摆。应改用异步客户端（`httpx.AsyncClient`）或 `await asyncio.to_thread(blocking_fn, ...)` 放到线程里。
2. **协程不被 `await` 就不会自动执行**：`hello()` 返回的是协程对象，不跑事件循环；交给 `asyncio.create_task` 后由循环后台调度。
3. **取消需要任务配合**。`task.cancel()` 发出取消请求，任务在下一次有机会执行时收到 `asyncio.CancelledError`。用 `finally` 释放资源。Python 3.12 的 `except Exception` 捕获不到它。若专门捕获了取消异常，通常应在清理后用 `raise` 继续传播。

超时和并发上限的标准组合：

```python
import asyncio

async def fetch_with_limit(sem, client_get, url):
    async with sem:  # 信号量限制同时在飞的请求数，避免瞬间打爆上游
        return await asyncio.wait_for(client_get(url), timeout=5)

async def main():
    sem = asyncio.Semaphore(4)
    # 假设 fetch_ok 是任意不访问外网的模拟协程
    async def fake_get(url):
        await asyncio.sleep(0.01)
        return {"url": url, "ok": True}
    tasks = [asyncio.create_task(fetch_with_limit(sem, fake_get, f"u{i}")) for i in range(12)]
    done, pending = await asyncio.wait(tasks, timeout=1)
    for t in pending:
        t.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    return len(done)

assert asyncio.run(main()) == 12
```

## 11. 实验与工程落点

- 在仓库根目录运行 `python -m unittest tests.test_principles_lab.RetryAndLoopTest.test_mini_event_loop_schedules_and_cancels -v`。这个测试单独验证 `MiniEventLoop` 的任务调度与取消。尝试先预测每次 `tick` 后哪些任务能继续，再核对断言。
- 本站修复后的 `src/python_agent_lab/basics/basic_decorator.py` 与 `threads/basic_async_io.py` 有对应自动化测试（`tests/test_basics.py`）。
- 思考问题：FastAPI 普通 `def` 路由函数和 `async def` 路由函数分别运行在哪？（普通 `def` 在 Starlette 线程池跑，内部可安全调同步库；`async def` 直接在主事件循环跑，里面绝不能放长阻塞同步调用。）

## 12. 闭卷自测

1. 为什么 `dict` 的 key 放进字典后不能修改其参与哈希计算的字段？
2. 装饰器忘写 `return fn(*args, **kwargs)` 会出现什么现象？忘写 `@wraps` 又会影响谁？
3. 生成器函数 `def g(): yield 1; yield 2` 执行 `g = g()` 后，函数体执行了几行？为什么？
4. `asyncio.gather` 里有一个任务超时，想让其余已启动任务停止占资源，应该怎么处理？
5. 在 `async def` 里捕获所有异常打印日志后继续执行，为什么可能让超时取消失效？

## 13. 自测参考

1. 插入时按旧哈希值定位。字段变化后，查找按新哈希值开始探测，原记录可能找不到，甚至可能插入两个相等的键。
2. 忘 `return` 时装饰后的函数返回 `None`，调用方拿到空结果；忘 `@wraps` 会让 `fn.__name__`/`__doc__` 变成 `wrapper`，影响路由名、依赖检查、日志与测试定位。
3. 0 行。生成器函数调用只创建生成器对象并冻结初始帧，首次 `next()` 才执行到第一个 `yield`。
4. 捕获超时后对剩余未完成任务调用 `task.cancel()`，并用 `await asyncio.gather(*pending, return_exceptions=True)` 等待它们真正退出清理完成，避免“后台泄漏任务”。
5. 如果写了 `except BaseException` 吞掉 `CancelledError` 不抛出，任务收不到取消信号继续运行。应让 `CancelledError` 原样重抛（Python 3.8+ 默认 `except Exception` 不会捕到它）。
