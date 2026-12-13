# 第 11 课　字符串、格式化与编码

字符串（str）是一串 Unicode 码点组成的不可变序列。单引号和双引号都可以表示字符串。包含换行的长文本也可以用三引号书写。

## 转义、索引和切片

```python
print("第一行\n第二行")
print(r"C:\notes\new.txt")
word = "Python"
print(word[0], word[1:4], word[-2:])  # P yth on
print("Py" in word, "py" in word)     # True False
```

反斜杠与后面的字符形成转义序列，例如 `\n` 表示换行，`\t` 表示制表符。r 前缀常用于路径和正则表达式，原始字符串也不能以奇数个反斜杠结束。

## 常用方法

| 方法 | 返回结果 |
| --- | --- |
| `strip()`、`lstrip()`、`rstrip()` | 去掉两端、左端或右端空白后的新字符串 |
| `lower()`、`upper()` | 英文字母转小写或大写 |
| `startswith(s)`、`endswith(s)` | 是否以指定内容开头或结尾 |
| `find(s)`、`index(s)` | 首次出现的位置，未找到时分别为 -1 和异常 |
| `replace(a,b)` | 替换指定内容得到的新文本 |
| `isdecimal()`、`isalpha()` | 是否全为十进制数字或字母，空串返回假 |

```python
line = "  Red, green, BLUE  "
colors = [x.strip().lower() for x in line.split(",")]
print(" / ".join(colors))  # red / green / blue
print(line)               # 仍保留原来的大小写与空格
```

`split` 从一串文字得到多段，`join` 从多段文字得到一串。`"a  b".split()` 合并连续空白，指定单个空格作分隔符时则会保留中间的空字段。

## 格式化与编码

```python
n, ratio = 7, 0.125
print(f"编号 {n:04d}，占比 {ratio:.1%}")   # 编号 0007，占比 12.5%
s = "A中"
data = s.encode("utf-8")
print(len(s), len(data), data.decode("utf-8"))  # 2 4 A中
```

编码把文字变成字节，解码按相同规则恢复文字。这里 A 占一个字节，中占三个。`len(s)` 统计码点数，带组合符号的一个可见字符有时会包含多个码点。

## 例题　从一行文字中取出字段

一行记录采用“姓名,城市,留言”的格式。留言里也允许出现逗号。若在每个逗号处都拆分，留言就会被分成几段。可以限制最多拆两次。

```python
line = "  黄桐, 杭州, 下午到,请留门  "
name, city, message = line.strip().split(",", 2)
print(name.strip(), city.strip(), message.strip(), sep=" | ")
print(line.find("黄"), line.find("李"))
```

得到“黄桐 | 杭州 | 下午到,请留门”和 `2 -1`。原始 line 仍有两个前导空格。用 `if line.find("李"):` 判断会出错，-1 的真假值为真，而恰好在开头找到时返回的 0 又是假。只想知道是否包含某段文字时，写 `if "李" in line:` 更合适。

再看一个容易误用的方法。`"abcaba".strip("ab")` 从两端连续移除集合中的 a 或 b，只剩 c。要去掉完整的开头 ab，用 `"abcaba".removeprefix("ab")`，结果为 caba。对应的结尾操作为 removesuffix。真实 CSV 文件若还要支持引号、换行等规则，请使用第 23 课的 csv 模块。

## 练习

把 `"  Ada   LOVELACE "` 规范为 `ada-lovelace`。再从 `"report.final.csv"` 单独取出最后的扩展名。

<details>
<summary>参考解答</summary>

`"-".join("  Ada   LOVELACE ".lower().split())` 合并空白并转换大小写。`"report.final.csv".rsplit(".", 1)[-1]` 从右侧最多切一次。对于没有点的文件名，应另外判断。

</details>
