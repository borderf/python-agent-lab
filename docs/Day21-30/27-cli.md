# 第 27 课　编程实战　命令行数据筛选

综合运用列表、字典、函数、模块和文件读写实现一个筛选程序。输入是一份活动清单、预算和室内偏好，输出是满足条件的活动。可以在练习目录单独新建文件夹，也可以直接进入仓库的 `examples/basics` 对照实验。

## 筛选函数

在当前练习文件夹新建 `filters.py`，文件名避开 python、json 等工具名。

```python
def select_events(rows, budget, *, inside_only=False):
    """按预算和室内偏好筛选，保留原顺序。"""
    result = []
    for row in rows:
        if row["price"] > budget:
            continue
        if inside_only and not row["indoors"]:
            continue
        result.append(row)
    return result
```

def 后面是函数名。rows、budget 是调用者要交进来的参数。星号后面的参数在调用时要写名字，省略 inside_only 就用 False。这样读到 `inside_only=True` 时直接知道打开了什么。

定义函数时 Python 先记住做法。单独运行这个文件终端没有输出，属于正常现象。把下面的代码放进同目录的 `try_filter.py`。

```python
from filters import select_events

rows = [
    {"title": "观鸟", "price": 0, "indoors": False},
    {"title": "蓝晒", "price": 39, "indoors": True},
]
cheap = select_events(rows, 0)
inside = select_events(rows, 50, inside_only=True)
print(cheap)
print(inside)
print(select_events([], 100))
```

运行 `python try_filter.py`，三次分别得到只含观鸟、只含蓝晒和空列表。一个 py 文件可以作为模块供别的文件导入。导入时顶层语句会执行，别在 filters 顶层放一个等待用户输入的 input。
## 写出一份 JSON

在 filters.py 旁边建 `events.json`。JSON 用双引号包住键和字符串，布尔值写小写，最后一项后面没有逗号。文件保存为 UTF-8。这份清单也会用于前端综合练习。

```json
[
  {"id": "bird", "title": "河岸观鸟", "day": "周六", "place": "北桥", "minutes": 120, "price": 0, "indoors": false, "capacity": 2},
  {"id": "blue", "title": "蓝晒工作坊", "day": "周六", "place": "艺术馆", "minutes": 90, "price": 39, "indoors": true, "capacity": 1},
  {"id": "draw", "title": "室内速写", "day": "周日", "place": "图书馆", "minutes": 60, "price": 0, "indoors": true, "capacity": 3}
]
```

## 读取、解析、检查

再建 `catalog.py`。路径、文件内容、内存里的列表是三样不同的东西，每一步都可能出错。

```python
import json
from pathlib import Path

DATA = Path(__file__).with_name("events.json")

def load_events(path=DATA):
    raw = path.read_text(encoding="utf-8")
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise ValueError("最外层应该是活动列表")
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"第 {index} 项应该是对象")
        if type(row.get("price")) is not int or row["price"] < 0:
            raise ValueError(f"第 {index} 项的价格必须是非负整数")
        if type(row.get("indoors")) is not bool or not row.get("title"):
            raise ValueError(f"第 {index} 项缺少室内标记或标题")
    return rows

if __name__ == "__main__":
    try:
        print("读到活动", len(load_events()))
    except FileNotFoundError:
        print("找不到文件", DATA)
    except json.JSONDecodeError as error:
        print("检查 JSON 的行和列", error.lineno, error.colno)
    except ValueError as error:
        print("检查内容", error)
```

`__file__` 表示当前脚本的路径。with_name 换掉最后的文件名，因此从上一级运行也能找到旁边的 JSON。`loads` 把文本解析成 Python 对象。`enumerate` 为每一项配上序号。遇到价格不合法就用 raise 发出异常，后续循环停止，控制权交到匹配的 except。

`__name__` 那行让演示代码仅在直接运行文件时执行，别的文件导入它时只使用读取函数。运行 `python catalog.py` 应看到 3。

## 分别制造两种坏数据

删掉第二个 price 后面的逗号，运行，记下行列。解析器经常在下一个字段才发现不对，所以也要看前一个字符。恢复逗号，再把 39 改成 `"39"`。这次 JSON 语法完全正确，但业务规则会指出第 2 项不合格。恢复原文件。

