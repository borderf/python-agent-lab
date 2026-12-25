# 06 Python 语法基础

> Python 与工程化　·　主课　·　本课焦点：写出第一个问题过滤器

**建议节奏**：约 2 小时（含本课验收与原理复盘）。「工程实践 / 核心进阶」是主线要求掌握的实践与进阶知识，不要当作可选项跳过；「加练 / 选做实战」与折叠的「补充阅读 / 原课自测清单 / 阶段小结存档」可留到第二轮。

**第一次写代码**　把一段示例保存成 `demo.py`，在它所在的目录运行 `python demo.py`。示例里的 `python3` 在激活的 Windows 虚拟环境中用 `python` 即可。下面先练输入、分支和循环，暂时用不到数据库、模型或异步。

> 本课目标：从 "看不懂代码" 到 "能写出 BMI 计算器、猜数字游戏、九九乘法表"。
> 你会反复地：**敲代码 → 报错 → 看报错 → 改 → 跑通**。这就是写程序最真实的样子。

## 1. Python 是什么？为什么是它？🤔

**类比**：如果说编程语言是"工具"，那么：

- **C++** 像一台手动挡的跑车 — 速度快，但你得自己换挡、自己润滑（管理内存）。
- **JavaScript** 像一台浏览器里的电动车 — 上路方便，但只在浏览器里跑得最舒服。
- **Python** 像一台自动挡 SUV — 启动快、能拉货（数据分析）、能爬山（AI / 后端 / 脚本），还自带导航（丰富的标准库）。

| 语言 | 学习曲线 | 速度 | 主要场景 |
|------|---------|------|---------|
| Python | 平 | 慢 | AI、脚本、后端、数据 |
| JavaScript | 中 | 中 | 浏览器、网页、Node 服务 |
| C++ | 陡 | 极快 | 游戏引擎、操作系统、嵌入式 |

> 💡 **划重点**：Python 是 "**胶水语言**" — 它的强项不是单打独斗最快，而是把别人的工具（C 库、AI 模型、数据库）粘在一起。

## 2. 第一个程序：Hello, World 👋

打开终端，输入 `python3` 进入交互式环境，然后敲：

```python
print("Hello, World!")  # print 是"打印"的意思，把括号里的东西显示到屏幕
```

**运行结果**：
```
Hello, World!
```

**逐行拆解**：
- `print(...)` — 函数（就像微波炉，丢进去食材，出来熟食）。这里"丢进去"的是一段文字，"出来"的是屏幕上的字。
- `"Hello, World!"` — **字符串**，两边的双引号告诉 Python "这是一段文字，不是代码"。单引号 `'...'` 也行。
- `#` 之后的内容是 **注释**，Python 会忽略它，注释是写给"未来的你"看的。

### 🎯 动手练习 1.1
在终端里依次打印你的名字、年龄、喜欢的颜色（每个一行）。

<details>
<summary>👀 参考答案</summary>

```python
print("张三")
print("18")
print("蓝色")
```
**解析**：每个 `print` 自动换行，所以三句会输出三行。
</details>

## 3. 变量与赋值

先算出等号右边的值，再让左边的名字指向它。下面的 `age` 会先后指向两个不同的整数。

```python
name = "李雷"      # 让 name 指向字符串“李雷”
age = 18           # 让 age 指向整数 18
age = age + 1      # 先计算 18 + 1，再把 age 绑定到结果 19
print(name, age)   # 打印两个名字当前指向的值
```

**运行结果**：
```
李雷 19
```

> 💡 **划重点**：`=` 用来赋值，`==` 用来比较值。在加一之前插入 `previous = age`，最后打印 `previous`。它仍然指向 18。

### 命名规则
- 只能用字母、数字、下划线，不能用数字开头：`name1` ✅，`1name` ❌
- 不能用 Python 保留字：`if`、`for`、`class`…
- 推荐 **小写蛇形**：`user_name`，而不是 `userName`

## 4. 六大基本类型 🧱

| 类型 | 例子 | 含义 |
|------|------|------|
| `int` 整数 | `42`、`-7` | 没有小数点的数 |
| `float` 浮点数 | `3.14`、`-0.5` | 带小数点的数 |
| `str` 字符串 | `"你好"` | 一段文字 |
| `bool` 布尔 | `True`、`False` | 真 / 假（首字母大写！） |
| `NoneType` | `None` | "什么都没有"的占位符 |
| `bytes` 字节 | `b"abc"` | 计算机里最原始的二进制数据 |

