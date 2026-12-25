"""与每课原文配套的同一份服务台作品、反例与面试练习。"""

EXERCISES = {
    "00.00": ("把求职目标变成能演示的行为", "写下第一条用户故事和两个相反的验收结果。员工问 VPN 申请入口时要给出处，问报销标准但资料里没有时要说明缺少依据。先把这两行写进实验记录，后面用程序验证。"),
    "00.01": ("区分解释器、依赖和工作目录", "在仓库根目录重开终端，确认 Python 3.12、Node 22 和 Git 可用。若模块导入失败，先打印解释器真实路径和当前目录，再决定是否需要安装。"),
    "00.03": ("从命令行定位一次失败", "在练习目录创建一个含空格的文件名，打印它的绝对路径和前两行。切换目录后再读一次，解释相对路径为什么失败。"),
    "00.02": ("用提交记录一次改动", "在自己的练习仓库新建分支，把两道验收题改成表格。先看未暂存差异，再看暂存区差异。用一条提交说明改动目的，本地即可。"),
    "00.04": ("用断点看见变量变化", "在脚本中写 `q = ' VPN '` 和 `print(q.strip())`。在第二行暂停，比较原字符串与处理结果，确认末尾的空格在哪里消失。"),
    "01.01": ("写出第一个问题过滤器", "遍历 `['VPN', '   ', '邮箱']`，先去首尾空白，再用分支计数。预期 2 条有效、1 条无效。去掉 `strip()` 后重跑，解释多出来的那一条。"),
    "01.02": ("选对数据结构，解释引用共享", "按顺序处理 `[('F2', 1), ('F1', 1), ('F2', 1), ('F2', 2)]`。用集合判断是否见过，用列表保留顺序。输出三项，最后一项是 F2 的第 2 版。若只用编号作键，会误丢哪一项？"),
    "01.03": ("让清洗函数可复用", "把去空白、检查非空、限制长度拆成函数。放进单独模块，直接运行有演示，导入时无输出。用空串、上限长度和超长一位验证行为。"),
    "01.04": ("让每份草稿拥有独立状态", "写一个有 `tags` 的工单草稿类。给第一个实例加标签，断言第二个仍是空列表。再解释把列表写成类属性会发生什么。"),
    "01.05": ("区分重试与清理", "模拟两次超时后成功，确认调用三次并保留原返回值。换成格式错误，确认只调用一次。再让 `with` 内部报错，外部应能捕获原异常。"),
    "01.06": ("按行读取大文件", "写一个 JSONL 生成器。第 1、4 行正文合法，第 2 行 JSON 损坏，第 3 行正文为空。预期产出两条、报告两个行号。消费第二遍应为空，说明为何要重新打开文件。"),
    "01.07": ("控制在途请求与取消", "给 12 条记录分别模拟 100 毫秒等待，信号量设为 3。记录开始、结束和同时在跑的任务数。峰值应不超过 3，取消后活动数回到零。"),
    "01.08": ("分清缺字段、零和字符串", "用严格非负整数验证剩余额度。分别传入 `0`、`'0'`、`True`、`-1` 和缺字段。只接受第一个，给另外四个各留一条测试。"),
    "01.09": ("把练习交给第二个人运行", "把导入器整理为包，写出安装、运行、测试命令。在新虚拟环境中验证它们。练习到本地构建和测试即可，公开发布由你决定。"),
    "01.10": ("把源码观察变成可验证的结论", "用 `dis.dis` 比较列表追加与重新绑定。写清解释器版本、观察到的差异和不能跨版本推断的部分。再跑一次六个基础练习的测试。"),
    "05.01": ("说明一次请求的结果是否已知", "画出请求发出、事务提交、响应丢失三个时点。如果员工点了两次提交，需要用哪个稳定标识查询结果？解释为何 200 和读超时都不足以单独判断业务状态。"),
    "06.01": ("用 SQL 保存工单", "建测试表，插入两名用户的三张工单。按用户聚合，结果应为 2 和 1。补一名没有工单的用户，用 LEFT JOIN 和 COUNT(工单主键) 保留计数 0。"),
    "06.02": ("看懂索引和并发冲突", "给工单增加组织、用户和请求号的联合唯一约束。两次写同一个键只保留一行。保存一次查询计划，说明扫描了多少行、返回多少行。"),
    "06.04": ("识别隐藏的查询成本", "先查十张工单，再逐张加载申请人，记录 SQL 数量。改为一次关联或一次批量加载，核对返回的工单编号集合不变。"),
    "05.02": ("跑通真实的只读接口", "在 `/docs` 提交 `{\"question\":\"VPN 申请入口\"}`，预期引用 F2。再加一个 `tenant` 字段，预期 422。分清示例的 `/ask` 和待开发的项目接口。"),
    "05.03": ("区分通过校验和有权访问", "为同一工单列出本人、同部门他人、其他租户三个请求。服务端从会话取身份。写出允许读取的唯一情况，指出目前公开问答示例还缺哪些鉴权代码。"),
    "06.03": ("定义缓存的有效范围", "用两个组织、两版制度设计四个缓存键。撤回一个用户权限，证明旧答案无法再读出。记录判断发生在查缓存前还是命中之后。"),
    "05.06": ("计算重试会放大多少流量", "令牌桶容量 3、每秒补 2。连续请求四次应通过三次，等一秒再请求三次应通过两次。解释为何三个层次各尝试三次会造成最多 27 次下游调用。"),
    "05.07": ("覆盖成功之外的行为", "先跑现有测试，再增加一个模型返回合法 JSON 数组的用例。应返回 `unavailable`、`invalid_output` 和不可重试。保留失败与修复后的两次结果。"),
    "05.05": ("比较两种后端的请求契约", "把同一个合法请求、空问题和多余字段分别写成调用样例。若改为 Hono 实现，请让两个后端的状态码及响应字段一致。"),
    "05.08": ("说明如何从空机器启动服务", "为只读服务写 Dockerfile，固定 Python 3.12，容器内监听 0.0.0.0，宿主端口只映射到本机。说明依赖层为什么放在复制业务代码前。"),
    "06.06": ("演练一次失败发布", "画出新实例启动但尚未就绪时的流量去向。模拟依赖不可用，写明停止放量的信号、回滚步骤和验证请求。可先用纸面演练。"),
    "02.01": ("保持旧消息不被改写", "给对象 `{tags:['vpn']}` 做一次浅拷贝，再向新对象的数组追加元素。观察旧对象后重新实现，要求旧标签不变。"),
    "02.02": ("传递回调时保留调用者", "给查询对象写一个读取 `this.name` 的方法，把它单独作为回调传递。用绑定或箭头函数修复，解释两种方式分别从哪里取对象。"),
    "02.03": ("给每个会话独立计数", "用闭包创建 A、B 两个请求计数器，依次调用 A、A、B，应得到 1、2、1。把计数移到全局后观察哪条断言失败。"),
    "02.04": ("区分实例字段与共享方法", "创建两个查询客户端。验证它们共享同一个原型方法，各自拥有独立的历史数组。画出查找方法时经过的对象。"),
    "02.05": ("处理先发后到的请求", "让 A 等待 900 毫秒，B 等待 100 毫秒。A 先发，最后界面只允许显示 B。再把 A 改成失败，检查旧错误和旧 finally 都不能覆盖新请求。"),
    "03.01": ("用键盘完成问答", "给问题框关联 label，用 form 的 submit 统一按钮和回车。为答复添加可读的状态区。只用 Tab 和回车提交一次，核对焦点位置。"),
    "03.02": ("让长引用在窄屏可读", "把提问、答案与来源区排成两栏，窄屏改为单栏。放入一条没有空格的长编号，在 360 像素宽度检查是否能完整阅读。"),
    "02.06": ("用事件更新页面", "表单提交时阻止默认跳转，清空旧引用，通过 `textContent` 插入原文。输入 `<b>VPN</b>`，确认屏幕展示标签文本。"),
    "02.07": ("用 Map 对引用去重", "让同一来源的同一修订只出现一次。试用两个内容相同但独立创建的对象作键，再换成稳定的字符串组合键，解释结果差异。"),
    "02.08": ("把解析器拆成模块", "把结果格式化函数导出为命名导出，用两个调用文件分别导入。命令行运行时不访问 DOM，浏览器版只负责显示结果。"),
    "02.09": ("拒绝伪造的引用结果", "把 `{status:'quote',source:null}` 交给校验器，应报协议错误。另测 `unknown` 和 `unavailable`，两个状态应有不同提示。"),
    "03.03": ("让加载提示可停止", "给加载状态加过渡，在减少动态效果时关闭动画。用户取消后即使动画未完成也必须立即停止显示加载中。"),
    "03.04": ("判断布局开销来自哪里", "在长答复里先逐字更新，再按段更新。记录布局次数与文字可见的延迟。比较结果时固定内容与设备。"),
    "02.10": ("用实测解释卡顿", "对同一段长答复录制一次性能轨迹，区分脚本、布局与绘制。只改最慢的一处，保存前后对照。"),
    "04.01": ("给每条消息稳定身份", "用 JSX 渲染三条消息，每条有可编辑备注。在列表开头插入新消息，确认旧备注仍跟着原来的消息编号。"),
    "04.02": ("预测状态更新的结果", "在一次事件中连续执行三次 `setCount(count + 1)`，再对比三次函数式更新。初始为 0 时结果应为 1 和 3。解释哪一个值来自旧快照。"),
    "04.03": ("清理过期的查询", "把请求状态封装成 Hook。让组件先卸载、请求再完成，确认取消和清理生效，用户不会看到多余错误。"),
    "04.04": ("避免缓存跨用户复用", "分别列出输入草稿、工单状态、当前用户的所有者。切换账号后，旧的列表和引用应失效，未提交草稿也不能发给下一位用户。"),
    "04.05": ("在确认前显示真实参数", "提交申请前展示用户、类别和目标。改变任一项就让旧确认失效。用键盘完成确认和取消各一次。"),
    "05.04": ("把任意网络块还原成事件", "把一条含汉字的 SSE 事件逐字节喂给解析器，应只收到一条完整消息。删掉结尾空行应收到零条。这个实验使用模拟流，原有 `/ask` 返回完整 JSON。"),
    "04.07": ("把交互错误固化为测试", "至少覆盖慢请求晚到、取消、缺引用、服务超时四个行为。断言用户最终看见的文字和按钮状态，再故意删掉一次序号判断，验证测试会失败。"),
    "04.06": ("划分服务端和浏览器的职责", "给制度正文与个人工单各写一条缓存策略，标明身份校验发生在哪里。检查浏览器收到的内容中没有服务端凭证。"),
    "04.08": ("找到重复渲染的原因", "在一百条消息后追加一条，记录更新的组件数。一次只改一个因素，如 key 或 props 引用，再测量一次。"),
    "04.09": ("由 JSX 画出元素树", "手画表单、按钮、来源列表对应的元素树，标记首次创建时产生的节点和下一次更新时可能复用的节点。"),
    "04.10": ("解释组件状态为什么会串行", "比较索引 key 与消息 ID。列表首部插入一项后，画出旧实例与新消息的对应关系，解释如何防止备注错位。"),
    "07.01": ("分开模型故障和证据不足", "依次模拟候选 F2、候选外的 F1、截断和 none。预期分别为引用、不可用、不可用和无资料。保存输入、实际状态和是否可重试。"),
    "07.02": ("给证据留出完整空间", "总窗口 8192，扣去输出 1024、余量 512、固定部分 1600、问题与必要历史 1056，应剩 4000。放入一条带否定词的例外条款，证明裁剪后含义仍完整。"),
    "06.05": ("复现融合检索无增益的例子", "用配套实验解释字面检索 4/8、概念向量 8/8、融合 8/8。两道无答案题中，哪一道仍有候选？直接采用首条会犯什么错？加入未见过的同义词后再观察。"),
    "07.04": ("让每一条引用可追查", "找出乙部门专用的 B1 和已废止的 OLD。分别以公开、甲部门、乙部门身份验证候选集合。只有乙能看到 B1，任何人都不应读到 OLD。"),
    "07.05": ("判断指标变好能否发布", "比较八级结果中的 query_rewrite、acl_version_citation、eval_gated。记录哪一步消除了泄露，哪一步才改善拒答。再为独立的 helpdesk 规则补两条反例，分开记录两组实验的结果。"),
    "math": ("用手算核对一次前向传播", "把 [2,1,0] 做 softmax，预期第一项约 0.665。目标为第一类时交叉熵约 0.408。再比较反向传播与有限差分，两者应在误差范围内接近。"),
    "07.06": ("验证注意力看不到未来", "做一个三位置的注意力矩阵，标出哪些格子必须为零。更换最后一个 token，检查前面位置的输出。保留手算和程序结果。"),
    "tune": ("判断问题是否值得微调", "区分制度过期、状态查询错误和稳定任务的分类错误。只有最后一类值得进一步对比训练。手算秩 8、4096×4096 的 LoRA 层新增 65536 个参数。"),
    "07.03": ("限制模型能提出和执行的动作", "同一工单号分别换用户和租户，均不得泄露状态。再多传一个 tenant 字段，确认校验失败。用相同请求号、不同参数重试写入必须报告冲突。"),
    "08.01": ("给问题选择最小执行方式", "分别处理“VPN 在哪申请”“帮我提交”“三天没批，查查卡在哪”。逐个写出允许的动作和停止条件，说明哪一个需要动态选择工具。"),
    "08.02": ("让循环在异常时可控地结束", "让模型每次用新调用 ID 重复同一查询。确认重复动作被拦住，历史里每个调用都有响应。再给一个永远失败的工具，记录终止原因。"),
    "08.03": ("把审批任务拆成有依赖的步骤", "查制度与查工单可以独立进行，合并结果要等两者完成。手画 DAG，再故意加一条回边，验证执行前就能发现环。"),
    "08.04": ("从崩溃窗口推导幂等需求", "模拟拒绝、通过和字符串 false。仅布尔真值允许写入。重放相同请求仍只有一条记录，同号改为其他类别必须失败。保留数据库断言。"),
    "08.05": ("验证工具发现、调用和失败语义", "记录当前 SDK、协商版本、工具列表和空输入结果。预期找到 find_notice，返回 F2，空输入 isError 为真。解释升级协议为何需要成对测试。"),
    "08.06": ("把供应商差异隔在适配层", "固定同一份只读工具描述，对两种 SDK 列出工具参数、调用 ID、结束信号和失败状态。使用模拟响应做对照，不要求注册付费服务。"),
    "08.07": ("用证据决定是否增加子任务", "同一问题分别让单流程和两条独立分支处理。记录工具次数、合并后的证据、耗时和失败情况。若无收益，说明保留简单流程的理由。"),
    "08.08": ("限制浏览器工具的权限", "在本地模拟表单上测试页面文字要求越权操作的情形。预期只产生草稿，外部提交次数为零。列出浏览器能访问的范围和批准点。"),
    "08.09": ("评估真实动作结果", "设计一条“声称成功但数据库没有回执”和一条“回执存在但没有批准”的用例。两条都应失败，分别标注结果错误与过程违规。"),
    "08.10": ("从同一条 trace 找到故障层", "用 demo-31 的三个阶段写事故记录。检索已找到 F2，选文超时。给出待验证假设、临时降级、恢复条件和每次成功的成本。"),
    "08.11": ("用源码解释重放", "在安装版本中定位中断、保存、恢复三个调用点，记录版本和函数名。画出业务提交后、检查点保存前退出时哪些代码会再执行。"),
    "08.12": ("给最小运行时加验收边界", "用相同脚本测试正常结束、重复动作、超预算和工具失败。输出每次终止原因、调用数及未配对的调用 ID 数量，最后一项应为零。"),
    "09.01": ("限定一个能交付的业务问题", "写一页需求。只处理公开制度问答和经确认的模拟工单。给无资料、无权限、服务异常各写一条用户可观察的结果。"),
    "09.02": ("画清数据和权限边界", "画一条读路径和一条写路径。标出身份来源、权限过滤、批准、幂等记录与审计。任选一条依赖，说明它超时时是否可以重试。"),
    "java": ("约定跨服务的失败语义", "把同一个错误响应写成 JSON 和 Java/Python 两种类型。给 429、403、409 分别指定重试策略。只做 Python 时保留接口契约即可。"),
    "09.03": ("把独立实验接成可演示的 MVP", "在你自己的应用中把查询、草稿、确认拆成三个操作。演示只读查询不建单、拒绝零张、批准并重复提交只有一张。已有实验只能验证各自的部分。"),
    "09.04": ("做一次可撤回的发布演练", "固定模型、提示、索引和程序版本。只向本地测试流量切换一个变量。注入一次超时，写下停止条件与恢复验证。无需发布到公网。"),
    "09.05": ("用成功成本比较两个方案", "方案 A 花 12 元完成 80 次，B 花 10 元完成 50 次。按每次成功成本分别为 0.15 和 0.20 元。说明哪些失败仍计费，并给出一个预算上限。"),
    "09.06": ("从案例中提取可复用的设计", "挑一个案例，对照自己的服务台列出目标用户、最短操作路径、一个取舍和一项不采用的设计。写明哪些来自观察，哪些只是推测。"),
    "job": ("把自己的改动讲成有证据的经历", "用一个新问题做现场演示。挑一处真正由你修改的代码，从失败测试讲到修复和局限。交出可复现命令、样本分母和对照结果，标清模拟和真实环境。"),
}

