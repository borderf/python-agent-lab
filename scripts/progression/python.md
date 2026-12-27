# 00.00
## 让一个看似会答的助手露出问题
手边只放一句资料。**在服务门户申请 VPN，需直属主管审批。** 写下三个问题的答案，分别问入口、审批人、费用上限。每写一句，就在原文中划出依据。

前两次能划出词，第三次划不出。假如答“上限为零”，相当于把资料里的空白当成了公司的明确规定。现在你有了一条能抓住错误的测试。
## 修好一个答案，为什么还要再问两遍
@case
@3
把费用问题改成“主管批了就能退钱吗”。若程序只在遇到“报销”两个字时拒答，新句子就会暴露它靠什么做决定。
## 怎样把这次发现留到明天
@depth
@guide
@7
合上本页，请同事只看你的记录复述错误。如果他还要追问“当时库里有什么资料”，就把那句原文补回记录。

# 00.01
## 先确认是哪一个 Python 在回答
把终端想成启动程序的入口。你键入 `python`，系统会找一个可执行文件来跑。编辑器的运行按钮也能自己选一个。先在两个窗口做同一件事。

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -m pip --version
```

第一行告诉你版本，第二行给出具体文件，第三行显示这个解释器使用的 pip。两个窗口都显示 3.12，第二行仍可能一条在项目里，一条在系统目录。若第一行都找不到命令，先按本机系统安装，再回来做这三个检查。
@more 2 3 4 5
## 把工具和依赖放进同一个环境
@guide
激活改变当前终端查找命令的顺序。关掉它，磁盘上的环境还在。新窗口没有沿用上次的选择，这就解释了为什么昨天能运行。
@depth
## 重开终端，故意省掉一次激活
@case
现在用项目环境给出一个能核对的证据。运行 `python -c "import fastapi; print(fastapi.__file__)"`，观察包的位置。若解释器正确却只找不到 `examples`，先确认当前目录里是否真的有这个文件夹。
@7

# 00.03
## 先把路径还原成一个确定的位置
在练习文件夹内打开 PowerShell。先看终端把哪个文件夹当作起点，再看这个起点下有哪些文件。第三行用引号把带空格的文件名作为一个参数传入。
```powershell
Get-Location
Get-ChildItem -File
Get-Content -LiteralPath '.\VPN 申请.txt' -TotalCount 2
```
@more 2 3
@case
## 只改起点，再找同一份文件
```powershell
Push-Location ..
try {
    Test-Path -LiteralPath '.\VPN 申请.txt'
    Test-Path -LiteralPath $p
} finally {
    Pop-Location
}
```
假设父目录没有同名文件，结果依次为 False、True。如果两次都为 True，用 `Resolve-Path` 打印两条完整路径，你可能正读着两份同名文件。
## 找到了文件，如何只取需要的数据
把 `Get-Content -LiteralPath $p` 的结果接到 `| Select-Object -First 1`。管道让下一步接收上一条命令的输出。现在把上游换成 `Get-ChildItem -File`，传下去的东西还是文字行吗？
@depth
@4
在 PowerShell 试 `Get-ChildItem -File | Select-Object Name, Length`。本课中带 `grep`、`head` 的示例供 Bash 终端使用。

# 00.02
## 让 Git 先有一个可以比较的起点
请使用独立的练习目录。先确认 Git 能运行，给练习仓库配置提交者身份，再保存一份初始文件。
@1 2
在准备存放练习的文件夹中打开 PowerShell。下方命令以全新的子目录为例，已有同名文件夹时请换一个新名字。只配置本仓库的练习身份即可。
```powershell
git init rules-practice
Set-Location rules-practice
git config user.name "Learner"
git config user.email "learner@example.invalid"
New-Item -ItemType File -Path rules.txt
git add -- rules.txt
git commit -m "建立规则文件"
git switch -c practice
```
运行 `git status --short`，没有输出就表示起点干净。下面两次编辑按引子的顺序做一遍即可。
## 把同一个文件留在三个不同的时刻
```powershell
Add-Content -LiteralPath rules.txt -Value '有资料要给出处'
git add -- rules.txt
Add-Content -LiteralPath rules.txt -Value '无资料要明确说明'
git status --short
git diff --cached -- rules.txt
git diff -- rules.txt
```
先只看状态里的两个 M。左边记暂存区相对上次提交的变化，右边记工作区相对暂存区的变化。
@case
@3
## 只交付第一条规则，第二条去哪了
在这个独立练习里运行 `git commit -m "记录引用要求"`。用 `git show HEAD:rules.txt` 读提交，再用 `Get-Content rules.txt` 读工作区。若两行都进了提交，回想一下你有没有再次执行 add。
@depth
@4
## 让别人也能看懂这次提交
现在单独提交第二条。想象审阅者只看到两次差异，他能分别给“有资料”和“没资料”写出验收问题吗？推送和拉取请求可以在本地验证通过后再做。
@more 5 6

# 00.04
## 在错误出现前暂停
在编辑器打开一个练习目录，创建 `check.py`。这里只需要知道引号内的空格也算字符。
```python
q = " VPN "
print(q.strip())
print(q == "VPN")
```
第二行打印 VPN，第三行却是 False。先别改第三行，把光标放回第二行。你想检查的是程序交给打印函数的值和它下次还会读取的值。
@more 2 4
@7
## 从一次暂停追到第一次不同
@case
在调试控制台比较 `len(q)` 和 `len(q.strip())`，分别为 5 和 3。在第二行前加入 `q = q.strip()`，重跑。现在第三行变成 True，变化发生在赋值时。
## 让新输入检验修复
若有人建议直接删除所有空格，换成 `" VPN 申请 "` 再试。两端空格应去掉，中间的空格要留下。
@depth
@10
把新的失败输入、断点处的值和预期写进提问。这样得到的修改建议也有一条可以当场验证的标准。

# 01.01
## 让看不见的字符显形
@guide
```python
raw = "   "
print(raw)
print(repr(raw))
print(len(raw))
```
第一行输出看起来是空白。第二行把引号显示出来，夹在里面的空格终于看得见了。第三行给出 3。`raw` 是给这段文本起的名字，`len` 数的是字符。试把三个空格删掉再运行一次，哪一行最容易看出区别？
@3
@more 2
## 清洗后再判断，为什么顺序不能反过来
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
@case
@6 8
## 一行会判断了，三行怎么办
```python
kept = 0
for raw in [" VPN ", "   ", "邮箱"]:
    line = raw.strip()
    if line:
        kept = kept + 1
    print(repr(raw), kept)
