# 04　看懂报错，用 Git 留下能退回去的版本

假设昨天的网页好好的，今天加了五处改动后按钮失灵。最有用的信息是第一处和昨天不一样的地方。我们先用一个短程序练习如何定位，再用 Git 保存能工作的版本。

## 三种失败长得不一样

在 `ticket.py` 中输入下面三行。

```python
price = 39
people = 2
print(price * people)
```

`price` 和 `people` 是给两个值起的名字。结果应为 78。接下来每次只改一处，运行，记下症状，然后恢复。

| 改动 | 看到了什么 | 发生在什么时候 |
| --- | --- | --- |
| 删去最后一个右括号 | SyntaxError | 解释器检查语法时 |
| 把最后一行的 people 写成 peple | NameError | 执行到最后一行查名字时 |
| 把星号改成加号 | 打印 41 | 运行结束，结果不符合题意 |

遇到异常报告，先从最后一行读错误种类，再向上找你的文件名和行号。行号告诉你解释器在哪里发现问题，错误可能来自更早的赋值。第三种尤其值得留意。程序可以成功执行一条错误的规则。把 `print(price, people)` 加在计算前，如果屏幕上是 39 和 2，就可以集中检查运算那一行。

## 保存文件和保存版本

先从 [Git 官网](https://git-scm.com/downloads) 安装 Git。新开终端输入 `git --version`。下面只在你自己创建的 `weekend-lab` 目录练习。确认 `ticket.py` 已经恢复为 78 元的版本。

```sh
git init
git status
git add ticket.py
git diff --cached
git commit -m "计算两人活动费用"
```

`init` 让 Git 管理当前目录。`add` 把此刻的文件内容加入暂存区，可以把它理解成你选定要保存的一组变化。`diff --cached` 让你在提交前逐行核对。`commit` 在这台电脑上创建一份可追溯的版本。若提示缺少作者信息，可以先执行 `git config user.name "Learner"` 和 `git config user.email "learner@example.com"`，再重试提交。示例身份只用于自己的练习目录。

## 做一次能看见差异的实验

把人数改为 3，保存，先不要提交。依次看三条命令。

```sh
git diff
git show HEAD:ticket.py
python ticket.py
```

差异里的减号标记旧行，加号标记新行。`HEAD` 在这里指向上次提交，所以第二条仍能看到人数 2。最后一条读取你磁盘上的新文件，打印 117。确认改对后再执行 `git add ticket.py` 和 `git commit -m "改为三人同行"`。用 `git log --oneline -2` 看两次记录。

发布前不要把访问密钥、真实用户数据、数据库和虚拟环境加入提交。对照 `git status` 逐个选择文件。你已经能边做边留记录了，后面的项目建议每完成一个可演示功能就保存一次。

## 练习

另建一个 `notes.txt` 写“带铅笔”，执行 `git add notes.txt`，再把内容改成“带铅笔和橡皮”。现在按下提交，究竟会存哪一句？用两条不同命令证明你的判断。

<details>
<summary>做完再看参考解法</summary>

`git diff --cached` 显示“带铅笔”，`git diff` 显示工作目录又多了“和橡皮”。直接提交会记录暂存的第一版。想保存第二版，重新执行 `git add notes.txt` 并复查。这样你知道以后为什么明明保存过文件，提交里却看不到最后一次修改。

</details>