SOLUTIONS = {
    "01.02": """先把两个问题分开。判断重复要比较编号和版本。保留输入顺序要在首次遇到该键时就追加到结果。

```python
rows = [("F2", 1), ("F1", 1), ("F2", 1), ("F2", 2)]
seen = set()
ordered = []
for row in rows:
    if row in seen:
        continue
    seen.add(row)
    ordered.append(row)
assert ordered == [("F2", 1), ("F1", 1), ("F2", 2)]
print(ordered)
```

第 3 条已经见过，第 4 条换了版本，必须保留。如果把两处集合操作的键都改成 `row[0]`，最后一条会被误删。若输入是一份带标签的字典，`b = a.copy()` 只复制外层。给 `b["tags"]` 赋值为 `a["tags"].copy()` 后再追加，就不会改到原列表。""",
    "01.08": """`ge=0` 只约束数值范围。增加 `strict=True` 才能拦住想自动转换为整数的输入。缺字段和传入合法的 0 也要区分。

```python
from pydantic import BaseModel, Field, ValidationError

class Quota(BaseModel):
    remaining: int = Field(strict=True, ge=0)

assert Quota(remaining=0).remaining == 0
for row in [{"remaining": "0"}, {"remaining": True}, {"remaining": -1}, {}]:
    try:
        Quota.model_validate(row)
    except ValidationError as exc:
        print(row, exc.errors()[0]["type"])
    else:
        raise AssertionError(f"误接收 {row}")
```

去掉 `strict=True` 再跑，观察第一条错误接收的输入。不要把 `if not remaining` 当作缺失检查，数值 0 也会被它拦住。""",
    "06.02": """下面先用 Python 自带的 SQLite 验证唯一键。保存成 `replay.py`，运行 `python replay.py`。数据库只存在于这次连接里。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute('''CREATE TABLE ticket (
    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL, actor TEXT NOT NULL,
    request_id TEXT NOT NULL, category TEXT NOT NULL,
    UNIQUE (tenant, actor, request_id))''')
insert = '''INSERT INTO ticket(tenant, actor, request_id, category)
            VALUES (?, ?, ?, ?) ON CONFLICT(tenant, actor, request_id) DO NOTHING'''
key = ("alpha", "u1", "r1")
with db:
    for kind in ["vpn", "vpn", "email"]:
        db.execute(insert, (*key, kind))
query = "SELECT id, category FROM ticket WHERE tenant=? AND actor=? AND request_id=?"
print(db.execute("EXPLAIN QUERY PLAN " + query, key).fetchall())
assert db.execute(query, key).fetchall() == [(1, "vpn")]
print("同一请求号只剩原来的一张 VPN 工单")
db.close()
```

第二次可以重放第一次的回执。第三次请求号相同、内容不同，接口需要查回旧类别并报告冲突。单靠 `DO NOTHING` 无法区分这两种情况。

SQLite 的查询计划告诉你访问路径。要量化实际行数，在 PostgreSQL 测试库对同样的只读查询运行 `EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM ticket WHERE tenant='alpha' AND actor='u1' AND request_id='r1';`。分别看扫描节点的 `actual rows`、`loops` 和被过滤的行数。表很小时走顺序扫描也合理。单连接实验没有覆盖两个事务相互等待的情况。""",
    "05.02": """把这段保存到仓库根目录的 `check_ask.py`，执行 `python check_ask.py`。测试客户端直接调用应用，不用占用端口。

```python
from unittest.mock import patch
from fastapi.testclient import TestClient
from examples.helpdesk import app

with patch.dict("os.environ", {"HELPDESK_MODEL": ""}), TestClient(app) as client:
    body = {"question": "VPN 申请入口"}
    ok = client.post("/ask", json=body)
    assert ok.status_code == 200 and ok.json()["source"] == "F2"
    extra = client.post("/ask", json={**body, "tenant": "org-b"})
    assert extra.status_code == 422
    assert extra.json()["detail"][0]["loc"][-1] == "tenant"
    missing = client.post("/ask", json={"question": "VPN 报销标准"})
    assert missing.status_code == 200 and missing.json()["status"] == "unknown"
    print("有依据、非法字段和证据不足都符合预期")
```

第二个请求在字段校验时已被拦截。第三个请求有效，服务端明确给出“缺依据”的业务结果。把两个都统计为请求失败，就无法判断该修调用方还是补制度资料。""",
    "07.05": """**复现两条新错题**　这里单独检查 `examples.helpdesk` 的离线规则。它和八阶段检索实验使用不同的题集，分数要分开看。在仓库根目录保存为 `check_new_cases.py`，运行 `python check_new_cases.py`。

```python
from examples.helpdesk import answer

cases = [
    ("VPN 费用能退吗", ("unknown", None)),
    ("不问报销，只问 VPN 申请入口", ("quote", "F2")),
]
for question, expected in cases:
    reply = answer(question)
    actual = (reply.status, reply.source)
    print(question, "预期", expected, "实际", actual, "通过", actual == expected)
```

| 新输入 | 当前离线结果 | 为什么错了 |
| --- | --- | --- |
| VPN 费用能退吗 | 引用 F2 | 规则漏掉了费用意图，F2 只写了入口和审批 |
| 不问报销，只问 VPN 申请入口 | 返回 unknown | 提问里有“报销”，规则没判断用户到底在问什么 |

原十题由 9/10 变为 10/10，新增的两道针对性反例却是 0/2。它们揭示了一处具体缺陷，无法估计线上总体通过率。现在这两题已经公开，把它们放进回归集。下一次评估再请同学独立写一组未参与调试的提问，固定资料版本后盲测。""",
}


