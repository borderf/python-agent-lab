"""10 课问题驱动长讲的补充内容编排：机制串讲归位、独有补充提升、原课对照卡去重。

设计原则：
- 正文已经用更好例子讲透的重复讲义，不再整段塞进一个巨型“原课存档”折叠块；
- 原课里正文没讲的独有知识点（namedtuple、变量交换、re.sub、Counter 等）用简洁正文补进对应步骤或独立练习卡；
- 其余有独立价值的原课小节各自单独成卡，并写明“这张卡比正文多讲了什么”，方便按需展开。
"""

# (key, anchor) -> ("step", 1-based step_no, title_override_or_None) | ("summary", 0, None)
NARRATIVE_MECH_PLACEMENT = {
    ("01.02", "3. 字典 dict"): ("step", 4, None),
    ("01.02", "7. 内存视角"): ("summary", 0, None),  # 只取选容器决策段，浅拷贝段与第 5 步重复
    ("01.05", "6. 类装饰器"): ("step", 4, "机制串讲 · 把计数器放在哪一层"),
    ("01.05", "10. 异常处理体系"): ("step", 6, None),
    ("01.06", "5. 生成器表达式"): ("step", 3, None),
    ("01.06", "7. 协程基础"): ("step", 6, None),
    ("01.07", "5. concurrent.futures"): ("step", 5, None),
    ("01.07", "10. 定时任务"): ("step", 7, None),
    ("02.05", "5. 回调地狱"): ("step", 3, None),
    ("02.05", "8. async"): ("step", 4, None),
}

# key -> [(1-based step_no, markdown_block)]
NARRATIVE_EXTRA_STEPS = {
    "01.02": [
        (1, """### 补充 · 反向切片与双层列表推导式

切片有三个位置参数：`[从哪里开始 : 到哪里停（不含） : 每次走几步]`。把第三个参数写成 `-1` 就表示从后往前倒着走，所以 `nums[::-1]` 直接把整个列表翻过来；写成 `2` 则每隔一项取一个。三者都可以省略，像 `nums[1:3]` 只写前两个就是默认从前往后。

列表推导式也能嵌套两层，读法和写嵌套循环一样：从左往右依次看 `for`。下面两个推导式分别演示了这两种写法。""" + """

```python
nums = [10, 20, 30, 40, 50]
assert nums[::-1] == [50, 40, 30, 20, 10]
assert nums[::2] == [10, 30, 50]

pairs = [(x, y) for x in [1, 2] for y in [3, 4]]
assert pairs == [(1, 3), (1, 4), (2, 3), (2, 4)]
print(nums[::-1], pairs)
```"""),
        (2, """### 补充 · remove 和 discard 的区别，以及 frozenset

从集合里删元素时，`discard` 遇到不存在的值会安静跳过，而 `remove` 会抛出 `KeyError`——如果你能确定值一定在集合里、且希望“不在”时立刻报错提醒，就用 `remove`。另外，`frozenset` 是“不能增删”的集合，因为本身不可变，它既能当字典的键，也能放进另一个 `set` 里。""" + """

```python
s = {"F1", "F2"}
s.discard("F3")
try:
    s.remove("F3")
except KeyError:
    print("remove 删不存在的键会抛 KeyError，discard 不会")

fs = frozenset(["VPN", "草稿"])
mapping = {fs: "权限标签组合"}
assert len(fs) == 2 and fs in mapping
print(fs, mapping)
```"""),
        (3, """### 补充 · 一行交换两个变量，以及给位置起名字的 namedtuple

解包还有一个常用技巧：交换两个变量不需要临时变量。`a, b = b, a` 会先把等号右边的值打包成元组 `(2, 1)`，再按位置拆给左边的 `a` 和 `b`，所以旧值不会提前被覆盖。

如果一个元组总是表示固定含义的几个字段（比如坐标 x 和 y），可以写成 `namedtuple`，让每个位置多一个属性名：用 `p.x` 代替 `p[0]`，调用方能直接看出坐标的含义。字段的绑定不能替换，只有所有字段都可哈希时，这个元组才能用作字典键。""" + """

```python
a, b = 1, 2
a, b = b, a
assert (a, b) == (2, 1)

from collections import namedtuple
Point = namedtuple("Point", ["x", "y"])
p = Point(3, 4)
assert p.x == 3 and p[0] == 3
print(p.x, p.y)
```"""),
        (4, """### 补充 · 删掉一个键，或者取走它的值再删

字典里不要某一项时，用 `del` 按下标键删掉；如果想“取出来顺便删掉”，用 `pop` 更顺手。`pop` 的第二个参数是键不存在时的兜底返回值——写上 `None`（或任何默认值），遇到没见过的键就不会抛 `KeyError`，这一点比 `list.pop()` 只能按位置删更灵活。""" + """

```python
latest = {"F1": 1, "F2": 2}
del latest["F1"]
assert latest == {"F2": 2}
old = latest.pop("F9", None)
assert old is None and latest == {"F2": 2}
print(latest, old)
```"""),
        (6, """### 补充 · 常用正则元字符与 re.sub 替换

正则里除了方括号 `[0-9]`，还有几个常用简写：`\\d` 表示一位数字，`\\w` 表示字母、数字或下划线，`\\s` 表示空白字符，`.` 表示除换行外的任意字符。后面跟的量词决定重复几次：`+` 是 1 次或更多，`*` 是 0 次或更多，`?` 是 0 或 1 次，`{n,m}` 是 n 到 m 次。比如 `1[3-9]\\d{9}` 匹配的是“1 开头、第二位在 3–9 之间、再接 9 位数字”的 11 位手机号。

除了“查找”还能“替换”：`re.sub(模式, 替换成什么, 原文)` 会把所有匹配到的片段换成指定文字。下面用它把字符串里的数字全部打码成星号。""" + """

```python
import re
text = "电话 13800138000，备用 010-1234567"
phones = re.findall(r"1[3-9]\\d{9}", text)
masked = re.sub(r"\\d", "*", "abc123")
assert phones == ["13800138000"]
assert masked == "abc***"
print(phones, masked)
```"""),
    ],
}

