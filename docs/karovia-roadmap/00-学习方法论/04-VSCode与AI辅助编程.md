---
courseOwned: true
---

# Day03.2 · 单步调试

<!-- course-reading -->

### 一步一步看，哪一行算错了？

第一课那位得了 60 分的同学，程序到底在哪一步把他判成了不及格？在 VS Code 新建 `score.py`，保存下面三行。

```python
score = 60
passed = score > 60
print(passed)
```

在第二行左侧单击加上断点，按 F5，选择调试当前 Python 文件。程序停在第二行时，这一行还没执行。此时可以看到 `score` 是 60。

按 F10 执行一步。`passed` 变成了 `False`（不成立）。还没打印就错了，改第二行的比较符号即可。换成 `>=` 再运行，这次应该得到 `True`（成立）。

### 找出第一处和预期不同的值

把最后一行暂时改成 `print(score, passed)`。你会同时看到输入和判断结果。这种做法叫打印调试，适合只有几行的程序。

| 程序停下的位置 | 此时能检查什么 |
| --- | --- |
| 第一行之前 | 本次运行还没给 `score` 赋值 |
| 第二行之前 | 可以核对输入是否为 60 |
| 第三行之前 | 能看到参与判断的分数和结果 |

如果看到 `60 False`，就回到第二行。若看到 `50 False`，这次比较本身没有错，应先找出分数在哪里变成了 50。程序变长以后，仍然可以用这个办法逐步缩小范围。

### 读懂一次异常报告

把 `print(passed)` 暂时写成 `print(passsed)`。名字多了一个 s，运行到这里会出现类似下面的报告，具体路径和提示可能不同。

```text
Traceback (most recent call last):
  File "score.py", line 3, in <module>
    print(passsed)
NameError: name 'passsed' is not defined
```

从最后一行往上看。`NameError` 提醒你程序找不到这个名字。上一行给出当时的代码，再上一行指出文件和行号。如果第二行写的是 `passed`，把两个名字统一就能运行。再以 60 分检查输出。这样可以区分两种任务，先让程序顺利执行，再检查它是否给出正确答案。

### 把一次调试过程讲给别人听

卡住时可以把问题缩小到一行。先写下预期，再写实测值，最后说明程序停在哪里。

> 输入 60，预期及格。在第二行按 F10 后，`passed` 却是 `False`。请只提示我比较哪两个值，留给我自己改。

拿到提示后，用 59、60、61 各跑一次。调试器没有停下来时，先确认启动的是当前文件，断点设在会被执行的那一行。

### 课后练习

**试一试**　停在第三行，为什么终端还没有结果？

<details class="course-answer">
<summary>核对思路</summary>

程序正等你执行打印语句。再按一次 F10 就能看到结果。

</details>

**独立练习**

把分数换成 59 和 61。先写下预测，再单步核对。请 AI 帮忙时，可以让它只提示该检查哪一行。

<!-- /course-reading -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/04-VSCode%E4%B8%8EAI%E8%BE%85%E5%8A%A9%E7%BC%96%E7%A8%8B.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。