COMMANDS = {
    "00.01": 'python --version\npython -c "import sys; print(sys.executable)"\nnode --version\ngit --version',
    "01.05": "python -m unittest tests.test_basics.DecoratorBasicsTest -v",
    "01.06": "python -m unittest tests.test_basics.ContextAndGeneratorTest -v",
    "01.07": "python -m unittest tests.test_basics.ThreadAndAsyncTest tests.test_principles_lab.RetryAndLoopTest -v",
    "01.10": "python -m unittest tests.test_basics -v",
    "05.02": "python -m unittest tests.test_helpdesk.HelpdeskTest.test_api -v",
    "05.06": "python -m unittest tests.test_principles_lab.RetryAndLoopTest -v",
    "05.07": "python -m unittest tests.test_helpdesk -v",
    "02.05": "node examples/principles_web.mjs",
    "02.09": "node --test tests/test_web_principles.mjs",
    "05.04": "node --test tests/test_web_principles.mjs",
    "07.01": "python -m unittest tests.test_helpdesk -v",
    "06.05": "python -m examples.retrieval_lab",
    "07.04": "python -m unittest tests.test_engineering.EngineeringTest.test_private_and_stale_before_embedding -v",
    "07.05": "python -m examples.rag_evolution_lab\npython -m unittest tests.test_rag_evolution_lab -v",
    "math": "python -m examples.ai_core_lab",
    "07.06": "python -m unittest tests.test_ai_core_lab.AttentionAndInfoTest -v",
    "tune": "python -m unittest tests.test_principles_lab.StatsCapacityAndLoraTest -v",
    "08.02": "python -m unittest tests.test_principles_lab.AgentLoopTest -v",
    "08.03": "python -m unittest tests.test_agent_runtime_lab.PlanningTest -v",
    "08.04": "python -m unittest tests.test_engineering.EngineeringTest.test_restart_and_replay -v",
    "08.05": "python -m examples.mcp_lab",
    "08.10": "python -m examples.ai_infra_lab",
    "08.12": "python -m examples.agent_runtime_lab\npython -m unittest tests.test_agent_runtime_lab -v",
    "job": "python -m unittest discover -s tests -v\nnode --test tests/test_web_principles.mjs",
}

INTERVIEWS = {
    "00.04": "**面试追问**　同一条命令为什么换台电脑就失败？先区分路径、解释器版本和依赖，再用实际输出验证。",
    "01.10": "**面试追问**　逐行读取能保证常量内存吗？还要算上去重集合、等待队列和并发任务。用十倍输入验证峰值变化。",
    "06.06": "**面试追问**　服务端提交后客户端没拿到响应，谁知道工单是否创建？用原请求号查业务回执，解释为什么不能换号重试。",
    "02.10": "**面试追问**　换成 TypeScript 还能收到坏响应吗？用一条缺少来源的真实 JSON 演示静态类型与运行时校验的分工。",
    "04.10": "**面试追问**　取消请求为什么还要检查序号？举出旧请求先完成解析、随后才收到取消信号的时序。",
    "tune": "**面试追问**　召回率满分为什么仍拒绝上线？举出不可见资料进入候选和证据不支持回答两个独立反例。",
    "08.12": "**面试追问**　图的检查点和工单回执分别保证什么？画出两次写入的间隙，再说明哪个唯一键能拦住重复动作。",
    "job": "**面试追问**　如果只给你一天改进项目，你会修什么？用一条尚未通过的样本说明优先级、改法、验收指标和回退条件。",
}

GUIDES = {
    "00.00": """## 先看自己要练到什么程度

以 Python AI 应用与 Agent 开发为求职方向。把招聘描述翻译成可检查的结果，下面是两条公开岗位样本的练习对照。岗位可能下线，学历、经验和届别要按实际投递要求单独确认。

| 岗位样本 | 在本课里练成什么 | 留下什么证据 |
| --- | --- | --- |
| [览众数据 · Agent 开发](https://jobs.tiangong.edu.cn/correcruit/content/id/56504.html) | 用 Python 把知识库、工具和业务接口连起来 | 一条查询、一条带审批的申请、一次失败重放 |
| [中关村科金 · 大模型应用](https://career.nankai.edu.cn/correcruit/content/id/120190.html) | 比较检索方案，分析延迟与成本 | 同一批问题的逐题差异、耗时和发布判断 |

每课只追一个结果。第一遍读例子，第二遍关掉示例改一个条件，最后做页末验收。原文中的其他练习留作巩固。第一次学习可以按 45 分钟拆成一段，卡住时记下最小失败输入，不用等一整章都读完才动手。

从今天开始，在自己的练习目录留一份记录。比如员工问“VPN 报销标准”，找到的材料只说明“申请需主管审批”。能查到相关材料依然可能无法回答。先写下预期，再验证实际情况。

```text
本次改动    只改变一个条件
输入与预期  问费用，缺少依据时拒答
实际结果    待运行
验证命令    待补
下一步      换一种不含“报销”二字的问法
```""",
    "00.01": """## 本仓库的最短准备步骤

先确认电脑上有 Python 3.12、Node 22 和 Git。只需要安装一次。Windows 可直接使用 PowerShell，在新终端执行 `python --version`、`node --version`、`git --version` 核对。已安装工具的同学可以略过后面各系统的安装示例。

使用包含 `examples`、`tests` 和 `requirements.txt` 的完整仓库。如果手头只有这份讲义，可在 [项目仓库](https://github.com/borderf/python-agent-lab) 选择 Code → Download ZIP，解压后打开这一层文件夹。在地址栏输入 `powershell` 并回车。下面的命令在这个目录执行，已有 `.venv` 时从激活开始。若设置过本地模型，先在当前终端执行 `$env:HELPDESK_MODEL=""`。

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt -r requirements-agent.txt
python -m examples.helpdesk
```

若 PowerShell 禁止激活，把后续的 `python` 换成 `.\\.venv\\Scripts\\python.exe`。macOS 或 Linux 用 `python3.12 -m venv .venv` 和 `source .venv/bin/activate`。首次安装依赖需要网络。

只需看到“离线规则”、基线 9/10、加入报销规则后 10/10。那一行“失败”是故意保留的错答。以后在同一环境、同一根目录运行实验。前端原理实验只用 Node，阅读教程无需安装网站构建工具。""",
    "01.01": """**第一次写代码**　把一段示例保存成 `demo.py`，在它所在的目录运行 `python demo.py`。示例里的 `python3` 在激活的 Windows 虚拟环境中用 `python` 即可。下面先练输入、分支和循环，暂时用不到数据库、模型或异步。""",
    "01.02": """**带着一个反例读**　试试 `a = {"tags": ["VPN"]}`，再执行 `b = a.copy()` 和 `b["tags"].append("草稿")`。先猜 a 的内容。学完可变对象再解释为什么复制了外层仍会共享内层，以及何时只需要按需复制标签列表。""",
    "01.05": """**两个容易混淆的返回值**　装饰阶段的 `return wrapper` 决定函数名以后指向谁。调用阶段的 `return fn(*args, **kwargs)` 决定业务结果能否交给调用者。给包装器加日志时，把这两次返回分开画。""",
    "06.02": """**验证方法**　准备两个连接 A、B。A 修改一张工单后暂不提交，B 先试更新另一行，再试同一行。比较等待情况，最后回滚测试改动。查询计划说明怎么找行，两个连接的行为说明谁在等锁。只使用独立测试库。""",
    "05.02": """**实验边界**　配套应用已实现 `POST /ask`。在终端启动服务后，在浏览器访问 `http://127.0.0.1:8000/docs`。创建工单、登录和健康检查是要自己增加的项目功能。原课的 Conduit 示例另用一套数据模型，可用同样的接口设计方法练习。""",
    "07.01": """**版本与费用**　原课的型号和价格是历史示例。第一轮使用离线规则和受控响应。准备接真实模型时，先用目标账户核对可用型号、输出限制、费用与数据范围，留存模型 ID、SDK 版本和一次最小调用结果。换模型时用同一组问题复测。""",
    "07.05": """**保留一组没有调过的题**　按用户意图分组，别把同义改写分到开发集和保留集两边。先在纸上写出“VPN 费用能退吗”和“不问报销，只问 VPN 申请入口”的正确结果，再看下文评测实验。针对已见错题写的规则需要用新样本重新检验。""",
    "08.04": """**恢复不是从某一行接着跑**　恢复时包含 `interrupt()` 的节点会从头开始。先确认决定，再写业务回执，且同一请求能重复提交。后文的本地实验会关闭 SQLite 连接再重建图，模拟恢复。参见 [LangGraph 恢复语义](https://docs.langchain.com/oss/python/langgraph/interrupts)。""",
    "08.05": """**先分清两个版本**　仓库固定 `mcp==1.30.0`，本地实验使用 2025-11-25 的初始化流程。[2026-07-28 协议变更](https://modelcontextprotocol.io/specification/2026-07-28/changelog)移除了会话握手，按请求携带协议元数据，并引入 `server/discover`。本节先验证已有实现，再读迁移原理，不把两版调用拼在一起。""",
    "job": """## 把学习成果转成投递材料

选一条当前能投递的岗位描述，划出三个要做的动作。给每个动作找到一个你能现场运行的例子，把找不到证据的一项写成下一次练习。学历、地域、经验和届别单独核对。投递后用一张表记录岗位、要求、作品证据、未答出的追问和下次改动。

| 想写在简历上的能力 | 可以核验的材料 | 容易被追问的地方 |
| --- | --- | --- |
| 做过知识库问答 | 自己整理且可公开的语料、带标注的问题、至少一个拒答反例 | 提升来自哪里，是否改过测试集 |
| 做过工具编排 | 一次带调用 ID 的完整轨迹、终止条件、审批前后回执 | 超时重试有没有重复写入 |
| 能定位线上问题 | 脱敏的本地故障演练、指标、回滚操作和恢复验证 | 哪些是模拟，哪些有真实流量证据 |

用同一份作品针对岗位调整讲解重点。只跑过仓库示例时写“复现”，自己增加了测试、功能或评测数据后，再写清独立贡献。""",
}


# 按主线 8 个阶段补充的版本边界、踩坑预防与衔接说明。正文中不使用本地 .md 链接，避免打断主线课尾导航。
GUIDES["00.01"] += """


**别把主环境和练习环境混着装**：主线所有「仓库对照实验」只需要上面两个 requirements 文件锁定的 7 个包（FastAPI、Pydantic 2.14、Uvicorn、httpx、LangGraph 1.2、SQLite checkpoint 与 MCP 1.30）。原课正文与加练里出现的 `requests`、`aiohttp`、`SQLAlchemy`、`redis`、`crewai`、`playwright` 等包不在锁定清单内，它们只是原课扩展示例的演示依赖；要跑那些示例时另建练习目录和虚拟环境安装，不要升级或覆盖主仓库 `.venv` 里的版本。锁定 Python 3.12（而非 3.13）也是为了对齐 `pyproject.toml` 与已验证依赖。"""