```python
a = 42                  # int
b = 3.14                # float
c = "Python"            # str
d = True                # bool
e = None                # 没有值
f = b"hello"            # 字节串

print(type(a), type(b), type(c), type(d), type(e), type(f))
```

**运行结果**：
```
<class 'int'> <class 'float'> <class 'str'> <class 'bool'> <class 'NoneType'> <class 'bytes'>
```

> 💡 `type(x)` 用来查 x 是什么类型 — 它是程序员的"显微镜"。

## 5. 运算符大全 ➕➖✖️➗

```python
# 算术运算
print(7 + 3)    # 10
print(7 - 3)    # 4
print(7 * 3)    # 21
print(7 / 3)    # 2.333...   /  是普通除法，结果是 float
print(7 // 3)   # 2          // 向下取整，例如 -7 // 3 得到 -3
print(7 % 3)    # 1          %  是取余数
print(2 ** 10)  # 1024       ** 是幂运算

# 比较运算（结果一定是 bool）
print(3 > 2)    # True
print(3 == 3)   # True
print(3 != 4)   # True

# 逻辑运算
print(True and False)  # False  — 都真才真
print(True or False)   # True   — 一真就真
print(not True)        # False  — 取反

# 赋值简写
x = 10
x += 5   # 等价 x = x + 5
x *= 2   # 等价 x = x * 2
print(x) # 30

# 位运算（高级，先了解）
print(5 & 3)  # 1   按位与
print(5 | 3)  # 7   按位或
print(5 ^ 3)  # 6   异或
```

### 🎯 动手练习 5.1
计算 `(15 + 27) * 3` 除以 7 的余数和商，分别打印出来。

<details>
<summary>答案</summary>

```python
total = (15 + 27) * 3   # 126
print(total // 7)       # 18  商
print(total % 7)        # 0   余数
```
</details>

## 6. 字符串：最常用的数据 🔤

### 6.1 创建与拼接
```python
s1 = "Hello"
s2 = '世界'        # 单双引号都行
s3 = """支持
多行"""             # 三引号 = 多行字符串

print(s1 + ", " + s2)        # 拼接
print("ha" * 3)              # haha 重复 3 次 → hahahaha
```

### 6.2 切片（像切面包片）🍞
```python
s = "Python"
print(s[0])     # P  第一个字符（下标从 0 开始！）
print(s[-1])    # n  最后一个
print(s[0:3])   # Pyt 取 0、1、2，不含 3
print(s[2:])    # thon 从 2 到结尾
print(s[::-1])  # nohtyP 反转
```

### 6.3 f-string 格式化（强烈推荐）⭐
```python
name = "小明"
score = 95.5
print(f"{name} 这次考了 {score} 分，{'及格' if score >= 60 else '不及格'}")
```
**运行结果**：`小明 这次考了 95.5 分，及格`

### 6.4 10 个常用方法
```python
s = "  Hello Python  "
print(s.strip())          # 'Hello Python'  去首尾空格
print(s.lower())          # 全小写
print(s.upper())          # 全大写
print(s.replace("o","0")) # 替换
print(s.split())          # ['Hello', 'Python']  按空格分割
print("-".join(["a","b","c"]))  # a-b-c  用 - 连接
print("Python".startswith("Py"))# True
print("Python".endswith("on"))  # True
print("Python".find("th"))      # 2  找不到返回 -1
print(len("Python"))            # 6  长度
```

## 7. input() 与类型转换 ⌨️

```python
name = input("请输入姓名：")    # 程序停下来等你打字 + 回车
age = input("请输入年龄：")    # 注意：input 拿到的永远是 str！

print(type(age))               # <class 'str'>
age = int(age)                 # 显式转 int
print(f"明年你 {age + 1} 岁")
```

| 转换函数 | 用途 |
|---------|------|
| `int(x)` | 转整数 |
| `float(x)` | 转浮点 |
| `str(x)` | 转字符串 |
| `bool(x)` | 转布尔（0 / 空 → False） |

> 💡 **隐式转换**：`1 + 2.0` Python 自动把 1 升级成 `1.0`。
> **显式转换**：`int("3")` 你主动告诉 Python 要换。

## 8. 分支：if / elif / else 🚦

```python
score = int(input("分数："))
if score >= 90:
    print("A")
elif score >= 80:
    print("B")
elif score >= 60:
    print("C")
else:
    print("不及格")

# 三元表达式
result = "及格" if score >= 60 else "不及格"
print(result)
```

> 💡 Python 用**缩进**（4 个空格）表示代码块，不像 C/Java 用 `{}`。**缩进错了就报错**。

## 9. 循环：while 与 for 🔁

