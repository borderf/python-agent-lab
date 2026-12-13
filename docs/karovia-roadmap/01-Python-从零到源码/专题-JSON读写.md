---
courseOwned: true
---

# 用 JSON 保存和交换数据

<!-- course-reading -->

### 怎样把字典保存下来，让另一个程序也能读？

上节把文件里的每一行都看成一个整数。现在想同时保存姓名、七天的阅读记录、是否完成目标。规定第几行代表什么当然可行，但一旦多加一项，读文件的程序也要跟着改。给每个值配上名字会方便很多。

```python
import json

record = {"name": "小林", "days": "1101110", "finished": True, "note": None}
text = json.dumps(record, ensure_ascii=False)
print(text)
print(type(record), type(text))
```

第一行是 `{"name": "小林", "days": "1101110", "finished": true, "note": null}`。原来的 `record` 是字典，`text` 已经是一段字符串。把对象变成便于存储和传输的形式叫序列化。`ensure_ascii=False` 让中文直接显示，去掉它仍可以正确还原。

### 从文字还原数据

```python
restored = json.loads(text)
print(restored["name"], restored["days"].count("1"))
print(restored == record)
```

程序打印“小林 5”和 `True`。注意 `loads` 末尾的 s，这次读取的是字符串。JSON 和 Python 的写法有几处区别。

| Python | JSON |
| --- | --- |
| 字典，键为字符串 | 对象，属性名用双引号 |
| 列表 | 数组 |
| `True`、`False` | `true`、`false` |
| `None` | `null` |

把 `str(record)` 交给 `json.loads` 试试。单引号和 `True` 符合 Python 的写法，却不符合 JSON 语法。用 `dumps` 才能完成这种转换。

### 读写文件

在空的练习目录里把下面这段接到最初的代码后面。

```python
with open("reading.json", "w", encoding="utf-8") as out:
    json.dump([record], out, ensure_ascii=False, indent=2)

with open("reading.json", encoding="utf-8") as source:
    rows = json.load(source)

print(rows[0]["name"])
```

`dump` 直接写文件，`load` 直接读文件。最外层的方括号说明文件里装着一组记录，所以先取第 0 项，再取姓名。`indent=2` 让文件按层次缩进，便于自己打开检查。

如果要逐行处理很多记录，可以约定每一行是一个完整的 JSON 对象，称为 JSON Lines。此时读取一行就调用一次 `loads`，不能把多行独立对象当成一个完整的 JSON 文档来读。后面的文件报告会用到它。

**试一试**　下面两种情况一样吗？一种是没有 `note` 字段，另一种是字段的值为 `null`。

<details class="course-answer">
<summary>核对思路</summary>

读成字典后，`record.get("note")` 都可能得到 `None`。若需要区分“没有提交”和“明确清空”，先检查 `"note" in record`。

</details>

<details class="course-practice">
<summary>独立练习</summary>

把两个人的记录放进列表写入新文件。重新运行一个只读脚本，逐人打印姓名和完成天数。再把列表改成空列表，检查程序是否仍能正常结束。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 为什么还要校验数据</summary>

<!-- course-material -->

`json.loads('{"days": 7}')` 能成功，却没有给出逐日记录。正确的 JSON 格式只说明程序可以读懂它的结构。若要求七位的签到记录，仍要检查类型、长度以及是否只含 0 和 1。

</details>
