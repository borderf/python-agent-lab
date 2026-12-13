# 全栈开发、AI 与产品设计 100 课

[离线阅读](从这里开始.html)　·　[第一课](docs/Day01-10/01-introduction.md)　·　[参考仓库逐章分析](参考仓库逐章分析.md)

这套教程从第一行 Python 程序讲起。每课集中讲一个题目，先读例子和运行结果，再改一处条件观察变化。课末有练习，可以做完再展开参考解答。编号表示阅读顺序，每天学几课由你决定。

零基础从[第 01 课](docs/Day01-10/01-introduction.md)开始，前 29 课只用 Python 标准库和开发工具。想先看网页，可以从[第 31 课](docs/Day31-40/31-html.md)开始。产品设计从[第 91 课](docs/Day91-100/91-product.md)开始，可以先在纸上练习。学机器学习前要会用函数、列表和字典，再从[第 61 课](docs/Day61-70/61-data.md)准备数据环境。

`weekend-lab` 是自己新建的练习目录。文中的“仓库根目录”指解压或克隆[配套仓库](https://github.com/borderf/python-agent-lab)后能看到 `requirements.txt`、`examples` 和 `weekend` 的文件夹。下载到电脑后，双击 `从这里开始.html` 就能离线阅读、搜索和记录学习进度。

“周末去哪儿”是用来练习全栈开发的活动报名网站。先在[第 27 课](docs/Day21-30/27-cli.md)写命令行筛选器，再在[第 40 课](docs/Day31-40/40-frontend.md)完成网页，[第 49 课](docs/Day41-50/49-integration.md)接上后端。网站使用虚构数据，默认用本地资料回答问题。模型下载和生成实验可以跳过。

## Day01-10　Python 语言基础

- [第 01 课　计算机程序与 Python](docs/Day01-10/01-introduction.md)　输入、处理与输出 / 解释器 / 安装验证
- [第 02 课　交互环境、脚本与输入输出](docs/Day01-10/02-hello.md)　终端 / .py 文件 / print 和 input
- [第 03 课　变量、数据类型和类型转换](docs/Day01-10/03-variables.md)　进制 / 名字与值 / int、float、str、bool
- [第 04 课　运算符与表达式](docs/Day01-10/04-operators.md)　整除和取余 / 比较 / 短路求值 / 优先级
- [第 05 课　分支结构](docs/Day01-10/05-branches.md)　if、elif、else / 条件组合 / match
- [第 06 课　循环结构](docs/Day01-10/06-loops.md)　for、while / range / break 与 continue / 嵌套
- [第 07 课　分支与循环的应用](docs/Day01-10/07-practice.md)　素数判断 / 枚举组合 / 递推
- [第 08 课　列表的创建、索引和切片](docs/Day01-10/08-lists.md)　正负下标 / 切片步长 / 遍历与计数
- [第 09 课　列表方法、推导式与拷贝](docs/Day01-10/09-list-methods.md)　增删与排序 / 列表推导式 / 嵌套列表的共享引用
- [第 10 课　元组、打包与解包](docs/Day01-10/10-tuples.md)　单元素元组 / 星号解包 / 可变元素

## Day11-20　容器、函数与面向对象

- [第 11 课　字符串、格式化与编码](docs/Day11-20/11-strings.md)　转义 / 查找与替换 / f 字符串 / UTF-8
- [第 12 课　集合及集合运算](docs/Day11-20/12-sets.md)　去重 / 成员判断 / 交、并、差集
- [第 13 课　字典与键值映射](docs/Day11-20/13-dictionaries.md)　键的约束 / 安全取值 / 词频与分组
- [第 14 课　函数的定义、参数与返回值](docs/Day11-20/14-functions.md)　位置参数 / 关键字参数 / 默认值 / 可变参数
- [第 15 课　作用域、模块与标准库](docs/Day11-20/15-modules.md)　局部名字 / import / 自定义模块 / 模块入口
- [第 16 课　高阶函数与排序](docs/Day11-20/16-higher-order.md)　函数作为参数 / lambda / 排序键 / partial
- [第 17 课　闭包与装饰器](docs/Day11-20/17-decorators.md)　自由变量 / 函数包装 / wraps
- [第 18 课　类、实例与方法](docs/Day11-20/18-classes.md)　构造实例 / self / 实例属性 / 数据类
- [第 19 课　属性、继承与多态](docs/Day11-20/19-inheritance.md)　属性管理 / 方法重写 / 不同对象的相同接口
- [第 20 课　面向对象程序设计实战](docs/Day11-20/20-objects.md)　购物车明细 / 金额单位 / 计算与校验

## Day21-30　文件、算法与开发工具

- [第 21 课　异常处理与调试](docs/Day21-30/21-exceptions.md)　异常类型 / try 与 except / 主动抛出异常
- [第 22 课　文件路径与读写](docs/Day21-30/22-files.md)　pathlib / 上下文管理器 / 文本和字节
- [第 23 课　JSON 与 CSV](docs/Day21-30/23-formats.md)　序列化 / 字段类型 / 表头与引号
- [第 24 课　正则表达式](docs/Day21-30/24-regex.md)　字符类与量词 / 分组 / 校验和提取
- [第 25 课　迭代器与生成器](docs/Day21-30/25-iterators.md)　可迭代对象 / next / yield / 惰性求值
- [第 26 课　递归、查找与算法复杂度](docs/Day21-30/26-algorithms.md)　终止条件 / 二分查找 / 时间复杂度
- [第 27 课　编程实战　命令行数据筛选](docs/Day21-30/27-cli.md)　活动清单 / 读入与校验 / 偏好类 / 自动检查
- [第 28 课　Git 版本控制与团队协作](docs/Day21-30/28-git.md)　工作目录 / 暂存区 / 提交 / 分支合并
- [第 29 课　操作系统、目录、进程和端口](docs/Day21-30/29-shell.md)　Shell / 相对路径 / 环境变量 / 本地地址
- [第 30 课　虚拟环境、依赖管理和自动测试](docs/Day21-30/30-packages.md)　venv / pip / 模块入口 / unittest

## Day31-40　HTML、CSS、JavaScript 与 Vue

- [第 31 课　HTML 文档、标签与表单](docs/Day31-40/31-html.md)　文档结构 / 列表 / 表单控件 / 标签关联
- [第 32 课　CSS 选择器、盒模型与布局](docs/Day31-40/32-css.md)　选择器优先级 / 内外边距 / 弹性布局
- [第 33 课　JavaScript 的类型与控制语句](docs/Day31-40/33-javascript.md)　动态类型 / 比较与转换 / 分支和循环
- [第 34 课　JavaScript 函数、数组与对象](docs/Day31-40/34-arrays.md)　箭头函数 / 数组变换 / 对象属性
- [第 35 课　DOM 操作与事件处理](docs/Day31-40/35-dom.md)　节点 / 事件监听 / 渲染列表
- [第 36 课　Promise、异步函数与网络请求](docs/Day31-40/36-promises.md)　异步等待 / fetch / 状态码 / 重试
- [第 37 课　ES 模块与 TypeScript 入门](docs/Day31-40/37-modules.md)　导入导出 / 类型声明 / 静态检查
- [第 38 课　Vue 的响应式数据与模板](docs/Day31-40/38-vue.md)　模板表达式 / 状态 / 计算属性 / 列表渲染
- [第 39 课　组件、属性和自定义事件](docs/Day31-40/39-components.md)　父子组件 / props / emit / 数据更新
- [第 40 课　前端综合练习　筛选、加载与空状态](docs/Day31-40/40-frontend.md)　检查页面状态 / 组合筛选 / 处理加载失败

## Day41-50　关系数据库与 Web 接口

- [第 41 课　关系数据库与 SQL 基本操作](docs/Day41-50/41-sql.md)　表、行、列 / 增删改查 / 参数绑定
- [第 42 课　条件查询、聚合与子查询](docs/Day41-50/42-query.md)　NULL / 排序 / GROUP BY / HAVING
- [第 43 课　主键、外键与多表连接](docs/Day41-50/43-joins.md)　表之间的关系 / 关联记录 / 分组统计
- [第 44 课　窗口函数、视图与索引](docs/Day41-50/44-windows.md)　排名与并列 / 分区 / 查询计划
- [第 45 课　事务与数据一致性](docs/Day41-50/45-transactions.md)　提交 / 回滚 / 并发冲突
- [第 46 课　HTTP 请求与响应](docs/Day41-50/46-http.md)　客户端与服务器 / 头字段 / 浏览器网络面板
- [第 47 课　FastAPI 路由与查询参数](docs/Day41-50/47-fastapi.md)　服务启动 / 参数类型 / 自动文档
- [第 48 课　请求体验证与接口测试](docs/Day41-50/48-validation.md)　Pydantic 模型 / JSON 请求体 / 测试客户端
- [第 49 课　全栈实战一　静态资源与动态接口](docs/Day41-50/49-integration.md)　挂载网页 / 读取接口 / 联调
- [第 50 课　全栈实战二　Cookie、会话与访问者识别](docs/Day41-50/50-session.md)　浏览器存储 / 服务端验证 / 不同访问者

## Day51-60　后端工程、测试与交付

- [第 51 课　全栈实战三　并发与报名事务](docs/Day51-60/51-concurrency.md)　同一名额的竞争 / 事务边界 / 失败路径
- [第 52 课　全栈实战四　幂等操作与状态同步](docs/Day51-60/52-idempotence.md)　重复请求 / 超时后查询 / 取消报名
- [第 53 课　线程、进程与异步编程](docs/Day51-60/53-async.md)　线程池 / 进程池 / 协程与事件循环
- [第 54 课　资源接口、分页与数据访问](docs/Day51-60/54-rest.md)　资源地址 / 参数约束 / 数据库访问方式
- [第 55 课　缓存与数据失效](docs/Day51-60/55-cache.md)　重复计算 / 缓存键 / 旧数据
- [第 56 课　单元测试、接口测试与并发测试](docs/Day51-60/56-tests.md)　临时数据库 / 断言 / 多个访客并发
- [第 57 课　后台任务、重试与去重](docs/Day51-60/57-jobs.md)　队列 / 超时与重试 / 重复消息
- [第 58 课　中间件、日志与耗时测量](docs/Day51-60/58-logging.md)　请求生命周期 / 计时 / 日志字段
- [第 59 课　应用交付与 Docker 容器](docs/Day51-60/59-deployment.md)　环境复现 / 构建镜像 / 持久化数据
- [第 60 课　数据备份与恢复](docs/Day51-60/60-backup.md)　SQLite 快照 / 恢复演练 / 核对记录

## Day61-70　数据处理、统计与机器学习

- [第 61 课　数据来源与数据分析的基本过程](docs/Day61-70/61-data.md)　记录粒度 / HTML 解析 / 分析环境
- [第 62 课　NumPy 数组、索引与广播](docs/Day61-70/62-numpy.md)　形状 / 索引与切片 / 逐元素运算
- [第 63 课　pandas 的 Series 和 DataFrame](docs/Day61-70/63-pandas.md)　列与行标签 / 选择数据 / 读取 CSV
- [第 64 课　数据清洗、合并与分组](docs/Day61-70/64-cleaning.md)　缺失值 / 关联键 / 分组汇总
- [第 65 课　数据可视化与图表选择](docs/Day61-70/65-charts.md)　图形选择 / 坐标轴 / 导出 PNG
- [第 66 课　描述统计与离散程度](docs/Day61-70/66-statistics.md)　均值与中位数 / 总体和样本 / 方差
- [第 67 课　向量、点积与余弦相似度](docs/Day61-70/67-vectors.md)　长度 / 方向 / 相似度与零向量
- [第 68 课　概率、条件概率与贝叶斯公式](docs/Day61-70/68-probability.md)　先验 / 条件概率 / 后验
- [第 69 课　线性回归与预测误差](docs/Day61-70/69-linear.md)　最小二乘 / 预测值 / 误差
- [第 70 课　分类、数据集划分与评价指标](docs/Day61-70/70-classification.md)　训练与测试 / 混淆矩阵 / 精确率与召回率

## Day71-80　机器学习与语言模型

- [第 71 课　k 近邻分类](docs/Day71-80/71-knn.md)　距离 / 投票 / 特征尺度
- [第 72 课　逻辑回归、损失函数与梯度下降](docs/Day71-80/72-logistic.md)　特征权重 / 概率 / 交叉熵 / 参数更新
- [第 73 课　决策树、随机森林与提升方法](docs/Day71-80/73-trees.md)　分裂 / 纯度 / 集成学习
- [第 74 课　朴素贝叶斯与文本分类](docs/Day71-80/74-bayes.md)　条件独立 / 词频 / 平滑
- [第 75 课　K 均值聚类](docs/Day71-80/75-clusters.md)　中心点 / 分配与更新 / 初始值
- [第 76 课　数据泄漏、流水线与交叉验证](docs/Day71-80/76-pipeline.md)　训练集拟合 / 验证集变换 / 交叉验证
- [第 77 课　神经网络、激活函数与反向传播](docs/Day71-80/77-networks.md)　ReLU / 链式法则 / 批次与轮次
- [第 78 课　文本表示、词频与词向量](docs/Day71-80/78-text.md)　词袋 / TF-IDF / 稠密表示
- [第 79 课　语言模型、Transformer 与自注意力](docs/Day71-80/79-transformer.md)　词元预测 / Q、K、V / softmax / 因果遮罩
- [第 80 课　语言模型的训练、推理与采样](docs/Day71-80/80-decoding.md)　交叉熵 / 贪心和采样 / 上下文长度与缓存

## Day81-90　生成式 AI 应用开发

- [第 81 课　本地推理服务与对话接口](docs/Day81-90/81-inference.md)　模型服务 / 消息格式 / 无模型评审
- [第 82 课　提示词、示例与结构化输出](docs/Day81-90/82-prompt.md)　少样本提示 / JSON / 字段与含义检查
- [第 83 课　全文检索与语义检索](docs/Day81-90/83-retrieval.md)　二元组 / 候选排序 / 嵌入模型
- [第 84 课　检索增强生成与来源校验](docs/Day81-90/84-rag.md)　RAG / 生成草稿 / 引用编号白名单
- [第 85 课　文档切分、索引更新与检索评估](docs/Day81-90/85-chunks.md)　文档块 / 滑动窗口 / 命中率与平均倒数排名
- [第 86 课　工具调用与智能体的执行过程](docs/Day81-90/86-tools.md)　动态余位 / 只读查询 / 决策循环
- [第 87 课　多轮对话、上下文管理与权限](docs/Day81-90/87-history.md)　会话隔离 / 历史裁剪 / 写操作确认
- [第 88 课　网页问答与异常处理](docs/Day81-90/88-chat.md)　浏览器状态 / 问答路由 / 服务降级
- [第 89 课　问答评测、基线与回归测试](docs/Day81-90/89-evaluation.md)　固定问题集 / 失败分类 / 回归与留出
- [第 90 课　AI 实战　自习室手册问答](docs/Day81-90/90-handbook.md)　手册索引 / 证据展示 / 模拟生成与反例

## Day91-100　产品设计与综合实战

- [第 91 课　用户、需求与产品定位](docs/Day91-100/91-product.md)　用户角色 / 替代办法 / 价值假设
- [第 92 课　用户访谈与需求分析](docs/Day91-100/92-interviews.md)　访谈提问 / 原话与解释 / 任务定义
- [第 93 课　需求优先级与产品需求文档](docs/Day91-100/93-prd.md)　优先级估算 / 需求范围 / 验收标准
- [第 94 课　信息架构、任务流程与原型](docs/Day91-100/94-prototype.md)　卡片分类 / 树测试 / 低保真原型
- [第 95 课　界面布局、交互反馈与可访问性](docs/Day91-100/95-interface.md)　视觉层级 / 键盘操作 / 状态提示
- [第 96 课　可用性测试与问题分级](docs/Day91-100/96-usability.md)　任务观察 / 严重程度 / 修改后的复测
- [第 97 课　埋点、漏斗与转化率](docs/Day91-100/97-metrics.md)　事件定义 / 统计单位 / 步骤顺序与分母
- [第 98 课　A/B 实验、随机误差与判断](docs/Day91-100/98-experiments.md)　随机分组 / 比例差 / 置信区间与干扰
- [第 99 课　留存、单位成本与 AI 产品迭代](docs/Day91-100/99-iteration.md)　同期群 / 每次解决成本 / 可撤回的发布
- [第 100 课　综合实战　从时长筛选到智能推荐](docs/Day91-100/100-capstone.md)　需求分析 / 前后端实现 / 助手与回归测试

## 运行配套程序

安装 Python 3.12，在仓库根目录按第 30 课创建独立环境。下面用 Windows PowerShell 举例。macOS 和 Linux 可把 `py -3.12` 换成 `python3.12`，把 `.\.venv\Scripts\python.exe` 换成 `.venv/bin/python`。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn weekend.main:app --reload
```

访问 [本机示例网站](http://127.0.0.1:8000/)，用 Ctrl+C 停止服务。数据分析、机器学习和手册问答在同一环境额外安装 `requirements-data.txt`。以下命令也会检查书中的示例和综合练习。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-data.txt
.\.venv\Scripts\python.exe -m examples.handbook "预约取消怎么办"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 构建阅读站

使用 Node.js 22，运行 `npm ci` 后执行 `npm run docs:dev` 预览。修改课文后运行 `npm run book` 生成离线版，`npm run docs:test` 检查目录与示例，`npm run docs:build` 构建静态站点。Windows PowerShell 限制脚本执行时可以用 `npm.cmd`。

## 编写参考

基础篇的讲述次序和分组目录参考骆昊的 [Python-100-Days](https://github.com/jackfrued/Python-100-Days)。本书按全栈开发、AI 应用与产品设计的学习目标重新编排，示例与练习围绕这些目标编写。[阅读记录](参考仓库逐章分析.md)列出了各篇的原文链接、教学方法、取舍与勘误依据。
