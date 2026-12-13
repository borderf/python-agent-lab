# 第 29 课　操作系统、目录、进程和端口

终端是输入命令和查看输出的窗口，Shell 负责解释命令。Windows 上常用 PowerShell，macOS 和 Linux 常用 zsh 或 bash。相同的文件操作在不同 Shell 中写法会有差异。

## 准备一个练习目录

继续用第 2 课的 `weekend-lab`。在 VS Code 里点“文件 → 打开文件夹”，选这个目录。左侧文件树里应能看到 `hello.py`。点“终端 → 新建终端”，窗口底部会出现一个能输入命令的区域。

终端一次接收一行命令。每个终端有一个自己的**当前目录**，命令中没有另说位置时就从这里找文件。下表同一行只选自己系统的一列，逐行运行。

| 动作 | Windows PowerShell | macOS 或 Linux |
| --- | --- | --- |
| 看当前位置 | `Get-Location` | `pwd` |
| 列出文件 | `Get-ChildItem` | `ls` |
| 新建空目录 | `New-Item -ItemType Directory notes` | `mkdir notes` |
| 进入它 | `Set-Location notes` | `cd notes` |
| 查看上一级的文件 | `Get-Item ../hello.py` | `ls ../hello.py` |
| 回去 | `Set-Location ..` | `cd ..` |

`.` 表示当前目录，`..` 表示上一层。假设你在 `notes` 里面，写 `hello.py` 表示在 notes 里面找。写 `../hello.py` 才会先退一层。路径有空格时，把整个路径放进一对英文引号里。

## 一个文件为什么可以有好几种写法

文件在电脑上的位置不变，描述它的方式可以变。**绝对路径**给出从磁盘根目录开始的完整位置。**相对路径**只说从当前目录出发怎么走。

假设文件放在 `D:\weekend-lab\hello.py`。当终端位于 `D:\weekend-lab`，写 `hello.py` 就够了。进入 notes 后，`hello.py` 指的是 notes 里面的另一个位置。要找原件，加上 `../` 先回到上一层。编辑器里当前打开的文件和终端所在的位置可以不同。

**两个终端都能看到同一个编辑器，为什么只有一个找得到文件？**

每个终端各自记住自己的当前目录。在两个终端分别查看当前位置，再对照文件路径。切换其中一个终端的目录，不会自动切换另一个。

## 环境变量、进程和退出状态

```python
import os
import sys

print(sys.executable)
print(os.getpid())
print(os.getenv("COURSE_MODE", "practice"))
```

在 PowerShell 里运行 `$env:COURSE_MODE = "demo"`，其他两种 Shell 运行 `export COURSE_MODE=demo`。再启动此脚本，第三行会改成 demo。环境变量由父进程传给新启动的子进程，已经运行的程序通常看不到后来改的值。

进程结束时通常用退出码 0 表示成功。PowerShell 用 `$LASTEXITCODE` 查看上一个外部程序的退出码，bash 和 zsh 用 `$?`。在前台运行的本地开发服务通常能用 Ctrl+C 中断。

## 地址和端口

127.0.0.1 表示本机回环地址，端口号用于将连接送往对应的服务。一个开发服务占用 8000 端口后，另一个程序再绑定同一地址与端口通常会失败。先确认是自己哪一个服务还在运行，或另选端口。

## 练习

在两个不同目录中分别运行同一个脚本，比较 `Path.cwd()`、`Path(__file__).resolve()` 和 `os.getpid()` 的结果。

<details>
<summary>参考解答</summary>

导入 pathlib 中的 Path 和 os 后分别打印这三个值。当前目录不同，脚本的绝对路径相同。两次是独立的进程，进程号通常不同，系统也可能回收复用编号。

</details>
