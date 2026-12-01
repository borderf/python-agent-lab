def example_01():
    def add_finding(job, text):
        job["findings"].append(text)

    job_a = {"name": "A", "findings": []}
    job_b = {"name": "B", "findings": []}

    add_finding(job_a, "缺少附件")

    assert job_a["findings"] == ["缺少附件"]
    assert job_b["findings"] == []


def example_02():
    class ReviewJob:
        def __init__(self, name) -> None:
            self.name = name
            self.findings = []

        def add(self, finding):
            self.findings.append(finding)

    a, b = ReviewJob("A"), ReviewJob("B")
    a.add("缺少附件")

    assert a.findings == ["缺少附件"] and b.findings == []
    assert a.findings is not b.findings


def example_03():
    class ReviewJob:
        findings = []

        def __init__(self, name) -> None:
            self.name = name

        def add(self, finding):
            self.findings.append(finding)

    a, b = ReviewJob("A"), ReviewJob("B")
    a.findings.append("aaaa")
    assert b.findings == ["aaaa"]


def example_04():
    class Limit:
        def __init__(self, value) -> None:
            if type(value) is not int or value <= 0:
                raise ValueError("limit必须是正整数")
            self._value = value

        @property
        def value(self):
            return self._value

        @classmethod
        def from_text(cls, text):
            return cls(int(text))

    limit = Limit.from_text("3")
    assert limit.value == 3
    try:
        # limit.value = 4  # 会报错，不可以直接赋值
        limit._value = 4
    except AttributeError:
        pass
    else:
        raise AssertionError("只读property应拒绝普通赋值")


def example_05():
    class Limit:
        def __init__(self, value):
            self.value = value

        @property
        def value(self):
            return self._value

        @value.setter
        def value(self, new_value):
            self._value = new_value

    limit = Limit(3)
    limit.value = 4
    assert limit.value == 4

    limit._value = 5
    assert limit.value == 5


def example_06():
    class Account:
        def __init__(self, owner, balance):
            self.owner = owner
            self._secret = "内部用"
            self.__pin = "1234"


    a = Account("张三", 123)
    print(a.owner)
    print(a._secret)
    # print(a.__pin) # 会报错
    a._Account__pin = "333"
    print(a._Account__pin)

def example_09():
    class Animal:
        def __init__(self, name):
            self.name = name

        def eat(self):
            print(f"{self.name} 在吃饭")

    class Dog(Animal):
        def __init__(self, name, breed):
            super().__init__(name)
            self.breed = breed

        def bark(self):
            print(f"{self.name}({self.breed})汪汪汪")


if __name__ == "__main__":
    # example_01()
    # example_02()
    example_06()