```
先用手指沿缩进走。每轮都会执行打印，只有通过判断的行才会使计数增加，所以右栏依次为 1、1、2。把 `kept = 0` 挪到循环里的第一行，最后只剩 1。原因是第二轮开始前，第一轮的结果已经被清零。
@9
@more 5
## 当内容看起来像数字
现在读到的是 `"0"`。作为制度编号，它是一段有效文字。若它表示“剩余次数”，就需要先确认非空，再按数字处理。比较 `print(bool("0"), bool(int("0")))`，两次判断针对的值分别是什么？
@4 7
连整数和小数也有不同的表示方式。若下一列是计时结果，直接比较两个小数还会遇到另一个问题。
@depth
最后把输入换成 `["0", "  ", " 0 "]`。按有效行计数应为 2。如果改问“有几个不同编号”，计数器已经记不住见过谁了。下一课就从这里开始。

# 01.03
## 先把一个输入变成一个可以测试的返回值
```python
def clean(raw):
    return raw.strip()

assert clean(" VPN ") == "VPN"
assert clean("   ") == ""
```
把 `return raw.strip()` 换成 `print(raw.strip())`。屏幕上仍有 VPN，第一条断言却会失败。调用方拿到的是 None，已经没有正文可以写入。改回 return 再继续。
@1
## 一份结果该还给谁
如果希望调用者提供列表来接收结果，先用 `out = []` 试一次。空列表也表示调用者明确提供了容器。接下来区分“没传”和“传了空的”。
@2
@depth
@3
@more 4 5
## 把函数交给另一个文件，为什么又弹出了输入框
将下面的代码单独保存为 `cleaner.py`。先运行 `python cleaner.py`，再在同一目录运行 `python -c "from cleaner import clean; print(clean(' VPN '))"`。
```python
def clean(raw):
    return raw.strip()

def main():
    print(clean(input("输入一行制度：")))

if __name__ == "__main__":
    main()
```
@case
@7 8
## 输入从键盘换成文件
把 `input()` 换成逐行读取。先给 `clean` 喂一行文本，再把结果装进 `{"text": ...}`。只有最外层关心文件名和编码，函数的两条断言仍然有效。
@10 11 12
如果第二份文件采用相同格式，先复用这个函数。等每份导入任务都要保留自己的失败历史时，再考虑把数据和操作放进同一个对象。

# 01.04
## 同一份操作，放到两张单上
@1
先定义一个只会记录动作的类。`Draft()` 每执行一次都会得到一个新实例。下面的断言验证了这一点，但还不能证明两份历史各自独立。
```python
class Draft:
    history = []

    def approve(self):
        self.history.append("批准")

