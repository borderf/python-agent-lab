# 第 30 课　虚拟环境、依赖管理和自动测试

第三方库可以由包管理工具安装。不同项目可能要求同一个包的不同版本。虚拟环境为一个项目提供独立的 Python 解释器入口和安装目录。

## 安装随书环境

打开本书仓库根目录，也就是同时能看到 `README.md`、`requirements.txt`、`examples` 与 `weekend` 的那层。与个人练习文件夹分开。首次安装需要联网。下面两组命令按系统选择一组。已有可用环境时可以跳过创建。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
```

后面运行仓库示例时，把 python 换成上面那条环境解释器路径。`python -m pip` 使用和该命令同一套解释器。`python -m pip show fastapi` 能看到安装路径。requirements.txt 列出直接依赖，pip 还会安装它们需要的其他库。请勿把 .venv 直接复制给另一台电脑。

## 模块、包与测试

包含多个模块的目录可以组成包。`python -m examples.learn` 按模块名运行 examples 包中的 learn.py。给模块写测试时，能导入函数而不启动主程序尤其重要。

在练习目录新建 `test_bounds.py`，输入以下完整内容。

```python
import unittest

def page_count(n, size=12):
    if n < 0 or size <= 0:
        raise ValueError("参数超出范围")
    return (n + size - 1) // size

class PagesTest(unittest.TestCase):
    def test_edges(self):
        for n, expected in [(0, 0), (12, 1), (13, 2)]:
            self.assertEqual(page_count(n), expected)

    def test_bad_size(self):
        with self.assertRaises(ValueError):
            page_count(3, 0)
```

进入文件所在目录运行 `python -m unittest test_bounds -v`。测试工具查找 TestCase 子类以及名字以 test 开头的方法。这里应显示两项通过。将公式中的 -1 暂时去掉再运行，观察哪个边界先失败。

## 练习

为 5 条记录、每页 2 条写一条测试。怎样确认程序真的用了调用者传入的 size？

<details>
<summary>参考解答</summary>

在 test_edges 中追加 `self.assertEqual(page_count(5, 2), 3)`。若函数始终用 12 做除数，原来的三组数据都可能通过，这一组就能暴露错误。

</details>
