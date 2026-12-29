# 06 Python 语法基础

> Python 与工程化　·　主课　·　本课焦点：写出第一个问题过滤器　·　含验收约 2.5 小时

## 引子 · 空行里有三个空格，算一条制度吗？

先拿 `[' VPN ', '   ', '邮箱']` 当作文件里的三行。人眼只看到两条记录，程序却能数出三个字符串。我们要找出在哪一步作决定。

**学到什么程度**　能预测类型转换、分支和循环结果。浮点数先理解误差来自哪一步。

**本课主线**　这一课看上去是十几种语法，其实只有一条主线：程序从外部拿到的是文本（input 返回字符串），先把它转成合适的值（数字或字符串），再用运算符和字符串方法加工，最后用分支和循环决定下一步做什么。变量只是给中间这些值起名字的便利贴。

## 第 1 步 · 让看不见的字符显形

**第一次写代码**　把一段示例保存成 `demo.py`，在它所在的目录运行 `python demo.py`。示例里的 `python3` 在激活的 Windows 虚拟环境中用 `python` 即可。下面先练输入、分支和循环，暂时用不到数据库、模型或异步。

```python
raw = "   "
print(raw)
print(repr(raw))
print(len(raw))
```
第一行输出看起来是空白。第二行把引号显示出来，夹在里面的空格终于看得见了。第三行给出 3。`raw` 是给这段文本起的名字，`len` 数的是字符。试把三个空格删掉再运行一次，哪一行最容易看出区别？

### 变量与赋值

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

#### 命名规则
- 只能用字母、数字、下划线，不能用数字开头：`name1` ✅，`1name` ❌
- 不能用 Python 保留字：`if`、`for`、`class`…
- 推荐 **小写蛇形**：`user_name`，而不是 `userName`

### 机制串讲 · 变量名不是盒子，而是标签

给 `x` 赋值 10，再执行 `y = x`，两个名字都指向同一个整数。执行 `y = 20` 只会改变 y 指向哪里。把 y 换成前面的 `age`，x 换成 `previous`，就能解释为什么其中一个值变了，另一个还保留原值。

试着预测 `a = [1]`、`b = a`、`b.append(2)` 执行后 a 的内容。这里没有给 b 重新赋值，`append` 直接往共享列表末尾加了一项，因而从 a 也能读到 `[1, 2]`。下一课会用这个区别解释为什么修改草稿会影响原稿。

<details>
<summary>按需展开 · 第一个程序：Hello, World</summary>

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


**动手练习 1.1**

在终端里依次打印你的名字、年龄、喜欢的颜色（每个一行）。

**👀 参考答案**

```python
print("张三")
print("18")
print("蓝色")
```
**解析**：每个 `print` 自动换行，所以三句会输出三行。

</details>

<details>
<summary>按需展开 · Python 是什么？为什么是它？</summary>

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

</details>

## 第 2 步 · 清洗后再判断，为什么顺序不能反过来

先认识分支。`if` 后面的条件成立就执行下方缩进的代码，否则执行 `else` 下面的代码。字符串用作条件时，只有长度为零才算假。先在纸上写出清洗前后的长度，再预测会打印哪个词。
```python
raw = "   "
line = raw.strip()
print(repr(raw), repr(line))
if line:
    print("保留")
else:
    print("跳过")
```
把 `if line` 临时改成 `if raw`。两个判断用的都是同一份输入，为什么走了相反的分支？

### 案例推演 · 先预测结果，再看演示

用 `bool` 可以直接看到判断结果。`bool('   ')` 为真，因为长度是 3。执行 `line = raw.strip()` 后，`line` 才变成空串。所以这一行会从“保留”变成“跳过”。换成字符串 `'0'` 再想一遍，它也有内容，不能跟数字零混在一起。

### 把清洗结果放回一行可读的文字
```python
line = " VPN 申请 ".strip()
print(line[0], line[:3])
print(f"保留了 {len(line)} 个字符")
```
第一行得到 V 和 VPN。方括号里单独写 0 取第一个字符，`[:3]` 从开头一直取到下标 3 之前。第二行显示 6 个字符，包括中间的空格。引号前的 f 让程序先计算花括号内的表达式，再把结果放回文字。下面可以展开查看拼接、切片与替换的其他写法。

