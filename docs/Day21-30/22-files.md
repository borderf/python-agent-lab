# 第 22 课　文件路径与读写

文件包含持久保存的字节。读文本需要约定字符编码，读图片等二进制文件可以直接处理字节。下面的代码只在新建的练习目录运行。

## 文件路径

```python
from pathlib import Path

print(Path.cwd())
p = Path("notes") / "one.txt"
print(p.name, p.stem, p.suffix)  # one.txt one .txt
print(p.resolve())
```

相对路径以当前工作目录为起点。`Path(__file__).resolve().parent` 取得当前脚本所在目录。在终端切换目录后运行同一脚本，这两者可能不同。交互环境通常没有 `__file__`。

## 常用模式

| 模式 | 含义 |
| --- | --- |
| r | 读取已有文件 |
| w | 创建或清空后重写 |
| x | 仅创建新文件，已存在时报错 |
| a | 在末尾追加 |
| rb、wb | 按字节读取或写入 |

## 逐行读写

```python
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    path = Path(folder) / "notes.txt"
    path.write_text("苹果\n", encoding="utf-8")
    with path.open("a", encoding="utf-8") as f:
        f.write("梨\n")
    with path.open(encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            print(number, line.rstrip("\n"))
    print(f.closed)   # True
```

临时目录在最外层 with 结束后清理。内层 with 结束时文件关闭，包括读取途中发生异常的情形。遍历文件逐行处理，比把大文件整体读入内存更节省空间。

## 二进制与文件位置

```python
from io import BytesIO

with BytesIO(b"abcde") as f:
    print(f.read(2), f.tell())  # b'ab' 2
    print(f.read())             # b'cde'
    print(f.read())             # b''
    f.seek(0)
    print(f.read(1))            # b'a'
```

BytesIO 在内存里模拟二进制文件。每次读完位置都会前移，读到末尾后需要 seek 才能再次从头读取。

## 练习

读取文本时怎样同时统计总行数和非空行数？为什么不能两次直接遍历同一个文件对象？

<details>
<summary>参考解答</summary>

在同一轮循环里累计 total，对 `line.strip()` 为真的行再累计 used。第一次迭代结束后位置已经到末尾，第二次迭代需重新打开或 `f.seek(0)`。

</details>
