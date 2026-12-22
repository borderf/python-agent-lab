class CountDown:

    def __init__(self, n) -> None:
        self.n = n

    def __iter__(self):
        return self

    def __next__(self):
        if self.n <= 0:
            raise StopIteration
        cur = self.n
        self.n -= 1
        return cur

def count_down(n):
    while n > 0:
        yield n
        n -= 1

# 生成器表达式
squres_gen = (x**2 for x in range(1000_000))

def sub():
    yield 1
    yield 2
    return "sub done"

def main():
    result = yield from sub()
    print(f"result == {result}")

if __name__ == "__main__":
    # nums = [1, 2, 3]
    # print(nums.__iter__)
    # # print(nums.__next__)
    # iter = iter(nums)
    # print(iter.__iter__)
    # print(iter.__next__)
    # print(sum(squres_gen))
    list(main())
