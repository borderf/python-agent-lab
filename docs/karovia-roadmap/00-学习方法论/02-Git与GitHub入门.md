---
courseOwned: true
---

# Git 暂存与提交

<!-- course-reading -->

### 提交时，Git 到底保存了哪一版？

改完一句话按下保存，下一次提交就一定会包含这次改动吗？先运行 `git --version` 检查 Git 是否可用。找不到命令时，按下方说明安装。

另建一个空文件夹，在里面打开终端执行 `git init`，让 Git 开始管理这个目录。今天只在本地练习。

在自己的练习仓库里，新建 `notes.txt`，写下“今天读书”并保存。运行下面两条命令。

```sh
git status
git add notes.txt
```

现在把文件改成“明天读书”并保存。先别再 `add`。

```sh
git diff
git diff --cached
```

第一条比较工作目录和暂存区，能看到“今天”变成了“明天”。第二条显示准备提交的改动。这里还没有过提交，所以能看到整个新文件，里面仍然是“今天”。

`git add` 把**当时的内容**放进暂存区。`git commit -m "记录阅读计划"` 默认根据暂存区创建本地提交。要把提交同步给协作者，还需要向对应的远程分支推送。

### 为什么一个文件会出现在两处

现在再运行一次 `git status`。同一份笔记既在准备提交的列表里，也在尚未暂存的列表里。把 Git 同时看到的几个版本排在一起就容易理解了。

| 刚做完的操作 | 工作目录 | 暂存区 |
| --- | --- | --- |
| 第一次保存 | 今天读书 | 还没有这份文件 |
| 第一次 `git add` | 今天读书 | 今天读书 |
| 第二次保存 | 明天读书 | 今天读书 |

用 `git diff --cached` 看准备提交的内容时，行首的 `+` 表示新增。在 `git diff` 里，旧行前面是 `-`，新行前面是 `+`。这些符号只出现在差异里，打开文件看不到它们。

**试一试**　想提交第二版，同时保留同目录里其他文件的修改，怎么做？

<details class="course-answer">
<summary>核对思路</summary>

再执行 `git add notes.txt`，用 `git diff --cached` 确认暂存区只有想提交的内容，再提交。未暂存的其他修改仍留在工作目录。

</details>

<details class="course-practice">
<summary>独立练习</summary>

只把第一版放入暂存区。分别运行 `git diff` 和 `git diff --cached`，指出“明天”出现在哪一份差异中。别在有其他改动的项目里练习提交。

</details>
<!-- /course-reading -->

<details class="course-reference">
<summary>选读 · 安装 Git 和检查第一次提交</summary>

<!-- course-material -->

找不到 `git` 命令时，按系统选择 [Git 安装包](https://git-scm.com/downloads)，装好后重新打开终端。完成本课的比较实验只需要本地仓库。

想试第一次提交，先运行 `git status`。同一个文件可以同时列在待提交和未暂存两处，因为你暂存之后又修改了它。

如果提交时提示缺少作者信息，可以只为这个练习目录设置名字和邮箱。请先把示例替换为你愿意随提交记录分享的信息。

```sh
git config user.name "Learner"
git config user.email "learner@example.com"
```

提交后运行 `git show HEAD:notes.txt` 查看这次保存的版本，再对照编辑器里的内容。

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/02-Git%E4%B8%8EGitHub%E5%85%A5%E9%97%A8.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站重新选材并改写了讲解与练习。

</details>