# 机制串讲只取第一段（后续段落与主线正文的浅拷贝/重复章节重叠时在此截断）
NARRATIVE_MECH_FIRST_PARA_ONLY = {
    ("01.02", "7. 内存视角"),
}

# 提升到主线小结可见区的原课小节序号
NARRATIVE_PROMOTE_SUMMARY = {
    "01.02": [6],  # 容器对比表：放在主线小结末尾作速查对照
}

# 正文已充分重讲、独有内容已用上方补充或下方加练卡承接的原课小节序号，不再整节重复
NARRATIVE_DROP_SECTIONS = {
    "01.02": [1, 2, 3, 4, 5, 7],
    "01.05": [17],          # 泛化的阶段加油小结，与引子和本课主线重复
    "06.02": [1],           # 导入口号段，已由引子问题替代
    "06.05": [1],           # ERR-4091 例子已在引子完整讲述
    "07.06": [1],           # “为什么要从零写”动机段，与引子重复
}

# 额外补充卡（不依赖整节原课讲义）：key -> [(label, intro_md, body_md)]
NARRATIVE_EXTRA_CARDS = {
    "01.02": [
        ("加练 · 列表推导式与字典词频计数", "下面两题分别练第 1 步的列表推导式和第 4 步的字典计数。先自己写，再展开核对参考答案。", """题目 1：给定 `nums = [3, 1, 4, 1, 5, 9, 2, 6]`，用一行代码取出所有偶数，再用一行代码把每个数字平方。

参考答案：

```python
nums = [3, 1, 4, 1, 5, 9, 2, 6]
print([x for x in nums if x % 2 == 0])   # [4, 2, 6]
print([x*x for x in nums])               # [9, 1, 16, 1, 25, 81, 4, 36]
```

题目 2：统计句子 `"the quick brown fox jumps over the lazy dog the end"` 里每个单词出现的次数。

参考答案：

```python
sentence = "the quick brown fox jumps over the lazy dog the end"
freq = {}
for word in sentence.split():
    freq[word] = freq.get(word, 0) + 1
print(freq)
# {'the': 3, 'quick': 1, 'brown': 1, ...}
```"""),
    ],
}