## 第 3 步 · 一行会判断了，三行怎么办

方括号把三段文字按顺序放进列表。`for raw in ...` 每次把下一段文字交给 `raw`，再执行一遍缩进的部分。`kept` 放在循环外面，负责把上一次的计数带到下一轮。
```python
kept = 0
for raw in [" VPN ", "   ", "邮箱"]:
    line = raw.strip()
    if line:
        kept = kept + 1
    print(repr(raw), kept)
```
先用手指沿缩进走。每轮都会执行打印，只有通过判断的行才会使计数增加，所以右栏依次为 1、1、2。把 `kept = 0` 挪到循环里的第一行，最后只剩 1。原因是第二轮开始前，第一轮的结果已经被清零。

### 循环：while 与 for

#### while

`while` 每轮先判断 `n <= 5`，为真才进循环体，所以打印 1 到 5。`n += 1` 每轮把 n 加 1，它和 `print(n)` 必须保持同样的 4 空格缩进。新手最常犯两个错：漏写 `n += 1` 导致条件永远为真，终端疯狂刷屏（按 Ctrl+C 强停）；或者把 `n += 1` 顶格写到循环外，循环照样停不下来。

```python
n = 1
while n <= 5:
    print(n)
    n += 1   # 千万别忘！否则死循环
```

#### for + range

`range` 生成的是惰性序列对象（不会一次把所有数字装进内存），规则是“含头不含尾”：`range(5)` 是 0 到 4，`range(1, 6)` 才是 1 到 5。第三个参数是步长，`range(0, 10, 2)` 每次跳 2 得到 0、2、4、6、8。用负步长时起点必须大于终点（如 `range(5, 0, -1)`），方向反了得到的是空序列。

```python
for i in range(5):       # 0,1,2,3,4
    print(i)

for i in range(1, 6):    # 1,2,3,4,5
    print(i)

for i in range(0, 10, 2):# 0,2,4,6,8  步长 2
    print(i)
```

#### break / continue
```python
for i in range(10):
    if i == 3:
        continue   # 跳过本次
    if i == 7:
        break      # 直接退出
    print(i)
# 输出 0 1 2 4 5 6
```

<details>
<summary>按需展开 · 运算符大全</summary>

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


**动手练习 5.1**

计算 `(15 + 27) * 3` 除以 7 的余数和商，分别打印出来。

**答案**

```python
total = (15 + 27) * 3   # 126
print(total // 7)       # 18  商
print(total % 7)        # 0   余数
```

</details>

### 实战 1：BMI 计算器

`input()` 读来的永远是字符串，必须先用 `float()` 转小数，否则 `height ** 2` 会报 TypeError。分支从上往下匹配、命中第一个真分支就停，所以 BMI 恰好 18.5 时 `bmi < 18.5` 为假，落进 `bmi < 24` 判为“正常”。最后 `{bmi:.2f}` 里的 `.2f` 表示保留两位小数输出，比如 `22.86`。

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

### 实战 2：猜数字游戏

`random.randint(1, 100)` 和 `range` 不同，它是首尾都包含的，确实可能随机出 100。外层 `while True:` 是无限循环，只有猜中时进 `else` 执行 `break` 才退出。注意 `count += 1` 放在三个分支判断之前，所以最后一次猜对也会被计数；若误放到 `else` 里，总次数就会少算 1 次。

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

### 实战 3：九九乘法表

内层 `range(1, i + 1)` 的终点跟着外层 `i` 变化：`i=1` 时内层只跑 1 次，`i=5` 时跑 5 次，所以输出是三角形而不是正方形。`print(..., end="\t")` 把默认换行换成制表符让同一行继续排；内层循环结束后那行无缩进的 `print()` 专门负责换到下一行。

```python
for i in range(1, 10):
    for j in range(1, i + 1):
        print(f"{j}×{i}={i*j}", end="\t")
    print()  # 换行
```

