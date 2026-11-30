def subtotal(cents, /, *, count=1):
    return cents * count

def greet():
    return "你好"

def at_least(minimum):
    def accepts(value):
        return value >= minimum
    return accepts

def make_reader():
    items = []
    def read():
        return items

    def replace(new_items):
        # 声明这不是一个局部变量，赋值要重新绑定最近的、已经存在于外层函数作用域的items
        nonlocal items
        items = new_items
    return read, replace, items


_MISSING = object()

def update_note(current_note, note=_MISSING):
    if note is _MISSING:
        return current_note
    return note

def example_01():
    def order(name, size="中杯", *toppings, **options):
        print(f"{name} 一杯 {size}")
        print(f"加料：{toppings}")
        print(f"配置：{options}")

    order("拿铁")

    order("美式", "大杯", "冰", "糖", sugar="少", milk="燕麦")

def example_02():
    square = lambda x: x * x
    print(square(5))

    nums = [(1, 2), (3, 1), (2, 5)]
    nums.sort(key=lambda t: t[1], reverse=True)
    print(nums)

def example_03():
    nums = [1, 2, 3, 4, 5]
    print(list(map(lambda x: x * x, nums)))

    print(list(filter(lambda x: x % 2 == 0, nums)))

    # 累计
    from functools import reduce
    print(reduce(lambda a, b: a + b, nums))



if __name__ == "__main__":
    # assert subtotal(100, count=3) == 300

    # action = greet
    # result = greet()
    # assert action() == result
    # assert action is greet

    # small = at_least(10)
    # print(small.__closure__)
    # large = at_least(100)
    # assert small(20) is True
    # assert large(90) is False

    # # assert small.__closure__[0] is not large.__closure__[0]

    # read, replace, original = make_reader()
    # print(read.__closure__)
    # print(replace.__closure__)
    # print(id(original))
    # original.append("旧的")
    # assert read() == ["旧的"]
    # replace(["新的"])
    # assert read() == ["新的"]
    # assert original == ["旧的"]
    example_03()