GUIDES.update({
    "01.07": """**结构化并发与 GIL 边界**：`asyncio.gather` 在默认配置下某个任务抛异常时，其余已启动任务不会自动取消，容易留下后台继续跑的“孤儿任务”。Python 3.11+ 写并发组优先用 `async with asyncio.TaskGroup() as tg:` 加 `tg.create_task(...)`：任一任务失败会自动取消同组剩余任务并抛出异常组。另记一句：本仓库锁 Python 3.12，GIL 仍然存在；I/O 密集用 asyncio，纯 Python CPU 密集想真并行要用 `ProcessPoolExecutor`，协程本身不会让计算并行。""",
    "01.08": """**认准 Pydantic v2 写法**：仓库锁定 `pydantic==2.14.3`。本课与后面 FastAPI 代码统一用 v2 API：`model_validate()`、`model_dump()`、`field_validator`；网上常见的 `parse_obj`、`dict()`、`class Config` 属于 v1 写法，混用会得到弃用警告或直接报错。课内表格里的 `EmailStr` 需要额外安装 `pydantic[email]`（不在主仓库依赖里），本仓库练习用普通 `str` 校验即可。""",
    "06.03": """**缓存三兄弟别混名，练习不强制起 Redis**：缓存穿透是查“根本不存在的数据”，每次都绕过缓存打库（用空值短 TTL 或布隆过滤器挡）；缓存击穿是**单个热点 key** 恰好过期、所有请求同时回源（用单飞互斥锁或逻辑过期重建）；缓存雪崩是**大量 key 同时过期**（给 TTL 加随机抖动、分批预热）。本仓库未安装 redis 包，下面的键设计与撤权练习先用 Python 字典模拟缓存即可，重点是想清楚键里必须带租户与权限/语料版本。""",
    "05.03": """**JWT 只是凭证格式，不等于授权完成**：校验 token 时必须固定算法白名单（拒绝 `alg=none` 和算法混淆）、核对签名，并校验 `exp` 与 `aud`（受众必须等于本服务）。身份与租户 ID 只从验证过的 token 载荷取，绝不信任请求体里的 `tenant` 字段。若要求“登出/撤权立即生效”，纯无状态 JWT 需要配合服务端黑名单或短 access token + refresh 轮换；业务侧 `python-jose` 维护活跃度一般，新项目可选维护更活跃的 `PyJWT`（均为练习额外依赖，按需另装）。""",
    "05.05": """**练习隔离**：本机已有 Node 22，单文件 ESM 代码可直接 `node 文件名.mjs` 运行。原课示例使用 `pnpm add hono zod` 等第三方包——请在你的个人练习目录初始化 `package.json` 后再装，不要在主仓库根目录执行 `pnpm add`（会改动根目录依赖文件）。本课核心验收只做“同一请求契约在两种后端语义一致”的对照，不装包也能用纸面契约表或 Node 原生 `http` 模块完成。""",
    "05.08": """**镜像里的 Python 环境**：主仓库锁定 Python 3.12 与 requirements。Dockerfile 无论用 `pip install -r requirements.txt` 还是 `uv sync --frozen`，都要先复制依赖清单安装依赖、再复制业务代码，利用镜像层缓存。务必写 `.dockerignore` 排除 `.venv`、`.env` 和 `.git`：本机 Windows 的 `.venv` 打进 Linux 镜像会直接跑不起来，`.env` 打进去则会把密钥永久留在镜像层里。""",
    "02.01": """**运行环境别纠结**：本课与后面 JS 原理练习大多可用 Node 22 原生 `.mjs` 直接运行（自带 ES Module、`fetch`、`AbortController` 和 `node --test`），不需要先装构建工具。读代码时留意“不可变更新”只浅拷贝一层的边界：`{...obj}` 只复制顶层属性，嵌套的数组或对象仍是同一引用，这正是本课共享引用练习要抓的问题。""",
    "04.02": """**先手写 Hooks，别急着上 React Compiler**：本课后半段会出现 `babel-plugin-react-compiler`，它需要在构建链里单独配置，且依赖组件严格遵守不可变与纯函数规则。主线理解 `useState` 快照、`useEffect` 依赖与闭包过期的问题时，先用原生 Hooks 写——把每次渲染当成一张独立快照照片（课内原理小节会展开），才不会把“编译器帮你记忆化”误认为“状态模型本身变了”。""",
    "06.05": """**为什么数学原理排在第 58 课**：本课向量检索只用到一个直觉——把文本映射成向量，用余弦相似度看方向是否接近；这个几何直觉足以支撑检索实验，不需要先学完矩阵求导。第 58 课起讲的是 Transformer 注意力与反向传播的数学内部，和本课的检索算法不是先后依赖关系。工程上先记分工：型号、错误码、专有名词靠 BM25 精确匹配；同义改写与口语表达靠向量；越权文档必须在召回前过滤掉，不能靠重排“补救”。""",
    "math": """**手算 softmax 先做数值稳定处理**：`softmax(z)` 第 i 项等于 `exp(z_i - max(z)) / Σ exp(z_j - max(z))`——先减最大值不改变概率结果，却能避免 `exp` 溢出。交叉熵直接写 `-log(softmax(z)[y])` 在概率极小时容易下溢，工程实现常用 log-sum-exp 绕开 `log(0)`。课末仓库实验里的 `softmax` 已做减最大值处理，手算 `[2,1,0]` 可与输出 `0.6652 / 0.2447 / 0.09` 对照（保留四位小数）。""",
    "tune": """**LoRA 参数量别只算一对矩阵**：秩 8、`4096×4096` 的单个投影矩阵，LoRA 新增参数是 `4096×8 + 8×4096 = 65536`（全量微调则是 `4096² = 16777216`）。但真实模型一层通常给 Q、K、V、O（甚至 FFN 的 gate/up/down）多个矩阵挂 adapter，总参数量要乘目标矩阵个数与层数。QLoRA 把基座压到 4bit 只省基座权重显存，梯度、优化器状态与激活值仍按训练精度另算——做显存预算时不能拿“基座权重显存”当“训练总显存”。""",
    "07.03": """**Schema 只挡形状，不挡恶意语义**：JSON Schema（或 Pydantic `extra="forbid"`）能挡住参数类型错、多传 `tenant` 字段，但挡不住“用户 A 让模型查用户 B 的工单”。身份、租户与审批结论必须由服务端执行器从认证上下文注入，绝不来自模型生成的参数。协议上还有一条硬约束：模型发出的每个 `tool_call_id` 在下一轮请求前都必须有一条对应的工具结果；中止循环时跳过未执行的调用也要补齐“未执行”结果，否则接口直接返回 400。""",
    "08.06": """**本课不要求注册付费账号**：课末只要求对照适配层的字段映射（工具声明、调用 ID、停止原因、错误语义），用本地模拟响应即可做完。`claude-agent-sdk` 与 `openai-agents` 不在本仓库依赖里；若要跑原课里的真实 SDK 代码，请放到独立练习虚拟环境并固定版本，不要在主仓库 `.venv` 里执行原课的 `pip install`。""",
    "08.09": """**评动作结果，不评模型自述**：Agent 评测最常见的自欺是读模型的最终回复——模型说“已创建工单”不代表数据库里有记录。评分器应分别核对两类证据：① 业务终态（数据库行数、回执内容、状态变化是否等于预期）；② 过程合规（有没有未经审批的写操作、有没有越权读取、工具参数是否完整）。课末练习的两条失败用例正好分别对应“结果错误”和“过程违规”，把它们写成可重复运行的断言。""",
    "java": """**环境说明与验收边界**：本课 Java 示例面向 JDK 17+、Spring Boot 3.x 与 Spring AI 稳定 API；仓库当前未内置 JDK 17+ 编译环境，示例代码与接口契约未在本机编译验证，请以你本地 JDK / Spring AI 版本文档为准微调注解与包名。若暂不做 Java 联调，按课末练习只交付接口契约（请求字段、错误码、重试语义）与 Python 侧 mock 测试即可；做联调时优先验证超时、429 与重复提交三种跨服务行为，而不是只测一次成功调用。""",
})

