---
courseOwned: true
---

# CSV 文件与数据统计

<!-- course-reading -->

### 怎样从一张表算出每个人的阅读天数？

同一份签到表，给程序读可以写成 JSON，交给同学在表格软件中打开也可以写成 CSV。把下面三行保存为 UTF-8 编码的 `reading.csv`。

```text
name,days,note
小林,1101110,"晨读,晚读"
小周,0101010,周末休息
```

### 为什么不能遇到逗号就切开

```python
line = '小林,1101110,"晨读,晚读"'
print(line.split(","))
```

表头只有三列，程序却拆出了四段。双引号里的逗号属于备注内容，不能当成分隔符。Python 的 `csv` 模块知道这条规则。

```python
import csv

with open("reading.csv", encoding="utf-8-sig", newline="") as source:
    for row in csv.DictReader(source):
        print(row["name"], row["days"].count("1"), row["note"])
```

第一行输出“小林 5 晨读,晚读”，第二行输出“小周 3 周末休息”。`DictReader` 把表头当成字典的键。从文件读到的 `0101010` 是字符串，所以开头的零还在。`newline=""` 让 CSV 模块自行处理换行。`utf-8-sig` 也能读取开头带有 UTF-8 签名的文件。

### 加入一条错误记录

在文件末尾加上 `小陈,1102,待确认`。如果只统计 1 的个数，程序会说小陈读了 2 天，没人知道原始记录有问题。用下面的版本替换前面的读取程序。

```python
import csv

counts = []
with open("reading.csv", encoding="utf-8-sig", newline="") as source:
    for number, row in enumerate(csv.DictReader(source), 2):
        days = row.get("days") or ""
        if len(days) != 7 or set(days) - set("01"):
            print("请复核第", number, "条记录（含表头）")
            continue
        counts.append(days.count("1"))

if counts:
    print(sum(counts) / len(counts))
else:
    print("没有有效记录")
```

表头占第一条，所以从 2 开始编号。第 4 条被跳过，只有两条有效记录参与平均，得到 4.0。这里统计的是记录序号，带换行的引号字段可能让一条记录占好几行。

**试一试**　为什么不用 `len(days) == 7` 作为唯一条件？

<details class="course-answer">
<summary>核对思路</summary>

七个字符里也可能混入字母或数字 2。集合差非空说明出现了不允许的字符。反过来，只看集合差也无法发现少写了一天。

</details>

<details class="course-practice">
<summary>独立练习</summary>

把前一课的 `longest_run` 函数用到 CSV 上，为每个有效读者同时输出总天数和最长连续天数。小林应是 5 和 3，小周应是 3 和 1。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 怎样写回 CSV</summary>

<!-- course-material -->

用 `open("summary.csv", "w", encoding="utf-8", newline="")` 打开新的输出文件，再用 `csv.writer(out)` 得到写入器。每次调用 `writerow` 传入一整行的列表，字段里的引号和逗号会根据 CSV 规则处理。

</details>
