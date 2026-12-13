# 从零做出「周末去哪儿」

**[打开离线教材](./从这里开始.html)**　下载整个项目并解压后，双击根目录的 `从这里开始.html`。可以搜索全文、复制代码、展开答案，在本机浏览器标记已完成的练习。阅读不需要联网。也可以直接看下方的 Markdown 目录。

想象朋友给你发来一句话。

> 周日只有一小时，可能下雨，想找个不花钱的地方学点东西。要带什么？还能报名吗？

你会从一张可以点击的卡片开始，逐渐做出一个能筛选活动、报名、取消、回答问题的小网站。你还会亲手训练一个中文分类器，试着用模型回答问题，并找出它答得很像真的、实际却没有依据的地方。

**第一次来，直接打开[第 1 课](docs/01-start/01-first.md)。** 准备浏览器和一个能写纯文本的编辑器就够了。想先看看效果，可以双击本地的 [first.html](docs/public/first.html)。不需要预先会英语、数学公式或命令行。

## 怎么学

1. **先猜结果。** 跑通之后改一个数、删一个符号，再解释发生了什么。遇到名词先看它在例子里干了什么。
2. **分清两个文件夹。** 前 16 课以自己的 `weekend-lab` 为主。从[第 17 课](docs/04-server/17-fastapi.md)开始用解压后的仓库。每次运行前看一眼终端位置。桌上有几个小时就学几步，不要求每天赶完一课。
3. **练习先独立做。** 每课末尾可展开解法。读完后把答案合上，换一条数据再试。能讲给同伴听再往下走。用本地编辑器阅读 Markdown 时切换到预览模式，或者直接看折叠标签内的文字。

## 一　起步与产品问题

完成一张可交互的卡片和一页需求记录，能自己运行脚本、定位报错，保存第一次版本。

- [01　做出第一个能点击的网页](docs/01-start/01-first.md)
- [02　产品设计从一次真实选择开始](docs/01-start/02-needs.md)
- [03　文件、终端与第一次运行 Python](docs/01-start/03-tools.md)
- [04　看懂报错，用 Git 留下能退回去的版本](docs/01-start/04-debug.md)

## 二　Python 编程

写一个命令行选课器，从文件读取活动，按预算和地点筛选，用三组输入检验边界。

- [05　用变量算清一趟出门的预算](docs/02-python/05-values.md)
- [06　让程序逐个检查活动](docs/02-python/06-decisions.md)
- [07　列表、字典和会一起变化的数据](docs/02-python/07-records.md)
- [08　把筛选规则写成可以反复调用的函数](docs/02-python/08-functions.md)
- [09　保存活动清单，读懂文件错误](docs/02-python/09-files.md)
- [10　完成一个命令行选课器](docs/02-python/10-cli.md)

## 三　浏览器与界面

做一个窄屏也能用的活动列表。键盘可以操作，加载失败时可以重试。

- [11　用 HTML 表达内容和操作](docs/03-web/11-html.md)
- [12　把卡片排成能伸缩的网格](docs/03-web/12-css.md)
- [13　从数据生成页面，响应每一次选择](docs/03-web/13-javascript.md)
- [14　等待网络结果，分清空数据和加载失败](docs/03-web/14-fetch.md)
- [15　在写更多代码前画出界面的状态](docs/03-web/15-states.md)

## 四　HTTP 与后端

从一次请求认识网络，在本机运行 API，用两个浏览器观察同一场活动。

- [16　沿着一次点击读懂 HTTP](docs/04-server/16-http.md)
- [17　从空环境启动第一个 API](docs/04-server/17-fastapi.md)
- [18　设计提问接口，挡住无效输入](docs/04-server/18-contract.md)
- [19　把网页和服务接在一起](docs/04-server/19-integration.md)
- [20　两个浏览器为什么看到不同的按钮](docs/04-server/20-identity.md)

## 五　数据库与可靠性

用 SQL 计算余位，做到重复报名不多占位置，八人同时争最后一席也不会超额。

- [21　在一次性数据库里学会增删改查](docs/05-data/21-sql.md)
- [22　用两张表回答还剩几席](docs/05-data/22-tables.md)
- [23　最后一个名额只能给一个人](docs/05-data/23-transaction.md)
- [24　一次报名要经历几次请求](docs/05-data/24-booking.md)
- [25　让八个人同时争最后一个名额](docs/05-data/25-tests.md)

## 六　AI 原理与模型

亲手标注、计算向量、训练分类器，分辨模型在哪些输入上看不到差异，选做本地推理。