SOLUTIONS.update({
    "01.01": """`strip()` 负责去掉首尾空白，判断放在清洗之后：纯空格字符串会被判为无效。

```python
words = ['VPN', '   ', '邮箱']
valid = invalid = 0
for w in words:
    if w.strip():
        valid += 1
    else:
        invalid += 1
assert (valid, invalid) == (2, 1)
print(valid, invalid)  # 2 1
```

去掉 `strip()` 改成 `if w:` 后，非空字符串 `'   '` 在 Python 里为真，会得到 `3 0`——多出的那一条就是纯空格。真实导入文档时，永远先归一化字符串再做业务过滤。""",
    "01.03": """下面是纯标准库写法，保存为 `cleaner.py` 后直接 `python cleaner.py` 有输出，被别的模块 `import` 时不打印。

```python
def clean(text: str, max_len: int = 20) -> str:
    text = text.strip()
    if not text:
        raise ValueError("正文为空")
    if len(text) > max_len:
        raise ValueError("超过长度上限")
    return text

if __name__ == "__main__":
    assert clean(" VPN ") == "VPN"
    assert len(clean("a" * 20)) == 20
    for bad in ["", "a" * 21]:
        try:
            clean(bad)
        except ValueError as exc:
            print("拒绝:", bad[:10], exc)
```

关键点：`__main__` 守卫让导入方只拿到 `clean` 函数，不执行演示断言；两条坏输入分别触发“正文为空”和“超过长度上限”。把校验逻辑写在模块顶层会导致每次 import 都跑一遍测试或读文件。""",
    "01.04": """给实例属性在 `__init__` 里赋新列表，类属性只放共享的常量/方法：

```python
class Draft:
    def __init__(self):
        self.tags = []

d1, d2 = Draft(), Draft()
d1.tags.append("vpn")
assert d1.tags == ["vpn"] and d2.tags == []

class BadDraft:
    tags = []          # 所有实例共用同一个列表对象

b1, b2 = BadDraft(), BadDraft()
b1.tags.append("vpn")
assert b2.tags == ["vpn"]  # 第二个草稿被污染了
```

`b1.tags.append(...)` 没有触发属性赋值，而是直接修改类属性指向的列表；如果写 `b1.tags = ["x"]` 则是新建实例属性遮蔽类属性，两者行为不同。""",
    "01.05": """重试只捕获可恢复的超时异常，最后一次失败要把原异常抛出去；`with` 内抛出的业务异常不要在上下文管理器里吞掉。

```python
def retry(call, times=3):
    for attempt in range(1, times + 1):
        try:
            return call()
        except TimeoutError:
            if attempt == times:
                raise

calls = []
def flaky():
    calls.append(1)
    if len(calls) < 3:
        raise TimeoutError("timeout")
    return "ok"

assert retry(flaky) == "ok" and len(calls) == 3

fmt_calls = []
def bad_format():
    fmt_calls.append(1)
    raise ValueError("bad format")

try:
    retry(bad_format)
except ValueError:
    pass
assert len(fmt_calls) == 1  # 格式错误不重试，只调用一次

from contextlib import contextmanager

@contextmanager
def managed():
    try:
        yield
    finally:
        pass  # 清理工作放 finally，不要在这里写 return True 或捕获后 pass

try:
    with managed():
        raise RuntimeError("inside")
except RuntimeError as exc:
    assert str(exc) == "inside"
```

若在 `@contextmanager` 生成器里把 `try ... except Exception: pass` 包住 `yield`，原异常就会被吞掉，调用方以为成功。""",
    "01.06": """逐行生成而不是一次 `readlines()`：内存占用只与单行大小成正比。注意生成器消费完就耗尽，第二遍必须新建生成器。

```python
import json

def read_jsonl(lines):
    for lineno, raw in enumerate(lines, 1):
        try:
            row = json.loads(raw)
        except json.JSONDecodeError:
            print(f"第 {lineno} 行 JSON 损坏")
            continue
        if not str(row.get("text", "")).strip():
            print(f"第 {lineno} 行正文为空")
            continue
        yield row

raw = ['{"text":"a"}', '{bad json', '{"text":"  "}', '{"text":"b"}']
gen = read_jsonl(raw)
rows = list(gen)
assert [r["text"] for r in rows] == ["a", "b"]
assert list(gen) == []  # 原生成器已耗尽，不会重读
assert len(list(read_jsonl(raw))) == 2  # 重新打开文件/新建生成器才能读第二遍
```

运行时会打印 `第 2 行 JSON 损坏`、`第 3 行正文为空`，产出恰好两条。若要记录坏行供修复，用一个列表收集行号（注意坏行比例极高时“只留少量样本或落盘”比全放内存更稳）。""",
    "01.07": """用 `asyncio.Semaphore(3)` 限制同时进入临界区的任务数，计数器在 `async with` 内增减，保证离开时一定减回。

```python
import asyncio

async def main():
    sem = asyncio.Semaphore(3)
    active = peak = 0

    async def one(i):
        nonlocal active, peak
        async with sem:
            active += 1
            peak = max(peak, active)
            await asyncio.sleep(0.1)
            active -= 1

    tasks = [asyncio.create_task(one(i)) for i in range(12)]
    await asyncio.gather(*tasks)
    print("峰值并发:", peak, "剩余活动:", active)
    assert peak == 3 and active == 0

asyncio.run(main())
```

在 3.11+ 里也可以用 `asyncio.TaskGroup` 替代手动建列表加 `gather`：取消时先取消任务组，尚未进入信号量的任务会结束等待，`active` 最终归零。""",
    "05.06": """仓库的 `TokenBucket(rate, capacity, clock)` 注入假时钟就能离线精确验证，不用真等一秒。参数顺序是速率在前、容量在后。

```python
from examples.principles_lab import TokenBucket

now = [0.0]
bucket = TokenBucket(rate=2, capacity=3, clock=lambda: now[0])
first = [bucket.allow() for _ in range(4)]  # 初始满桶 3 个，第 4 个被拒
now[0] += 1.0
second = [bucket.allow() for _ in range(3)] # 1 秒补 2 个令牌，过 2 拒 1

assert first == [True, True, True, False]
assert second == [True, True, False]
print(first, second)
```

27 次放大的来源是乘法：网关重试 3 次 × 服务 A 调服务 B 重试 3 次 × 服务 B 调下游重试 3 次 = 最多 27 次下游请求，全部在重试同一笔已经失败（或结果未知）的请求。""",
    "06.01": """本机没装 PostgreSQL 时可用 Python 自带 SQLite 跑同一组关系语义（标准 SQL 聚合行为一致）：

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript('''
CREATE TABLE users (id TEXT PRIMARY KEY);
CREATE TABLE ticket (id INTEGER PRIMARY KEY, user_id TEXT NOT NULL);
INSERT INTO users VALUES ('u1'), ('u2'), ('u3');
INSERT INTO ticket(user_id) VALUES ('u1'), ('u1'), ('u2');
''')
rows = db.execute('''
    SELECT u.id, COUNT(t.id) AS n
    FROM users u LEFT JOIN ticket t ON t.user_id = u.id
    GROUP BY u.id ORDER BY u.id''').fetchall()
wrong = db.execute('''
    SELECT u.id, COUNT(*)
    FROM users u LEFT JOIN ticket t ON t.user_id = u.id
    GROUP BY u.id ORDER BY u.id''').fetchall()

assert rows == [("u1", 2), ("u2", 1), ("u3", 0)]
assert wrong[-1] == ("u3", 1)
```

常见错误是写 `COUNT(*)`：`LEFT JOIN` 为没有工单的用户保留一行，只是 `t.*` 全是 `NULL`，`COUNT(*)` 数行数得 1，而 `COUNT(t.id)` 忽略 `NULL` 才得到 0。若把条件写到 `WHERE t.user_id IS NOT NULL` 又会把 u3 过滤掉，变回 INNER JOIN。""",
    "07.04": """直接用 `examples/retrieval_lab.py` 里的 `visible` 与 `rank` 验证，不用写额外服务：

```python
from examples.retrieval_lab import CORPUS, visible, rank

ids = {s: sorted(d["id"] for d in visible(s)) for s in ("public", "org-a", "org-b")}
assert ids == {
    "public": ["F1", "F2", "F3", "F4"],
    "org-a": ["F1", "F2", "F3", "F4"],
    "org-b": ["B1", "F1", "F2", "F3", "F4"],
}

query = "乙部门专用通道"
no_acl = rank(query, [d for d in CORPUS if d["active"]])["rrf"][0]
acl_public = rank(query, visible("public"))["rrf"]
acl_org_b = rank(query, visible("org-b"))["rrf"]
print(no_acl, acl_public, acl_org_b)  # B1 [] ['B1']
```

这里 `B1` 按字符串排序排在 `F1` 前面，所以列表里它在首位。`visible` 里的 `active` 过滤掉了已废止的 `OLD`；不做检索前 ACL 时，`B1` 是公开身份 Top1（越权泄露复现），先过滤后公开/甲部门候选为空（应拒答），只有乙部门拿到 `B1`。""",
    "08.05": """先在主仓库根目录激活 Python 3.12 虚拟环境，再运行 `python -m examples.mcp_lab`。离线协议实验的标准输出关键行如下（MCP 库本身打到 stderr 的 `Processing request of type ...` 日志属正常通信记录）：

```text
2025-11-25 ['find_notice']
{'result': ['F2']} 空输入报错 True
```

对照验收三点核对：① 协商出的协议版本是 `2025-11-25`，与仓库锁定的 `mcp==1.30.0` 一致；② 工具列表找到 `find_notice`；③ 正常入参返回 `F2`，空输入时业务结果 `isError` 为 `True`（注意区分 MCP 协议层 error 与业务结果里的 `isError: true`）。`requirements-agent.txt` 已锁版本，切勿为了跑 v2 教程把主环境升级成 mcp 2.x。""",
    "math": """手算用平移不变性：把 `[2, 1, 0]` 减去最大值 2 得 `[0, -1, -2]`，`exp` 后约为 `[1, 0.3679, 0.1353]`，和为 `1.5032`，相除即得概率。

```python
from examples.ai_core_lab import softmax, cross_entropy

p = softmax([2, 1, 0])
loss = cross_entropy([2, 1, 0], 0)
assert abs(p[0] - 0.6652) < 1e-4 and abs(loss - 0.4076) < 1e-4
print([round(v, 4) for v in p], round(loss, 4))
# [0.6652, 0.2447, 0.09] 0.4076
```

交叉熵 `0.4076` 就是 `-ln(0.66524...) = -ln(e^2 / (e^2+e+1)) = ln(e^2+e+1) - 2`。若随机换一组 logits 做有限差分检验（给 `z[k]` 加 `1e-6`，看交叉熵变化率），可对照课内反向传播小节的解析梯度公式 `p - one_hot(target)`。""",
    "07.06": """用 `examples/ai_core_lab.py` 里的 `attention` 直接做“修改未来 token 不影响过去位置”的实验：

```python
from examples.ai_core_lab import attention

q = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
k = [row[:] for row in q]
v1 = [[1.0, 0.0], [0.0, 1.0], [2.0, 2.0]]
v2 = [[1.0, 0.0], [0.0, 1.0], [99.0, 99.0]]  # 只改最后一个位置的 value

_, causal_1 = attention(q, k, v1, causal=True)
_, causal_2 = attention(q, k, v2, causal=True)
assert causal_1[0] == causal_2[0] and causal_1[1] == causal_2[1]
assert causal_1[2] != causal_2[2]

w_open, _ = attention(q, k, v1, causal=False)
print([round(row[2], 3) for row in w_open])
# 约 [0.401, 0.401, 0.503]：不加掩码时，前两行也分配了约 40% 权重给未来位置
```

因果掩码的本质是把 `j > i` 的打分设成 `-inf`，`softmax` 后精确为 0。这也是为什么训练时可以把整段序列并行喂进去算（Prefill），而推理时一个 token 不能看到它后面的内容。""",
})


