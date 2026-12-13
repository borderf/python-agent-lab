# 第 21 课　异常处理与调试

语法错误使程序不能正常开始。异常表示运行到某一步时操作无法继续。逻辑错误则可能从头运行到尾，只是结果不对。

## 读异常信息

```text
Traceback (most recent call last):
  File "convert.py", line 2, in <module>
    n = int(raw)
ValueError: invalid literal for int() with base 10: '3.5'
```

先读最后一行的异常类型和值，再看上方文件名、行号和那行代码。上述错误说明文字可以传给 int，但其内容不能解释成十进制整数。

| 异常 | 常见原因 |
| --- | --- |
| NameError | 名字拼错或还未定义 |
| TypeError | 参数类型或数量不匹配 |
| ValueError | 类型合适，但具体值无法处理 |
| IndexError、KeyError | 位置超界、字典缺键 |
| ZeroDivisionError | 除数为 0 |
| FileNotFoundError | 指定文件不存在 |

## try、except、else 和 finally

```python
for raw in ["4", "0", "三"]:
    try:
        n = int(raw)
        result = 12 / n
    except ValueError:
        print("请用整数")
    except ZeroDivisionError:
        print("除数不能是零")
    else:
        print(result)
    finally:
        print("本轮结束")
```

第一次输出 3.0，后两次分别进入不同的 except。else 仅在 try 正常完成时执行。finally 用于正常或异常退出时都需要执行的收尾操作。捕捉范围尽量小，具体异常放在它的父类前面。

## 主动抛出异常

```python
def average(values):
    if not values:
        raise ValueError("没有样本，无法计算均值")
    return sum(values) / len(values)

try:
    print(average([]))
except ValueError as error:
    print(error)
```

函数发现输入不满足约定就抛出异常，外层决定如何报告。空样本与所有数都为零的样本有不同含义。用一个宽泛的 except 一律返回 0 会丢掉这种区别。

## 练习

为正整数写一个转换函数。用 `"2"`、`"0"`、`"a"` 测试，区分格式错误和范围错误。

<details>
<summary>参考解答</summary>

```python
def positive(raw):
    n = int(raw)
    if n <= 0:
        raise ValueError("需要大于零")
    return n
```

第一项返回 2，第二项由自定义判断发出异常，第三项由 int 发出异常。调用者可在循环中用 `except ValueError as error` 打印各自说明。

</details>
