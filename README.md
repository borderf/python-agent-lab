# 从 Python 到 AI 应用 · 100 天

第一次写程序时，只要三行就能算出一本书还剩多少页。接下来，你会用字典和函数给短句分类，给分类器接上网页，再让程序从样本中学习。最后做两个能接受检验的应用。DocPilot 给出答案和可核对的原文，ProcureAgent 读取采购资料，在需要审批时暂停，重启后还能继续。

**[从 Day01 开始](docs/karovia-roadmap/00-学习方法论/00-如何高效学习编程.md)**　·　[已装好 Python，从 Day05 开始](docs/karovia-roadmap/01-Python-从零到源码/实作-数字与文字.md)　·　[按项目检查进度](docs/学习导航.md)

一天围绕一个主题。有两节时先读 .1，再做 .2。先猜例子的输出，运行后换一组输入，最后合上例子做练习。项目可以分几天完成。完成 Day100 后，可以继续读架构与产品两篇，或用 Go 重做对账服务。

课程编排参考骆昊的 [Python-100-Days](https://github.com/jackfrued/Python-100-Days)。[教材来源与许可](docs/karovia-roadmap/index.md#来源与许可) · [网站阅读与本地预览](docs/文档网站使用说明.md) · [项目代码与运行说明](docs/karovia-roadmap/09-综合实战-毕业项目/项目-index.md)

<!-- syllabus -->

## 课程目录

- [Day01–Day04 · 起步与调试](#stage-preparation)
- [Day05–Day32 · Python 语言与实战](#stage-python)
- [Day33–Day35 · HTML 与 CSS](#stage-web)
- [Day36–Day45 · JavaScript 与 TypeScript](#stage-javascript)
- [Day46–Day51 · HTTP 与 FastAPI](#stage-api)
- [Day52–Day56 · SQL 与数据存储](#stage-data)
- [Day57–Day61 · React 与页面状态](#stage-react)
- [Day62–Day64 · 全栈接口与权限](#stage-delivery)
- [Day65–Day82 · 机器学习、语言模型与 DocPilot](#stage-ai)
- [Day83–Day93 · 工具调用与 ProcureAgent](#stage-agent)
- [Day94–Day100 · 可靠性、部署与毕业项目](#stage-projects)
- [进阶 · 软件架构](#stage-architecture)
- [进阶 · 产品与创业](#stage-product)
- [选修 · Go 语言与后端](#stage-go)

<a id="stage-preparation"></a>

## Day01–Day04 · 起步与调试

能在自己的电脑上运行、修改和检查一个小程序。

### Day01 · [初识 Python](docs/karovia-roadmap/00-学习方法论/00-如何高效学习编程.md)

- 程序、解释器和脚本 · 把及格规则翻译成代码 · 用边界值验证结果

### Day02 · [终端与文件路径](docs/karovia-roadmap/00-学习方法论/03-命令行终端基础.md) / [安装与运行 Python](docs/karovia-roadmap/00-学习方法论/01-环境配置完全指南.md)

- 工作目录 · 相对路径和绝对路径 · 找到配套仓库
- uv 与虚拟环境 · 选择解释器 · 排查导入错误

### Day03 · [输入、输出与注释](docs/karovia-roadmap/00-学习方法论/专题-第一个程序.md) / [单步调试](docs/karovia-roadmap/00-学习方法论/04-VSCode与AI辅助编程.md)

- print 和 input · 表达式的求值顺序 · 交互模式与脚本
- 断点和单步执行 · 检查变量 · 找到第一处错误

### Day04 · [用 Git 保存代码](docs/karovia-roadmap/00-学习方法论/02-Git与GitHub入门.md)

- 工作区和暂存区 · 比较差异 · 提交和查看历史


<a id="01--python"></a>

<a id="python"></a>

<a id="01--python从执行过程到完整程序"></a>

<a id="stage-python"></a>

## Day05–Day32 · Python 语言与实战

写出小函数、分类器和文件处理程序，再完成一份综合报告。

### Day05 · [变量与数据类型](docs/karovia-roadmap/01-Python-从零到源码/实作-数字与文字.md)

- 整数、浮点数和字符串 · 命名与赋值 · 类型转换 · 阅读进度计算器

### Day06 · [运算符与表达式](docs/karovia-roadmap/01-Python-从零到源码/专题-表达式与运算符.md)

- 四则运算、整除和求余 · 运算优先级 · 秒数换算

### Day07 · [条件判断与分支](docs/karovia-roadmap/01-Python-从零到源码/W01-语法基础.md)

- 布尔值和短路求值 · if、elif 和 else · match 模式匹配 · 分段计费

### Day08 · [循环与累计](docs/karovia-roadmap/01-Python-从零到源码/实作-循环与累计.md)

- for、range 和 while · break 和 continue · 嵌套循环

### Day09 · [分支与循环实战](docs/karovia-roadmap/01-Python-从零到源码/专题-分支循环实战.md)

- 寻找因数 · 连续阅读天数 · 整数反转 · 猜数字的策略

### Day10 · [列表的基本操作](docs/karovia-roadmap/01-Python-从零到源码/实作-列表与记录.md)

- 索引 · 增删和遍历 · 筛选成绩 · 排序与原地修改

### Day11 · [嵌套列表与复制](docs/karovia-roadmap/01-Python-从零到源码/专题-嵌套列表与复制.md)

- 列表推导式 · 对象共享和浅复制 · 统计各列成绩

### Day12 · [元组与拆包](docs/karovia-roadmap/01-Python-从零到源码/专题-元组与拆包.md)

- 打包与解包 · 交换变量 · 遍历多条记录

### Day13 · [字符串与切片](docs/karovia-roadmap/01-Python-从零到源码/实作-字符串与切片.md)

- 正负索引 · 切片步长 · 拆分、连接与文件名处理

### Day14 · [集合与去重](docs/karovia-roadmap/01-Python-从零到源码/专题-集合与去重.md)

- 成员测试 · 交集、并集和差集 · 保留第一次签到的顺序

### Day15 · [字典与频数统计](docs/karovia-roadmap/01-Python-从零到源码/W02-数据结构.md)

- 键和值 · get 与默认值 · 遍历键值对 · 统计重复订单

### Day16 · [函数与模块](docs/karovia-roadmap/01-Python-从零到源码/W03-函数与模块.md)

- 定义和调用 · 返回值 · import · 直接运行与被导入

### Day17 · [参数与作用域](docs/karovia-roadmap/01-Python-从零到源码/专题-作用域和参数.md)

- 位置参数和关键字参数 · 局部变量 · 可变默认值

### Day18 · [函数应用实战](docs/karovia-roadmap/01-Python-从零到源码/专题-函数应用实战.md)

- 提取重复逻辑 · 汇总空记录 · 把函数用作排序规则

### Day19 · [实战一　短句分类器](docs/karovia-roadmap/01-Python-从零到源码/实作-问题分类器.md)

- 手算相似度 · 最高分和平局 · 检查无匹配的输入

### Day20 · [类与实例](docs/karovia-roadmap/01-Python-从零到源码/W04-面向对象.md)

- 属性和方法 · 初始化 · self · 多个计数器

### Day21 · [组合与继承](docs/karovia-roadmap/01-Python-从零到源码/专题-类的组合与继承.md)

- 限制计数上限 · 复用对象 · 覆盖方法 · 选择设计

### Day22 · [文件读写与异常处理](docs/karovia-roadmap/01-Python-从零到源码/实作-文件与报错.md)

- 编码与文件路径 · with · try 和 except · 保留出错行号

### Day23 · [JSON 数据交换](docs/karovia-roadmap/01-Python-从零到源码/专题-JSON读写.md)

- 序列化与反序列化 · 文件读写 · 校验字段和取值

### Day24 · [CSV 与数据统计](docs/karovia-roadmap/01-Python-从零到源码/专题-CSV与统计.md)

- 带引号的逗号 · 逐行校验 · 读书记录与平均数

### Day25 · [正则表达式与文本清洗](docs/karovia-roadmap/01-Python-从零到源码/专题-正则表达式与文本清洗.md)

- 字符类和重复次数 · 整行匹配 · 分组提取 · 保留坏行

### Day26 · [日期、时间与时区](docs/karovia-roadmap/01-Python-从零到源码/专题-日期、时间与时区.md)

- 日期运算 · 跨月与闰日 · 带偏移量的时间 · 按本地日期统计

### Day27 · [装饰器与资源管理](docs/karovia-roadmap/01-Python-从零到源码/W05-装饰器与上下文.md)

- 函数对象与闭包 · 装饰时机 · 异常时的清理

### Day28 · [迭代器与生成器](docs/karovia-roadmap/01-Python-从零到源码/W06-迭代器与生成器.md)

- 可迭代对象 · iter 和 next · yield 的暂停和恢复

### Day29 · [并发与异步](docs/karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md)

- 串行等待 · 协程与任务 · 并发结果的顺序 · 限制并发量

### Day30 · [类型标注与数据校验](docs/karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md)

- 类型提示 · 运行时检查 · 数据转换与严格校验

### Day31 · [测试与发布](docs/karovia-roadmap/01-Python-从零到源码/W09-工程化与发布.md)

- 断言与参数化测试 · 模块查找路径 · 安装包验证

### Day32 · [实战二　订单报告](docs/karovia-roadmap/01-Python-从零到源码/进阶12-Python综合项目与独立验收.md)

- 读取 JSON Lines · 去重和冲突检测 · 整数分汇总 · 保护旧报告

**延伸阅读**　[CPython 指令入门](docs/karovia-roadmap/01-Python-从零到源码/W10-CPython源码导读.md) · [Python 数据清洗与 pandas 基础](docs/karovia-roadmap/01-Python-从零到源码/进阶33-Python数据清洗与pandas基础.md)


<a id="03--html-与-css"></a>

<a id="stage-web"></a>

## Day33–Day35 · HTML 与 CSS

写出能用键盘提交、窄屏也能看清的搜索表单。

### Day33 · [HTML 文档结构](docs/karovia-roadmap/03-HTML-CSS-现代Web/专题-网页的结构.md) / [表单与可访问性](docs/karovia-roadmap/03-HTML-CSS-现代Web/W01-HTML5与可访问性.md)

- 标签与层级 · 标题、列表和链接 · 浏览器中的文档树
- 标签和输入框 · 提交字段 · 键盘操作

### Day34 · [CSS 选择器与层叠](docs/karovia-roadmap/03-HTML-CSS-现代Web/专题-样式和选择器.md)

- 选择器优先级 · 属性继承 · 键盘焦点

### Day35 · [盒模型与弹性布局](docs/karovia-roadmap/03-HTML-CSS-现代Web/W02-CSS基础与Flex-Grid.md) / [响应式页面](docs/karovia-roadmap/03-HTML-CSS-现代Web/W03-CSS进阶与动画.md)

- 盒子占用的宽度 · Flex 空间分配 · 对齐与间距
- 视口与媒体查询 · 断点 · 窄屏下的搜索框

**延伸阅读**　[Tailwind 与浏览器渲染](docs/karovia-roadmap/03-HTML-CSS-现代Web/W04-Tailwind与渲染原理.md)


<a id="02--javascript-与-typescript"></a>

<a id="typescript-与-ai"></a>

<a id="stage-javascript"></a>

## Day36–Day45 · JavaScript 与 TypeScript

给表单加交互，用类型区分加载、成功和失败。

### Day36 · [JavaScript 的值和类型](docs/karovia-roadmap/02-JavaScript-从零到源码/W01-语法与类型.md)

- 声明变量 · 隐式转换和严格相等 · 检查空字符串和零

### Day37 · [数组、对象与函数](docs/karovia-roadmap/02-JavaScript-从零到源码/实作-数组对象与函数.md) / [数组转换与解构](docs/karovia-roadmap/02-JavaScript-从零到源码/W07-ES6进阶特性.md)

- 对象属性 · for…of · 函数与箭头函数
- map 和 filter · 默认值 · 展开语法与共享引用

### Day38 · [函数调用与 this](docs/karovia-roadmap/02-JavaScript-从零到源码/W02-函数与this.md) / [原型与继承](docs/karovia-roadmap/02-JavaScript-从零到源码/W04-原型与继承.md)

- 方法调用 · 回调丢失接收者 · bind
- 实例与共享方法 · 属性查找链 · 覆盖与删除

### Day39 · [作用域与闭包](docs/karovia-roadmap/02-JavaScript-从零到源码/W03-闭包与作用域.md)

- 词法作用域 · 两个独立的翻页器 · 回调捕获的变量

### Day40 · [异步与事件循环](docs/karovia-roadmap/02-JavaScript-从零到源码/W05-异步与事件循环.md)

- 同步代码 · Promise 与微任务 · await · 定时器

### Day41 · [DOM 与事件](docs/karovia-roadmap/02-JavaScript-从零到源码/W06-DOM与事件.md)

- 提交表单 · 阻止默认行为 · 更新结果列表 · 事件委托

### Day42 · [模块与导入](docs/karovia-roadmap/02-JavaScript-从零到源码/W08-模块系统与工程化.md)

- 导入和导出 · 浏览器和 Node.js · 复用同一份规则

### Day43 · [TypeScript 与页面状态](docs/karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md)

- 类型推断 · 可辨识联合 · 分支缩窄 · 校验外部输入

### Day44 · [异步请求的错误处理](docs/karovia-roadmap/02-JavaScript-从零到源码/工程案例-TS异步与模块.md)

- 并行查询 · 部分失败 · 取消和超时

### Day45 · [浏览器存储与 Worker](docs/karovia-roadmap/02-JavaScript-从零到源码/W11-浏览器存储与WebWorker.md)

- 刷新后恢复 · 缓存过期 · 消息传递

**延伸阅读**　[V8 与性能测量](docs/karovia-roadmap/02-JavaScript-从零到源码/W10-V8引擎与性能优化.md)


<a id="05--后端与接口"></a>

<a id="05--从程序到-http-服务"></a>

<a id="stage-api"></a>

## Day46–Day51 · HTTP 与 FastAPI

从浏览器跟踪一次请求，把问题分类器接到网页，能区分空结果、坏输入和服务故障。

### Day46 · [HTTP 请求与响应](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W01-HTTP与REST.md) / [用 fetch 查询数据](docs/karovia-roadmap/05-后端开发-FastAPI-Node/专题-浏览器请求实战.md)

- 方法、路径、请求头和状态码 · 查询参数
- 编码关键词 · 解析响应 · 区分空结果和请求失败

### Day47 · [程序分层与配置](docs/karovia-roadmap/05-后端开发-FastAPI-Node/进阶13-环境、分层、配置与工程交付.md) / [第一个 FastAPI 接口](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W02-FastAPI入门.md)

- 日期规则 · 业务函数与入口 · 交接日的测试
- 定义路由 · 校验参数 · 从浏览器调用 Python

### Day48 · [实战三　分类网页](docs/karovia-roadmap/05-后端开发-FastAPI-Node/实作-问题分流网页.md)

- 复用短句分类器 · 同源请求 · 显示结果和错误

### Day49 · [从输入到显示的排错练习](docs/karovia-roadmap/09-综合实战-毕业项目/项目-阶段整合任务.md)

- 分别验证函数、接口和页面 · 对照真实响应 · 缩小故障范围

### Day50 · [可靠调用外部接口](docs/karovia-roadmap/05-后端开发-FastAPI-Node/进阶14-外部数据模型、HTTP与可靠调用.md)

- 超时与重试 · 总时间预算 · 不确定结果的处理

### Day51 · [服务生命周期](docs/karovia-roadmap/05-后端开发-FastAPI-Node/进阶15-FastAPI、接口模型与服务生命周期.md)

- 应用启动与关闭 · 共享连接池 · 请求资源的清理


<a id="06--数据库与可靠工程"></a>

<a id="06--数据事务与持久状态"></a>

<a id="stage-data"></a>

## Day52–Day56 · SQL 与数据存储

用 SQL 查询数据，验证记录能保存、重复提交只生效一次。

### Day52 · [SQL 单表查询](docs/karovia-roadmap/06-数据库与工程化/专题-SQL单表查询.md)

- 建表和插入 · 条件筛选与排序 · 分组统计 · 参数绑定

### Day53 · [多表连接](docs/karovia-roadmap/06-数据库与工程化/W01-SQL与PostgreSQL.md) / [SQLite 持久化](docs/karovia-roadmap/06-数据库与工程化/进阶08-标准库文件与SQLite综合应用.md)

- 内连接与左连接 · NULL、零和缺失记录
- 跨进程读写 · 唯一约束 · 提交与回滚

### Day54 · [事务与并发更新](docs/karovia-roadmap/06-数据库与工程化/W02-索引事务锁.md)

- 读写竞争 · 条件更新 · 用受影响行数判断胜者

### Day55 · [数据库迁移](docs/karovia-roadmap/06-数据库与工程化/W04-ORM与迁移.md)

- 增加字段 · 回填历史数据 · 收紧约束 · 检查重复执行

### Day56 · [任务状态与幂等](docs/karovia-roadmap/06-数据库与工程化/进阶16-数据库、任务状态、幂等与审批.md)

- 请求标识 · 数据库唯一性 · 重复请求和内容冲突


<a id="04--react"></a>

<a id="04--react组件状态与交互"></a>

<a id="stage-react"></a>

## Day57–Day61 · React 与页面状态

把已有页面改成组件，处理加载、失败、旧请求和重试。

### Day57 · [React 组件与 JSX](docs/karovia-roadmap/04-前端框架-React/W01-React入门与JSX.md) / [状态与 Hooks](docs/karovia-roadmap/04-前端框架-React/W02-Hooks全集.md)

- 组件和属性 · 渲染列表 · 稳定的 key
- 渲染快照 · 更新队列 · 函数式更新

### Day58 · [异步请求与清理](docs/karovia-roadmap/04-前端框架-React/W03-自定义Hook与Context.md) / [共享状态与缓存](docs/karovia-roadmap/04-前端框架-React/W04-状态管理与数据获取.md)

- Effect 的清理时机 · 忽略过期响应
- 缓存键 · 空数组和未命中 · 切换团队

### Day59 · [路由与表单](docs/karovia-roadmap/04-前端框架-React/W05-路由与表单.md)

- 草稿与已提交条件 · 查询参数 · 恢复浏览历史

### Day60 · [页面测试](docs/karovia-roadmap/04-前端框架-React/W07-测试与质量.md)

- 加载、空结果与故障 · 手动控制响应顺序 · 检查可见行为

### Day61 · [测量渲染性能](docs/karovia-roadmap/04-前端框架-React/W08-性能优化.md)

- 输入延迟 · 拆分计算与渲染 · 比较优化前后

**延伸阅读**　[Next.js 的服务端与客户端组件](docs/karovia-roadmap/04-前端框架-React/W06-Next.js全栈.md) · [手写渲染器 · 生成页面](docs/karovia-roadmap/04-前端框架-React/W09-手写mini-react-v1.md) · [手写渲染器 · 保存状态](docs/karovia-roadmap/04-前端框架-React/W10-手写mini-react-v2.md)


<a id="可靠服务与-agent"></a>

<a id="07--可靠服务与部署"></a>

<a id="stage-delivery"></a>

## Day62–Day64 · 全栈接口与权限

让页面只显示有权查看的数据，能处理流式更新和重复提交。

### Day62 · [身份与权限](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W03-认证授权.md) / [Node.js 与 Hono](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W05-Node与Hono.md)

- 身份来源 · 对象级授权 · 跨团队测试
- 为页面设计接口 · 转发请求 · 筛选响应字段

### Day63 · [流式响应与实时消息](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W04-WebSocket与SSE.md)

- SSE 事件边界 · 增量显示 · 中断和重连

### Day64 · [接口测试实战](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W07-测试.md)

- 重复发送 · 更换请求号 · 对照数据库里的实际写入


<a id="07--ai-基础与原理"></a>

<a id="08--ai从模型调用到有证据的回答"></a>

<a id="stage-ai"></a>

## Day65–Day82 · 机器学习、语言模型与 DocPilot

用样本训练短句分类器，再验证问答系统给出的原文、版本与权限。

### Day65 · [样本、标签与评估](docs/karovia-roadmap/07-AI基础-Prompt与LLM/专题-样本与评估.md)

- 基线 · 精确率和召回率 · 数据划分与泄漏

### Day66 · [向量与相似度](docs/karovia-roadmap/07-AI基础-Prompt与LLM/基础-向量与相似度.md) / [从点积到矩阵](docs/karovia-roadmap/07-AI基础-Prompt与LLM/专题-向量与矩阵.md)

- 特征、点积与长度 · 余弦相似度 · 零向量
- 权重和偏置 · 维度检查 · 批量打分

### Day67 · [概率与损失](docs/karovia-roadmap/07-AI基础-Prompt与LLM/基础-概率与损失.md)

- 用 softmax 把分数变成概率 · 交叉熵 · 比较预测置信度

### Day68 · [从误差到训练](docs/karovia-roadmap/07-AI基础-Prompt与LLM/基础-从误差到训练.md)

- 有限差分 · 梯度与学习率 · 链式法则 · 过拟合

### Day69 · [实战四　训练短句分类器](docs/karovia-roadmap/07-AI基础-Prompt与LLM/专题-训练分类器.md)

- 特征提取 · 更新权重 · 在新句子上与规则比较

### Day70 · [词元、嵌入与位置](docs/karovia-roadmap/07-AI基础-Prompt与LLM/专题-词元与嵌入.md)

- 词表和编号 · 向量查表 · 词序信息

### Day71 · [注意力与下一个词的预测](docs/karovia-roadmap/07-AI基础-Prompt与LLM/W06-从零实现GPT.md)

- 查询、键和值 · 缩放点积 · 因果遮挡 · 预测目标

### Day72 · [语言模型怎样生成回答](docs/karovia-roadmap/07-AI基础-Prompt与LLM/W01-LLM全景与API.md)

- 逐步生成 · 采样与序列概率 · 流畅却错误的回答

### Day73 · [消息与结构化输出](docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶18-大模型基础、消息与结构化输出.md) / [提示词设计](docs/karovia-roadmap/07-AI基础-Prompt与LLM/W02-Prompt工程进阶.md)

- 消息角色 · JSON 解析 · 字段约束与依据
- 任务与材料分开 · 缺失信息 · 用对照题比较提示词

### Day74 · [文档解析与证据定位](docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶19-文档解析、字段抽取与证据定位.md)

- 文本和扫描页 · 字段抽取 · 原文偏移和版本

### Day75 · [检索增强生成（RAG）](docs/karovia-roadmap/07-AI基础-Prompt与LLM/W04-RAG完整实现.md)

- 切块、检索和回答 · 过滤日期与权限 · 追踪引用

### Day76 · [关键词与向量检索](docs/karovia-roadmap/06-数据库与工程化/W05-向量数据库与全文搜索.md) / [向量库与模型版本](docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶20-RAG、Embedding、向量库与权限过滤.md)

- 编号匹配 · 同义问法 · 近邻搜索
- 索引构建 · 向量空间 · 重建索引和权限过滤

### Day77 · [混合检索与重排](docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶21-混合检索、重排与RAG评测.md)

- 倒数排名融合 · 候选召回 · 重排能修正的错误

### Day78 · [检索评测与模型评审](docs/karovia-roadmap/07-AI基础-Prompt与LLM/W05-评测与LLM-as-Judge.md) / [成本与失败分析](docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶22-AI评测、提示注入、追踪与成本.md)

- 命中与名次 · 人工标注 · 检查评分偏差
- 每次成功的成本 · 失败分母 · 追踪异常

### Day79 · [装配本地问答系统](docs/karovia-roadmap/09-综合实战-毕业项目/项目-从实验到项目交付.md)

- 数据、服务和页面地址 · 离线运行 · 更换模型的条件

### Day80 · [跟踪一次带引用的问答](docs/karovia-roadmap/09-综合实战-毕业项目/专题-问答接口实战.md)

- TestClient · 鉴权、检索和答复 · 无依据时转复核

### Day81 · [实战五　DocPilot](docs/karovia-roadmap/09-综合实战-毕业项目/进阶23-项目实战一：DocPilot从零到检索系统.md)

- 导入与切块 · 按版本检索 · 引用核对 · 独立验收

### Day82 · [从搜索页面打开原文](docs/karovia-roadmap/09-综合实战-毕业项目/项目-最小全栈切片.md)

- React、BFF 和 Python 联调 · 比对来源 · 浏览器验收

**延伸阅读**　[多模态输入与视觉应用](docs/karovia-roadmap/07-AI基础-Prompt与LLM/进阶31-多模态输入与视觉应用.md)


<a id="08--agent-与受控执行"></a>

<a id="09--agent状态工具与受控执行"></a>

<a id="stage-agent"></a>

## Day83–Day93 · 工具调用与 ProcureAgent

从一次工具调用开始，逐步实现审批、暂停、恢复与审查。

### Day83 · [工具调用与结果回填](docs/karovia-roadmap/07-AI基础-Prompt与LLM/W03-Function-Calling与Tool-Use.md)

- 模型提出调用 · 应用校验参数 · 执行和回填

### Day84 · [什么时候需要 Agent](docs/karovia-roadmap/08-AI-Agent-框架与源码/W01-Agent全景与5模式.md) / [手写工具循环](docs/karovia-roadmap/08-AI-Agent-框架与源码/W02-手写Agent不用框架.md)

- 固定流程与动态选择 · 明确停止条件
- 保存观察 · 处理失败 · 限制调用次数

### Day85 · [根据查询结果决定下一步](docs/karovia-roadmap/08-AI-Agent-框架与源码/专题-工具循环实战.md) / [同时调用多个工具](docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md)

- 从书名追到作者 · 缺失记录 · 调用轨迹
- 请求标识 · 乱序返回 · 处理缺失结果

### Day86 · [LangGraph 节点与条件分支](docs/karovia-roadmap/08-AI-Agent-框架与源码/W03-LangGraph入门.md)

- 状态和节点 · 条件边 · 零预算与缺失预算 · 运行一张图

### Day87 · [并行检查与合并](docs/karovia-roadmap/08-AI-Agent-框架与源码/W04-LangGraph进阶.md) / [暂停与恢复](docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md)

- 分支结果 · 重复和冲突 · 合并函数
- 检查点 · 人工复核 · 版本变更后重新审批

### Day88 · [MCP 工具协议](docs/karovia-roadmap/08-AI-Agent-框架与源码/W05-MCP协议详解.md) / [跨系统调用](docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶27-MCP与跨系统工具边界.md)

- 工具发现 · 请求与响应 · 编号匹配
- 适配器与身份 · 超时 · 未知执行结果

### Day89 · [Agent SDK 与接口适配](docs/karovia-roadmap/08-AI-Agent-框架与源码/W06-Claude与OpenAI-Agent-SDK.md)

- 隔离供应商格式 · 统一事件 · 对照测试

### Day90 · [多 Agent 分工](docs/karovia-roadmap/08-AI-Agent-框架与源码/W07-多Agent协作.md) / [并行任务与合并](docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶28-Multi-Agent的分工、并行与合并.md)

- 合同和预算 · 共同输入 · 汇总依据
- 核对版本 · 缺项处理 · 与单流程比较

### Day91 · [浏览器自动化与结果验证](docs/karovia-roadmap/08-AI-Agent-框架与源码/W08-浏览器与Computer-Use.md)

- 页面操作 · 防止误读旧结果 · 核对服务端记录

### Day92 · [Agent 评测](docs/karovia-roadmap/08-AI-Agent-框架与源码/W09-Agent评测.md) / [追踪一次工具调用](docs/karovia-roadmap/08-AI-Agent-框架与源码/W10-可观测性.md)

- 结论和过程分开评分 · 必需步骤与先后关系
- 记录时间线 · 并行耗时 · 找到影响总时长的步骤

### Day93 · [实战六　ProcureAgent](docs/karovia-roadmap/09-综合实战-毕业项目/进阶26-项目实战二：ProcureAgent审查系统.md)

- 证据与审查 · 人工批准 · 重启恢复 · 防止重复执行

**延伸阅读**　[LangGraph 源码阅读](docs/karovia-roadmap/08-AI-Agent-框架与源码/W11-LangGraph源码导读.md) · [封装一个工具注册表](docs/karovia-roadmap/08-AI-Agent-框架与源码/W12-写mini-agent-sdk.md)


<a id="09--综合项目"></a>

<a id="10--综合项目与独立迁移"></a>

<a id="stage-projects"></a>

## Day94–Day100 · 可靠性、部署与毕业项目

为已有作品加缓存和故障处理，完成部署演练，再换一组资料独立交付。

### Day94 · [Redis 与缓存](docs/karovia-roadmap/06-数据库与工程化/W03-Redis全集.md)

- 缓存键 · 过期时间 · 数据变更与撤权

### Day95 · [定位服务延迟](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W06-限流缓存日志.md) / [熔断与降级](docs/karovia-roadmap/05-后端开发-FastAPI-Node/进阶35-熔断降级与弹性模式.md)

- 排队和查询 · 连接持有时间 · 日志关联
- 连续失败 · 恢复探测 · 保留可用的检索结果

### Day96 · [可复现的依赖环境](docs/karovia-roadmap/05-后端开发-FastAPI-Node/进阶32-依赖安全与供应链.md) / [用 Docker 部署服务](docs/karovia-roadmap/05-后端开发-FastAPI-Node/W08-Docker部署.md)

- 锁文件与平台差异 · 排查安装失败
- 镜像与容器 · 端口映射 · 检查运行状态

### Day97 · [可观测性与可靠性](docs/karovia-roadmap/06-数据库与工程化/进阶17-部署、可观测性与可靠性.md) / [评测与故障演练](docs/karovia-roadmap/09-综合实战-毕业项目/项目-评测与故障演练.md)

- 服务就绪与业务成功 · 可用性目标
- 固定输入 · 模拟超时 · 记录恢复前后的差异

### Day98 · [逐笔对账与试点评审](docs/karovia-roadmap/09-综合实战-毕业项目/项目-逐笔对账与试点评审.md)

- 按编号比较 · 缺失与金额差异 · 判断是否扩大试点

### Day99 · [源码阅读与改造](docs/karovia-roadmap/09-综合实战-毕业项目/项目-源码阅读与改造.md)

- 从测试找到调用路径 · 改一条边界规则 · 回归验证

### Day100 · [毕业项目　发布规范助手](docs/karovia-roadmap/09-综合实战-毕业项目/项目-毕业项目与交付验收.md)

- 迁移资料与业务规则 · 验证版本、团队和依据 · 独立交付

**延伸阅读**　[Kubernetes 与监控](docs/karovia-roadmap/06-数据库与工程化/W06-K8s与监控.md)


<a id="架构产品与创业"></a>

<a id="stage-architecture"></a>

## 进阶 · 软件架构

用同一个作品解释边界、容量、可靠性与演进取舍。

### 画出系统边界

- [架构职责与决策方法](docs/karovia-roadmap/11-软件架构/01-架构职责与决策方法.md)　导入资料时查询变慢，要不要拆服务？
- [运行时、网络与资源边界](docs/karovia-roadmap/11-软件架构/02-运行时网络与资源边界.md)　请求已经发出，时间花到哪里去了？
- [领域建模、模块与服务边界](docs/karovia-roadmap/11-软件架构/03-领域建模模块与服务边界.md)　哪个模块负责判断制度有效？
- [接口契约与跨系统集成](docs/karovia-roadmap/11-软件架构/04-接口契约与跨系统集成.md)　接口里一个数字为什么容易引起误解？

### 分析并发、性能与故障

- [数据库设计、事务与并发正确性](docs/karovia-roadmap/11-软件架构/05-数据库设计事务与并发正确性.md)　同时批准和改价，怎样避免旧决定生效？
- [缓存、检索与数据生命周期](docs/karovia-roadmap/11-软件架构/06-缓存检索与数据生命周期.md)　删除了原文，为什么还能搜到摘要？
- [消息、任务与分布式一致性](docs/karovia-roadmap/11-软件架构/07-消息任务与分布式一致性.md)　数据库提交了，消息没发出去怎么办？
- [性能分析、容量与成本](docs/karovia-roadmap/11-软件架构/08-性能分析容量与成本.md)　四十个请求每秒，需要多少并发？
- [可靠性、可观测性与故障恢复](docs/karovia-roadmap/11-软件架构/09-可靠性可观测性与故障恢复.md)　备份成功等于能恢复吗？

### 从技术选择到架构评审

- [安全、多租户与隐私边界](docs/karovia-roadmap/11-软件架构/10-安全多租户与隐私边界.md)　两个团队都上传了编号为 7 的文件
- [部署发布与渐进式演进](docs/karovia-roadmap/11-软件架构/11-部署发布与渐进式演进.md)　新旧版本同时在线，怎样改数据库？
- [AI系统架构与技术选型](docs/karovia-roadmap/11-软件架构/12-AI系统架构与技术选型.md)　给制度查询加模型，到底改善了什么？
- [架构评审、技术领导与协作](docs/karovia-roadmap/11-软件架构/13-架构评审技术领导与协作.md)　怎样写一份别人能复查的架构决定？
- [综合架构实战与阶段答辩](docs/karovia-roadmap/11-软件架构/14-综合架构实战与阶段答辩.md)　三组请求记录够不够支持拆服务？


<a id="stage-product"></a>

## 进阶 · 产品与创业

从用户任务一路推到采用、经营与投入决定。

### 验证谁需要这个功能

- [产品型工程师与机会判断](docs/karovia-roadmap/12-产品与创业/01-产品型工程师与机会判断.md)　用户需要更快的回答，还是更容易核对的出处？
- [用户研究、访谈与证据整理](docs/karovia-roadmap/12-产品与创业/02-用户研究访谈与证据整理.md)　访谈里哪一句可以接着追问？
- [市场定位、价值主张与商业假设](docs/karovia-roadmap/12-产品与创业/03-市场定位价值主张与商业假设.md)　用户为什么要放弃已有的收藏夹？
- [需求优先级、产品规格与路线图](docs/karovia-roadmap/12-产品与创业/04-需求优先级产品规格与路线图.md)　先做自动摘要，还是先把日期放到结果旁？

### 交付与验证效果

- [交互设计、可用性与无障碍](docs/karovia-roadmap/12-产品与创业/05-交互设计可用性与无障碍.md)　让用户在复制数字前看见适用日期
- [全栈开发与最小产品交付](docs/karovia-roadmap/12-产品与创业/06-全栈开发与最小产品交付.md)　只做一个能独立完成的任务
- [指标、埋点、漏斗与留存](docs/karovia-roadmap/12-产品与创业/07-指标埋点漏斗与留存.md)　三个人里到底有几个人独立完成？
- [实验设计与产品迭代](docs/karovia-roadmap/12-产品与创业/08-实验设计与产品迭代.md)　怎样判断新版日期入口有没有帮助？
- [AI产品体验、评估与人工协作](docs/karovia-roadmap/12-产品与创业/09-AI产品体验评估与人工协作.md)　AI 有答案时，人还要检查什么？

### 判断是否继续投入

- [定价、单位经济与现金流](docs/karovia-roadmap/12-产品与创业/10-定价单位经济与现金流.md)　每月收 2000 元，首月能剩多少？
- [获客、销售与客户成功](docs/karovia-roadmap/12-产品与创业/11-获客销售与客户成功.md)　谁在用，谁批准，谁付钱？
- [运营交付、协作与经营边界](docs/karovia-roadmap/12-产品与创业/12-运营交付协作与经营边界.md)　制度更新以后，谁负责让答案跟着变？
- [创业路径、资源配置与决策](docs/karovia-roadmap/12-产品与创业/13-创业路径资源配置与决策.md)　只有两个人，下一周应该验证什么？
- [综合产品实战与创业验证](docs/karovia-roadmap/12-产品与创业/14-综合产品实战与创业验证.md)　该扩大试点，还是再验证一次？


<a id="10--go-语言补充"></a>

<a id="go-语言补充"></a>

<a id="stage-go"></a>

## 选修 · Go 语言与后端

用同一份对账输入比较类型、内存、并发与服务契约。

### 用 Go 表达数据和行为

- [程序与类型](docs/karovia-roadmap/10-Go语言补充/01-程序与类型.md)　用 Go 把 199 分显示成 1.99 元
- [集合与值语义](docs/karovia-roadmap/10-Go语言补充/02-集合与值语义.md)　复制切片后改一笔，原账单会变吗？
- [方法与接口](docs/karovia-roadmap/10-Go语言补充/03-方法与接口.md)　哪种方法能改到原账单？
- [输入与错误](docs/karovia-roadmap/10-Go语言补充/04-输入与错误.md)　文件中的金额读不出来，怎样告诉调用者？

### 测试、服务和性能

- [逐笔对账与测试](docs/karovia-roadmap/10-Go语言补充/05-逐笔对账与测试.md)　用同一份数据比较 Go 和 Python
- [并发与取消](docs/karovia-roadmap/10-Go语言补充/06-并发与取消.md)　不再需要查询结果时怎样停止工作？
- [HTTP服务与契约](docs/karovia-roadmap/10-Go语言补充/07-HTTP服务与契约.md)　怎样验证 Go 接口返回了什么？
- [性能与架构取舍](docs/karovia-roadmap/10-Go语言补充/08-性能与架构取舍.md)　对账变慢，先优化哪一步？

<!-- /syllabus -->

## 第一次开始

刚开始可以先用纸笔做第一课。下面的命令用于准备配套仓库，等学到环境配置再运行。只要能运行 Python 并打印出 100，就能开始 Python 练习。

在终端用 `uv --version` 确认工具可用。首次使用时可按系统选择安装方式。[uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/)

从仓库根目录执行下列命令，按锁文件准备项目的 Python 3.12 环境。教程统一使用 `--frozen` 复用已锁定版本，不在运行示例时重新解析或改写锁文件；主动升级依赖时再单独更新与验证锁文件：

```powershell
uv sync --frozen --inexact
uv run --frozen python -X utf8 -m practice.python_ai_course.preflight
uv run --frozen python -m pytest practice/python_ai_course/checks_week01.py -q -k "name or format"
```

最后一条确认配套练习可以运行。第一次写代码从 [变量与数据类型](docs/karovia-roadmap/01-Python-从零到源码/实作-数字与文字.md)开始。

## 学完函数、类型和测试后再改订单项目

到 [Python 综合项目](docs/karovia-roadmap/01-Python-从零到源码/进阶12-Python综合项目与独立验收.md)时，打开[整数分迁移练习](practice/python_ai_course/练习说明.md#从旧订单迁移到整数分)，只实现 [week01_orders.py](practice/python_ai_course/week01_orders.py) 的 `total_amount_cents`，用下面的命令验证空输入、按状态汇总和换一组金额：

```powershell
uv run --frozen python -m pytest practice/python_ai_course/checks_week01.py -q -k "money_total or money_not_hardcoded"
```

起始代码在这里抛出 `NotImplementedError`，实现后应通过。同一批订单随后会用于去重、报告、HTTP 接口和只读工具。

## 独立实现AI项目

Day81 提供[从空文件完成DocPilot的20步](docs/karovia-roadmap/09-综合实战-毕业项目/进阶23-项目实战一：DocPilot从零到检索系统.md)，Day85 提供[工具循环的12步](docs/karovia-roadmap/08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md#42-从零-12-步写出可验收的工具循环)。[学习者验收](tests/learner/练习说明.md)可以导入你的模块，逐步检查资料、切块、权限、日期、引用、工具执行、模型故障、幂等与跨进程恢复；默认 `pytest` 通过不代表这些任务完成。

## 需要时打开

| 当前任务 | 入口 |
| --- | --- |
| 找章节、决定下一步 | [学习导航](docs/学习导航.md) · [Python 与 AI 工程进阶](docs/karovia-roadmap/01-Python-从零到源码/Python-教材目录.md) · [AI 基础原理](docs/karovia-roadmap/07-AI基础-Prompt与LLM/AI-教材目录.md) · [TypeScript 与 AI 交付](docs/karovia-roadmap/02-JavaScript-从零到源码/TS-教材目录.md) · [软件架构](docs/karovia-roadmap/11-软件架构/教材目录.md) · [产品与创业](docs/karovia-roadmap/12-产品与创业/教材目录.md) |
| 练语言、找代码位置 | [语言检查表](docs/karovia-roadmap/01-Python-从零到源码/Python-附录C-Python能力检查表.md) · [章节实验区](practice/chapter_labs/练习说明.md) · [配套练习及检查文件](practice/python_ai_course/练习说明.md) |
| 实现两份 AI 作品 | [从实验到项目交付](docs/karovia-roadmap/09-综合实战-毕业项目/项目-从实验到项目交付.md) · [虚构数据与可运行实验](practice/enterprise_ai/虚构数据说明.md) · [接口、工具与审批规格](docs/karovia-roadmap/09-综合实战-毕业项目/项目-项目实践规格.md) |
| 比较语言、做架构与试点决定 | [Go 语言与后端原理](docs/karovia-roadmap/10-Go语言补充/教材目录.md) · [逐笔对账与试点评审](docs/karovia-roadmap/09-综合实战-毕业项目/项目-逐笔对账与试点评审.md) |
| 读源码、换场景做一次交付 | [源码阅读与改造](docs/karovia-roadmap/09-综合实战-毕业项目/项目-源码阅读与改造.md) · [毕业项目与交付验收](docs/karovia-roadmap/09-综合实战-毕业项目/项目-毕业项目与交付验收.md) |
| 验收与复盘 | [项目里程碑](docs/karovia-roadmap/01-Python-从零到源码/Python-附录E-项目里程碑与交付检查.md) · [评测与故障演练](docs/karovia-roadmap/09-综合实战-毕业项目/项目-评测与故障演练.md) · [学习记录模板](docs/karovia-roadmap/01-Python-从零到源码/Python-附录D-学习记录模板.md) |

接口与持久化参考切片从 `uv sync --frozen --group web --inexact` 开始；LangGraph、向量库、MCP 和 PostgreSQL 分别安装对应可选组，命令见项目装配手册。默认 `uv run --frozen python -m pytest` 会跳过未安装组的集成实验。使用模块入口使仓库根目录在导入路径中；直接调用 pytest 命令可能找不到 practice。GitHub 的 Python 工作流安装 web、agent、vector、mcp 组，检查教材及这些离线集成；外部模型、PostgreSQL 服务与 Docker 另按实际环境验收。

## 当前验证状态

| 范围 | 已能证明 | 仍需环境/未验证 |
| --- | --- | --- |
| Python 教材 | 离线示例、契约与静态检查 | 真实模型、PostgreSQL、Docker、部署 |
| Go 配套 | 语言小程序、逐笔对账 CLI、HTTP 处理器、取消实验与离线测试 | 大批次容量、并发批处理与实际业务接入 |
| TS 示例 | typecheck、单元/集成/React/server 测试、BFF→Python HTTP | Playwright 浏览器交互、真实供应商流 |
| 最小全栈宿主 | React 页面、BFF、Python 搜索、来源面板 | 独立来源页、真实浏览器证据 |
| 架构/产品 | 结构检查、案例与算例 | 真实负载、客户访谈、支付与经营结果 |

“可运行配套”“需装配”“待实现目标”按上表区分；静态检查通过不等于外部环境已经打通。

## 常用命令

```powershell
# 运行已有的订单集合示例
uv run --frozen python -m python_agent_lab.basics.basic_collections

# 验证已实现的仓库代码；配套 TODO 用上面的显式路径检查
uv run --frozen python -m pytest

# 检查教材结构、本地链接和配套实验
uv run --frozen python -X utf8 scripts/verify_learning_tracks.py
```
