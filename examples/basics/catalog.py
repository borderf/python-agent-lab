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