a, b = Draft(), Draft()
assert a is not b
a.approve()
print(a.history, b.history, a.history is b.history)
```
## 两个对象不同，怎么会拿到同一个列表
先猜最后一个值。如果是 True，下一步该追踪列表在哪一行、哪个时刻创建。
@case
@2
删掉类体里的 `history = []`，在类内补上下面的方法，保留原来的 approve，再从头执行整个文件。
```python
def __init__(self):
    self.history = []
```
两份历史现在分别为 `["批准"]` 和 `[]`。再调用一次 `b.approve()`，两份列表内容相同，身份依然不同。
## 同一个方法，怎么知道这次要改谁
@depth
@3 4
把 `a.approve()` 改写为 `Draft.approve(a)`。若日志要另存到文件，可以把负责存储的对象交给草稿，让 approve 调用它。这叫组合，测试时可以换成只记次数的对象。
@more 5 6 7 8 9
## 减少样板代码时，别把共享状态带回来
@10
试着给数据类的历史字段写 `history: list[str] = field(default_factory=list)`，从 `dataclasses` 导入 `field`。每次构造才调用一次 list。继续用刚才两张草稿的测试验证它。

# 01.08
## 先证明零是在哪一步丢掉的
```python
for row in [{}, {"retries": 0}, {"retries": "0"}, {"retries": None}]:
    print(row, repr(row.get("retries") or 2), repr(row.get("retries", 2)))
```
第二行暴露了默认值的错误。改用 get 的默认参数能保住整数零，却也放过了字符串和显式的 None。现在需要一份约定来描述允许的数据。
@1 2
## 写出约定后，谁来发现错误
给函数标上 `retries: int`，然后传字符串。普通 Python 调用不会自动检查这条注解。开发时可以检查已写出的调用，但外部明天发来的 JSON 还没出现。
@6 7 8
## 在数据进门时执行一次检查
@guide
@case
@10
试着把默认值删掉，缺字段也会失败。重试次数可缺省，剩余额度必须上报。字段类型一样，缺失时的处理不同，这就是课末验收要改的条件。
## 校验完成后，把调用者的权限缩小
只需要遍历记录的函数若声明接收可写列表，它还可以追加元素。调用方能否接受这种变化？用读取和修改两个操作理解接口能承诺什么。
@5
@depth

# 01.09
## 换个位置再导入
在已经能运行配套实验的终端执行 `python -c "import examples; print(examples.__spec__)"`。换到项目外再试，分别记录能否找到、找到哪个位置。若两次都成功，也要看是否来自同一份源码。
@2
@case
## 把发现包的偶然条件改成安装步骤
在练习项目里先声明打包工具、包名和依赖，再用绑定到当前解释器的 pip 安装。开发时的可编辑安装可以直接指向源目录，交付包还要检查构建产物。
@4 3
@depth
## 安装成功后，从用户的位置做测试
先验证 `import` 不会请求输入，再从外部目录调用入口。故意漏掉一份配置文件，观察错误是在导入时还是读取配置时出现。前者检查包结构，后者检查资源是否随包分发。
@5 6 8
## 发布前做最后一次交接
@9 11
让同事只拿构建产物和说明重跑。能复现才记录版本，上传公共平台留作选做。

# 01.10
## 先把旁观者的视角固定下来
```python
import dis

def observe(append):
    x = [1]
    y = x
    if append:
        x.append(2)
    else:
        x = x + [2]
    return x, y, x is y

print(observe(True))
print(observe(False))
dis.dis(observe)
```
@case
## 在执行路径里找那次写回
先看源代码如何变成指令，再对照上面的分支。只找针对 x 的存储，跳过创建列表时两条路径共有的第一次赋值。
@1 2 3
## 对象没换，存放元素的空间够用吗
对象身份保持稳定，内部存放引用的数组仍可能搬家。用 `id(x)` 和 `x.__sizeof__()` 分别追踪它们，记录后者跳变的位置。大小变化本身无法证明数据一定搬到了另一个地址。
@5 6
@depth
## 旧对象什么时候才能释放
第二条路径已经改写 x，为什么旧列表还在？沿着 y 这条引用追下去，再考虑 y 也离开作用域时会发生什么。
@10
把结论写成三句，分别记录 Python 层能观察到的行为、这个解释器的实现、换版本需要复测的部分。
