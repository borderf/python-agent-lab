from functools import wraps
import time, random


def example_basic():
    events = []

    def record(fn):
        def wrapper(left, right):
            events.append("start")
            result = fn(left, right)
            events.append("success")
            return result

        return wrapper

    def add(left, right):
        return left + right

    add = record(add)
    assert add(2, 3) == 5
    assert events == ["start", "success"]


def example_decorator():
    events = []

    def record(fn):
        @wraps(fn)
        def wrapper(left, right):
            events.append("start")
            result = fn(left, right)
            events.append("success")
            return result

        return wrapper

    @record
    def add(left, right):
        """相加两笔整数金额。"""
        return left + right

    assert add(2, 3) == 5
    assert add.__name__ == "add" and add.__doc__ == "相加两笔整数金额。"
    assert add.__wrapped__(2, 3) == 5
    assert events == ["start", "success"]


def example_01():

    def timer(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            result = fn(*args, **kwargs)
            duration = time.perf_counter() - start
            print(f"{fn.__name__} 用时 {duration:.4f} s")
            return result

        return wrapper

    @timer
    def slow_num(n):
        return sum(range(n))

    print(slow_num(100_000_000))


def example_02():
    def retry(times=3, delay=0.5):
        def decorator(fn):
            @wraps(fn)
            def wrapper(*args, **kwargs):
                for i in range(times):
                    try:
                        return fn(*args, **kwargs)
                    except Exception as e:
                        print(f"第 {i + 1} 次失败：{e}")
                        time.sleep(delay)
                raise RuntimeError(f"{fn.__name__} 重试 {times} 次仍然失败")

            return wrapper

        return decorator

    @retry(times=3, delay=0.5)
    def may_fail():
        if random.random() < 0.7:
            raise ValueError("value error")
        return "ok"

    print(may_fail())


def example_03():

    class CountCalls:
        def __init__(self, fn):
            wraps(fn)(self)
            self.fn = fn
            self.n = 0

        def __call__(self, *args, **kwargs):
            self.n += 1
            print(f"{self.fn.__name__} 被调用第 {self.n} 次")
            return self.fn(*args, **kwargs)

    @CountCalls
    def greet(name):
        print(f"hi, {name}")

    greet("a")
    greet("b")


def example_04():
    class Timer:
        def __enter__(self):
            import time

            self.start = time.perf_counter()
            return self

        def __exit__(self, exc_type, exc, tb):
            import time

            self.cost = time.perf_counter() - self.start
            print(f"耗时：{self.cost:.4f}s")

    with Timer() as t:
        sum(range(1000_000))


if __name__ == "__main__":
    # example_basic()
    # example_decorator()
    example_04()