JSONDecodeError 也是 ValueError 的一种，所以把具体的错误放在前面。只写一个空的 except 然后返回空列表，会让“数据损坏”和“本周没有活动”看起来一模一样。
## 把一组相关的值放在一起

在同目录新建 `picker.py`。运行前确认有 `filters.py`、`catalog.py`、`events.json`。

```python
from dataclasses import dataclass
from catalog import load_events
from filters import select_events

@dataclass(frozen=True)
class Preference:
    budget: int
    inside_only: bool

    def apply(self, rows: list[dict]) -> list[dict]:
        if self.budget < 0:
            raise ValueError("预算不能是负数")
        return select_events(rows, self.budget, inside_only=self.inside_only)

def main():
    value = input("最多花多少元？").strip()
    if not value.isdecimal():
        print("预算请填非负整数")
        return
    inside = input("只看室内？y/n ").strip().lower()
    if inside not in ("y", "n"):
        print("请填 y 或 n")
        return
    preference = Preference(int(value), inside == "y")
    chosen = preference.apply(load_events())
    for row in chosen:
        print(f"{row['title']} · {row['price']} 元")
    print(f"共 {len(chosen)} 场")

if __name__ == "__main__":
    main()
```

`class` 定义一类东西的共同结构。`Preference(39, True)` 会创建一个具体对象。装饰器 `@dataclass` 根据字段替你生成初始化方法。frozen 限制创建后重新赋值。apply 是写在类里的函数，也叫方法。通过对象调用时，Python 会把对象自己传给 self。

`int` 和 `list[dict]` 是类型提示，箭头右边说明返回类型，便于编辑器发现拼写和使用上的问题。Python 默认不会替你按类型提示拒绝字符串，因此入口还要检查。输入 -1 的时候，在构造对象前就会得到提示。

## 同一个类怎样记住两个人的偏好

**类**规定有哪些字段和方法，**实例**是按这个规定创建的一个具体对象。看两次独立的创建过程。

| 创建对象 | `self.budget` | `self.inside_only` | 调用 `apply(rows)` 的结果 |
| --- | ---: | --- | --- |
| `a = Preference(0, False)` | 0 | False | 观鸟和速写 |
| `b = Preference(39, True)` | 39 | True | 蓝晒和速写 |

`a.apply(rows)` 和 `b.apply(rows)` 共用同一段方法代码。前一次调用里的 `self` 指向 a，后一次指向 b。把第一次展开来看，它最终调用的就是 `select_events(rows, 0, inside_only=False)`。本课开头写的筛选函数仍然负责做决定。

**如果把 a 和 b 的调用顺序换一下，结果会变吗？**

在这里不会。两个实例各自保存自己的预算和室内偏好，筛选函数每次新建结果列表，也不改动原记录。调用完 b 后再调用 a，a 仍然只找免费活动。

## 第一次让程序替你验收

每改一次程序都要手填三遍太慢。在同目录建 `check_picker.py`，导入刚写好的类，再用断言说出预期。

```python
from catalog import load_events
from picker import Preference

rows = load_events()
for budget, inside, expected in [
    (0, False, ["bird", "draw"]),
    (38, True, ["draw"]),
    (39, True, ["blue", "draw"]),
]:
    result = Preference(budget, inside).apply(rows)
    actual = [row["id"] for row in result]
    assert actual == expected, (budget, inside, actual)
print("3 个例子都通过了")
```

先运行 `python picker.py` 体验，再运行 `python check_picker.py`。临时把 filters 里的 `>` 换成 `>=`，第一项就会报 AssertionError。恢复后再测。断言适合写练习检查，有些运行模式会关闭它，用户输入的检查应保留普通 if。

## 练习

挑选器目前在清单损坏时会给朋友看一长串报错。只改 main 中加载清单的部分，让它给出下一步提示。再用空清单验收一次。

<details>
<summary>参考解答</summary>

把 `chosen = preference.apply(load_events())` 替换为下面代码，保持在 main 内的缩进。

```python
    try:
        rows = load_events()
    except (OSError, ValueError) as error:
        print("请检查 events.json 的位置和内容。", error)
        return
    chosen = preference.apply(rows)
```

文件改成 `[]` 时，程序正常显示“共 0 场”。改成 `[` 才会提示文件内容问题。恢复原始三条记录，提交一次 Git 快照。你已经把输入、规则、数据和展示分开，网页版本会继续沿用这个思路。

</details>