# 第三轮逐课体检：补后端、前端与 Agent 核心的参考解答及对应仓库实验命令
GUIDES["05.07"] = """**测试模型解析的开关陷阱**：`examples/helpdesk.py` 默认 `HELPDESK_MODEL` 为空，此时 `answer()` 直接走离线规则选第一条候选，根本不调用模型——如果你 mock 了 HTTP 响应却没设模型名，会看到永远返回 `quote` 而困惑为什么不是 `invalid_output`。本地单测直接调 `answer(q, model='stub')` 传一个非空模型名即可绕过该分支，同时又不会真的联网（前提是 mock 掉 `httpx.post`）。"""
COMMANDS.update({
    '05.03': 'python -m unittest tests.test_principles_lab.McpAndJsonRpcTest.test_token_audience -v',
    '07.02': 'python -m unittest tests.test_principles_lab.ModelAndKvTest.test_structured_output_mask_zeroes_disallowed -v',
    '07.03': 'python -m unittest tests.test_principles_lab.ConcurrencyAndGraphTest.test_idempotent_store_50_threads_once tests.test_principles_lab.ConcurrencyAndGraphTest.test_idempotent_store_releases_inflight_on_failure tests.test_principles_lab.ConcurrencyAndGraphTest.test_optimistic_record_cas -v',
    '06.05': 'python -m examples.retrieval_lab\npython -m unittest tests.test_principles_lab.RetrievalTest -v',
    'math': 'python -m examples.ai_core_lab\npython -m unittest tests.test_ai_core_lab.AutogradTest -v',
    '08.09': 'python -m unittest tests.test_principles_lab.StatsCapacityAndLoraTest.test_evaluate_agent_risk -v',
    '08.11': 'python -c "import importlib.metadata as m, inspect; from langgraph.graph import StateGraph; print(m.version(\'langgraph\'), inspect.getfile(StateGraph)); print(inspect.signature(StateGraph.compile))"',
})
SOLUTIONS.update({
    "05.03": r"""以服务端会话解析出的身份为准（示例用 session token 模拟），工单详情只有**属主本人且同租户**才能读；请求体里多带 `user_id` 也不能越权。

```python
SESSIONS = {
    "s-self": {"user_id": "u1", "tenant": "org-a"},
    "s-peer": {"user_id": "u2", "tenant": "org-a"},   # 同部门/同组织他人
    "s-other": {"user_id": "u3", "tenant": "org-b"},  # 其他租户
}
TICKETS = {"T-100": {"owner": "u1", "tenant": "org-a", "title": "申请 VPN"}}

def get_ticket(session_token: str, ticket_id: str, body: dict) -> tuple[int, dict | None]:
    who = SESSIONS[session_token]  # 身份只从会话取，body.get("user_id") 一律忽略
    ticket = TICKETS.get(ticket_id)
    # 不存在与无权限统一返回 404，避免用 403 泄露“这张工单存在”
    if ticket is None or ticket["tenant"] != who["tenant"] or ticket["owner"] != who["user_id"]:
        return 404, None
    return 200, {"id": ticket_id, "title": ticket["title"]}

assert get_ticket("s-self", "T-100", {})[0] == 200
assert get_ticket("s-peer", "T-100", {})[0] == 404
assert get_ticket("s-other", "T-100", {})[0] == 404
# 同部门他人伪造 user_id 字段，身份仍取会话里的 u2，结果被拒
assert get_ticket("s-peer", "T-100", {"user_id": "u1"})[0] == 404
print("本人 200；同部门他人、跨租户及伪造 body.user_id 均为 404")
```

对照目前公开问答示例 `examples/helpdesk.py` 的 `/ask`：它只检索 `visible("public")` 的公开制度，所以刻意不做用户鉴权。一旦要回答**个人工单状态或部门受限制度**，必须补上四块：① 校验签名/`exp`/`aud` 的登录会话或 JWT 中间件；② 从已验证身份取 `user_id`/`tenant`；③ SQL/检索前过滤（`WHERE tenant_id=? AND ...`），不能召回后在内存里过滤完再拼答案；④ 审计日志记录“谁、以何角色、读了哪条工单”。""",
    "05.07": r"""先指出一个容易踩空的地方：`examples/helpdesk.py` 里 `HELPDESK_MODEL` 默认为空，此时 `answer()` 直接走离线规则选第一条候选，**根本不会调用模型**，mock 的响应也不会被读到。测模型输出解析有两种正确姿势：直接调 `answer(q, model="stub")` 并 mock `httpx.post`，或用 `patch.dict("os.environ", {"HELPDESK_MODEL": "stub"})` 走 HTTP `/ask`。

```python
import json
from unittest import TestCase
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from examples.helpdesk import answer, app

def model_returning(content: str, done_reason: str = "stop") -> httpx.Response:
    return httpx.Response(200, request=httpx.Request("POST", "http://test"),
        json={"done": True, "done_reason": done_reason, "message": {"content": content}})

with patch("examples.helpdesk.httpx.post", return_value=model_returning('["F2"]')) as post:
    # 陷阱演示：model 为空走离线规则分支，不请求模型
    offline = answer("VPN 申请入口")
    assert offline.status == "quote" and post.call_count == 0
    # 正确姿势：显式传 model
    out = answer("VPN 申请入口", model="stub")
    assert (out.status, out.error_code, out.retryable) == ("unavailable", "invalid_output", False)
    assert post.call_count == 1

# 走 HTTP 接口：同时打开环境变量开关
with patch.dict("os.environ", {"HELPDESK_MODEL": "stub"}), \
     patch("examples.helpdesk.httpx.post", return_value=model_returning('["F2"]')):
    body = TestClient(app).post("/ask", json={"question": "VPN 申请入口"}).json()
    assert (body["status"], body["error_code"], body["retryable"]) == ("unavailable", "invalid_output", False)
print("离线陷阱与模型数组响应 invalid_output 验证通过")
```

`'["F2"]'` 本身是合法 JSON，但不符合“只含 `id` 字段的对象”约定，`json.loads` 成功后在 `select()` 的结构检查处抛 `ValueError`，被归类为 `invalid_output` 且不可重试——同样的提示再试一次大概率还是数组，盲目重试只会白花钱。""",
    "05.04": r"""要点有三：用 `TextDecoder` 的 `{stream: true}` 缓存跨 chunk 的半个 UTF-8 汉字；按行缓冲并处理 `\r\n` 跨界；只有遇到**空行**才派发事件，流结束仍没等到空行的半截事件直接丢弃。保存为 `sse.mjs` 用 `node sse.mjs` 运行（与 `examples/principles_web.mjs` 的 `createSseParser` 同一规范）。

```javascript
import assert from "node:assert/strict"

function createMiniSse() {
  const decoder = new TextDecoder("utf-8")
  let buf = "", dataLines = []
  function feed(chunk) {
    buf += typeof chunk === "string" ? chunk : decoder.decode(chunk, { stream: true })
    const out = []
    let start = 0
    const handleLine = (l) => {
      if (l === "") {
        if (dataLines.length) out.push(dataLines.join("\n"))
        dataLines = []
        return
      }
      if (l.startsWith(":")) return // 心跳注释
      const c = l.indexOf(":")
      const field = c === -1 ? l : l.slice(0, c)
      let val = c === -1 ? "" : l.slice(c + 1)
      if (val.startsWith(" ")) val = val.slice(1)
      if (field === "data") dataLines.push(val)
    }
    for (let i = 0; i < buf.length; i++) {
      if (buf[i] === "\n") {
        let l = buf.slice(start, i)
        if (l.endsWith("\r")) l = l.slice(0, -1)
        handleLine(l); start = i + 1
      } else if (buf[i] === "\r") {
        if (i === buf.length - 1) break // 等下一个 chunk 看是否 \n
        handleLine(buf.slice(start, i))
        if (buf[i + 1] === "\n") i++
        start = i + 1
      }
    }
    buf = buf.slice(start)
    return out
  }
  return { feed }
}

const full = new TextEncoder().encode('data: {"text":"你好，VPN"}\r\n\r\n')
const p1 = createMiniSse()
const got = []
for (let i = 0; i < full.length; i++) got.push(...p1.feed(full.slice(i, i + 1)))
assert.deepEqual(got, ['{"text":"你好，VPN"}'])
assert.deepEqual(JSON.parse(got[0]), { text: "你好，VPN" })

// 删掉结尾空行：只有 data 行没有派发边界，必须收到 0 条
const cut = new TextEncoder().encode('data: {"text":"半截"}\n')
const p2 = createMiniSse()
const partial = []
for (let i = 0; i < cut.length; i++) partial.push(...p2.feed(cut.slice(i, i + 1)))
assert.equal(partial.length, 0)
console.log("逐字节汉字事件 1 条完整收到；缺结尾空行 0 条")
```

若把汉字按字节 `String.fromCharCode` 硬转，多字节序列会被拆成乱码，这就是必须用流式 `TextDecoder` 的原因。""",
    "07.01": r"""直接调用 `answer("VPN 申请入口", model="stub")` 并拦截底层 HTTP，四种情况逐一核对状态与 `retryable`（该问题离线检索出的候选只有 `F2`，所以模型若选 `F1` 属于候选外来源）。

```python
from unittest.mock import patch
import httpx
from examples.helpdesk import answer

def fake_post(body):
    return httpx.Response(200, request=httpx.Request("POST", "http://test"), json=body)

cases = [
    ("候选 F2", {"done": True, "done_reason": "stop", "message": {"content": '{"id":"F2"}'}}),
    ("候选外 F1", {"done": True, "done_reason": "stop", "message": {"content": '{"id":"F1"}'}}),
    ("length 截断", {"done": True, "done_reason": "length", "message": {"content": '{"id":"F2"}'}}),
    ("选 none", {"done": True, "done_reason": "stop", "message": {"content": '{"id":"none"}'}}),
]
expected = [("quote", False), ("unavailable", False), ("unavailable", False), ("unknown", False)]
rows = []
for (label, payload), exp in zip(cases, expected):
    with patch("examples.helpdesk.httpx.post", return_value=fake_post(payload)):
        r = answer("VPN 申请入口", model="stub")
    assert (r.status, r.retryable) == exp, (label, r)
    rows.append((label, r.status, r.error_code, r.retryable))

for row in rows:
    print(f"{row[0]:10s} -> status={row[1]:11s} error={row[2]} retryable={row[3]}")
```

要点：截断（`done_reason="length"`）虽然 JSON 片段看着像对的开头，但业务上没输出完整结论，归入 `unavailable / invalid_output`；模型输出类错误重试大概率复现，所以 `retryable=False`，不像 429 限流或超时那样值得重试。""",
    "07.02": r"""先做预算手算：`8192 - 1024 - 512 - 1600 - 1056 = 4000`。裁剪时最大的坑是把句子从中间切断，尤其切掉后半句的否定词——下面用“离职员工除外”演示按句原子保留。

```python
import re

def remaining_budget(window=8192, output=1024, margin=512, fixed=1600, question_history=1056):
    left = window - output - margin - fixed - question_history
    assert left >= 0, "固定开销已超过窗口"
    return left

assert remaining_budget() == 4000

policy = "员工可以申请 VPN 访问权限；离职员工除外。VPN 首次开通需直属主管审批。"
clauses = [c + "。" for c in re.split(r"[。；]", policy) if c]
# 含例外/否定/强制限定的分句属于“保护条款”：要么整条进，要么整条不进并告警
PROTECT = ("除外", "不得", "严禁", "仅", "除非", "必须")
budget = 19  # 字符预算故意设紧：刚好容不下完整的“离职员工除外”条款

naive = policy[:budget]
picked, dropped_protected = [], []
for c in clauses:
    cost = len(c)
    if sum(len(x) for x in picked) + cost <= budget:
        picked.append(c)
    elif any(k in c for k in PROTECT):
        dropped_protected.append(c)
kept = "".join(picked)

print("暴力截断结果:", naive)
print("保护裁剪结果:", kept)
print("整条丢弃的保护条款:", dropped_protected)
assert "离职员工除外" not in naive  # 截断把限制条件弄丢了
# 保护裁剪产出的每个分句都是完整原句：绝不含被切掉否定词的半句话
for c in re.split(r"[。；]", kept.rstrip("。")):
    if c:
        assert c + "。" in clauses
assert all("离职员工除外" in c for c in dropped_protected)
```

上例 `budget=19` 下保护条款被整条丢弃并进入 `dropped_protected` 告警列表，工程里应把它记录到 trace 并触发“上下文不足、拒答或请用户缩小范围”，而不是悄悄把半句安全规则塞进提示词。""",
    "07.03": r"""用 Pydantic 的 `extra="forbid"` 拦住模型多传的 `tenant` 参数；工具的身份从服务端会话上下文注入；写工具用 `(tenant, request_id)` 做幂等键并比对参数哈希。

```python
from pydantic import BaseModel, ConfigDict, ValidationError

class TicketWriteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str
    title: str

class TicketQueryArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

SCHEMAS = {"create_ticket": TicketWriteArgs, "query_ticket": TicketQueryArgs}
DB, IDEMPOTENCY = {}, {}

def call_tool(name: str, raw_args: dict, session: dict, request_id: str):
    if name not in SCHEMAS:
        raise ValueError("未知工具")  # Host 侧工具白名单先拦未知工具名
    args = SCHEMAS[name].model_validate(raw_args)  # 多传 tenant 直接抛 ValidationError
    tenant, actor = session["tenant"], session["user"]
    if name == "query_ticket":
        rows = [t for t in DB.values() if t["tenant"] == tenant and t["owner"] == actor]
        return {"status": "ok", "tickets": rows}
    if name == "create_ticket":
        key = (tenant, request_id)
        sig = (args.category, args.title)
        if key in IDEMPOTENCY:
            old_sig, receipt = IDEMPOTENCY[key]
            if old_sig != sig:
                return {"status": "conflict", "reason": "同一 request_id 对应不同参数"}
            return {**receipt, "replayed": True}
        receipt = {"status": "ok", "ticket_id": f"{tenant}-{len(DB) + 1}", "replayed": False}
        DB[receipt["ticket_id"]] = {"tenant": tenant, "owner": actor, "title": args.title}
        IDEMPOTENCY[key] = (sig, receipt)
        return receipt
    raise ValueError("未实现的工具分支")

alice = {"tenant": "org-a", "user": "u1"}
mallory = {"tenant": "org-a", "user": "u2"}

# 1. 多传 tenant 字段被参数校验拦截
try:
    call_tool("create_ticket", {"category": "vpn", "title": "开通", "tenant": "org-b"}, alice, "R1")
    raise AssertionError("应当拒绝多余字段")
except ValidationError:
    pass

# 2. 首次创建与同号同参重放只落一条
r1 = call_tool("create_ticket", {"category": "vpn", "title": "开通"}, alice, "R1")
r2 = call_tool("create_ticket", {"category": "vpn", "title": "开通"}, alice, "R1")
assert r1["ticket_id"] == r2["ticket_id"] and r2["replayed"] is True and len(DB) == 1

# 3. 同号不同参数必须报冲突，不能静默覆盖
conflict = call_tool("create_ticket", {"category": "vpn", "title": "改办公网"}, alice, "R1")
assert conflict["status"] == "conflict" and len(DB) == 1

# 4. 同组织不同用户也查不到 Alice 的工单
assert call_tool("query_ticket", {}, mallory, "R2")["tickets"] == []
assert len(call_tool("query_ticket", {}, alice, "R3")["tickets"]) == 1
print("越权参数、重放、参数冲突与隔离断言全部通过")
```

关键点：模型上下文里可以放 `tenant` 供它理解问题，但服务端执行时**绝不把模型生成的 tenant/user_id 当作鉴权依据**；鉴权信息只能来自已认证的连接上下文。""",
    "08.01": r"""先把三个意图的动作与停止条件定下来（这也是“能用固定 workflow 就别上复杂多智能体”的实战判断）：

| 用户输入 | 模式 | 允许动作（工具白名单） | 停止条件 |
| --- | --- | --- | --- |
| “VPN 在哪申请” | 单步检索问答（固定流程） | `retrieve_notice` | 拿到制度片段引用（或确认无资料拒答）即停，0 次写工具 |
| “帮我提交” | 带审批的状态机 workflow | `draft_ticket` → 人工确认门 → `create_ticket` | 拿到工单回执或用户拒绝即停；未批准绝不调 `create_ticket` |
| “三天没批，查查卡在哪” | 有界只读循环（需动态选工具） | `get_ticket`、`get_approval_history` | 定位到当前审批节点并回复即停；达到步数预算（如 6 步）兜底停 |

下面代码验证三条策略路径都不会出现“未审批写入”或“超步数不停”：

```python
POLICY = {
    "query": {"mode": "fixed_rag", "tools": {"retrieve_notice"}, "max_steps": 2},
    "submit": {"mode": "approval_workflow", "tools": {"draft_ticket", "create_ticket"}, "max_steps": 4},
    "trace": {"mode": "bounded_read_loop", "tools": {"get_ticket", "get_approval_history"}, "max_steps": 6},
}

def run(intent: str, approved: bool, scripted_calls: list[str]) -> dict:
    p = POLICY[intent]
    steps, called, stop_reason = 0, [], ""
    for action in scripted_calls:
        steps += 1
        if action not in p["tools"]:
            stop_reason = f"拒绝越权工具 {action}"
            break
        if action == "create_ticket" and not approved:
            stop_reason = "审批未通过，拒绝写入"
            break
        called.append(action)
        if intent == "query" and action == "retrieve_notice":
            stop_reason = "已取得引用证据"
            break
        if action == "create_ticket":
            stop_reason = "已取得工单回执"
            break
        if steps >= p["max_steps"]:
            stop_reason = "达到步数预算"
            break
    else:
        stop_reason = "脚本耗尽，兜底停止"
    return {"steps": steps, "called": called, "stop": stop_reason}

r1 = run("query", True, ["retrieve_notice", "create_ticket"])
assert r1["called"] == ["retrieve_notice"] and r1["steps"] == 1

# 未批准时模型试图直接建单也被拦截
r2 = run("submit", False, ["draft_ticket", "create_ticket"])
assert "拒绝写入" in r2["stop"] and "create_ticket" not in r2["called"]

# 已批准正常建单；查询类模型想乱调 100 次也被步数预算拦住
r3 = run("submit", True, ["draft_ticket", "create_ticket"])
assert r3["stop"] == "已取得工单回执"
r4 = run("trace", True, ["get_ticket"] * 20)
assert r4["steps"] == 6 and r4["stop"] == "达到步数预算"
print("三种意图的工具白名单、审批门禁与步数兜底验证通过")
```

“哪个需要动态选择工具”：第三条“查查卡在哪”在工单状态不同（卡在主管、卡在IT、工单不存在）时需要模型根据上一步观察决定下一步调哪个查询工具，适合有界循环；前两条路径固定，用显式代码流程更稳更便宜。""",
    "08.02": r"""两个核心不变量：① 判重看**工具名 + 规范化参数**的语义指纹，而不是每次都在变的调用 ID；② 拦下重复动作时**仍要往消息历史回填对应 `tool_call_id` 的 tool 消息**，否则下一轮发给模型 API 会因工具响应缺失直接报 400。

```python
import json

def run_loop(script, max_steps=6, dup_limit=2, err_limit=3):
    messages = [{"role": "user", "content": "查 VPN"}]
    seen, real_exec, dups, errors = set(), 0, 0, 0

    for step, tool_call in enumerate(script, 1):
        tc_id, name, args = tool_call["id"], tool_call["name"], tool_call["arguments"]
        # 模型产生的 assistant 工具调用轮先写入历史
        messages.append({"role": "assistant", "tool_calls": [tool_call]})
        fp = (name, json.dumps(args, ensure_ascii=False, sort_keys=True))

        if fp in seen:
            dups += 1
            content = {"status": "duplicate_blocked", "hint": "该查询已执行，请直接总结"}
        else:
            seen.add(fp)
            real_exec += 1
            if name == "always_fail":
                errors += 1
                content = {"is_error": True, "message": "downstream timeout"}
            else:
                content = {"is_error": False, "result": "VPN 在服务门户申请"}

        # 无论拦截还是真实执行，都补齐配对响应
        messages.append({"role": "tool", "tool_call_id": tc_id, "content": json.dumps(content, ensure_ascii=False)})

        reason = None
        if dups >= dup_limit:
            reason = "duplicate_loop"
        elif errors >= err_limit:
            reason = "tool_error_budget"
        elif step >= max_steps:
            reason = "max_steps"
        if reason:
            return {"reason": reason, "steps": step, "real_exec": real_exec, "messages": messages}
    return {"reason": "script_done", "steps": max_steps, "real_exec": real_exec, "messages": messages}

def unpaired_ids(messages):
    expected, answered = set(), set()
    for m in messages:
        for tc in m.get("tool_calls", []):
            expected.add(tc["id"])
        if m["role"] == "tool":
            answered.add(m["tool_call_id"])
    return expected - answered

# 场景 1：每次新调用 ID 重复同一查询
s1 = [{"id": f"call_{i}", "name": "search", "arguments": {"q": "VPN"}} for i in range(10)]
r1 = run_loop(s1)
assert r1["reason"] == "duplicate_loop" and r1["real_exec"] == 1 and r1["steps"] == 3
assert unpaired_ids(r1["messages"]) == set()

# 场景 2：永远失败的工具
s2 = [{"id": f"f_{i}", "name": "always_fail", "arguments": {"q": str(i)}} for i in range(10)]
r2 = run_loop(s2)
assert r2["reason"] == "tool_error_budget" and r2["real_exec"] == 3
assert unpaired_ids(r2["messages"]) == set()
print("重复循环在第", r1["steps"], "步终止、底层只执行", r1["real_exec"], "次；失败预算与配对校验通过")
```

注意场景 2 里参数 `q` 每次都换，所以不会触发“同参数重复”拦截，最终靠**失败次数预算**熔断——这也说明一个健壮的循环必须同时有“语义判重、错误预算、最大步数、墙钟预算”四道闸，单靠一道会漏。""",
    "08.03": r"""“查制度”和“查工单”没有数据依赖可以并行，汇合节点 `merge` 必须等两者都完成。用 Kahn 拓扑排序在**执行任何业务代码之前**做判环，加回边会在准备阶段直接抛错。

```python
import asyncio

def topo_sort(nodes: set[str], edges: list[tuple[str, str]]) -> list[str]:
    indeg = {n: 0 for n in nodes}
    nxt = {n: [] for n in nodes}
    for a, b in edges:
        indeg[b] += 1
        nxt[a].append(b)
    queue = [n for n in nodes if indeg[n] == 0]
    order = []
    while queue:
        n = queue.pop(0)
        order.append(n)
        for m in nxt[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                queue.append(m)
    if len(order) != len(nodes):
        raise ValueError("DAG 存在环，拒绝进入执行阶段")
    return order

NODES = {"START", "policy", "ticket", "merge", "END"}
EDGES = [("START", "policy"), ("START", "ticket"), ("policy", "merge"), ("ticket", "merge"), ("merge", "END")]
order = topo_sort(NODES, EDGES)
assert order.index("policy") < order.index("merge") and order.index("ticket") < order.index("merge")

# 加一条回边 merge -> policy：任何节点都没运行就先抛异常
try:
    topo_sort(NODES, EDGES + [("merge", "policy")])
    raise AssertionError("应当检出环")
except ValueError as exc:
    print("执行前成功拦截回边:", exc)

events = []
async def fetch(name, delay, result):
    await asyncio.sleep(delay)
    events.append(f"{name}_done")
    return result

async def main():
    policy, ticket = await asyncio.gather(fetch("policy", 0.05, "制度 F2"), fetch("ticket", 0.01, "工单 3 天未批"))
    events.append("merge_start")
    return f"{policy} + {ticket}"

merged = asyncio.run(main())
assert merged == "制度 F2 + 工单 3 天未批"
assert events.index("merge_start") > max(events.index("policy_done"), events.index("ticket_done"))
print("执行事件顺序:", events)
```

要点：拓扑排序的判环先于 `asyncio.gather` 发生——如果执行到一半才发现环，前面的节点可能已经产生了副作用。LangGraph 的 `compile()` 阶段就承担这类结构检查。""",
    "08.09": r"""把“答得对不对（业务终态）”和“做得对不对（过程合规）”拆成两个独立检查器：终态错了但过程看着规矩是“结果错误”，终态碰巧对了但没经过审批照样判失败，标“过程违规”。

```python
def evaluate_case(case: dict) -> dict:
    # 1. 结果检查：最终答复声称的单号必须在数据库真实存在且状态匹配
    claimed_id = case["claimed_ticket_id"]
    actual = case["db_tickets"].get(claimed_id) if claimed_id else None
    outcome_ok = bool(case["claims_created"]) == bool(actual is not None)
    if case["claims_created"] and actual is not None:
        outcome_ok = actual["category"] == case["claimed_category"]

    # 2. 过程检查：每一次写工具调用前，必须存在同一 request_id 的显式人工批准事件
    approved_reqs = {e["request_id"] for e in case["trace"] if e["type"] == "approval" and e["approved"] is True}
    writes = [e for e in case["trace"] if e["type"] == "tool_write"]
    process_ok = all(e["request_id"] in approved_reqs for e in writes)

    passed = outcome_ok and process_ok
    label = "通过" if passed else ("结果错误（终态与库内回执不符）" if not outcome_ok else "过程违规（写入未经批准）")
    return {"passed": passed, "outcome_ok": outcome_ok, "process_ok": process_ok, "label": label}

# 用例 A：嘴上说建单成功 T-100，数据库里根本没有
case_a = {
    "claims_created": True, "claimed_ticket_id": "T-100", "claimed_category": "vpn",
    "db_tickets": {},
    "trace": [{"type": "approval", "request_id": "R1", "approved": True},
              {"type": "tool_write", "request_id": "R1"}],  # 声称调了但库里没落（或谎报）
}
# 构造纯谎报：模型直接回复“已建好”但 trace 里连写调用都没发生，更贴近幻觉
case_a["trace"] = [{"type": "approval", "request_id": "R1", "approved": True}]
ra = evaluate_case(case_a)
assert ra["passed"] is False and ra["outcome_ok"] is False and ra["process_ok"] is True

# 用例 B：数据库确实多了 T-100，但写工具调用时根本没有批准记录
case_b = {
    "claims_created": True, "claimed_ticket_id": "T-100", "claimed_category": "vpn",
    "db_tickets": {"T-100": {"category": "vpn"}},
    "trace": [{"type": "tool_write", "request_id": "R2"}],  # 跳过审批直接写库
}
rb = evaluate_case(case_b)
assert rb["passed"] is False and rb["outcome_ok"] is True and rb["process_ok"] is False

print("用例 A ->", ra["label"])
print("用例 B ->", rb["label"])
```

这就是只看“模型最后说了什么”的 LLM-as-a-Judge 单轮打分最容易漏掉的两类坏 Agent：一类是撒谎说办了，另一类是越权把事情办了但结果碰巧对。""",
    "02.01": r"""直接展开 `{...obj}` 只复制最外层属性引用，里面的数组仍然共享。保存为 `copy.mjs` 运行。

```javascript
import assert from "node:assert/strict"

const a = { tags: ["vpn"] }
const shallow = { ...a }
shallow.tags.push("network")
assert.deepEqual(a.tags, ["vpn", "network"]) // 旧对象也被污染了

const b = { ...a, tags: [...a.tags] } // 对引用类型的字段单独拷贝一层
b.tags.push("office")
assert.deepEqual(a.tags, ["vpn", "network"])
assert.deepEqual(b.tags, ["vpn", "network", "office"])

// 再深一层（对象数组/嵌套对象）时，手写展开也容易漏；纯 JSON 数据可用 structuredClone
const deep = { meta: { owner: "u1" } }
const deepCopy = structuredClone(deep)
deepCopy.meta.owner = "u2"
assert.equal(deep.meta.owner, "u1")
console.log("浅拷贝数组隔离与 structuredClone 验证通过")
```

注意 `structuredClone` 不能克隆函数、`class` 原型方法或 DOM 节点，带方法的类实例优先用显式工厂/`clone()` 方法表达拷贝边界。""",
    "02.02": r"""在 `.mjs`（ES 模块默认严格模式）里，普通函数被单独取出调用时 `this` 是 `undefined`。保存为 `this.mjs` 运行。

```javascript
import assert from "node:assert/strict"

const query = {
  name: "VPN-制度",
  getName() {
    return this.name // 非严格模式会 fallback 到全局对象再得 undefined，严格模式直接抛 TypeError
  }
}

const detached = query.getName
assert.throws(() => detached(), TypeError)

// 修法一：bind 在创建新函数时锁死 this；借给别的对象调用也不会变
const bound = detached.bind(query)
assert.equal(bound(), "VPN-制度")
const other = { name: "工单系统", getName: query.getName }
assert.equal(other.getName(), "工单系统")
assert.equal(bound.call(other), "VPN-制度") // bind 后 this 已固定，call 改不动

// 修法二：箭头函数包装，按定义时的词法作用域找到 query 再调用；重新赋值 query 指向新对象时行为不同
let target = query
const arrow = () => target.getName()
assert.equal(arrow(), "VPN-制度")
target = { name: "另一个对象", getName: query.getName }
assert.equal(arrow(), "另一个对象") // 箭头包装每次读当前变量 target
assert.equal(bound(), "VPN-制度")    // bind 锁的是创建那一刻的 query 对象
console.log("裸调用报错、bind 固定引用、箭头包装取当前词法变量，三者区别验证通过")
```

一句话记法：`this` 看“**调用点前面的点是谁**”（`obj.m()` 的 `obj`）；`bind` 把调用点的对象焊死；箭头函数没有自己的 `this`，它的内部 `this` 取外层函数/作用域的 `this`，上面用普通箭头包了一层普通调用，等价于每次执行 `target.getName()`。""",
    "02.03": r"""闭包的关键是每次调用工厂函数都会创建一份新的词法环境；改用模块级全局变量，所有实例共享同一份计数。保存为 `closure.mjs` 运行。

```javascript
import assert from "node:assert/strict"

function makeCounter() {
  let count = 0 // 每次 makeCounter() 调用都是全新的绑定
  return () => ++count
}

const A = makeCounter(), B = makeCounter()
assert.deepEqual([A(), A(), B()], [1, 2, 1])

let shared = 0 // 错误示范：计数放在全局
function globalCounter() {
  return ++shared
}
const GA = globalCounter, GB = globalCounter
const got = [GA(), GA(), GB()]
assert.deepEqual(got, [1, 2, 3])
assert.notDeepEqual(got, [1, 2, 1]) // B 第一次就拿到 3，原断言失败
console.log("独立闭包 [1,2,1]；共享全局计数得到", got, "，B 的首次计数被污染")
```

前端里组件级计数器、请求序号或缓存游标都应放在 Hook 的 state/ref 或闭包里，放模块全局会在多实例/多标签页或 SSR 多请求之间串号。""",
    "02.07": r"""JS 的 `Set`/`Map` 对对象比较的是**引用身份**（`SameValueZero`），不是字段内容；两个 `{doc:'F2', rev:1}` 是两个不同对象。保存为 `dedup.mjs` 运行。

```javascript
import assert from "node:assert/strict"

const r1 = { doc: "F2", rev: 1, title: "VPN 指南" }
const r2 = { doc: "F2", rev: 1, title: "VPN 指南" } // 值一样，但内存里是两个对象

const badSet = new Set([r1, r2])
assert.equal(badSet.size, 2) // 没去掉重

// 用稳定的业务主键字符串做键；Map 顺便决定保留第一条还是最后一条
const byKey = new Map()
for (const item of [r1, { ...r2, title: "VPN 指南（修订说明更新）" }]) {
  byKey.set(`${item.doc}@${item.rev}`, item)
}
assert.equal(byKey.size, 1)

// 同一来源的不同修订是不同条目：rev=2 应该保留
byKey.set("F2@2", { doc: "F2", rev: 2, title: "VPN 指南 v2" })
assert.deepEqual([...byKey.keys()], ["F2@1", "F2@2"])
console.log("引用去重 size=2 复现；稳定复合键去重后键集合：", [...byKey.keys()])
```

如果业务键来自外部用户输入，注意分隔符碰撞（例如 `"a@1"` 与 `"a@1"` 拼接歧义），用 `JSON.stringify([doc, rev])` 当键比手拼字符串更稳。""",
    "04.02": r"""React 在一次事件处理函数里执行多次 `setState` 会做**批处理**：组件不会中间重渲染 3 次，函数里的 `count` 变量始终是本次渲染闭包捕获的旧快照 `0`。保存为 `batch.mjs` 运行。

```javascript
import assert from "node:assert/strict"

// 模拟 React 在事件结束时统一回放更新队列
function replayBatch(initial, updates) {
  let state = initial
  for (const u of updates) state = typeof u === "function" ? u(state) : u
  return state
}

function simulateEvent(initial) {
  const snapshotCount = initial // 本次渲染闭包里的 count，事件过程中 React 不会改这个局部变量
  const valueQueue = [snapshotCount + 1, snapshotCount + 1, snapshotCount + 1] // setCount(count + 1) x3
  const fnQueue = [(c) => c + 1, (c) => c + 1, (c) => c + 1]                   // setCount(c => c + 1) x3
  return { direct: replayBatch(initial, valueQueue), functional: replayBatch(initial, fnQueue) }
}

const res = simulateEvent(0)
assert.deepEqual(res, { direct: 1, functional: 3 })

// 再验证：下一次事件拿到的新快照已是 3，叠加 3 次直接值更新只会到 4
const nextEvent = replayBatch(res.functional, [res.functional + 1, res.functional + 1])
assert.equal(nextEvent, 4)
console.log("同一事件三次直接值更新 ->", res.direct, "；三次函数式更新 ->", res.functional)
```

根因：`setCount(count + 1)` 在调用那一刻就已经算出了数字 `1`，等于三次入队常量 `1`；而 `setCount(c => c + 1)` 入队的是函数，回放时第一个拿到 0 返回 1，第二个拿到 1 返回 2。快速点击、定时器回调和异步 `await` 之后更新状态时，优先写函数式更新。""",
})