## 第 4 步 · 当内容看起来像数字

现在读到的是 `"0"`。作为制度编号，它是一段有效文字。若它表示“剩余次数”，就需要先确认非空，再按数字处理。比较 `print(bool("0"), bool(int("0")))`，两次判断针对的值分别是什么？

### 六大基本类型

| 类型 | 例子 | 含义 |
|------|------|------|
| `int` 整数 | `42`、`-7` | 没有小数点的数 |
| `float` 浮点数 | `3.14`、`-0.5` | 带小数点的数 |
| `str` 字符串 | `"你好"` | 一段文字 |
| `bool` 布尔 | `True`、`False` | 真 / 假（首字母大写！） |
| `NoneType` | `None` | "什么都没有"的占位符 |
| `bytes` 字节 | `b"abc"` | 计算机里最原始的二进制数据 |

看输出里 None 和 bytes 这两项，`None` 的类型名是 `NoneType`，带 `b` 前缀的 `b"hello"` 是字节串 `bytes`（网络和二进制文件用），不是普通文本 str。还有两个反直觉细节：`bool` 其实是 `int` 的子类，`True + 1` 会算出 2，所以检查整数时当心混入布尔值；判断空值推荐写 `x is None` 而不是 `x == None`。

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

### input() 与类型转换 ⌨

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

现在看分数分级的例子。`input` 先读入文字，`int` 再把它转成整数，`elif` 只在上一个条件不成立时才做下一次比较。用 90、89、80 分别走一遍。

### 分支：if / elif / else

`if / elif` 从上往下判断，命中第一个为真的条件后执行并直接跳过后面所有分支。顺序乱了就出错：如果把 `score >= 60` 写到第一行，考 95 分也会在第一个分支被判成 C，`>= 90` 那行永远轮不到。末尾三元表达式 `A if 条件 else B` 只适合做简单二选一赋值，别塞复杂多行逻辑。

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

连整数和小数也有不同的表示方式。若下一列是计时结果，直接比较两个小数还会遇到另一个问题。

### 字符串：最常用的数据

#### 创建与拼接

单双引号在 Python 里完全等价，字符串里含另一种引号时换着用最省事。关键是字符串不可变：`s1 + ", " + s2` 是新建了一个字符串再打印，并没有改动 `s1` 本身；如果在循环里对长文本反复 `+` 会不断创建新对象，量大时改用 `"".join(parts)`。`"ha" * 3` 是把 `ha` 重复 3 次，输出 `hahahaha`（共 6 个字符）。

```python
s1 = "Hello"
s2 = '世界'        # 单双引号都行
s3 = """支持
多行"""             # 三引号 = 多行字符串

print(s1 + ", " + s2)        # 拼接
print("ha" * 3)              # ha 重复 3 次 → hahahaha
```

#### 切片（像切面包片）

切片 `[起点:终点]` 是“左闭右开”：取起点不取终点，所以 `s[0:3]` 是 `Pyt`。负数下标从尾巴倒数，`-1` 是最后一个字符 `n`；`s[::-1]` 第三个位置是步长，`-1` 表示倒着走得到 `nohtyP`。切片越界宽容（`s[0:99]` 不报错只给到末尾），但直接下标 `s[99]` 会抛 IndexError。

```python
s = "Python"
print(s[0])     # P  第一个字符（下标从 0 开始！）
print(s[-1])    # n  最后一个
print(s[0:3])   # Pyt 取 0、1、2，不含 3
print(s[2:])    # thon 从 2 到结尾
print(s[::-1])  # nohtyP 反转
```

#### f-string 格式化（强烈推荐）
```python
name = "小明"
score = 95.5
print(f"{name} 这次考了 {score} 分，{'及格' if score >= 60 else '不及格'}")
```
**运行结果**：`小明 这次考了 95.5 分，及格`

<details>
<summary>速查手册：10 个常用方法 · 用到再查，不必背</summary>

**10 个常用方法**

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

</details>

### 机制串讲 · 字符串不可变，以及为什么 input 返回字符串

