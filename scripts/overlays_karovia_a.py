"""原课 00–04 章（50 页）的导学条目。"""

K00 = "karovia-roadmap/00-学习方法论/"
K01 = "karovia-roadmap/01-Python-从零到源码/"
K02 = "karovia-roadmap/02-JavaScript-从零到源码/"
K03 = "karovia-roadmap/03-HTML-CSS-现代Web/"
K04 = "karovia-roadmap/04-前端框架-React/"

ENTRIES = {
    # ---------------- 00 学习方法论 ----------------
    K00 + "00-如何高效学习编程.md": {
        "level": "快读（方法总纲）",
        "time": "20 分钟",
        "prereq": ["roadmap"],
        "principles": [
            "编程能力来自“主动提取”而非“重复阅读”：看懂代码不算会，能闭卷写出机制、跑出反例、讲清为什么才算会。",
            "学习顺序应按“依赖图”而不是“目录顺序”：原理（机制）→ 最小实验 → 项目需求 → 回补语法细节；避免在环境配置与工具选择上无限打转。",
        ],
        "task": [
            "按系统主线的每周 12 小时模板，安排自己接下来两周的具体时间段。",
            "选一个你已经“看过但写不出”的知识点，用五步法（状态→不变量→反例→实验→复述）重新过一遍。",
        ],
        "next": ["roadmap", "k:00/06"],
        "next_note": "结合费曼学习法建立自己的闭卷复盘习惯",
    },
    K00 + "01-环境配置完全指南.md": {
        "level": "快读 · 按需查",
        "time": "30 分钟（做到能跑测试即可）",
        "prereq": ["roadmap"],
        "principles": [
            "环境配置的目标不是“装全所有工具”，而是能稳定复现三件事：Python 3.12 虚拟环境、Node 22、以及仓库自带测试命令。",
            "依赖要隔离且锁定版本：项目用 `pyproject.toml`/`requirements*.txt` 固定版本，避免“我机器能跑”的版本漂移；遇到权限或路径问题优先用项目内目录与虚拟环境。",
        ],
        "task": [
            "用 Python 3.12 创建虚拟环境，执行 `pip install -e \".[agent]\"`（或 `pip install -r requirements.txt -r requirements-agent.txt`），跑通 `python -m unittest discover -s tests -v`。",
            "确认 `node --version` 为 22.x 且 `npm ci` 后 `npm run docs:test` 通过。",
        ],
        "next": ["k:00/02", "p:python"],
        "next_note": "环境就绪后学 Git 与命令行，再进入 Python 主课",
    },
    K00 + "02-Git与GitHub入门.md": {
        "level": "快读 · 动手为主",
        "time": "35 分钟",
        "prereq": ["k:00/03"],
        "principles": [
            "Git 的核心模型是**提交快照的有向无环图 + 分支指针**：提交不可变，分支只是可移动指针；理解这个模型后 rebase/merge/reset 就不再是背命令。",
            "回滚安全原则：不要对已共享的历史做 `push --force`；用新提交 revert 而不是改写历史；提交前看 `git diff --staged`，不把密钥与临时文件提交进仓库。",
        ],
        "task": [
            "为本仓库创建分支，做一次小改动（例如新增一个测试），用 `git diff`/`git status` 核对后提交。",
            "练习一次“改坏了 → 用 `git restore` 恢复工作区”和“提交错了 → 用 `git revert` 生成反向提交”。",
        ],
        "next": ["k:00/03", "k:00/04"],
        "next_note": "掌握命令行与编辑器后再开始写代码",
    },
    K00 + "03-命令行终端基础.md": {
        "level": "快读 · 按需查",
        "time": "30 分钟",
        "prereq": [],
        "principles": [
            "命令行是**以进程为单位的组合工具**：管道 `|` 把前一个进程的 stdout 接到后一个进程的 stdin，重定向 `>`/`>>`/`2>` 控制输出流向；理解 stdin/stdout/stderr 三通道比背命令重要。",
            "路径与退出码是自动化的基础：相对路径相对于当前工作目录、`..` 是上级；退出码 `0` 表示成功、非 `0` 表示失败，脚本与 CI 靠它判断成败。",
        ],
        "task": [
            "在仓库根目录运行：`python -m unittest tests.test_principles_lab 2>&1 | tail -n 5`，并解释 `2>&1` 与管道各自做了什么。",
            "用 `echo $?` 查看上一条命令退出码，故意跑一个失败测试观察非零退出码。",
        ],
        "next": ["k:00/04", "k:00/02"],
        "next_note": "接着配置编辑器与 AI 辅助编程",
    },
    K00 + "04-VSCode与AI辅助编程.md": {
        "level": "快读 · 按需查",
        "time": "25 分钟",
        "prereq": ["k:00/01"],
        "principles": [
            "AI 辅助编码的正确分工：让 AI 解释报错、生成样板测试、做小步重构；**核心不变量、权限边界、幂等与事务设计必须自己推**，因为 AI 看不到你系统的全部约束。",
            "用 AI 生成的代码要过三关：能通过现有测试、能解释每一行为什么这么写、边界输入（空值/超长/恶意输入）有测试覆盖；不要直接粘贴 `eval`、动态拼接 SQL、关闭校验的代码。",
        ],
        "errata": [
            "原文末尾“进入下一章《01 - 编程基础》”指向的章节不存在，已修正为指向 01 Python 总纲。",
        ],
        "task": [
            "让 AI 解释 `examples/principles_lab.py` 里的 `safe_calc`，然后自己补充一个它没想到的恶意表达式测试并确认被拒绝。",
            "配置编辑器使用项目虚拟环境解释器，确认能跳转到 `examples/` 与 `src/` 的定义。",
        ],
        "next": ["k:01/总纲", "k:00/06"],
        "next_note": "方法与环境就绪后，正式进入 Python 章",
    },
    K00 + "05-GitHub项目精选-入门导航.md": {
        "level": "选读（按需查）",
        "time": "15 分钟",
        "prereq": ["k:00/02"],
        "principles": [
            "读开源项目不是从 README 一路看到源码：先看**解决什么问题、目录结构、入口文件、测试怎么跑**，再沿一条调用链读下去。",
            "判断项目是否适合学习：最近提交是否活跃、有没有测试与 CI、依赖是否清晰、License 是否允许你的用途；收藏夹里的项目不等于学会。",
        ],
        "task": [
            "从清单挑 1 个与你阶段匹配的小项目，跑通它的测试，并记录“入口文件 → 核心模块 → 测试文件”的路径图。",
        ],
        "next": ["k:00/07", "roadmap"],
        "next_note": "把选项目的时间花在精读与动手上",
    },
    K00 + "06-费曼学习法与笔记系统.md": {
        "level": "精读 · 方法核心",
        "time": "20 分钟",
        "prereq": ["roadmap"],
        "principles": [
            "费曼学习法的可操作版本：**合上资料，用 5 句话向一个没学过的人讲清机制 + 一个反例 + 一个不变量**；讲不清的地方就是知识漏洞，而不是“记不住”。",
            "笔记要面向“未来自己”的可检索问答而不是抄写：每篇原理只记三样——核心公式/状态图、反例、对应测试名；其余交给资料检索。",
        ],
        "task": [
            "任选已读完的一篇原理（如原理 02），不看资料写 5 句话总结并录一段 1 分钟口述，对照原文标出漏掉的点。",
            "把系统主线的“闭卷自测”纳入每周复盘，答错的题记成下周第一项任务。",
        ],
        "next": ["f:index", "k:00/07"],
        "next_note": "用五步法开始读原理精讲",
    },
    K00 + "07-反向工程别人的代码.md": {
        "level": "选读 · 方法",
        "time": "20 分钟",
        "prereq": ["k:00/02"],
        "principles": [
            "反向工程的核心方法是**提出可验证的假设并做最小实验**：先猜调用链，再在关键函数下断点/打日志/写最小复现，用运行结果修正理解。",
            "读源码必须锁定版本：先 `git checkout` 到与你安装包一致的 tag/commit，再看文件；否则你读的 `main` 可能已经重构（例如某些包入口文件只剩 re-export）。",
        ],
        "task": [
            "在 `examples/principles_lab.py` 中挑一个函数，用最小脚本调用并打印中间状态验证你的理解，再写一个测试固定这个行为。",
        ],
        "next": ["k:01/总纲", "roadmap"],
        "next_note": "开始 Python 章系统学习",
    },

    # ---------------- 01 Python ----------------
    K01 + "01-Python总纲.md": {
        "level": "导航页 · 快读",
        "time": "10 分钟",
        "prereq": ["f:02", "roadmap"],
        "principles": [
            "Python 章 10 周按“语言机制 → 工程化 → 解释器原理”递进：W01–W03 语法与函数、W04–W06 对象模型与迭代协议、W07 并发异步、W08 类型与校验、W09 工程化、W10 解释器内部。",
            "有后端经验者可快读 W01–W03，但 W04–W08 必须精读：装饰器、生成器、`async/await`、Pydantic 是后面 FastAPI 与 Agent 循环的地基。",
        ],
        "task": [
            "主线第 06–15 课已合并 Python 语法、原理与导入实验。按课末结果检查掌握程度。",
            "先读原理 02 再进入 W04，遇到不懂的魔术方法与协程调度回原理页对照。",
        ],
        "next": ["f:02", "k:01/W01"],
        "next_note": "先建立对象模型与事件循环直觉，再逐周学",
    },
    K01 + "11-GitHub项目精选-Python.md": {
        "level": "选读",
        "time": "15 分钟",
        "prereq": ["k:01/总纲"],
        "principles": [
            "挑 Python 项目学习时优先看“测试完善、结构清晰”的小型工具库，而不是巨型框架；能跑通测试并改一个小功能，胜过读十个仓库。",
        ],
        "task": [
            "选 1 个库跑通测试并画出模块依赖图；对照本仓库 `pyproject.toml` 看它如何声明包结构与依赖。",
        ],
        "next": ["k:01/W09", "roadmap"],
        "next_note": "工程化周会用到这类项目结构经验",
    },
    K01 + "W01-语法基础.md": {
        "level": "快读 / 按诊断跳过",
        "time": "30 分钟",
        "prereq": ["f:02"],
        "principles": [
            "变量是**对象引用**而非值盒子：`a = [1]; b = a` 后两者指向同一列表，改 `b` 会改 `a`；不可变对象（int/str/tuple）重新赋值只是让变量指向新对象。",
            "`is` 比较身份（是否为同一对象）、`==` 比较值；小整数/短字符串驻留让 `is` 偶尔“看起来对”，但绝不能用来比较值相等。",
        ],
        "task": [
            "输入一段文字，用 `strip()` 去掉首尾空白。分别打印处理前后的长度，检查空字符串走哪个分支。",
            "用 `for` 处理 `[\"VPN\", \" \", \"邮箱\"]`，只统计去掉空白后仍有内容的条目。结果应为 2。",
        ],
        "next": ["k:01/W02", "f:02"],
        "next_note": "进入容器数据结构与引用语义",
    },
    K01 + "W02-数据结构.md": {
        "level": "快读 / 按诊断跳过",
        "time": "35 分钟",
        "prereq": ["f:02", "k:01/W01"],
        "principles": [
            "列表/字典/集合是**可变容器**，tuple/frozenset/str 是不可变容器；只有可哈希（不可变且相等对象哈希相同）的对象才能做 dict 的键或 set 的元素。",
            "列表尾部 append/pop 均摊 O(1)，头部 insert(0)/pop(0) 是 O(n)；字典/集合基于哈希表平均 O(1) 查找，但哈希冲突严重或频繁扩容时退化。",
            "`sorted` 返回新列表、`list.sort` 原地排序；切片是浅拷贝，嵌套列表的切片拷贝仍共享内层对象。",
        ],
        "task": [
            "构造一个“列表头部插入 vs 尾部追加”的耗时对比（各 5 万次），用 `time.perf_counter()` 量化差异。",
            "写一个函数安全地对嵌套字典做默认值更新（不用可变默认参数），并测试多次调用互不污染。",
        ],
        "next": ["k:01/W03", "f:02"],
        "next_note": "进入函数、作用域与模块组织",
    },
    K01 + "W03-函数与模块.md": {
        "level": "快读 / 按诊断跳过",
        "time": "35 分钟",
        "prereq": ["f:02", "k:01/W02"],
        "principles": [
            "Python 参数传递是**按对象引用传递**：函数内重新绑定形参不影响调用方，但修改可变对象内容会影响调用方。",
            "作用域按 LEGB（Local → Enclosing → Global → Builtin）查找；闭包捕获的是**变量绑定**而非定义时的值，循环里创建函数并晚调用会看到循环结束后的最终值（用默认参数或工厂函数固定）。",
            "`if __name__ == '__main__'` 保证模块被导入时不执行脚本逻辑；包通过 `__init__.py` 与模块路径组织。",
        ],
        "task": [
            "写一个闭包计数器（每次调用 +1），再写一个循环创建 3 个 lambda 的陷阱示例并修复。",
            "把一个小脚本拆成可导入模块并加 `if __name__ == '__main__'` 入口，验证导入无副作用。",
        ],
        "next": ["k:01/W04", "f:02"],
        "next_note": "进入面向对象与对象模型",
    },
    K01 + "W04-面向对象.md": {
        "level": "精读",
        "time": "50 分钟",
        "prereq": ["f:02", "k:01/W03"],
        "principles": [
            "`__init__` 只负责初始化实例，真正创建实例的是 `__new__`；属性查找顺序：实例 `__dict__` → 类属性 → 基类，方法调用会绑定 `self` 形成方法对象。",
            "魔术方法是**协议钩子**：`__eq__` 定义值相等、`__hash__` 定义哈希（重写 `__eq__` 后默认 `__hash__` 变为 None，需要可哈希时必须显式成对实现）；`__repr__` 面向调试，`__str__` 面向用户。",
            "`@property` 把方法伪装成属性做校验/计算；`@classmethod` 接收 `cls` 常做替代构造器；`@staticmethod` 只是放在类命名空间里的普通函数。",
        ],
        "errata": [
            "原文末尾“下周是 W01 阶段的高潮”表述有误：W05 是前 5 周阶段的小结而非整个 Python 章结束，已修正。",
        ],
        "task": [
            "实现一个 `Money` 类：支持相等比较、可哈希、`__repr__`，并写测试验证放入 set 后相同金额去重。",
            "用 `@property` 实现带范围校验的字段，验证非法赋值抛异常且不污染旧值。",
        ],
        "next": ["k:01/W05", "f:02"],
        "next_note": "进入装饰器与上下文管理器",
    },
    K01 + "W05-装饰器与上下文.md": {
        "level": "精读",
        "time": "50 分钟",
        "prereq": ["f:02", "k:01/W04"],
        "principles": [
            "装饰器本质是**高阶函数**：`@deco` 等价于 `fn = deco(fn)`；带参数装饰器多一层闭包（`retry(times=3)` 返回真正的 decorator）。`@wraps` 复制原函数的名字和文档等信息，并让包装器的 `__wrapped__` 指向原函数。",
            "上下文管理器协议是 `__enter__` 返回绑定值、`__exit__(exc_type, exc, tb)` 负责清理；`__exit__` 返回真值会**吞掉异常**，通常应返回 `None/False` 让异常继续传播，清理放 `try/finally`。",
            "`@contextmanager` 把生成器变成上下文管理器：`yield` 之前是进入逻辑，之后是退出逻辑；必须把清理放在 `finally` 中，否则代码块抛异常时清理不会执行（原课 `bad_timer` 正是反例）。",
        ],
        "task": [
            "跑 `python -m unittest tests.test_basics -v`，对照 `src/python_agent_lab/basics/basic_decorator.py` 与 `basic_context_manager.py` 说明修复前后差异。",
            "用 `retry_with_budget`（`examples/principles_lab.py`）实现带截止时间的重试，并测试：不可重试异常只调用一次、超预算抛 `DeadlineExceeded`。",
        ],
        "next": ["k:01/W06", "f:02"],
        "next_note": "理解迭代协议与生成器状态机",
    },
    K01 + "W06-迭代器与生成器.md": {
        "level": "精读",
        "time": "45 分钟",
        "prereq": ["f:02", "k:01/W05"],
        "principles": [
            "迭代协议：可迭代对象实现 `__iter__` 返回迭代器，迭代器实现 `__next__` 并在耗尽时抛 `StopIteration`；`for` 循环就是不断调用 `next()` 直到捕获 `StopIteration`。",
            "生成器函数调用时**不执行函数体**，只返回生成器对象；第一次 `next()` 才开始执行到第一个 `yield` 并挂起现场，因此生成器只能消费一次，重复遍历需重新创建。",
            "`yield from` 把子生成器委托出去并把它的 `return` 值作为表达式结果；生成器表达式是惰性求值，若其中嵌套的 lambda 引用循环变量会**晚绑定**（读到循环结束后的最终值），立即消费（`list(...)`）或改用带默认参数的 lambda（`lambda i=i: i`）可避免陷阱。",
        ],
        "task": [
            "跑 `python -m unittest tests.test_basics -v` 中生成器/迭代器用例，并手写一个带 `send()` 的累加生成器。",
            "写一个逐行读取大文件并过滤的生成器管道（`read_lines` → `parse_jsonl` → `filter_ok`），验证内存不随文件大小线性增长。",
        ],
        "next": ["k:01/W07", "f:02"],
        "next_note": "进入线程、进程与 asyncio 异步",
    },
    K01 + "W07-并发与异步.md": {
        "level": "精读",
        "time": "60 分钟",
        "prereq": ["f:02", "k:01/W06"],
        "principles": [
            "并发模型选择看瓶颈：**CPU 密集**用多进程（绕开 GIL 真正并行），**I/O 密集**用线程（阻塞调用简单）或 asyncio（单线程事件循环，协程在 `await` 处让出）。",
            "同一事件循环上的任务协作运行。阻塞式 I/O 可以交给 `asyncio.to_thread`，大量纯 Python 计算优先评估进程池。等待已经完成的任务时，`await` 可能立即返回。",
            "`asyncio.CancelledError` 在 Python 3.8+ 继承 `BaseException`，不会被 `except Exception` 捕获；取消协程时必须让它传播或在清理后重新抛出，否则任务变僵尸。并发上限用 `asyncio.Semaphore` + `asyncio.wait_for` 控制。",
            "`queue.Queue` 消费者每 `get()` 一次必须配对一次 `task_done()`（放 `finally`），否则 `q.join()` 永久等待；`Queue(maxsize=N)` 在满时阻塞生产者形成背压。",
        ],
        "task": [
            "运行 `python -m examples.principles_lab` 中 `MiniEventLoop` 相关演示，并跑 `tests/test_principles_lab.py` 的取消与令牌桶用例。",
            "运行 `python -m unittest tests.test_basics -v`，对比 `basic_thread.test_queue` 与 `basic_async_io.run_with_concurrency` 的峰值并发断言。",
            "写一个 `asyncio.gather` 任务组：给 10 个假请求加 `Semaphore(3)` 与单请求超时，统计峰值并发与超时数量。",
        ],
        "next": ["k:01/W08", "f:02"],
        "next_note": "进入类型系统与 Pydantic 数据校验",
    },
    K01 + "W08-类型系统与Pydantic.md": {
        "level": "精读",
        "time": "50 分钟",
        "prereq": ["f:02", "k:01/W07"],
        "principles": [
            "Python 类型注解在**运行时默认不强制**（只是元数据，供静态检查器与框架读取）；真正的运行时校验靠 Pydantic 等在边界处解析与验证。",
            "Pydantic v2 用 `model_config = ConfigDict(...)`、`field_validator`/`model_validator`；`extra='forbid'` 拒绝未声明字段，`str_strip_whitespace=True`、`min_length/max_length` 在入口拦截脏数据，`model_dump()`/`model_validate()` 负责序列化与解析。",
            "边界校验不变量：来自网络/LLM 的数据先 `model_validate` 成强类型对象再使用；不要在业务代码里到处 `dict.get()` 猜字段，也不要把校验失败静默吞掉。",
        ],
        "errata": [
            "Pydantic v1 的 `@validator`/`class Config` 写法已过时；本仓库锁定 `pydantic==2.14.3`，统一用 v2 的 `model_config`/`field_validator`。",
        ],
        "task": [
            "阅读 `examples/helpdesk.py` 的 `Question` 与 `Answer` 模型，跑 `tests/test_helpdesk.py` 验证空字符串与多余字段返回 422。",
            "给 `Answer` 增加一个字段级校验（如 `source` 非空时才允许 `status='quote'`），并补测试。",
        ],
        "next": ["k:01/W09", "f:11"],
        "next_note": "把校验与工程化发布结合，为写工具打基础",
    },
    K01 + "W09-工程化与发布.md": {
        "level": "精读",
        "time": "45 分钟",
        "prereq": ["k:01/W08", "f:01"],
        "principles": [
            "`pyproject.toml` 是现代 Python 项目的唯一元数据入口：声明构建后端、依赖、可选依赖（extras）、`requires-python` 与包发现规则；`src/` 布局强制你先安装再导入，避免“在仓库根目录碰巧能 import”。",
            "可复现性来自锁定版本与隔离环境：依赖版本写死、测试在干净虚拟环境跑通、CI 执行同样命令；发布前版本号、License、README 与测试必须一致。",
            "测试是工程化的验收线：单元测试覆盖不变量与边界，集成测试覆盖真实协议/文件/数据库路径，外部服务用 mock 注入，不依赖外网。",
        ],
        "task": [
            "查看根目录 `pyproject.toml` 与 `src/python_agent_lab/__init__.py`，用 `pip install -e \".[agent]\"` 安装后运行 `python -m unittest discover -s tests -v`。",
            "为你的练习项目补一个 `pyproject.toml` 与最小 CI 配置（安装依赖 → 跑测试）。",
        ],
        "next": ["k:01/W10", "f:02"],
        "next_note": "最后选读 CPython 源码导读，理解运行时与 GIL",
    },
    K01 + "W10-CPython源码导读.md": {
        "level": "选读（主线完成后再深挖）",
        "time": "40 分钟",
        "prereq": ["f:02", "k:01/W09"],
        "principles": [
            "CPython 执行链路：源码 → 词法/语法分析生成 AST → 编译为字节码（`co_code`）→ 解释器求值循环执行；函数对象持有代码对象、全局命名空间与闭包单元。",
            "引用计数是主要回收机制（对象头记录引用数，归零立即释放），循环引用靠分代 GC 兜底；`sys.getrefcount` 与 `gc` 模块可观察，但不要在生产依赖其内部细节。",
            "GIL 保护 CPython 解释器内部状态：同一进程同一时刻只有一个线程执行字节码，I/O 与部分 C 扩展会释放 GIL；这正是 CPU 密集用多进程、I/O 密集用线程/异步的根因。3.13+ 的 free-threading 构建仍需按实验特性对待。",
        ],
        "errata": [
            "原文末尾“下一站：03 HTML/CSS 总纲”跳过了 JavaScript 章，已修正为指向 02 JavaScript 总纲；按系统主线先完成前端 JS 基础再学 React。",
        ],
        "task": [
            "用 `dis.dis` 反汇编一个简单函数，观察字节码指令；用 `sys.getrefcount` 验证列表引用计数变化。",
            "对照原理 02 的 GIL 小节，解释为什么 `time.sleep` 在线程里不阻塞其他线程而纯 Python 死循环会。",
        ],
        "next": ["k:02/总纲", "f:02"],
        "next_note": "Python 章完成后进入 JavaScript 与 TypeScript",
    },

    # ---------------- 02 JavaScript ----------------
    K02 + "02-JavaScript总纲.md": {
        "level": "导航页 · 快读",
        "time": "10 分钟",
        "prereq": ["f:03", "roadmap"],
        "principles": [
            "JS 章 10 周的主线是“运行时模型 → 异步 → 模块与类型 → 引擎优化”：W03 闭包与 W05 事件循环是后面 React 与流式解析的全部基础，必须精读。",
            "前端学习不能只学框架 API：不懂事件循环微任务顺序、Promise 不可取消、闭包捕获绑定，写 React 与 SSE 时会出现“看起来随机”的竞态 bug。",
        ],
        "task": [
            "先读原理 03 建立事件循环与类型擦除直觉，再按主线进入 W03 与 W05。",
            "在 Node 22 下运行 `node examples/principles_web.mjs`，观察输出再读代码。",
        ],
        "next": ["f:03", "k:02/W01"],
        "next_note": "建立运行时直觉后开始语法与类型",
    },
    K02 + "11-GitHub项目精选-JavaScript.md": {
        "level": "选读",
        "time": "15 分钟",
        "prereq": ["k:02/总纲"],
        "principles": [
            "挑 JS/TS 项目时先看 `package.json` 的 scripts 与 `type` 字段（ESM/CJS）、测试框架和目录结构；能跑通测试并读一个小模块比收藏一堆仓库有价值。",
        ],
        "task": [
            "挑 1 个小仓库跑通测试，说明它是 ESM 还是 CommonJS、入口文件在哪里。",
        ],
        "next": ["k:02/W08", "roadmap"],
        "next_note": "模块系统与工程化周会直接用到这些经验",
    },
    K02 + "W01-语法与类型.md": {
        "level": "快读 / 按诊断跳过",
        "time": "30 分钟",
        "prereq": ["f:03"],
        "principles": [
            "原始值（string/number/boolean/null/undefined/symbol/bigint）按值复制且不可变；对象/数组/函数按**引用**共享，修改属性会影响所有引用者。",
            "`==` 会做隐式类型转换（`'' == 0`、`null == undefined` 为真），业务代码统一用 `===`；`NaN !== NaN`，判断用 `Number.isNaN`；`typeof null === 'object'` 是历史遗留坑。",
            "`const` 只禁止重新绑定，不冻结对象内容；要不可变更新用展开运算符/`Object.freeze`/结构共享（React 状态更新依赖这一点）。",
        ],
        "task": [
            "在 Node 中验证 `const obj = {a:1}; obj.a = 2` 与 `const arr = [1]; arr.push(2)` 是否报错，并解释原因。",
            "写出 `0.1 + 0.2 !== 0.3` 的原因与金额计算的安全替代（整数分或 decimal 库）。",
        ],
        "next": ["k:02/W02", "f:03"],
        "next_note": "进入函数、this 与闭包",
    },
    K02 + "W02-函数与this.md": {
        "level": "快读",
        "time": "30 分钟",
        "prereq": ["f:03", "k:02/W01"],
        "principles": [
            "`this` 由**调用方式**决定（默认绑定、隐式方法调用、显式 `call/apply/bind`、`new` 绑定），箭头函数没有自己的 `this`，它捕获外层词法作用域。",
            "函数声明会提升（hoisted），函数表达式/箭头函数赋给 `const` 不提升；回调里用普通函数时 `this` 可能丢失（如 `setTimeout(obj.method, 0)`），用箭头函数或 `bind` 固定。",
        ],
        "task": [
            "写一个对象方法在 `setTimeout` 中丢失 `this` 的复现，再用箭头函数/`bind` 修复。",
            "说明为什么 React 类组件时代要 `bind` 事件处理函数，而函数组件 + Hooks 不需要。",
        ],
        "next": ["k:02/W03", "f:03"],
        "next_note": "深入闭包与作用域，这是 React 过期闭包的根源",
    },
    K02 + "W03-闭包与作用域.md": {
        "level": "精读 · 核心",
        "time": "45 分钟",
        "prereq": ["f:03", "k:02/W02"],
        "principles": [
            "闭包是函数与其**词法环境**的组合：内层函数引用外层变量后，即使外层函数已返回，这些变量仍存活在闭包中；`var` 是函数作用域（循环共享同一绑定），`let/const` 是块级作用域（每次迭代新绑定）。",
            "闭包捕获的是变量绑定而非快照值：React 函数组件每次渲染都有自己的 props/state 闭包，异步回调或 `setInterval` 里读到的是创建时的旧值（过期闭包）；解决方式是函数式状态更新、依赖数组正确声明、或用 ref 保存最新值。",
            "内存视角：闭包会阻止被引用变量被回收；长生命周期回调持有大对象会造成内存泄漏，需在卸载时清理定时器/监听器/订阅。",
        ],
        "task": [
            "运行 `node -e` 验证 `for (var i=0;i<3;i++) setTimeout(()=>console.log(i))` 与 `for (let i=0;i<3;i++)` 输出差异，并解释。",
            "读原理 03/04 的过期闭包小节，写一个最小 React 示例复现并修复。",
        ],
        "next": ["k:02/W04", "f:03"],
        "next_note": "理解原型链与类继承，再看异步事件循环",
    },
    K02 + "W04-原型与继承.md": {
        "level": "快读",
        "time": "30 分钟",
        "prereq": ["f:03", "k:02/W03"],
        "principles": [
            "JS 继承基于**原型链**：对象通过内部 `[[Prototype]]` 指向原型对象，属性查找沿链向上直到 `null`；`class` 只是原型机制的语法糖，`extends` 建立子类原型链并调用 `super`。",
            "`new F()` 创建对象 → 把对象原型指向 `F.prototype` → 以对象为 `this` 执行 `F` → 返回对象（除非构造函数显式返回另一个对象）。",
            "不要修改内置原型（如 `Array.prototype`），会污染全局并破坏可枚举性与性能；现代代码用组合/类，不手写原型链继承。",
        ],
        "task": [
            "用 `Object.create` 手写一个两层的原型继承并调用 `instanceof` 验证；再用 `class extends` 改写对比。",
            "解释 `Array.isArray` 为什么比 `instanceof Array` 更可靠（跨 iframe/Realm 原型不同）。",
        ],
        "next": ["k:02/W05", "f:03"],
        "next_note": "进入异步与事件循环（本模块最核心的一周）",
    },
    K02 + "W05-异步与事件循环.md": {
        "level": "精读 · 核心",
        "time": "55 分钟",
        "prereq": ["f:03", "k:02/W03"],
        "principles": [
            "事件循环一轮的顺序：执行当前**宏任务**（script/setTimeout/setInterval/I/O 回调）→ 清空**微任务队列**（Promise 回调、`queueMicrotask`、`MutationObserver`）→ 必要时渲染 → 取下一个宏任务。微任务在宏任务之间全部排空，所以 `Promise.resolve().then` 总在 `setTimeout(...,0)` 之前。",
            "Promise 状态一旦落定不可逆，且**本身不可取消**：取消要靠 `AbortController`/`AbortSignal` 把信号传到 `fetch`、定时器或自定义异步函数；只忽略结果不取消请求仍会占带宽与服务端资源。",
            "`async/await` 是 Promise 的语法糖：`await` 后面的代码相当于 `.then` 回调，进入微任务；`try/catch` 能捕获被 `await` 的 Promise 拒绝，但未处理的拒绝会导致进程警告/崩溃。",
            "并发请求返回顺序不确定，慢响应可能覆盖新结果：用递增请求序号门（`createRequestGate`）或 `AbortController` 取消旧请求保证只采纳最新结果。",
        ],
        "task": [
            "在 Node 22 运行一段包含 `console.log`、`Promise.resolve().then`、`setTimeout(...,0)`、`queueMicrotask` 的代码，先手写预测输出顺序再验证。",
            "运行 `node --test tests/test_web_principles.mjs`，阅读 `createRequestGate` 与 `runWithTimeout` 的实现和测试。",
        ],
        "next": ["k:02/W06", "f:04"],
        "next_note": "把异步模型用到 DOM 事件与流式交互",
    },
    K02 + "W06-DOM与事件.md": {
        "level": "快读",
        "time": "35 分钟",
        "prereq": ["f:04", "k:02/W05"],
        "principles": [
            "DOM 是树形对象模型；**事件冒泡**从目标向祖先传播，**捕获**从祖先向目标传播；`addEventListener(type, fn, {capture})` 可选阶段，`stopPropagation` 阻止继续传播但不阻止同元素其他监听器。",
            "事件委托利用冒泡：在父容器监听一次，通过 `event.target.closest(...)` 判断来源，减少大量监听器并支持动态子节点；`preventDefault` 阻止默认行为（表单提交/链接跳转），不阻止冒泡。",
            "频繁读写布局属性会触发同步重排（layout thrashing）：先批量读、再批量写；动画优先用 `transform`/`opacity` 走合成层。",
        ],
        "task": [
            "写一个事件委托列表（点击任意按钮输出其 `data-id`），再解释为什么动态新增的按钮也能响应。",
            "在浏览器 Performance 面板观察一次循环里 `offsetWidth` 读取 + 样式写入交替导致的强制重排（Layout Shift/Forced reflow）。",
        ],
        "next": ["k:02/W07", "f:04"],
        "next_note": "进入 ES6+ 特性与模块化",
    },
    K02 + "W07-ES6进阶特性.md": {
        "level": "快读",
        "time": "30 分钟",
        "prereq": ["f:03", "k:02/W05"],
        "principles": [
            "解构、默认参数、展开/剩余、可选链 `?.`、空值合并 `??`、`Map/Set`、`Symbol`、迭代器与生成器让代码更声明式；注意 `??` 只对 `null/undefined` 生效，`||` 对 `0/''/false` 也会回退。",
            "`for...of` 走可迭代协议（`Symbol.iterator`），`for...in` 枚举可枚举属性键（含继承属性），遍历数组值用 `for...of` 而不是 `for...in`。",
        ],
        "task": [
            "写一个自定义可迭代对象（如范围 `range(1,5)`）支持 `for...of` 与展开运算符。",
            "对比 `x || fallback` 与 `x ?? fallback` 在 `x = 0` 时的差异并说明业务含义。",
        ],
        "next": ["k:02/W08", "f:03"],
        "next_note": "进入模块系统与工程化",
    },
    K02 + "W08-模块系统与工程化.md": {
        "level": "精读",
        "time": "35 分钟",
        "prereq": ["f:03", "k:02/W07"],
        "principles": [
            "CommonJS（`require/module.exports`）同步加载、运行时解析；ESM（`import/export`）静态语法、支持顶层 `await` 与静态分析（tree-shaking）、模块只求值一次并导出活绑定。",
            "`package.json` 的 `\"type\": \"module\"` 让 `.js` 按 ESM 解析；`.mjs`/`.cjs` 可显式指定模块类型；ESM 中 `__dirname` 不存在，用 `import.meta.url` 与 `fileURLToPath` 获取路径。",
            "构建工具（Vite/esbuild）负责开发服务器、转译与打包；Node 22 原生 ESM 已可直接运行本仓库的 `examples/principles_web.mjs`，无需安装依赖。",
        ],
        "task": [
            "解释为什么在 `\"type\": \"module\"` 的项目里不能用 `require()`，并在 Node 22 运行 `node examples/principles_web.mjs` 验证 ESM 直接可用。",
            "在本仓库写一个小脚本用 `import.meta.url` 计算相对路径，并解释跨平台（Windows 反斜杠）处理。",
        ],
        "next": ["k:02/W09", "f:03"],
        "next_note": "进入 TypeScript，理解类型擦除与运行时校验的边界",
    },
    K02 + "W09-TypeScript完全指南.md": {
        "level": "精读 · 核心",
        "time": "55 分钟",
        "prereq": ["f:03", "k:02/W08"],
        "principles": [
            "TypeScript 类型在编译后被**擦除**，运行时不检查任何类型：`as Reply` 只是命令编译器闭嘴，不会验证 JSON 结构；来自网络/存储的数据必须用 `unknown` 接收并写运行时类型守卫（`narrowReply`）。",
            "结构化类型（鸭子类型）：只要结构兼容就赋值成功，但对象字面量会触发多余属性检查；`unknown` 是安全顶层类型，使用前必须收窄，`any` 会关闭检查应避免。",
            "联合类型用判别字段收窄（`if (reply.status === 'quote')`），`never` 用于穷尽检查（`switch` 漏分支时编译报错）；泛型用于保持输入输出类型关联，而非到处 `any`。",
            "类型断言与类型守卫的差别是“编译期谎言 vs 运行时验证”；`satisfies` 校验表达式符合类型但不改变推断结果。",
        ],
        "errata": [
            "TypeScript 7 转向 Go 原生编译器，`target: es5`、`moduleResolution: node/node10/classic`、`baseUrl` 等旧配置不再支持；新项目用现代 `moduleResolution: bundler/nodenext` 与 `strict: true`，具体生效版本与迁移以官方公告为准。",
        ],
        "task": [
            "运行 `node --test tests/test_web_principles.mjs`，阅读 `narrowReply` 实现，并补充测试拒绝“缺少 status”“source 为数字”等脏数据。",
            "把一段 `as SomeType` 代码改写成 `unknown` + 类型守卫，确保错误数据在运行时抛 `TypeError` 而不是悄悄进入业务逻辑。",
        ],
        "next": ["k:02/W10", "f:03"],
        "next_note": "最后看 V8 引擎与性能优化（选读）",
    },
    K02 + "W10-V8引擎与性能优化.md": {
        "level": "选读",
        "time": "35 分钟",
        "prereq": ["f:03", "k:02/W09"],
        "principles": [
            "V8 执行链路：解析生成 AST → Ignition 解释执行字节码并收集类型反馈 → 热点函数由 TurboFan/Maglev 优化编译为机器码；对象形状（hidden class/Shape）稳定时属性访问更快，动态增删属性或 `delete` 会导致形状退化。",
            "微基准测试要警惕 JIT 死代码消除与热身不足：用 `performance.now()` 多次采样取中位数、确保结果被使用；多数业务瓶颈在渲染/网络而非 JS 算术，先测量再优化。",
        ],
        "errata": [
            "原文末尾“下一站：第 03 章——前端三大框架（Vue 3 / React / 鸿蒙 ArkUI）”与本站路线不一致（原课第 03 章是 HTML/CSS，Vue 非本站主线）；已修正为指向 03 HTML/CSS 总纲，再按主线进入 React。",
        ],
        "task": [
            "写两个函数：一个使用固定形状对象，一个动态增删属性，在 Node 中用 `performance.now()` 粗测并解释差异（不做绝对性能结论）。",
            "说明为什么“把数组遍历改成 for 循环”通常不是前端性能优化重点，真正该先查什么。",
        ],
        "next": ["k:03/总纲", "f:04"],
        "next_note": "进入 HTML/CSS 与浏览器渲染原理",
    },

    # ---------------- 03 HTML/CSS ----------------
    K03 + "03-HTML-CSS总纲.md": {
        "level": "导航页 · 快读",
        "time": "10 分钟",
        "prereq": ["f:04", "roadmap"],
        "principles": [
            "HTML 负责语义结构与可访问性（表单 label、按钮类型、标题层级、`aria-*`），CSS 负责布局与视觉；语义化不是为了 SEO 玄学，而是让键盘用户、读屏器与自动化测试都能正确操作界面。",
            "现代布局优先 Flex（一维）与 Grid（二维），动画优先 `transform`/`opacity`（合成层），渲染原理对应原理 04 的 DOM/CSSOM→Layout→Paint→Composite 管线。",
        ],
        "task": [
            "主线第 33–34、39–40 课覆盖 HTML 与 CSS。动手写一个可键盘提交、有可见焦点与错误提示的问答表单。",
        ],
        "next": ["f:04", "k:03/W01"],
        "next_note": "先读渲染与可访问性原理，再写页面",
    },
    K03 + "05-GitHub项目精选-CSS与设计.md": {
        "level": "选读",
        "time": "15 分钟",
        "prereq": ["k:03/总纲"],
        "principles": [
            "学习 CSS 项目重点看布局结构、响应式断点、可访问性与设计 token 组织，而不是只收集动画特效；能拆解一个组件库的按钮/表单实现最有价值。",
        ],
        "task": [
            "挑 1 个组件库查看其按钮与表单的 DOM 结构与 ARIA 属性，记录 3 个可复用模式。",
        ],
        "next": ["k:03/W01", "roadmap"],
        "next_note": "回到 HTML 语义与可访问性基础",
    },
    K03 + "W01-HTML5与可访问性.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:03/总纲"],
        "principles": [
            "可访问性核心：所有交互用原生语义元素（`button`、`label`、`input`、`form`）优先，键盘可操作、焦点顺序合理、焦点可见、错误可被读屏器感知（`aria-live`/`aria-invalid`/`aria-describedby`）。",
            "流式输出的对话区域用 `aria-live=\"polite\"` 让读屏器在内容稳定后播报，避免每来一个 token 就打断；提交按钮在加载时禁用并给出状态文本，防止重复提交。",
            "表单不只用 placeholder 当标签（输入后消失且读屏器不可靠），每个输入必须有显式 `label`；错误提示与字段用 `aria-describedby` 关联。",
        ],
        "task": [
            "写一个“问题输入框 + 提交按钮 + 流式回答区”的 HTML 骨架：纯键盘可完成提交，焦点可见，回答区带 `aria-live`。",
            "用浏览器 DevTools 的无障碍树检查表单元素可访问名称是否正确。",
        ],
        "next": ["k:03/W02", "f:04"],
        "next_note": "用 Flex/Grid 把页面布局做稳",
    },
    K03 + "W02-CSS基础与Flex-Grid.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:03/W01"],
        "principles": [
            "盒模型 `box-sizing: border-box` 让宽高包含 padding/border，避免布局计算失控；常规流、浮动、定位、Flex、Grid 各有适用场景，优先 Flex/Grid 而不是绝对定位堆页面。",
            "Flex 是**一维**布局（主轴 `justify-content` + 交叉轴 `align-items`，子项 `flex-grow/shrink/basis`），Grid 是**二维**布局（`grid-template-columns/rows` + `fr` 单位 + `gap`）；响应式用相对单位与媒体查询/容器查询。",
        ],
        "task": [
            "用 Grid 实现“侧边栏 + 主内容区”的自适应布局（窄屏自动堆叠），并说明为何不用绝对定位。",
            "用 Flex 做一个消息列表，长文本不撑破容器（`min-width: 0` 或 `overflow-wrap`），并验证长 URL 换行。",
        ],
        "next": ["k:03/W03", "f:04"],
        "next_note": "进入 CSS 进阶与动画",
    },
    K03 + "W03-CSS进阶与动画.md": {
        "level": "快读",
        "time": "25 分钟",
        "prereq": ["f:04", "k:03/W02"],
        "principles": [
            "CSS 变量（自定义属性）支持主题切换与设计 token；层叠上下文由 `position + z-index`、`transform`、`opacity`、`filter` 等创建，弹窗被遮挡常是层叠上下文问题而不是 `z-index` 不够大。",
            "动画性能：`transform`/`opacity` 只触发合成，`width/height/top/left` 触发重排重绘；使用 `@media (prefers-reduced-motion: reduce)` 尊重用户减少动画偏好。",
        ],
        "task": [
            "实现一个流式加载指示器（只用 `transform/opacity` 动画），并在系统开启“减少动态效果”时关闭动画。",
            "解释一个弹窗被父元素 `transform` 困在局部层叠上下文的问题及修复方法。",
        ],
        "next": ["k:03/W04", "f:04"],
        "next_note": "进入 Tailwind 与渲染原理",
    },
    K03 + "W04-Tailwind与渲染原理.md": {
        "level": "快读",
        "time": "30 分钟",
        "prereq": ["f:04", "k:03/W03"],
        "principles": [
            "工具类 CSS（Tailwind）把样式原子化写在标记里，减少命名与死 CSS，但组件复杂时应抽取组件或 `@apply` 组合，避免一长串类名难维护；构建时只保留用到的类。",
            "浏览器渲染管线：解析 HTML 构建 DOM、解析 CSS 构建 CSSOM → 合成渲染树 → Layout 计算几何 → Paint 生成绘制指令 → Composite 分层合成；改变几何触发 Layout，改变颜色触发 Paint，`transform/opacity` 通常只触发 Composite。",
        ],
        "errata": [
            "Tailwind CSS v4 起改为 CSS-first 配置（`@import \"tailwindcss\"`、`@theme`），不再强制要求 `tailwind.config.js`；按当前官方文档版本为准。",
        ],
        "task": [
            "在浏览器 DevTools 的 Layers/Rendering 面板观察一次动画是否触发 Layout/Paint（开启 Paint flashing）。",
            "用 Tailwind（或原生 CSS）实现一个响应式卡片，并说明每个断点的布局变化。",
        ],
        "next": ["k:04/总纲", "f:04"],
        "next_note": "进入 React，把状态快照与渲染原理结合",
    },

    # ---------------- 04 React ----------------
    K04 + "04-React总纲.md": {
        "level": "导航页 · 快读",
        "time": "10 分钟",
        "prereq": ["f:04", "roadmap"],
        "principles": [
            "React 章 10 周从使用到源码：W01–W05 组件、Hooks、状态与数据获取（必精读），W06 Next.js（选读），W07–W08 测试与性能（精读），W09–W10 手写 mini-react（选读深挖）。",
            "React 的心智模型只有两条：**UI 是状态的函数（快照）**、**effect 用于和外部系统同步**；绝大多数“奇怪 bug”都来自把这两条搞混。",
        ],
        "task": [
            "先读原理 04 的渲染管线、状态快照、effect 与 POST SSE 小节，再按主线进入 W01/W02。",
        ],
        "next": ["f:04", "k:04/W01"],
        "next_note": "带着状态快照心智模型开始 React",
    },
    K04 + "11-GitHub项目精选-React生态.md": {
        "level": "选读",
        "time": "15 分钟",
        "prereq": ["k:04/总纲"],
        "principles": [
            "React 生态选型看维护活跃度、类型支持、与现有栈的契合度，而不是“star 多”；先掌握原生 Hooks 与 TanStack Query 级别的服务端状态，再评估状态库与元框架。",
        ],
        "task": [
            "挑 1 个生态库读其 README 的 Quick Start 与迁移说明，记录它解决的核心问题与不适用场景。",
        ],
        "next": ["k:04/W02", "roadmap"],
        "next_note": "Hooks 是后续所有章节的基础",
    },
    K04 + "W01-React入门与JSX.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:04/总纲"],
        "principles": [
            "JSX 是 `React.createElement` 的语法糖，最终生成描述 UI 的普通 JS 对象（虚拟 DOM 元素）；组件名必须大写，`{表达式}` 中不能写语句，`className` 代替 `class`。",
            "渲染是**声明式**的：你只描述“状态为 X 时 UI 长什么样”，React 负责比较新旧元素树并更新真实 DOM（协调/Reconciliation）；不要手动操作 DOM 节点来“配合”React。",
            "列表渲染必须给稳定 `key`（用业务 id，不要用数组下标）：key 是 React 判断组件身份的依据，下标 key 在插入/删除/排序时会导致状态错位到错误项。",
        ],
        "task": [
            "写一个问答结果列表组件：有证据来源时展示来源与原文，无结果/失败时展示不同状态，并为列表项提供稳定 key。",
            "在 DevTools React 面板观察一次状态更新时哪些组件重新渲染，解释为什么。",
        ],
        "next": ["k:04/W02", "f:04"],
        "next_note": "进入 Hooks 全集，理解快照与批处理",
    },
    K04 + "W02-Hooks全集.md": {
        "level": "精读 · 核心",
        "time": "55 分钟",
        "prereq": ["f:04", "k:04/W01"],
        "principles": [
            "`useState` 返回当前渲染的**状态快照**与 setter：同一次事件里连续 `setCount(count+1)` 三次，读到的都是同一个旧 `count`，最终只加 1；函数式更新 `setCount(c=>c+1)` 依次作用于队列中的前一个状态，三次加 3。",
            "`useEffect` 用于把组件同步到**外部系统**（订阅、定时器、网络、DOM）；依赖数组决定何时重新执行，返回清理函数在卸载或依赖变化前执行；不要在 effect 里做“由状态推导状态”的事（用渲染期计算或事件处理函数）。",
            "`useRef` 保存跨渲染可变值且不触发重渲染（适合定时器 id、最新值引用）；`useMemo/useCallback` 是性能优化而非语义保证，不要用它们掩盖错误的依赖数组。",
            "状态更新是异步批处理的（React 18+ 自动批处理）：更新后不要立刻读 state 期望新值，需要基于旧值计算用函数式更新，需要监听变化用 effect。",
        ],
        "task": [
            "运行 `node examples/principles_web.mjs`，对照 `simulateStateQueue` 解释三次 `c=>c+1` 与三次 `count+1` 的结果。",
            "写一个带 `setInterval` 的计时器组件，正确处理清理与闭包过期问题（或改用函数式更新）。",
        ],
        "next": ["k:04/W03", "f:04"],
        "next_note": "进入自定义 Hook 与 Context",
    },
    K04 + "W03-自定义Hook与Context.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:04/W02"],
        "principles": [
            "自定义 Hook 是**复用状态逻辑**的函数（以 `use` 开头、内部调用其他 Hook），不是复用 UI；每次调用都是独立的闭包与状态副本，不要在 Hook 之间共享可变模块级变量。",
            "Context 解决跨层级传值，但每次 Provider 的 `value` 引用变化会让所有消费者重渲染：用稳定引用（`useMemo`）或拆分 Context；高频变化的状态不适合放 Context，考虑专门状态库。",
            "跨组件共享异步数据应交给服务端状态库（如 TanStack Query）处理缓存、重试、失效与乐观更新，不要手写 `useEffect + fetch` 大杂烩。",
        ],
        "task": [
            "把“请求问答并处理加载/错误/取消”的逻辑抽成自定义 Hook，并写一个测试或最小页面验证切换问题时取消旧请求。",
            "给一个 Context 拆分“主题”与“用户”两个 Provider，说明为何不要合在一起。",
        ],
        "next": ["k:04/W04", "f:04"],
        "next_note": "进入状态管理与数据获取",
    },
    K04 + "W04-状态管理与数据获取.md": {
        "level": "精读",
        "time": "45 分钟",
        "prereq": ["f:04", "k:04/W03"],
        "principles": [
            "先区分**客户端状态**（UI 开关、表单草稿）与**服务端状态**（来自 API、需要缓存/刷新/去重/重试）：服务端状态不要塞进全局 store 手动同步，用 TanStack Query/SWR 管理缓存键、失效与并发去重。",
            "请求竞态：快速切换问题会发出多个请求，返回顺序不确定；用请求序号门或 `AbortController` 只采纳最新请求结果。乐观更新要保存回滚快照，失败时恢复并提示。",
            "全局状态（Zustand/Redux）只在确实跨多个远距离组件共享且非服务端缓存时使用；状态越局部越好维护。",
        ],
        "task": [
            "为问答页接入数据获取：同一问题重复提交命中缓存、切换问题时取消旧请求、失败展示可重试错误态。",
            "用 `createRequestGate` 或等价逻辑写一个竞态测试：先发慢请求 R1，再发快请求 R2，最终界面只能是 R2。",
        ],
        "next": ["k:04/W05", "f:04"],
        "next_note": "进入路由、表单与审批确认交互",
    },
    K04 + "W05-路由与表单.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:04/W04"],
        "principles": [
            "前端路由是**把 URL 映射到 UI 状态**（History API 或 hash），刷新与直达链接必须能恢复同一页面状态；路由守卫只改善体验，真正的权限校验永远在服务端。",
            "表单受控 vs 非受控：需要实时校验/联动用受控组件，简单表单可用非受控减少重渲染；提交前做前端校验提升体验，但服务端必须重复校验（前端可用 Zod `.strict()`，后端 Pydantic 用 `extra='forbid'`，再加长度/枚举）。",
            "审批/删除等高风险交互要让用户确认**具体内容**：确认弹窗展示将要提交的关键字段，提交时带上草稿 id 与内容指纹，避免确认后内容被并发修改。",
        ],
        "errata": [
            "原文末尾“恭喜完成第 04 章…下一章进入 Next.js”存在误导：本章还有 W07 测试与 W08 性能未学，Next.js（W06）只是选读；已修正为继续 W07/W08，下一章为 05 后端开发。",
        ],
        "task": [
            "给表单加提交中禁用、错误字段 `aria-invalid` 与错误消息关联，并验证键盘可完整操作。",
            "设计一个“确认提交工单”弹窗：展示租户/类别/摘要，提交携带 `draft_id` 与内容哈希；说明服务端如何防止确认后被篡改。",
        ],
        "next": ["k:04/W07", "f:04"],
        "next_note": "按主线继续测试与质量（W06 Next.js 选读）",
    },
    K04 + "W06-Next.js全栈.md": {
        "level": "选读",
        "time": "45 分钟",
        "prereq": ["f:04", "k:04/W05"],
        "principles": [
            "Next.js 的 App Router 区分服务端组件与客户端组件：服务端组件在服务器渲染、可直接访问数据源但不能用浏览器 API/状态；需要交互的组件加 `'use client'`。",
            "服务端渲染/静态生成/增量再生成（ISR）与请求时缓存是不同层级的缓存：CDN、路由缓存、fetch 缓存、React 缓存各管一段，排查“数据不更新”要逐层确认。",
            "Server Actions 在服务端执行写操作，必须在函数内重新鉴权与校验，不能信任客户端传来的用户/租户信息。",
        ],
        "errata": [
            "原文示例把 `fetch` 默认行为说成 SSG/force-cache：Next.js 15+ 起 `fetch` 默认不再缓存（no-store 语义），需显式 `{ cache: 'force-cache' }` 或 `{ next: { revalidate } }`；示例中重复声明 `const res` 已改为四个独立变量以便直接复制运行。",
            "Next 15+ 动态路由 `params`/`searchParams` 为 Promise，需要 `await params`。",
        ],
        "task": [
            "用 Next.js（或仅阅读示例）对比四种 fetch 缓存策略在构建/请求时的差异，并说明本项目主项目为何不强制用 Next.js。",
            "给一个 Server Action 补上服务端鉴权与输入校验，说明为什么不能只靠页面隐藏按钮做权限。",
        ],
        "next": ["k:04/W07", "f:04"],
        "next_note": "回到主线继续 React 测试与性能",
    },
    K04 + "W07-测试与质量.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:04/W05"],
        "principles": [
            "前端测试金字塔：大量单元测试（纯函数/自定义 Hook）、适量组件集成测试（Testing Library 按用户可见行为断言，不测实现细节）、少量端到端测试（关键用户路径）。",
            "测试要覆盖**失败路径与竞态**：加载态、空结果、429/超时、非法响应、取消请求、慢响应覆盖新结果；只测“成功渲染”的测试会在线上第一个异常就崩。",
            "无障碍与测试相通：按角色/标签查询元素（`getByRole('button', {name})`）迫使你写对语义化 HTML，读屏器与测试同时受益。",
        ],
        "task": [
            "为问答组件写 4 个测试：正常展示引用、unknown 拒答、429 错误提示、快速切换问题时旧响应不覆盖新结果。",
            "运行 `node --test tests/test_web_principles.mjs` 观察本仓库纯函数测试的写法，作为组件测试的基础。",
        ],
        "next": ["k:04/W08", "f:04"],
        "next_note": "进入性能优化",
    },
    K04 + "W08-性能优化.md": {
        "level": "精读",
        "time": "40 分钟",
        "prereq": ["f:04", "k:04/W07"],
        "principles": [
            "先测量再优化：用 React Profiler 找渲染耗时组件、用浏览器 Performance 面板找长任务（>50ms 阻塞主线程）与布局抖动；不要盲目到处加 `useMemo/useCallback`。",
            "常见有效手段：状态下沉到最小使用范围、长列表虚拟化、拆分长任务（分片调度/`startTransition`）、按路由/组件懒加载、流式渲染优先展示已到达内容；流式文本高频更新可节流合并渲染。",
            "并发渲染可重入：渲染阶段可能被打断重跑，所以渲染函数必须**纯**（不写外部变量、不发请求、不改 DOM）；副作用放 effect 或事件处理函数。",
        ],
        "task": [
            "用 React Profiler 记录一次问答流式更新的渲染次数，做一次状态下沉或节流优化并对比前后数据。",
            "解释为什么在组件渲染函数体里直接 `fetch` 或修改外部变量在并发渲染下会出错。",
        ],
        "next": ["k:04/W09", "f:04"],
        "next_note": "选读手写 mini-react，理解 Fiber 与 Hooks 实现",
    },
    K04 + "W09-手写mini-react-v1.md": {
        "level": "选读（面试深挖）",
        "time": "50 分钟",
        "prereq": ["f:04", "k:04/W08"],
        "principles": [
            "Fiber 架构把递归渲染改成**可中断的链表遍历**：每个 Fiber 节点记录 child/sibling/return 指针，渲染工作可分片执行并在浏览器帧间让出，避免长任务卡死交互。",
            "渲染分两阶段：render 阶段（协调，可中断、纯计算、不碰真实 DOM）与 commit 阶段（把变更一次性应用到 DOM，不可中断）。",
        ],
        "task": [
            "跑通 mini-react v1 示例，画出一次更新时 Fiber 树的遍历顺序与 commit 的 DOM 操作列表。",
        ],
        "next": ["k:04/W10", "f:04"],
        "next_note": "继续 mini-react v2（Hooks 与 Diff）",
    },
    K04 + "W10-手写mini-react-v2.md": {
        "level": "选读（面试深挖）",
        "time": "50 分钟",
        "prereq": ["f:04", "k:04/W09"],
        "principles": [
            "Hooks 在 Fiber 节点上以**链表**保存状态：`memoizedState` 指向第一个 Hook，每个 Hook 记录 state 与 next 指针；这就是为什么 Hooks 必须在顶层无条件调用（依赖调用顺序一一对应）。",
            "Diff 基于同层比较 + key 复用：同类型同 key 复用 Fiber 节点、更新 props；类型变化或 key 不匹配则卸载旧子树、挂载新子树；列表 key 不稳定会导致状态错位与多余 DOM 操作。",
        ],
        "errata": [
            "原文末尾“下一章见——第 05 章 Vue 生态”有误：原课第 05 章为后端开发（FastAPI / Node），本站主线也不以 Vue 为核心；已修正为指向 05 后端开发总纲。",
        ],
        "task": [
            "在 mini-react v2 中加一个测试：列表头部插入一项，用稳定 key 与用数组下标 key 分别观察组件状态是否错位。",
            "解释 `useState` 在 Fiber 上如何通过 Hook 链表找到自己对应的状态。",
        ],
        "next": ["k:05/总纲", "f:04"],
        "next_note": "前端主线完成，进入后端开发与数据库",
    },
}