# 保留原课补充卡的专属导读：key -> {section_index: 一句话说明这张卡比正文多提供了什么}
NARRATIVE_CARD_BRIDGES = {
    "01.02": {
        8: "正文用手动字典计数讲了词频统计的原理；这张卡用标准库 `collections.Counter` 的 `most_common` 一行完成统计和取前 N 名，适合对比“手写循环”和“标准库工具”两种写法。",
        9: "把 list 装 dict 和排序合在一起的小综合练习；其中的 `lambda s: s[\"avg\"]` 是下一课才细讲的匿名函数，这里先把它理解成“按平均分比较大小”即可。",
        10: "在本课词频统计实战的基础上只按词频高低排序输出符号排行，代码很短，适合想立刻看到“数据变成可视化小图形”反馈时展开练一遍。",
    },
    "01.05": {
        1: "用一组简短代码集中对比 `f = hello`（传函数本身）和 `f()`（立刻调用）的区别，正文步骤里这些概念是分开讲的，想快速过一遍手感时可以展开。",
        2: "从“两个导入任务不要共享计数器”的角度再推一遍闭包，并附“为什么循环里三个回调都读到最后一项”的经典陷阱与三种解法。",
        3: "不用 `@` 语法糖、手动写 `ask = trace(ask)` 的版本，专门用 `events` 列表追踪装饰发生的那一刻与函数真正被调用的那一刻，适合理清装饰时机。",
        4: "计时装饰器的独立完整实现，额外对照了 `finally` 在正常返回与抛异常两条路径上的执行顺序，以及忘记写 `return` 会吃掉返回值的细节。",
        5: "带参重试装饰器的另一个完整版本，重点演示裸 `raise` 放在 `except` 内与挪到循环外的区别，以及 `timer` 与 `retry` 叠放顺序对耗时指标的影响。",
        6: "正文讲的是函数装饰器，这里补充“类装饰器”：`CountCalls` 实例靠 `__call__` 接收调用，计数器挂在实例属性 `self.n` 上跨多次调用保存。",
        8: "用类实现上下文管理器的对照版本，重点看清 `__enter__` 返回值和 `as` 绑定对象的关系，以及 `__exit__` 收到三个异常参数后 `return True` 吞掉异常的边界。",
        9: "用事件列表追踪 `@contextmanager` 生成器在 with 块抛错时从哪一行被“扔回”异常，帮你判断 `except` 后到底该不该重新抛出。",
        10: "正文围绕资源和重试讲异常，这张卡补齐 `try/except/else/finally` 四个子句的完整对照表、自定义异常类和 `raise ... from ...` 异常链写法。",
        11: "把本课 5 种典型装饰器（计时、重试、手写 dict 缓存、弃用提醒、参数校验）放在同一个脚本里集中训练，适合学完第 6 步后闭卷默写一遍。",
        12: "正文第 6 步用临时文件演示了原子写入，这张卡用 `NamedTemporaryFile` 写一个可复用的 `safe_writer` 上下文管理器版本，方便迁移到自己的项目。",
        13: "用模拟数据库连接演示 `contextmanager` 的 `try/finally` 结构：取消注释里的 `raise RuntimeError` 就能验证即使中途报错连接也一定会关闭。",
    },
    "01.06": {
        1: "用“出盘机、整柜盘子、按一下按钮”的类比区分迭代器与可迭代对象，适合对 `iter`/`next` 还很陌生的读者先建立画面感。",
        2: "正文偏问题推演，这里给出 iterable 与 iterator 的概念对照表，以及把 `for` 改写成 `iter()` + `next()` + `try/except` 的等价代码和一道动手练习。",
        3: "另一个手写迭代器练习：`MyRange(start, stop, step)`，比正文的示例多练了步长 `step` 与结束条件边界判断。",
        4: "用普通函数与生成器函数的对比表梳理 `return` 和 `yield` 的差异，并演示打印生成器对象的类型，确认调用时函数体确实没有执行。",
        5: "把列表推导式 `[]` 换成 `()` 变成生成器表达式的对照例子，附带一道“1GB CSV 统计第 3 列之和、内存不超过 100MB”的完整练习。",
        6: "`yield from` 的极简对照：先用普通 `for` 循环写 `chain`，再改成 `yield from`，直观看到省掉了什么。",
        7: "一个极短的 `echo` 收发示例，专门演示 `msg = yield` 右边表达式接收到 `send()` 发来值的瞬间，以及 `g.close()` 的退出效果。",
        8: "正文只挑了常用的 itertools 函数讲，`itertools` 十件套（`product`/`combinations`/`permutations`/`accumulate`/`cycle`/`takewhile` 等）总表和 `groupby` 先排序的坑收在这里。",
        9: "动手实现 `my_range`、`my_enumerate`、`my_zip`、`my_chain` 四个内置工具的精简版，是检验自己是否真懂迭代器协议的好练习。",
        10: "正文第 7 步讲了日志流处理，这张卡把“边读边写临时文件去重”的完整代码和“一百万条不同行时内存照样爆”的边界分析放在一起对照。",
    },
    "01.07": {
        1: "一张并发与并行的对照表加“一个厨师三口锅 vs 三个厨师”的类比，适合学完决策树后回头快速自测概念是否清晰。",
        2: "GIL 的极简总结卡：用“办公室只有一支笔”解释为什么 CPU 密集任务多线程不能加速、I/O 密集却能加速。",
        3: "正文侧重锁与队列的原理推演，这张卡补齐 `threading.Thread` 的 `start`/`join` 基础写法、`with lock:` 保护计数器的完整例子，以及带 `q.task_done()` 和哨兵退出的线程 `Queue` 写法。",
        4: "`multiprocessing.Pool` 的最短完整示例，特别标注了 Windows/macOS 下必须写 `if __name__ == \"__main__\":` 的原因与进程间序列化成本。",
        5: "`ThreadPoolExecutor` 与 `ProcessPoolExecutor` 统一接口的对照写法，想给已有函数加线程池或进程池时可以直接套用这里的模板。",
        6: "正文偏原理推演，这里把事件循环、协程、`await`、`Task` 四个术语做成速查表，并对比了 `time.sleep` 卡死事件循环与 `await asyncio.sleep` 让出控制权的代码。",
        7: "真实第三方库 `aiohttp` 发起并发 HTTP 请求的完整写法（`ClientSession` 复用连接），正文用的是离线 socket 模拟，需要接真实网络请求时展开这张卡。",
        8: "把同步 `requests`、多线程池 `ThreadPoolExecutor`、异步 `aiohttp` 三种方案抓同一个网站的代码并排摆在一起比较，适合直观对比三种写法的代码量与耗时差异。",
        9: "`asyncio.Queue` 生产者—消费者完整实现，附带一道用 `asyncio.Semaphore(10)` 限制最多 10 个并发抓接口的练习，是限流实战的直接模板。",
        10: "用 `asyncio.create_task` 跑一个每秒执行的心跳任务、5 秒后 `task.cancel()` 取消的短例，补充正文没细讲的“后台周期任务如何启停”。",
    },
    "06.02": {
        2: "索引选型速查：B-tree 之外还有 Hash、GIN、GiST、SP-GiST、BRIN 各自适合什么数据，以及复合索引最左匹配、覆盖索引 `INCLUDE` 和不建议建索引的四种情况。",
        3: "正文带你看了一次 EXPLAIN，这张卡把执行计划里常见的扫描方式（Seq/Index/Index Only/Bitmap Scan）、三种 Join、cost 与 actual 偏差、`Buffers` 命中率做成一张完整对照表。",
        4: "除了 `EXPLAIN`，线上排查慢查询还要靠 `pg_stat_statements` 找高频慢 SQL；这里给出开启与查询它的 SQL，以及一个“相关子查询改 CTE 先 LIMIT 再聚合，从 5s 降到 50ms”的完整调优案例。",
        5: "ACID 四个字母的含义与转账示例、四种隔离级别与三类读异常的完整对照表。隔离级别切换 SQL 和“PostgreSQL 的 Repeatable Read 实际是快照隔离”的说明都在这里。",
        6: "补充行锁的两种高级用法 `FOR UPDATE SKIP LOCKED`（队列抢任务）和 `NOWAIT`、手动表锁写法，以及 PostgreSQL 自动检测死锁与“按固定 id 顺序加锁”的预防原则。",
        7: "用 `xmin`/`xmax` 字段解释 MVCC 为什么能让读不阻塞写，以及代价 `dead tuples` 表膨胀和 `VACUUM` 回收机制，附一条观察表膨胀的 SQL。",
        8: "两道数据库综合实战任务：写一份慢 SQL 调优报告，以及用“原子 UPDATE”和“行锁”两种写法对比防超卖、并用 `asyncio.gather` 并发压测验证。",
    },
    "02.05": {
        1: "用奶茶店排队与取号等位类比同步阻塞与异步回调，并和 Python `asyncio` 做了一句对照，适合需要给非前端同事讲清楚异步概念时参考。",
        2: "调用栈、任务队列、微任务队列的结构示意框图，配一个输出 `1 4 3 2` 的最短 `console.log` + `Promise.then` + `setTimeout` 例子，可当顺序题热身。",
        3: "一张表分清哪些是宏任务（`setTimeout`/I/O/UI 渲染）、哪些是微任务（`Promise.then`/`queueMicrotask`/`MutationObserver`），背规则前先看来源。",
        4: "补充 Node.js 事件循环的六个阶段（timers → poll → check 等），以及 Node 11+ 与浏览器行为对齐的说明，写服务端 Node 代码时有用。",
        5: "正文直接用手写 Promise 解决嵌套回调，这张卡保留了嵌套三层的原始“回调地狱”代码样子，方便直观对照重构前后的代码结构。",
        6: "Promise 三种状态（pending/fulfilled/rejected）与“状态一旦改变就不可逆”的规则表，外加 `fetch` 链式调用骨架。",
        7: "`Promise.resolve` 等静态方法的集中代码演示，适合查 API 用法时展开对照。",
        8: "`async/await` 基础语法与“串行 await 两次（慢）vs 先发起 Promise 再一起 await（并行快）”的代码对比，重点看第二次写法为什么不等前一个请求完成才发。",
        9: "一个完整的 `class MyPromise` 简化版手写实现（约百行），正文只讲了 Promise 直觉，想深入面试手写题时可以展开逐行研读。",
        10: "`AbortController` 的最短独立示例：创建控制器、把 `signal` 传给 `fetch`、调用 `abort()` 取消请求。",
        11: "三道配套练习题：把回调地狱改写成 async/await、手写并发限制器 `asyncPool(limit, items, worker)`、以及一道考 `new Promise` 同步执行器的执行顺序谜题（附详细讲解）。",
    },
    "06.05": {
        2: "用“修车要多少钱”与维修手册的匹配例子对比字面匹配和向量语义搜索的差异，是 BM25 与向量检索关系的一个直观小例子。",
        3: "嵌入向量小专题：用 `[1, 0]`、`[2, 0]`、`[0, 1]` 三个二维向量手算余弦距离与点积，解释“为什么相似度越大越好、pgvector 却按距离升序排”，并附主流嵌入模型维度/特点对照表。",
        4: "ANN 近似最近邻四种算法（HNSW、IVF、PQ、IVF-PQ）的原理与优缺点速查表，以及“数据量小时先做精确检索 baseline”的选型建议。",
        5: "`pgvector` 的完整工程操作卡：Docker 启动带向量扩展的 Postgres、`CREATE EXTENSION`、三种距离运算符（`<->`、`<#>`、`<=>`）、SQL 与 Python asyncpg 检索、以及元数据过滤 SQL。",
        6: "专业向量库 Qdrant 的本地 Docker 启动与 `AsyncQdrantClient` 建库插入示例，并附 pgvector、Qdrant、LanceDB、Chroma、Milvus、Pinecone 等七家工具的横向对比与选型建议。",
        7: "全文检索工程方案汇总：PostgreSQL 原生 FTS（含中文 `pg_jieba`/`zhparser` 分词扩展）、Meilisearch 轻量方案代码、Elasticsearch/Typesense 适用场景，以及 BM25 打分的三条直觉。",
        8: "混合检索流水线结构图、RRF 公式参数 `k` 的经验取值、三款常用 Reranker 模型（Cohere、bge-reranker）以及 `sentence_transformers.CrossEncoder` 的重排代码。",
        9: "RAG 入库前的工具速查：四种 PDF/文档解析器（PyMuPDF、Unstructured、Docling、LlamaParse）、五种切片策略对比表，以及 `RecursiveCharacterTextSplitter` 的 overlap 重叠比例建议。",
        10: "一个端到端的结项小项目任务单：用 100 篇 Markdown 笔记搭“解析 → 切片 → 嵌入 → pgvector + Meilisearch → 混合检索 → Recall@10/MRR 评测 → FastAPI 接口”的全流程清单。",
    },
    "07.06": {
        3: "PyTorch 最小入门四件套示例：创建 `tensor`、自动求导 `autograd`（附 `x.grad` 输出）、`nn.Module` 自定义网络类和优化器更新，跑模型前可以先确认这些基础语法。",
        4: "训练数据 tinyshakespeare 的下载命令与字符集统计代码（约 1MB 的莎士比亚剧本，原始文件只用来离线复现）。",
        5: "正文侧重字符级 Tokenizer 原理，这张卡补充了 BPE 字节对合并的示意过程（高频字符对逐步合并成子词）和用 OpenAI `tiktoken` 查看真实 GPT 分词编号的代码。",
        6: "`nn.Embedding` 的最小代码与输出形状说明：`(3, n_embd)` 表示 3 个 token 编号各自被查成了一行 `n_embd` 维向量。",
        7: "单头 `SelfAttention` 的完整 PyTorch 类实现（含 `tril` 下三角掩码的 causal mask 写法），配合正文公式对照矩阵维度变化时可以展开。",
        8: "多头注意力 `MHA` 类的精简 PyTorch 实现：怎样把 `d` 维拆成多个头并行算注意力再拼回来。",
        9: "位置编码两种方案对照：GPT-2 的绝对位置 `nn.Embedding` 写法，以及现代模型常用的相对位置 RoPE（旋转位置编码）简化函数实现。",
        10: "前馈网络 `FFN` 和 `Block`（注意力 + 前馈 + 残差连接 + LayerNorm）的类实现，并指出 Pre-LN（先归一化再进子层）为什么训练更稳定。",
        11: "把前面所有积木拼起来的完整 `GPT(nn.Module)` 类：包含 `forward`（计算 logits 与交叉熵损失）和带 `temperature`、`top_k` 参数的 `generate` 生成函数。",
        12: "完整训练循环代码：随机采样批次 `get_batch`、前向算损失、反向传播与优化器更新，以及 Mac MPS 上的参考训练时长与生成样例。",
        13: "四种文本生成解码策略（贪心、温度 temperature、top-k、top-p 核采样）的一句话对照表和常用参数组合，调模型输出随机性时直接查这张表。",
        14: "两本适合继续深入的开源教材推荐：`karpathy/nanoGPT`（约 300 行复现 GPT-2）和 Sebastian Raschka 的 `LLMs-from-scratch`（含 BPE、SFT、LoRA 章节）。",
        16: "本课实战交付检查清单：跑通字符级小 GPT、画 loss 曲线、加 dropout 看变化、换 RoPE、写一篇完整复盘博客的结构提纲。",
        17: "五个进阶练习方向：换《红楼梦》中文语料、手工构造 100 对指令数据做 SFT、加 LoRA 低秩微调、给 `generate` 加 KV Cache 加速、跑 124M 参数的 GPT-2 复现。",
    },
    "08.02": {
        1: "把工具循环剥到最简的伪代码骨架（`while True` + 判断退出信号 + 追加工具结果），并用纯本地固定返回函数替代模型，适合不带 API 环境时先看懂循环骨架。",
        2: "第一个带真实模型接口的完整版本 `v1_calculator.py`：重点看用 `ast`（抽象语法树）代替危险的 `eval` 写安全计算器 `safe_calc`，以及如何从响应里提取文本块与 `tool_use` 块。",
        3: "第 2 版代码：定义两个工具后，模型在同一回合返回多个 `tool_use` 块时怎样遍历执行并分别写回 `tool_result`。",
        4: "第 3 版代码：一段简洁的 `SYSTEM` 系统提示词示例，展示怎样约束模型的计算行为和回答风格。",
        5: "第 4 版代码：带 `retries` 的 `safe_run` 包装器——重点不是无限重试，而是把 `ERROR: ...` 字符串作为工具结果塞回给模型，让它自己换思路。",
        6: "第 5 版流式调用代码：演示流式响应里 `text` 增量与 `tool_use` 块交错到达时怎么拼接，解释为什么工具参数必须收齐才能执行。",
        7: "第 6 版历史压缩函数 `compress_if_long`：用 `count_tokens` 估算长度，超过阈值后把早期 80% 消息摘要化、保留最近 20% 原文。",
        8: "第 7 版人工审批钩子 `maybe_ask_human`：用 `DANGEROUS` 集合列出危险工具名，在执行前询问用户是否放行。",
        9: "第 8 版 `Trace` 日志类：把 Agent 每一步的输入、工具调用与输出以 JSONL 格式逐行追加到 `trace.jsonl`，方便事后回放排障。",
        10: "第 9 版 `Budget` 成本类：同时限制最大步数和美元预算上限，根据 API 返回的 `usage` 累计输入输出 token 费用并在超限时停止。",
        11: "第 10 版多步规划提示词：让模型先输出分步计划再执行，或者提供一个 `make_plan` 工具让模型产出结构化 JSON 计划。",
        12: "把前面 10 个增量版本组装成一个模块化项目 `mini_agent/` 的目录结构与 `MiniAgent` 主类骨架，展示怎样把审批、预算、压缩、追踪拆成独立文件组合起来。",
        13: "五个验收小任务清单（写诗存盘、跑 shell 命令总结、接搜索 API、复杂计算、总结 README），用来检验你的 mini-agent 是否能在真实工具上跑通并留下 trace。",
        14: "把 mini-agent 整理成作品集项目的 README 撰写要点清单，以及面试时可能被追问的 `stop_reason` 考点提示。",
    },
    "08.03": {
        1: "从“换模型时少改接入代码”和“换流程时看清步骤走向”两个维度区分 LangChain 与 LangGraph 的职责，避免初学者因为包名相似把它们混为一谈。",
        2: "在纸上画“读取申请 → 核对证据 → 等待批准 → 提交工单”四节点图的小练习，并解释内存检查点为什么能跨进程恢复、为什么数据库仍要防重复建单。",
        3: "LangGraph 本课所需的 pip 依赖安装命令。",
        4: "最小可运行的 `StateGraph` 完整脚本（定义 `TypedDict` 状态、写节点函数、加边、编译、`invoke`），复制到本地即可跑出 `{'text': 'HELLO'}`。",
        5: "把 `State`（共享字典）、`Node`（只返回部分更新的普通函数）、`Edge`（固定边、条件边、`START`/`END`）拆开各给了一段短代码，适合查这三个概念的精确定义。",
        6: "把“定义 State → 建 graph → add_node → add_edge → compile → invoke/stream”浓缩成一段 6 步注释模板，写新图时照着填空即可。",
        7: "实例 1：顺序执行的多节点图（生成文章大纲 → 写正文 → 润色），演示一个节点的输出字段怎样成为下一个节点的输入。",
        8: "实例 2：带客服分类的条件分支图（`classify` 判断退款/技术/FAQ，`route` 返回字符串决定走哪条边），练条件边路由的最小完整例子。",
        9: "实例 3：条件边回到自身形成循环的计数器小图（跑满 5 次后走到 `END`），帮助理解图循环与终止条件设计。",
        10: "`Reducer` 合并策略的最小示例：默认字段直接覆盖，用 `Annotated[list, add_messages]` 让消息列表追加并按 id 去重、用 `Annotated[int, add]` 做累加。",
        12: "不用预制模板、手动把 `ToolNode` 和 `call_llm` 节点连成 ReAct 循环图的完整代码，并带你追踪“工具持续失败时流程从哪里退出”。",
        13: "把上一课（Agent 5 模式）用 LangGraph 重写的图结构对照表：Prompt Chaining、Routing、Parallelization、Orchestrator-Workers（`Send` API）与 Evaluator-Optimizer 各自对应什么边结构。",
    },
}