### 9.1 while
```python
n = 1
while n <= 5:
    print(n)
    n += 1   # 千万别忘！否则死循环
```

### 9.2 for + range
```python
for i in range(5):       # 0,1,2,3,4
    print(i)

for i in range(1, 6):    # 1,2,3,4,5
    print(i)

for i in range(0, 10, 2):# 0,2,4,6,8  步长 2
    print(i)
```

### 9.3 break / continue
```python
for i in range(10):
    if i == 3:
        continue   # 跳过本次
    if i == 7:
        break      # 直接退出
    print(i)
# 输出 0 1 2 4 5 6
```

## 10. 实战 1：BMI 计算器 🏃

```python
height = float(input("身高（米）："))
weight = float(input("体重（千克）："))
bmi = weight / (height ** 2)

if bmi < 18.5:
    level = "偏瘦"
elif bmi < 24:
    level = "正常"
elif bmi < 28:
    level = "超重"
else:
    level = "肥胖"

print(f"你的 BMI 是 {bmi:.2f}，属于 {level}")
```

## 11. 实战 2：猜数字游戏 🎲

```python
import random
target = random.randint(1, 100)
count = 0
while True:
    guess = int(input("猜 1-100："))
    count += 1
    if guess < target:
        print("小了")
    elif guess > target:
        print("大了")
    else:
        print(f"猜对了！用了 {count} 次")
        break
```

## 12. 实战 3：九九乘法表 ✖️

```python
for i in range(1, 10):
    for j in range(1, i + 1):
        print(f"{j}×{i}={i*j}", end="\t")
    print()  # 换行
```

<details>
<summary>原课自测清单（选做）</summary>

- [ ] 能解释什么是变量、什么是类型
- [ ] 看到 `int`、`float`、`str`、`bool` 能立刻举例
- [ ] 会写 if / elif / else
- [ ] 能用 while 和 for 写循环
- [ ] 独立完成 BMI、猜数字、乘法表 三个程序
- [ ] 知道 `=` 与 `==` 的区别
- [ ] 保持同一代码块缩进一致，按惯例每级使用 4 个空格

</details>

## 🐛 常见错误集合

| 错误信息 | 原因 | 解决 |
|---------|------|------|
| `IndentationError` | 缩进不一致 | 全部用 4 个空格 |
| `NameError: x is not defined` | 用了没定义的变量 | 先 `x = ...` 再用 |
| `TypeError: can't add str and int` | 类型不匹配 | 用 `int()` / `str()` 转 |
| `ValueError: invalid literal for int()` | `int("abc")` | 检查输入是否是数字 |
| 死循环 | while 里忘了 `n += 1` | 加上更新语句 |

<details>
<summary>补充阅读（选做）</summary>

- 官方教程：https://docs.python.org/zh-cn/3/tutorial/
- PEP 8 代码风格：https://peps.python.org/pep-0008/
- 在线练手：https://www.codewars.com/

</details>

## 要点复盘

- 变量是**对象引用**而非值盒子：`a = [1]; b = a` 后两者指向同一列表，改 `b` 会改 `a`；不可变对象（int/str/tuple）重新赋值只是让变量指向新对象。
- `is` 比较身份（是否为同一对象）、`==` 比较值；小整数/短字符串驻留让 `is` 偶尔“看起来对”，但绝不能用来比较值相等。

## 本课验收

遍历 `['VPN', '   ', '邮箱']`，先去首尾空白，再用分支计数。预期 2 条有效、1 条无效。去掉 `strip()` 后重跑，解释多出来的那一条。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

`strip()` 负责去掉首尾空白，判断放在清洗之后：纯空格字符串会被判为无效。

```python
words = ['VPN', '   ', '邮箱']
valid = invalid = 0
for w in words:
    if w.strip():
        valid += 1
    else:
        invalid += 1
assert (valid, invalid) == (2, 1)
print(valid, invalid)  # 2 1
```

去掉 `strip()` 改成 `if w:` 后，非空字符串 `'   '` 在 Python 里为真，会得到 `3 0`——多出的那一条就是纯空格。真实导入文档时，永远先归一化字符串再做业务过滤。

</details>

---

原作者 Karovia · [W01-语法基础](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/01-Python-%E4%BB%8E%E9%9B%B6%E5%88%B0%E6%BA%90%E7%A0%81/W01-%E8%AF%AD%E6%B3%95%E5%9F%BA%E7%A1%80.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./05-VSCode与AI辅助编程.md)　·　[主线目录](./index.md)　·　[下一课 · 07 容器、对象引用与哈希 →](./07-容器、对象引用与哈希.md)
