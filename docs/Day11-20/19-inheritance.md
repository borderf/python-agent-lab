# 第 19 课　属性、继承与多态

当多个对象有共同操作时，可以让子类继承父类已有的方法，也可以让不同类各自提供相同的调用方式。

## 属性和类方法

```python
class Rectangle:
    def __init__(self, width, height):
        if width <= 0 or height <= 0:
            raise ValueError("边长必须为正数")
        self.width = width
        self.height = height

    @property
    def area(self):
        return self.width * self.height

    @classmethod
    def square(cls, side):
        return cls(side, side)

r = Rectangle.square(4)
print(r.area)   # 16
r.width = 5
print(r.area)   # 20
```

property 把方法作为属性读取，每次读取都会重新计算。这样无需同时维护边长和面积。classmethod 的首个参数 cls 接收调用它的类，常用于另一种创建对象的方式。staticmethod 则不会自动传进实例或类，适用于放在类内部的独立辅助函数。

## 方法覆盖

```python
class Message:
    def render(self):
        return "通知"

class Urgent(Message):
    def render(self):
        return "紧急" + super().render()

for message in [Message(), Urgent()]:
    print(message.render())
```

同一个调用得到“通知”和“紧急通知”。子类写出同名方法来改变行为，称为覆盖。super 让当前实现能够沿方法解析顺序继续调用已有实现。

## 多态和组合

调用者只要求对象有 render 方法，具体输出由各自的对象决定，这种行为叫多态。Python 中，即使类没有共同的业务父类，只要支持相同操作，也可以一起使用。

一个报告“包含”多条消息，适合把消息列表保存为报告的属性，这叫组合。紧急通知“属于”通知的一种，适合考虑继承。单下划线前缀表示内部使用的约定。双下划线会触发名称改写，主要用于避免子类不小心重名。

## 例题　给通知增加发送记录

有的通知要记录发送次数，有的直接显示。可以让记录器持有一个能生成文字的对象，自己只负责计数。这样同一个记录器可以配合多种消息使用。

```python
class Notice:
    def __init__(self, text):
        self.text = text

    def render(self):
        return self.text

class Log:
    def __init__(self, notice):
        self.notice = notice
        self.count = 0

    def show(self):
        text = self.notice.render()
        self.count += 1
        print(self.count, text)

log = Log(Notice("借书到期"))
log.show()
log.show()
```

调用 log.show 时，先通过 self.notice 找到传入的对象，再在该对象上调用 render。第一次输出“1 借书到期”，第二次输出“2 借书到期”。如果记录器还要支持带日期的通知，可以另外编写一个 render 返回日期和文字的类，原来的 Log 不必修改。

创建对象时通过参数把依赖的对象传进来，测试也更方便。准备一个只会返回固定文字的对象，就可以单独检查两次调用后 count 是不是 2。

## 练习

写一个独立类 Reminder，不继承 Message，也能放入上面的循环。再说明 area 后为什么没有圆括号。

<details>
<summary>参考解答</summary>

```python
class Reminder:
    def render(self):
        return "提醒"
```

把 `Reminder()` 追加到循环中的列表即可。area 通过 property 在属性读取时执行，render 仍须显式调用。

</details>
