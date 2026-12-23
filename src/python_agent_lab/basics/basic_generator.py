def count_down(n):
    while n >= 0:
        yield n
        n -= 1

def test_gen():
    x = 10
    gen = (x for _ in range(3))
    x = 20
    print(list(gen))

def inner():
    print("inner 开始")
    yield 1
    print("inner: yield 1 之后")
    yield 2
    print("inner: yield 2 之后")
    return "done"

def outer():
    print("outer 开始")
    result = yield from inner()
    print(f"outer: yield from 的返回值 = {result!r}")
    yield 3
    print("outer 结束")



if __name__ == "__main__":
    g = count_down(3)
    print(type(g))
    print(hasattr(g, "__next__"))
    print(iter(g) is g)
    print(next(g))
    # 生成器只能消费一次
    print(list(g))
    print(list(g))

    # 生成器表达式
    squares_gen = (x**2 for x in range(1_000_000))

    # 晚绑定
    test_gen()

    g = outer()
    print("---第一次 next ---")
    print(next(g))
    print("--- 第二次 next ---")
    print(next(g))
    print("--- 第三次 next ---")
    print(next(g))
    print("--- 第四次 next ---")
    try:
        print(next(g))
    except StopIteration as e:
        print(f"StopIteration value is == {e.value}")
