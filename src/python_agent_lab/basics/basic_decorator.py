import time
from functools import wraps
from typing import Any, Callable


def shout(fn):
    @wraps(fn)
    def wrapper():
        return fn().upper() + "!!!"
    return wrapper


def timer(fn):
    """计时装饰器：打印耗时并原样透传返回值与函数元数据。"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"{fn.__name__} 耗时: {time.perf_counter() - start:.6f}s")
    return wrapper


@shout
@timer
def hello():
    """say hi"""
    return "hi"


def retry(times=3, delay=0.5, backoff=1.0, retryable=(Exception,)):
    """重试装饰器：最多调用 times 次；仅捕 retryable 异常，最后一次失败原样重抛。

    不捕获 KeyboardInterrupt / SystemExit（继承 BaseException 而非 Exception）。
    """
    if times < 1:
        raise ValueError("times 必须 >= 1")
    if delay < 0 or backoff < 0:
        raise ValueError("delay 与 backoff 必须 >= 0")

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except retryable:
                    if attempt == times:
                        raise
                    time.sleep(delay * (backoff ** (attempt - 1)))
        return wrapper
    return decorator


@retry(times=3, delay=0.3)
def may_fail():
    pass


class CountCall:
    def __init__(self, fn: Callable) -> None:
        wraps(fn)(self)
        self.fn = fn
        self.n = 0

    def __call__(self, *args: Any, **kwds: Any) -> Any:
        self.n += 1
        print(f"{self.fn.__name__} 被调用了第 {self.n} 次")
        return self.fn(*args, **kwds)


@CountCall
def greet(name):
    print(f"hi, {name}")
    return f"hello {name}"


if __name__ == "__main__":
    print(hello.__name__, hello.__doc__)
    print(hello())
    greet("Ada")
