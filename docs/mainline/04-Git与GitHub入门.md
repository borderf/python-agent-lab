# 04 Git与GitHub入门

> 入门与开发环境　·　主课　·　本课焦点：用提交记录一次改动　·　含验收约 1 小时

## 引子 · 同一份文件能同时显示已暂存和未暂存吗？

在练习分支先加上“有资料要给出处”，暂存，再补一行“无资料要明确说明”。先猜现在提交会收进去几行。

**学到什么程度**　能分清提交、分支与未提交改动。对象存储格式可以后学。

## 第 1 步 · 让 Git 先有一个可以比较的起点

请使用独立的练习目录。先确认 Git 能运行，给练习仓库配置提交者身份，再保存一份初始文件。

### 什么是版本控制？

想象三个场景：

1. **打游戏存档：** 你怕 BOSS 太难，先存档，打死了再继续；打不过就读档重来。
2. **Word 撤销：** Ctrl+Z 一下回到上一秒。
3. **多人改 PPT：** 张三改一版，李四改一版，最后谁的版本是对的？

Git 解决的就是这三件事：**存档、回滚、合并多人改动**。

- **Git** = 工具本身（在你电脑上跑）
- **GitHub** = 一个网站，把你的"存档"放到云端，方便分享和协作

⚠️ Git ≠ GitHub。Gitee、GitLab 都是类似 GitHub 的网站，底层用的都是 Git。

暂存就是选定下一次要提交的内容。先用 `git --version` 检查安装情况。下面用 `git init` 建仓库、`git add` 选文件、`git commit` 保存版本，最后用 `git switch -c` 创建练习分支。已经装好 Git 可以跳过安装说明和全局配置。

<details>
<summary>按需展开 · Git 安装与初始配置</summary>

**安装**


```bash
# macOS（如果上一节装了 Xcode 工具就已经有）
brew install git

# WSL / Ubuntu
sudo apt install git
```


**初始配置（只需做一次）**


```bash
git config --global user.name "你的名字"
git config --global user.email "你的邮箱@example.com"
git config --global init.defaultBranch main
git config --global core.editor "code --wait"   # 装了 VSCode 后再设
```

> 这个邮箱要和后面 GitHub 注册邮箱一致，否则贡献统计不显示头像。


**验证**


```bash
git config --list
```

</details>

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

## 第 2 步 · 把同一个文件留在三个不同的时刻

```powershell
Add-Content -LiteralPath rules.txt -Value '有资料要给出处'
git add -- rules.txt
Add-Content -LiteralPath rules.txt -Value '无资料要明确说明'
git status --short
git diff --cached -- rules.txt
git diff -- rules.txt
```
先只看状态里的两个 M。左边记暂存区相对上次提交的变化，右边记工作区相对暂存区的变化。

### 案例推演 · 先预测结果，再看演示

把上次提交、暂存区和工作目录写成三列，新增行数依次是 0、1、2。`git diff` 比较后两列，只显示第二行。`git diff --cached` 比较前两列，只显示第一行。暂存保存的是执行 add 时的内容。

### 四大区域模型（必须看懂）

看这张流向图记四个位置的分工：工作区是正在编辑的文件，`git add` 拍快照进暂存区，`git commit` 把暂存区固化进本地 `.git` 历史，`git push` 才传到 GitHub。回退箭头里最容易混的是：`git restore --staged` 只把文件移出暂存区，代码改动还在；不带 `--staged` 丢弃改动就恢复不了了，要慎用。

```
┌─────────────┐  git add   ┌──────────┐  git commit  ┌──────────┐  git push   ┌──────────┐
│  工作区     │ ─────────> │ 暂存区    │ ───────────> │ 本地仓库  │ ──────────> │ 远程仓库  │
│ (你编辑文件) │            │ (Staging) │              │ (.git 目录)│            │ (GitHub)  │
└─────────────┘ <───────── └──────────┘ <─────────── └──────────┘ <────────── └──────────┘
                git restore --staged   git reset       git pull / git fetch
```

| 区域 | 含义 | 类比 |
|------|------|------|
| 工作区 | 你正在改的文件 | 草稿纸 |
| 暂存区 | 准备提交的内容 | 装订夹 |
| 本地仓库 | 你机器上的存档 | 自己的存档槽 |
| 远程仓库 | GitHub 上的存档 | 云端备份 |

## 第 3 步 · 只交付第一条规则，第二条去哪了

在这个独立练习里运行 `git commit -m "记录引用要求"`。`commit` 保存的不是你眼前编辑器的画面，而是“上一次暂存（`git add`）快照”的内容。用 `git show HEAD:rules.txt` 读刚提交进去的文件，再用 `Get-Content rules.txt` 读工作区磁盘上的文件。若两行都进了提交，回想一下你有没有第二次执行 `git add`；若第二行只留在工作区，运行 `git status --short` 看它前面的状态字母是 `M` 还是第二列的改动标记。

