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


from functools import wraps
from contextlib import contextmanager
from pathlib import Path
import tempfile, os, json

def retry(times=3):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            for i in range(times):
                try:
                    return fn(*args, **kwargs)
                except TimeoutError as e:
                    print(f"第 {i+1} 次尝试失败：{e}")
                    if i == times - 1:
                        raise
            return None
        return wrapper
    return deco

@contextmanager
def atomic_writer(target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            yield f
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()

@retry(times=3)
def import_config(payload, target):
    with atomic_writer(target) as f:
        if payload.get("broken"):
            raise TimeoutError("模拟写入中途失败")
        f.write(json.dumps(payload, ensure_ascii=False))

if __name__ == "__main__":
    with Timer() as t:
        sum(range(1_000_000))

    with timer("求和") as t:
        sum(range(1_000_000))

    with bad_timer("测试"):
        raise ValueError