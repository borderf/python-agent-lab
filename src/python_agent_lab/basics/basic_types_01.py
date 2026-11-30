from decimal import Decimal, ROUND_HALF_UP
import math

def example_01():
    assert 0.1 + 0.2 != 0.3
    exact = Decimal("0.1") + Decimal("0.2")
    assert exact == Decimal("0.3")
    rounded = Decimal("1.005").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    assert rounded == Decimal("1.01")

def example_02():
    assert (-7 // 3, -7 % 3) == (-3, 2)
    assert math.isclose(0.1 + 0.2, 0.3)
    cents = 19901
    yuan, remainder = divmod(cents, 100)
    print(f"{cents} 分 = {yuan} 元 {remainder} 分")

def example_03():
    height = float(input("身高（米）："))
    weight = float(input("体重（千克）："))

    bmi = weight / (height ** 2)

    if bmi < 18.5:
        level = "偏瘦"
    elif bmi < 24:
        level = "正常"
    elif bmi < 28:
        level = "超重"
    else:
        level = "肥胖"

    print(f"你的 BMI 是 {bmi:.2f}， 属于{level}")

def example_04():
    squares = []
    for i in range(1, 6):
        squares.append(i)

    print(f"squres is {squares}")
    squares = [i * i for i in range(1, 6)]
    print(squares)

    events = [i * i for i in range(1, 10) if i % 2 == 0]
    print(f"events is {events}")

    pairs = [(x, y) for x in [1, 2] for y in [3, 4]]
    print(f"pairs is {pairs}")

def example_05():
    point = (3, 4)
    x, y = point
    print(f"(x, y) is ({x}, {y})")

    from collections import namedtuple

    Point = namedtuple("Point", ["x", "y"])
    p = Point(3, 4)
    print(p.x, p.y)

def example_06():
    sentence = "the quick brown fox jumps over the lazy dog the end"
    words_count_map = {}
    for word in sentence:
        words_count_map[word] = words_count_map.get(word, 0) + 1

    print(f"word_count = {words_count_map}")

def example_07():
    from collections import Counter
    import re
    text = """
    Python is great Python is easy Python is fun
    We love Python because Python makes life easy
    """

    words = re.findall(r"\w+", text)
    counter = Counter(words)
    print(counter)
    print(counter.most_common(3))


def example_08():
    students = []

    def add_student(name, math, en):
        students.append({"name": name, "math": math, "en": en})

    add_student("小明", 90, 85)
    add_student("小红", 78, 92)
    add_student("小刚", 65, 70)

    for s in students:
        s["avg"] = (s["math"] + s["en"]) / 2

    students.sort(key=lambda stu: stu["avg"], reverse=True)

    for s in students:
        print(f"{s["name"]:>4} 数学{s["math"]} 英语{s["en"]} 平均分{s["avg"]:.1f}")


if __name__ == "__main__":
    # example_01()
    # example_02()
    example_08()