对比 `raw.strip()` 和 `raw = raw.strip()`。前者返回处理结果，原来的文字保持不变。后者还让 raw 指向了返回值。即使这次没有空格可删、结果和原文完全一样，这条规则也成立。

键盘输入 `007` 时，程序并不知道你想录入工号还是数量。`input()` 先保留文字 `'007'`，工号可以直接使用，数量才需要用 `int` 转成 7。一旦只保留 7，就无法知道原来有几个前导零了。

### 原理推演 · 为什么显示为 0.1，计算后却有尾差？

十进制 1/3 写成有限小数会有舍入，二进制表示 1/10 也会遇到同一问题。试 `format(0.1, '.17f')`，再看 `0.1 + 0.2 == 0.3`。测量值可以按业务容差用 `math.isclose` 比较。精确记账可以用整数分，或从原始十进制字符串构造 Decimal。把已有浮点数再转成 Decimal 会连之前的误差一起保留。

最后把输入换成 `["0", "  ", " 0 "]`。按有效行计数应为 2。如果改问“有几个不同编号”，计数器已经记不住见过谁了。下一课会用集合记录出现过的编号，也会解释多份记录如何意外共用同一份数据。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 常见错误集合（用到再查）</summary>

| 错误信息 | 原因 | 解决 |
|---------|------|------|
| `IndentationError` | 缩进不一致 | 全部用 4 个空格 |
| `NameError: x is not defined` | 用了没定义的变量 | 先 `x = ...` 再用 |
| `TypeError: can't add str and int` | 类型不匹配 | 用 `int()` / `str()` 转 |
| `ValueError: invalid literal for int()` | `int("abc")` | 检查输入是否是数字 |
| 死循环 | while 里忘了 `n += 1` | 加上更新语句 |

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 本课目标：从 "看不懂代码" 到 "能写出 BMI 计算器、猜数字游戏、九九乘法表"。
> 你会反复地：**敲代码 → 报错 → 看报错 → 改 → 跑通**。这就是写程序最真实的样子。

**延伸阅读**

- 官方教程：https://docs.python.org/zh-cn/3/tutorial/
- PEP 8 代码风格：https://peps.python.org/pep-0008/
- 在线练手：https://www.codewars.com/

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 赋值不是复制，== 也不是 is**

预测 `a = [1, 2]; b = a; b.append(3); print(a)` 的输出，并说明 `is` 与 `==` 的区别。

**自测 2 · 为什么 0.1 + 0.2 不等于 0.3**

解释为什么金额要用整数分或 Decimal，以及 `round(2.675, 2)` 为什么不等于 2.68。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 赋值不是复制，== 也不是 is**

- 直觉：`a = b` 是给同一个对象再贴一个名字；`==` 比较值，`is` 比较是不是同一个对象。
- 卡点：小整数和短字符串有缓存，`is` 偶尔"看起来对"，换成大整数或长字符串就翻车。

**2. 为什么 0.1 + 0.2 不等于 0.3**

- 直觉：计算机用二进制小数存数，0.1 和 0.2 都只能存成近似值，相加后误差显现。
- 卡点：拿 `==` 比较浮点数；金额计算用浮点。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 变量是**对象引用**而非值盒子：`a = [1]; b = a` 后两者指向同一列表，改 `b` 会改 `a`；不可变对象（int/str/tuple）重新赋值只是让变量指向新对象。
- `is` 比较身份（是否为同一对象）、`==` 比较值；小整数/短字符串驻留让 `is` 偶尔“看起来对”，但绝不能用来比较值相等。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**本课检查清单**

- [ ] 能解释什么是变量、什么是类型
- [ ] 看到 `int`、`float`、`str`、`bool` 能立刻举例
- [ ] 会写 if / elif / else
- [ ] 能用 while 和 for 写循环
- [ ] 独立完成 BMI、猜数字、乘法表 三个程序
- [ ] 知道 `=` 与 `==` 的区别
- [ ] 保持同一代码块缩进一致，按惯例每级使用 4 个空格

</details>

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