### 原理推演 · 分支切回去，为什么改动也跟过去？

在一个干净练习仓库，从同一提交创建两个分支。改一行但不提交，切到内容相同的分支时，那一行通常仍在。分支名指向提交，尚未提交的内容还在工作目录。若切换会覆盖本地修改，Git 通常会阻止操作。先看 `git status` 和差异，再决定把修改保存到哪个分支。

## 第 4 步 · 让别人也能看懂这次提交

现在单独提交第二条。想象审阅者只看到两次差异，他能分别给“有资料”和“没资料”写出验收问题吗？推送和拉取请求可以在本地验证通过后再做。下面的核心命令手册折叠收好，忘记参数时按场景查即可，不用死记顺序。

<details>
<summary>按需展开 · 核心 10 命令场景手册</summary>

**1. `git init` —— 创建仓库**


> 场景：你写了一个新项目，想用 Git 管理。

```bash
mkdir my-project && cd my-project
git init
```

会生成隐藏的 `.git` 目录（这就是仓库本体，别删）。


**2. `git clone` —— 克隆别人的仓库**


> 场景：你想要别人在 GitHub 上的项目代码。

```bash
git clone https://github.com/torvalds/linux.git
```


**3. `git add` —— 加入暂存区**


> 场景：改完文件，告诉 Git "这次提交要带上它们"。

```bash
git add README.md           # 加单个文件
git add .                   # 加全部改动
```


**4. `git commit` —— 存档**


> 场景：到了一个里程碑，存一下。

```bash
git commit -m "feat: 添加登录页面"
```


**5. `git push` —— 推到远程**


> 场景：把本地存档传到 GitHub。

```bash
git push origin main
```


**6. `git pull` —— 拉取远程更新**


> 场景：同事更新了代码，你要同步下来。

```bash
git pull origin main
```


**7. `git branch` —— 分支管理**


> 场景：你想在不影响主线的情况下试个新功能。

```bash
git branch                  # 列出所有分支
git branch feature/login    # 新建分支
git branch -d old-branch    # 删除分支
```


**8. `git checkout` / `git switch` —— 切换分支**


```bash
git switch feature/login        # 切到分支
git switch -c feature/signup    # 新建并切换
```


**9. `git merge` —— 合并分支**


> 场景：feature 分支测好了，合到 main。

```bash
git switch main
git merge feature/login
```


**10. `git log` —— 看历史**


```bash
git log --oneline --graph --all    # 漂亮的图形化历史
```


**自我检查**


```bash
mkdir git-test && cd git-test
git init
echo "hello" > a.txt
git add a.txt
git commit -m "first commit"
git log
```

看到一条提交记录就成功了。

</details>

<details>
<summary>按需展开 · GitHub 注册 + SSH key 配置</summary>

**1. 注册 GitHub**


