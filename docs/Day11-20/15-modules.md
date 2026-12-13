# 第 15 课　作用域、模块与标准库

变量的作用域决定代码里哪些位置可以使用这个名字。函数中定义的参数和局部变量一般只在这次调用中有效。

## 同名变量

```python
rate = 10

def adjust(amount):
    rate = 2
    return amount * rate

print(adjust(5), rate)  # 10 10
```

读取名字时，Python 通常先找局部，再找外层函数、模块全局和内置名字。函数中给 rate 赋值会使它成为局部名。如果先读取这个局部名再赋值，会引发 UnboundLocalError。修改外层函数的绑定可以用 nonlocal，修改模块级绑定可以用 global。初学时，优先通过参数和返回值传递结果。

## 自定义模块

新建 `number_tools.py`，写入一个判断素数的函数。模块名一般取不含后缀的文件名。不要把自己的模块命名为 math.py。

```python
from math import isqrt

def is_prime(n):
    if n < 2:
        return False
    for d in range(2, isqrt(n) + 1):
        if n % d == 0:
            return False
    return True

if __name__ == "__main__":
    print(is_prime(49))
```

同目录创建 `demo.py`。

```python
import number_tools as tools

print([n for n in range(10) if tools.is_prime(n)])  # [2, 3, 5, 7]
```

直接运行第一个文件时它的 `__name__` 为 `"__main__"`。被 demo 导入时，顶层定义仍会执行，末尾的演示却会跳过。在同一解释器进程里再次正常导入同名模块，通常会复用已经加载的对象。

## 常用标准库

```python
from collections import Counter
from datetime import date, timedelta
from statistics import median

print(Counter("banana").most_common(1))       # [('a', 3)]
print(date(2024, 2, 28) + timedelta(days=1))  # 2024-02-29
print(median([8, 3, 2, 7]))                   # 5.0
```

## 如何找到模块

执行 `import number_tools` 时，解释器先检查已经载入的模块，再尝试按导入规则寻找模块。下面的例子适合放进 demo.py 末尾，确认实际使用的解释器和文件。

```python
import sys
import number_tools

print(sys.executable)
print(number_tools.__file__)
print(sys.path[0])
```

用 `python demo.py` 运行时，第三行通常指向 demo.py 所在的目录。如果本来要用标准库 random，却在同目录写了一个 random.py，那么 import 有可能导入自己的文件。遇到“模块没有这个属性”时，先打印模块路径，再检查函数拼写。改名后需要重新启动已经导入旧文件的交互环境。

## 三种常见的导入方式

| 写法 | 求 81 的整数平方根 | 名字来自哪里 |
| --- | --- | --- |
| `import math` | `math.isqrt(81)` | 模块属性 |
| `import math as m` | `m.isqrt(81)` | 当前文件给模块起的别名 |
| `from math import isqrt` | `isqrt(81)` | 当前文件直接使用函数名 |

三种方式都得到 9。导入某个名字后再定义同名函数会覆盖当前文件里这个名字的绑定。多个模块具有同名函数时，用模块名区分更清楚。

## 练习

在模块中新增 `primes_until(limit)`，包含上界。导入后检查 1、2 和 11 三个边界。

<details>
<summary>参考解答</summary>

函数体可以写 `return [n for n in range(2, limit + 1) if is_prime(n)]`。结果分别为 `[]`、`[2]`、`[2, 3, 5, 7, 11]`。把调用留在 demo 中，避免导入时就读输入。

</details>