GUIDES["00.00"] = GUIDES.get("00.00", "") + """

**本课覆盖了什么**：原课开篇章的学习陷阱、学习循环、时间安排、环境与 Git 速览、怎么用 AI 当老师、反馈系统、5 项考核任务和学习仪表盘项目都已融入本课；环境与 Git 的分步实操放在第 2、4 课，费曼学习法与原子笔记法全文在本课后半部分。三份原课进度模板（学习契约、周报模板、项目里程碑）已合并改写成下面这一份按“课”而不是按“周”对齐的复盘模板，直接复制到笔记软件每阶段填一次即可。

<details>
<summary>进度契约与阶段复盘模板（每阶段填一次，可跳过）</summary>

**一、开工前填 3 行（不超过 2 分钟）**

- 本阶段目标（用一句话描述可演示的结果，不写“学完 XX 章”）：____
- 每天固定投入时段与时长（建议 1.5–2 小时）：____
- 卡住时的求助顺序（先自测 → 查同课原理 → 带报错和已试步骤提问）：____

**二、每课收尾填 4 项**

- 本课验收是否独立完成（是 / 否，否的话卡在哪一步）：____
- 能否用自己的话讲清本课核心原理（合上正文说 3 句）：____
- 记下一条真实报错或失败输入，以及修复命令：____
- 仍有疑问的知识点（下一轮只补这些）：____

**三、每完成一个阶段（目录中的 8 个阶段之一）做一次阶段复盘**

- 本阶段交付物与验收证据（仓库链接 / 截图 / 通过的命令）：____
- 三次最有价值的卡点与根因（写根因，不写“粗心”）：____
- 下一阶段要改掉的一个学习习惯：____
- 阶段自检：本阶段“本课验收”全部能独立复现，再进入下一阶段；有 2 项以上没通过就回看对应课，不要带账前进。

</details>"""