- [26　先给十句中文问题打标签](docs/06-ai/26-dataset.md)
- [27　把句子变成数字，量一量相似度](docs/06-ai/27-vectors.md)
- [28　亲手训练一个分类器](docs/06-ai/28-training.md)
- [29　从分类走向生成，算一次注意力](docs/06-ai/29-generation.md)
- [30　接入本地语言模型，做一次提示词实验](docs/06-ai/30-local.md)

## 七　AI 应用与评测

把活动说明和实时余位分开处理，核对模型引用，练习工具调用，用固定样例比较改动前后。

- [31　做一个能指出原文出处的搜索器](docs/07-assistant/31-retrieval.md)
- [32　检索增强生成和可以核对的引用](docs/07-assistant/32-rag.md)
- [33　让助手查实时余位，给工具调用设边界](docs/07-assistant/33-tools.md)
- [34　把问答接到网页，处理等待和失败](docs/07-assistant/34-chat.md)
- [35　从一次错误回答做出回归测试](docs/07-assistant/35-evaluation.md)

## 八　产品验证与交付

观察试用，分析数据，交付项目并恢复备份。最后独立实现跨页面、接口与助手的新功能。

- [36　请一个没看过代码的人试用](docs/08-ship/36-usability.md)
- [37　算一次转化率，决定下一周做什么](docs/08-ship/37-metrics.md)
- [38　把项目交到另一台电脑上](docs/08-ship/38-release.md)
- [39　做一次备份和恢复演练](docs/08-ship/39-recovery.md)
- [40　毕业项目，把一小时的空闲变成一次选择](docs/08-ship/40-graduation.md)

## 项目和练习在哪里

| 想做什么 | 位置 | 从哪一课开始 |
| --- | --- | --- |
| 打开第一张卡片 | `docs/public/first.html` | [01](docs/01-start/01-first.md) |
| 分段对照早期练习 | `examples/basics` 与 `examples/web` | [08](docs/02-python/08-functions.md) |
| 运行最小 API | `examples/hello_api.py` | [17](docs/04-server/17-fastapi.md) |
| 启动完整教学项目 | `weekend/main.py`、`weekend/static` | [19](docs/04-server/19-integration.md) |
| 检查报名表、事务和并发测试 | `weekend/store.py`、`tests/test_weekend.py` | [22](docs/05-data/22-tables.md) |
| 训练一个分类器 | `examples/learn.py` | [28](docs/06-ai/28-training.md) |
| 生成草稿、对照证据 | `examples/chat.py`、`examples/rag.py` | [30](docs/06-ai/30-local.md) |
| 查资料、选原文、执行只读工具 | `weekend/assistant.py`、`weekend/model.py`、`examples/agent.py` | [31](docs/07-assistant/31-retrieval.md) |
| 评估、统计和恢复 | `examples/evaluate.py`、`examples/funnel.py`、`examples/backup.py` | [35](docs/07-assistant/35-evaluation.md) |

## 已经会用终端时

在仓库根目录使用 Python 3.12，首次安装需要联网。Windows PowerShell 运行下面三行。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn weekend.main:app
```

macOS 或 Linux 使用以下命令。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn weekend.main:app
```

浏览器打开 `http://127.0.0.1:8000/`。选“仅免费”，勾“只看室内”，试试报名、提问“室内速写还有名额吗”、刷新、取消。按 Ctrl+C 停止服务。数据库默认保存在当前目录的 `weekend.sqlite3`。活动均为虚构，匿名凭证只保留七天。请勿提交真实隐私或付款。

默认问答采用本地匹配和实时查询。它不会下载模型。安装 Ollama 并设置 `WEEKEND_MODEL` 后可选用模型选择原文，步骤在[第 32 课](docs/07-assistant/32-rag.md)。自由生成的回答留在独立草稿实验，供人工对照。[第 28 课](docs/06-ai/28-training.md)训练的分类器用于学习和查错，网页不会拿它自动替用户报名。

## 阅读站与验证

在虚拟环境中运行 `python -m unittest discover -s tests -v`。运行 `python -m examples.evaluate` 可复现检索基线和修订结果。

想在浏览器中连续阅读，可另装 Node.js 22，在根目录执行以下命令。阅读站与报名项目相互独立。Windows PowerShell 若无法运行 npm，可改用 npm.cmd。

```sh
npm ci
npm run docs:test
npm run docs:dev
```

打开终端显示的网址。`npm run docs:build` 生成静态教材。GitHub Pages 的默认路径为 `/python-agent-lab/`。修改课文后，用 `npm run book` 重新生成单文件离线版。
