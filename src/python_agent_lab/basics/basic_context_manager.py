import time
class Timer:
    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.cost = time.perf_counter() - self.start
        print(f"耗时: {self.cost:.4f}s")


from contextlib import contextmanager

@contextmanager
def timer(label="任务"):
    start = time.perf_counter()
    try:
        yield
    finally:
        cost = time.perf_counter() - start
        print(f"{label}耗时: {cost:.4f}s")

@contextmanager
def bad_timer(label="任务"):
    start = time.perf_counter()
    yield
    print(f"{label}耗时: {time.perf_counter() - start:.4f}s")   # 异常时不会执行

if __name__ == "__main__":
    with Timer() as t:
        sum(range(1_000_000))

    with timer("求和") as t:
        sum(range(1_000_000))

    with bad_timer("测试"):
        raise ValueError