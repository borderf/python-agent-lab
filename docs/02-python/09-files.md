# 09　保存活动清单，读懂文件错误

重启程序后，变量里的清单就消失了。今天把活动放到一个能被 Python 和浏览器共同读懂的文本文件里。下次新增活动时，只改数据文件。

## 写出一份 JSON

在 filters.py 旁边建 `events.json`。JSON 用双引号包住键和字符串，布尔值写小写，最后一项后面没有逗号。文件保存为 UTF-8。这份小清单会一直用到网页课。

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

## 练习

另建 `export_free.py`，导出免费活动到旁边的 `free.json`，保留中文和缩进。打开新文件验收，原件应仍有三场。

<details>
<summary>做完再看参考解法</summary>

```python
import json
from catalog import DATA, load_events
from filters import select_events

free = select_events(load_events(), 0)
target = DATA.with_name("free.json")
target.write_text(json.dumps(free, ensure_ascii=False, indent=2), encoding="utf-8")
print([row["id"] for row in free])
```

结果是 bird 和 draw。dumps 将对象变回文本，write_text 会覆盖目标文件，所以一定给导出结果取另一个名字。文件适合交换清单，多人同时修改报名情况时我们会改用数据库。

</details>
