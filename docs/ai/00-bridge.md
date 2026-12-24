# 00　把已有后端经验用到 AI 项目里

员工问“VPN 怎么申请？能帮我开个工单吗？”先拆成三件事。审批制度来自最新公告，已有工单状态来自服务台 API，创建新单需要用户确认和事务。模型可以帮你区分意图，但它生成的单号不能证明建单成功。

## 先把同一套环境跑通

在 [配套仓库](https://github.com/borderf/python-agent-lab) 根目录用 Python 3.12。已有虚拟环境可以直接激活。以下为 Windows PowerShell，其他系统用 `source .venv/bin/activate` 激活。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m unittest discover -s tests -p test_helpdesk.py -v
```

如果终端禁止激活，直接用 `.\.venv\Scripts\python.exe` 替换命令中的 `python`。以上实验只用本地虚构数据。09、10 另装 `python -m pip install -r requirements-agent.txt`。

## 三道摸底题

1. **Python。** 把 `{"remaining": 0}`、`{}` 和 `{"remaining": "0"}` 分开处理。若用 `if not row.get("remaining")`，前两种都会进入空分支，第三种反而当真。用 [类型和 Pydantic](../karovia-roadmap/01-Python-从零到源码/W08-类型系统与Pydantic.md) 做严格校验。把下面存为 `check_row.py` 运行。
2. **并发。** 同一张工单被两人同时接单。两人先读再改，最后一次写入会覆盖先前的领取人。用 [事务与锁](../karovia-roadmap/06-数据库与工程化/W02-索引事务锁.md) 解释 `UPDATE ticket SET owner = ? WHERE id = ? AND owner IS NULL` 为什么要检查影响行数。模型调用放在事务外，写入时重验资格。异步请求里直接调同步模型客户端会阻塞事件循环，回看 [并发与异步](../karovia-roadmap/01-Python-从零到源码/W07-并发与异步.md)。
3. **浏览器。** 连发 A、B 两次搜索，让 A 最后返回。用递增请求号丢弃过期响应。取消请求只减少浪费，界面仍需检查序号。用 [TypeScript](../karovia-roadmap/02-JavaScript-从零到源码/W09-TypeScript完全指南.md) 将结果定义成 `quote | unknown | unavailable` 三种分支，再做 [前端联调](../practice/web.md)。TS 类型在运行时消失，实际响应仍要校验。

```python
from pydantic import BaseModel, Field, ValidationError

class Snapshot(BaseModel):
    remaining: int = Field(strict=True, ge=0)

for row in [{"remaining": 0}, {}, {"remaining": "0"}]:
    try:
        print(Snapshot.model_validate(row).remaining)
    except ValidationError as exc:
        print(exc.errors()[0]["type"])
```

输出依次是 `0`、`missing`、`int_type`。再试 `True` 和 `-1`。前者在 Python 中能参与整数运算，严格整数校验会拒绝它，后者违反非负约束。把两个失败保存成测试。

## Java 服务保留哪些职责

已有 Spring 服务时，让它继续持有登录态、工单事务和幂等记录。Python 服务只接收必要的上下文，返回候选来源或待确认动作。浏览器通过后端访问模型。画一张时序图，在每条箭头标明超时、凭证、重试条件。单机练习可先全用 Python，按 [FastAPI 请求体验证](../karovia-roadmap/05-后端开发-FastAPI-Node/W02-FastAPI入门.md) 观察错误返回。

**过关**　关掉模型仍能查公告，字符串形式的剩余配额会被拒绝，回答文本不能改变工单记录。不会的部分回到 [00–09 路线](../karovia-roadmap/index.md) 补读。接下来做 [模型接入](./01-model.md)。
