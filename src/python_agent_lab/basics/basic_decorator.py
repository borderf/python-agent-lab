from fnmatch import fnmatch
from functools import wraps


def shout(fn):
    @wraps(fn)
    def wrapper():
        return fn().upper() + "!!!"
    return wrapper

def timer(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper

@shout
@timer
def hello():
    """say hi"""
    return "hi"

def retry(times=3, delay=0.5):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@retry(times=3, delay=0.3)
def may_fail():
    pass

class CountCall:
    def __init__(self, fn) -> None:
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


if __name__ == "__main__":
    # hello = shout(hello)
    # print(hello())
    print(hello.__name__)
    print(hello.__doc__)
