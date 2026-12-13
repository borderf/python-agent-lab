# 03　文件、终端与第一次运行 Python

网页可以直接双击。后端程序需要你告诉电脑“用哪个工具，运行哪个文件”。本课先把运行环境和工作位置分清。

## 准备一个练习目录

继续用第 1 课的 `weekend-lab`。从 [VS Code 官网](https://code.visualstudio.com/) 安装编辑器，点“文件 → 打开文件夹”，选这个目录。左侧文件树里应能看到 `index.html`。点“终端 → 新建终端”，窗口底部会出现一个能输入命令的区域。

终端一次接收一行命令。每个终端有一个自己的**当前目录**，命令中没有另说位置时就从这里找文件。下表同一行只选自己系统的一列，逐行运行。

| 动作 | Windows PowerShell | macOS 或 Linux |
| --- | --- | --- |
| 看当前位置 | `Get-Location` | `pwd` |
| 列出文件 | `Get-ChildItem` | `ls` |
| 新建空目录 | `New-Item -ItemType Directory notes` | `mkdir notes` |
| 进入它 | `Set-Location notes` | `cd notes` |
| 查看上一级的页面 | `Get-Item ../index.html` | `ls ../index.html` |
| 回去 | `Set-Location ..` | `cd ..` |

`.` 表示当前目录，`..` 表示上一层。假设你在 `notes` 里面，写 `index.html` 表示在 notes 里面找。写 `../index.html` 才会先退一层。路径有空格时，把整个路径放进一对英文引号里。

## 安装解释器

我们使用 Python 3.12，随课程序在这个版本上验证。可以从 [Python 下载页](https://www.python.org/downloads/) 获取适合自己系统的安装包。有 Python 3.12 的电脑可直接检查。安装后关掉旧终端再开一个。

- Windows 运行 `py -3.12 --version`。若没有 py 命令，试 `python --version`。
- macOS 或 Linux 运行 `python3.12 --version`。若系统只有 `python3`，先看 `python3 --version` 的输出。

下面用 `python` 代表你刚确认可用的那条解释器命令。比如 Windows 上的 `python hello.py` 可以写成 `py -3.12 hello.py`。解释器就是读取 Python 代码并执行它的程序。

## 把第一条命令和第一段代码分别放对位置

在文件树中新建 `hello.py`，在编辑器里写入三行并保存。

```python
print("周末去哪儿")
print(60 + 30)
print("60 + 30")
```

在终端输入以下命令，不要把这行也写进文件。

```sh
python hello.py
```

屏幕上应出现三行。

```text
周末去哪儿
90
60 + 30
```

引号里的内容按文字处理。引号外面的加法先计算，计算出来的数再交给 `print` 显示。把加号换成星号，第二行应该变成 1800。第三行只有当你也改了引号里的内容才会变。

## 分清两个工作地点

前半程在自己的练习目录写代码。课程中的“仓库根目录”专指下载或克隆整套教材后，同时放着 `README.md`、`requirements.txt` 和 `weekend` 的那层目录。后面运行完整项目时，用编辑器打开那一层，再新建终端。两个文件夹可以并排保留。

## 练习

在 `notes` 下写 `minutes.py`，打印两小时有多少分钟。从父目录运行，再进入 notes 运行。若直接输入 `python` 后出现 `>>>`，那是 Python 的交互环境，输入 `exit()` 回到终端。

<details>
<summary>做完再看参考解法</summary>

文件里只需要 `print(2 * 60)`。在父目录运行 `python notes/minutes.py`，进入 notes 后运行 `python minutes.py`。两次都应看到 120。遇到 `can't open file` 时，先列出当前目录里的内容，再逐层看路径拼写。解释器已经启动，问题出在它没找到脚本。

</details>