去 [github.com](https://github.com) 注册，邮箱用之前 git config 设的那个。


**2. 生成 SSH key**


**什么是 SSH key？** 一对密钥（公钥 + 私钥）。把公钥告诉 GitHub，以后传代码就不用每次输密码了。

```bash
ssh-keygen -t ed25519 -C "你的邮箱@example.com"
```

一路回车（密码留空就行）。


**3. 上传公钥到 GitHub**


```bash
cat ~/.ssh/id_ed25519.pub
```

复制输出（以 `ssh-ed25519` 开头）。

打开 GitHub → Settings → SSH and GPG keys → New SSH key → 粘贴 → Save。


**4. 测试**


```bash
ssh -T git@github.com
```

看到 `Hi xxx! You've successfully authenticated.` 就成功了。


**5. 装 gh CLI（GitHub 官方命令行）**


```bash
# macOS
brew install gh

# WSL
sudo apt install gh

# 登录
gh auth login
```

之后可以 `gh repo create`、`gh pr create` 等。

</details>

<details>
<summary>速查 · 约定式提交规范</summary>

让你的提交信息一眼能看懂：

```
<类型>(<范围>): <简短描述>

[可选的详细说明]
```

| 类型 | 含义 | 例子 |
|------|------|------|
| feat | 新功能 | `feat(auth): 添加微信登录` |
| fix | 修 bug | `fix(api): 修正空指针` |
| docs | 文档 | `docs: 更新 README` |
| style | 格式（不影响逻辑） | `style: 统一缩进` |
| refactor | 重构 | `refactor: 抽取工具函数` |
| test | 测试 | `test: 添加登录用例` |
| chore | 杂项 | `chore: 升级依赖` |

</details>

<details>
<summary>速查 · 第一个 PR 实战</summary>

PR = Pull Request = "请把我的改动合并到你的项目里"。开源协作的标准动作。


**流程**


```
你 fork → 你 clone → 改代码 → 你 push → 在 GitHub 上发起 PR → 项目作者审核合并
```


**步骤**


1. 在 GitHub 找一个项目，点右上角 **Fork**（复制一份到你账号下）
2. clone 你 fork 后的仓库：
   ```bash
   git clone git@github.com:你的用户名/项目名.git
   cd 项目名
   ```
3. 新建分支：
   ```bash
   git switch -c fix/typo
   ```
4. 改文件，比如修一个错别字
5. 提交：
   ```bash
   git add .
   git commit -m "docs: 修正 README 错别字"
   git push origin fix/typo
   ```
6. 用 gh 一键开 PR：
   ```bash
   gh pr create --fill
   ```

🎉 你已经迈出了开源贡献第一步！

</details>

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

<details>
<summary>速查 · 常见报错解决方案（用到再查）</summary>

**merge conflict（合并冲突）**


```
CONFLICT (content): Merge conflict in xxx.txt
```

打开冲突文件，会看到：

```
    <<<<<<< HEAD
你的版本
    =======
对方的版本
    >>>>>>> branch-name
```

手动选择保留哪部分，删掉 `<<<<<<<` `=======` `>>>>>>>` 这些标记，然后：

```bash
git add xxx.txt
git commit
```


**detached HEAD（游离状态）**


意思是你切到了某个具体的 commit，不在任何分支上。修了东西也保不下来。

**解决：**

```bash
git switch -c temp-branch    # 创建分支保住改动
```


**`! [rejected] main -> main (fetch first)`**


**原因：** 远程有你本地没有的提交。

**解决：**

```bash
git pull --rebase origin main
git push origin main
```


**不小心 commit 了密钥/密码**


⚠️ 立刻去服务商**重置那个密钥**！Git 历史里清掉很麻烦，公开仓库等于已泄露。

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 不会 Git 的程序员就像不会保存文件的作家——所有努力都可能瞬间归零。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 四个区域与"我明明改了"**

用 `git status` 和 `git log --oneline` 判断一次修改停在了哪一步。

**自测 2 · 分支为什么很轻，冲突又是怎么来的**

为什么"先 pull 再 push"能减少冲突，却不能消除语义冲突？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 四个区域与"我明明改了"**

- 直觉：工作区（改文件）到暂存区（git add）到本地仓库（git commit）到远程（git push）；commit 是整棵项目树的一个快照，不是一条 diff。
- 卡点：add 了没 commit、commit 了没 push、push 前没拉，任何一步漏掉都会出现"改了却看不到"。

**2. 分支为什么很轻，冲突又是怎么来的**

- 直觉：分支只是指向某个提交的可移动指针，HEAD 指向当前分支；创建分支几乎零成本。
- 卡点：两个分支从同一祖先分叉后改了同一文件的同一区域，Git 无法替你猜保留哪边，只能标记冲突让人决定。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- Git 的核心模型是**提交快照的有向无环图 + 分支指针**：提交不可变，分支只是可移动指针；理解这个模型后 rebase/merge/reset 就不再是背命令。
- 回滚安全原则：不要对已共享的历史做 `push --force`；用新提交 revert 而不是改写历史；提交前看 `git diff --staged`，不把密钥与临时文件提交进仓库。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**我学完了吗？ checklist**

- [ ] 能讲清楚 工作区/暂存区/本地仓库/远程仓库 四个区域
- [ ] 会用 init / add / commit / push / pull
- [ ] 会建分支并合并
- [ ] 配好了 SSH key，能免密 push
- [ ] 装了 gh CLI 并 `gh auth login`
- [ ] 完成了人生第一个 PR
- [ ] 提交信息会用约定式规范
- [ ] 遇到 merge conflict 不慌

</details>

## 本课验收

在自己的练习仓库新建分支，把两道验收题改成表格。先看未暂存差异，再看暂存区差异。用一条提交说明改动目的，本地即可。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

用 `git switch -c practice/acceptance` 建分支。两行都准备好后再对该文件执行一次 `git add`，用 `git diff --cached` 核对两行都在，提交后用 `git show --stat` 核对文件范围。

</details>

---

原作者 Karovia · [02-Git与GitHub入门](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/00-%E5%AD%A6%E4%B9%A0%E6%96%B9%E6%B3%95%E8%AE%BA/02-Git%E4%B8%8EGitHub%E5%85%A5%E9%97%A8.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./03-命令行终端基础.md)　·　[主线目录](./index.md)　·　[下一课 · 05 VSCode与AI辅助编程 →](./05-VSCode与AI辅助编程.md)
