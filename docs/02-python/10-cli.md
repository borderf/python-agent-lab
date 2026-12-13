# 10　完成一个命令行选课器

把上两课的成果合在一起。今天给朋友一个目标，输入预算和是否只看室内，立刻看到符合条件的清单。先列出几种能判断对错的输入。

| 预算 | 只看室内 | 应有结果 |
| --- | --- | --- |
| 0 | 否 | 河岸观鸟、室内速写 |
| 38 | 是 | 室内速写 |
| 39 | 是 | 蓝晒工作坊、室内速写 |
| -1 | 任意 | 明确说明输入有问题 |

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
<summary>做完再看参考解法</summary>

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
