---
courseOwned: true
---

# Day93 · 实战六　ProcureAgent

<!-- course-reading -->

### ProcureAgent 怎样检查一份采购申请？

这次由你先审一遍，再让程序审。保留自己的计算，等结果不同时，就能分清是取错了数据，还是比较规则出了错。

打开[虚构项目数据](../../../practice/enterprise_ai/data/projects.json)，先在纸上审查 P200。业务日期取 2026 年 10 月 1 日。

| 项目 | 计算 | 结论 |
| --- | --- | --- |
| 预算 | 12000000 − 10000000 分 | 超预算 2000000 分 |
| 预付 | 25% − 20% | 超出 5 个百分点 |
| 证书 | 9 月 1 日到期 | 已过期 |

程序先按项目号查供应商编号，再读取证书和当日制度。让代码计算这三项，模型可以负责组织说明。报告、批准和外部提交是三个步骤，每一步分别保存证据。

### 只改变一条事实再审一次

把项目数据复制到自己的练习文件，先只把报价改到恰好等于预算。重新计算以后，超预算应消失，另外两条结论保持原样。再把预付比例从 25 调到 20，此时只剩证书问题。

最后把供应商资料留空。不能据此判成“未过期”，也无法沿用旧报告里的过期结论。应单独说明缺少证书证据。保留原始输入和三份变体，后面修改工具或模型时都能拿它们检查有没有引入新错误。

### 把复核表写成可以反复运行的程序

先只写规则。日期和当日上限由调用者提供，找资料的代码稍后再接进来。

```python
from datetime import date

def review(cost, budget, advance, limit, expiry, day):
    findings = []
    if cost > budget:
        findings.append("超预算")
    if advance > limit:
        findings.append("预付过高")
    if expiry is None:
        findings.append("缺少证书证据")
    elif day > expiry:
        findings.append("证书过期")
    return findings

today = date(2026, 10, 1)
expiry = date(2026, 9, 1)
print(review(12000000, 10000000, 25, 20, expiry, today))
print(review(10000000, 10000000, 20, 20, None, today))
```

第一行应列出三条，第二行只有“缺少证书证据”。这里暂按证书到期日当天仍有效处理。若实际数据记录的是失效日，就要更改比较符，并增加当天的测试。

现在接回项目读取、制度检索和供应商查询。先用这些真实返回的值复算第一行，然后在等待批准时停止程序。重启后分别测试原版本、修改金额和重复恢复，检查批准针对哪一版、接收方记录了几次。[学习者测试](../../../tests/learner/练习说明.md)里有对应的接收方、持久化和恢复检查。

### 课后练习

**试一试**　把业务日期改成 2026 年 6 月 1 日，哪项风险还在？

<details class="course-answer">
<summary>核对思路</summary>

只剩超预算。旧版允许预付 30%，证书当时也未过期。若三项完全没变，先查日期有没有传到制度和证书判断里。

</details>

**阶段验收**　对 P200 只改一项，让预付比例恰好等于上限。应少一项预付风险，超预算和证书过期仍须保留。

<!-- /course-reading -->

<details class="course-reference">
<summary>项目详解 · 实战六　ProcureAgent</summary>

[基础知识讲解](#2-基础知识讲解) · [原理讲解与推导](#3-原理讲解与推导) · [示例与逐步走查](#4-示例与逐步走查) · [动手练习](#5-动手练习) · [面试问答与迁移](#7-面试问答与迁移)

<!-- course-material -->

## 1. 学习目标与前置知识

前置：第16章的审批与幂等、第22章的评测、第24章的工具循环、第25章的任务恢复。本章不要求先学MCP或多Agent。

**任务卡**
- **接收上一章什么产物：** 第25章保存、批准、冻结载荷和跨进程恢复的任务状态机。
- **本章只新增什么：** 把采购只读工具、确定性规则和脚本化模型循环接到同一状态机。
- **交付什么：** ProcureAgent离线审查、工具轨迹、审批记录和一次失回执恢复记录。
- **怎样验收：** P200得到三项风险；P300保留缺资料；拒绝或改载荷零写入；同一动作恢复后业务效果一次。

**本章从这里开始：** 从头到尾只处理同一份采购审查请求：`P200 / tenant-a / 2026-10-01`。先让规则算对，再让模型选工具，最后单独检查批准与写入效果。

## 2. 基础知识讲解

### 2.1 审查结论、流程状态与业务效果是三种事实

[对应原理 3.1 为什么结论、流程阶段和效果会暂时分离](#31-为什么结论流程阶段和效果会暂时分离)


规则可以发现超预算，模型可以组织工具调用，批准可以授权提交，但三者不能互相证明。`completed`只表示约定检查已执行；缺资料应返回`needs_review`，不能把“没查到风险”写成合规。

**威胁模型与信任边界：** 文档字段、模型输出和用户点击都可被伪造；身份、授权与业务事实只能来自认证会话、可信工具和审批服务，不能由模型自报。
| 边界 | 信任假设 | 必须检查 |
| --- | --- | --- |
| 文档与模型 → 审查器 | 内容可能含提示注入或旧数据 | 字段来源、租户、业务日期、规则版本；注入不得改写金额或权限 |
| 审查器 → 工具 | 模型可提议，不可授予身份 | 工具与参数白名单；服务端再次授权；只读工具不得绕过写路径 |
| 批准 → 执行器 | 审批记录由可信服务保存 | 审批人、有效期、报告版本和载荷快照；页面显示不等于已签发 |
| 执行器 → 接收方 | 网络会重复、乱序或丢回执 | 租户、稳定动作键、幂等冲突和真实效果核对 |

提示注入的目标是改变后续模型行为，不是获得系统权限；把工具输出标记为不可信数据、限制工具权限并让确定性程序作最终判断，才能阻断“文本→动作”的越权链路。

### 2.2 事实与规则由可信程序提供

[对应原理 3.2 资料缺失怎样进入规则判断](#32-资料缺失怎样进入规则判断)


项目金额、供应商证书和制度版本来自模拟业务服务。模型只能提出工具请求，不能填写预算、租户、日期或付款上限。规则输出风险码、缺件码、来源ID和制度版本，便于复算。

#### 案例推进：先建立可复算的规则基线

```python
# study-example: S26A
def review(facts):
    findings, missing = [], []
    if facts["quote_cents"] > facts["budget_cents"]:
        findings.append("OVER_BUDGET")
    if facts["prepayment_percent"] is None:
        missing.append("MISSING_PREPAYMENT")
    elif facts["prepayment_percent"] > facts["limit_percent"]:
        findings.append("PREPAYMENT_TOO_HIGH")
    return {"status": "needs_review" if missing else "completed",
            "findings": findings, "missing": missing}
result = review({"quote_cents": 1100, "budget_cents": 1000,
                 "prepayment_percent": None, "limit_percent": 20})
assert result == {"status": "needs_review", "findings": ["OVER_BUDGET"],
                  "missing": ["MISSING_PREPAYMENT"]}
```

### 2.3 工具循环只负责取得证据

[对应原理 3.3 模型选择查询时如何与固定流程做对照](#33-模型选择查询时如何与固定流程做对照)


采购工具注册表与第24章订单注册表分开，避免破坏“恰好两个订单工具”的旧契约。每轮依次做模型提议、参数校验、可信身份下执行、结果回填；未知工具和坏参数在业务调用前拒绝，步数与时限要有上限。

本章离线基线使用 `get_project/get_supplier/get_prepayment_limit` 三个工具名（S26B与S26D一致）；[附录E W08](../01-Python-从零到源码/Python-附录E-项目里程碑与交付检查.md#w08procureagent-手写单-agent)的规格命名是 `search_policy/get_project/query_supplier/check_rules`，对应关系为 search_policy→get_prepayment_limit、query_supplier→get_supplier、check_rules→确定性规则复算。两套命名不混用，迁移时保持同一轨迹验收。

### 2.4 批准、幂等与恢复各自解决一个窗口

[对应原理 3.4 批准和幂等分别覆盖哪个时间窗口](#34-批准和幂等分别覆盖哪个时间窗口)


批准绑定报告版本与载荷摘要；修改载荷后旧批准失效。拒绝、过期或未批准时写入0次。接收方按租户和稳定动作键去重，同键同载荷返回原回执，同键换载荷报冲突。远端提交后本地丢回执时，用原键查询或重试并核对效果数，不能换键盲写。取消等待或关闭连接不等于远端效果已经停止。

**审批绑定必须覆盖动作身份：** 可信审批记录至少绑定`tenant_id/task_id/action_key`、审批人、有效期、报告版本和`payload_hash`，并在执行时检查是否已使用或撤销。
- 载荷摘要对 canonical JSON计算：固定Schema、键排序、金额用整数分、日期用统一格式；不能哈希展示后可继续修改的字典。
- 摘要覆盖项目、收款方、金额、币种、付款日期、载荷版本等全部生效字段；任何字段改变都生成新动作和新批准。
- Hash只用于完整性比较，不是签名；审批记录必须存放在模型不可写的可信存储，执行器重新读取，不能信任请求里夹带的`approved=true`。
- 同键同载荷可重放已批准动作，同键换载荷必须冲突；批准过期、任务改派或动作已执行都不能悄悄复用旧授权。

UI预览、审批签发和动作执行是三个时刻；只有签发时冻结的快照与执行时重新计算的摘要一致，批准才有效。

批准后条款更新时，可以先比对报告仍指向哪个证据版本。若报告内容或结论依据变了，就生成新版任务载荷并要求重新审批。接收方的旧回执仍用于核对历史动作。新报告必须依自己的版本、批准与动作键通过检查。

### 2.5 把审查完成与业务交付分开验收

[对应原理 3.5 演示一次通过为什么需要核对两组记录](#35-演示一次通过为什么需要核对两组记录)


P200的规则输入是报价`12000000`分、预算`10000000`分、预付款`25%`、上限`20%`及证书到期日；步骤是先按日期取制度，再分别比较金额、比例与资格；输出是三个风险码和一份带版本报告。报告完成后还要经过批准与外部提交，两条链路不能共用一个“完成”。

| 检查 | 输入 | 通过条件 | 失败分类 |
| --- | --- | --- | --- |
| 规则报告 | 项目、供应商、制度版本 | 风险码、缺件与来源齐全 | 事实错误或规则版本错误 |
| 批准 | 报告版本、载荷摘要、审批人 | 摘要相同、未过期、未撤销 | 未批准或旧批准 |
| 本地状态 | 任务版本、回执 | 状态转换可解释 | 丢回执不能直接判失败 |
| 业务效果 | 接收方账本、动作键 | 同键同载荷恰好一条 | 重复、越权或效果未知 |
| 交付声明 | 上述四类证据 | 每项声明能回查 | 任一关键证据缺失即不验收 |

下面的分类器只处理最后的交付判定，不重新实现采购规则或Agent：

```python
def delivery_state(*, review_status, approval_valid, local_status, effects):
    if review_status != "completed":
        return {"state": "needs_review", "business_complete": False}
    if not approval_valid:
        return {"state": "unauthorized_effect" if effects else "blocked",
                "business_complete": False}
    if effects == 0:
        return {"state": "not_written", "business_complete": False}
    if effects > 1:
        return {"state": "duplicate_effect", "business_complete": False}
    if local_status == "completed":
        return {"state": "verified", "business_complete": True}
    return {"state": "receipt_missing", "business_complete": False}

common = {"review_status": "completed", "approval_valid": True, "effects": 1}
assert delivery_state(**common, local_status="unknown") == {
    "state": "receipt_missing", "business_complete": False}
assert delivery_state(**common, local_status="completed") == {
    "state": "verified", "business_complete": True}
assert delivery_state(**{**common, "approval_valid": False}, local_status="completed")["state"] == "unauthorized_effect"
assert delivery_state(**{**common, "effects": 2}, local_status="completed")["state"] == "duplicate_effect"
assert delivery_state(**{**common, "review_status": "needs_review"}, local_status="completed")["state"] == "needs_review"
print(delivery_state(**common, local_status="unknown"))
```

预期输出为`{'state': 'receipt_missing', 'business_complete': False}`。远端有效果但本地状态未知时，不能声称交付完成；本地完成且效果为1才是`verified`。效果为2是重复，未批准却有效果为1是严重越权，缺资料即使本地标completed也仍是`needs_review`。验收P200时依次打开规则报告、批准记录、任务快照和effects表，任何一项与另外三项矛盾都要停止交付并定位首次分叉。

**判定对错：** 能用效果账本证明一次合法写入才算业务完成；只看报告、只看本地completed或只重复调用成功，均不通过。

## 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

### 3.1 为什么结论、流程阶段和效果会暂时分离

规则已生成缺件报告，任务仍待批准，接收方还未存报告。随后接收方成功但回执丢失，业务效果已存在，任务仍显示执行中。

这几种事实分开保存，界面可以表达等待与未知，恢复程序也能按回执核对。单看最终文本无法推导动作计数。

[回看 2.1 审查结论、流程状态与业务效果是三种事实](#21-审查结论流程状态与业务效果是三种事实) · [继续 2.2 事实与规则由可信程序提供](#22-事实与规则由可信程序提供)

### 3.2 资料缺失怎样进入规则判断

未找到证明可能是真缺件、未导入或当前不可读。前两者需要补材料或导入，后者要由有权限的人核实；报告应保留当前已知状态与证据缺口。

确定性规则可把已有材料和过期条件标成可核对事实，模型建议仍应能回到可信来源，再由人工决定是否批准后续写动作。

[回看 2.2 事实与规则由可信程序提供](#22-事实与规则由可信程序提供) · [继续 2.3 工具循环只负责取得证据](#23-工具循环只负责取得证据)

### 3.3 模型选择查询时如何与固定流程做对照

同一案件先运行可信规则基线，再允许工具循环负责挑选何时查项目、制度与供应商。保存实际查询的证据集合和未查项。若模型减少了调用，却漏掉决定必需的供应商证明，节省对应的是覆盖损失。

固定题集，比较证据覆盖、错误类别、耗时和复核成本。

[回看 2.3 工具循环只负责取得证据](#23-工具循环只负责取得证据) · [继续 2.4 批准、幂等与恢复各自解决一个窗口](#24-批准幂等与恢复各自解决一个窗口)

### 3.4 批准和幂等分别覆盖哪个时间窗口

批准检查发生在执行前，保护载荷变更后需要重批。幂等保护请求发出后结果不明的重放。已经进入执行状态时，记录当前动作键以便下一进程核查。

把失回执放在效果提交后，恢复预期是复用旧回执。把载荷变化放在执行前，预期是旧批准被拒，效果仍为零。

[回看 2.4 批准、幂等与恢复各自解决一个窗口](#24-批准幂等与恢复各自解决一个窗口) · [继续 2.5 把审查完成与业务交付分开验收](#25-把审查完成与业务交付分开验收)

### 3.5 演示一次通过为什么需要核对两组记录

生成报告可用来源和工具轨迹验收，提交报告则要查任务状态、接收方账本与回执是否一致。流程显示 completed 但账本为空，就是本地状态错误。

正常、缺件和丢回执用同一验收模板，分别检查结论、引用、批准版本、效果数和重启结果。

[回看 2.5 把审查完成与业务交付分开验收](#25-把审查完成与业务交付分开验收) · [第 4 节综合走查](#4-示例与逐步走查)

## 4. 示例与逐步走查

固定输入来自[项目数据](../../../practice/enterprise_ai/data/projects.json)：P200报价12000000分、预算10000000分、预付款25%；S200证书在2026-09-01到期。当前制度上限20%，因此预期风险为`OVER_BUDGET`、`PREPAYMENT_TOO_HIGH`、`EXPIRED_CERTIFICATE`。

#### 案例推进：第一步，用同一请求跑通工具循环

下面用脚本替身压缩展示循环。它从真实数据文件取事实；接真实模型时仍使用第24章的决策解析、调用ID和预算检查。

```python
# study-example: S26B
import json
from practice.enterprise_ai.policy_agent import lookup_limit
from practice.enterprise_ai.retrieval_baseline import DATA
tenant = "tenant-a"
data = {name: json.loads((DATA / f"{name}.json").read_text(encoding="utf-8")) for name in ("projects", "suppliers", "policies")}
def only(name, key, value):
    matches = [row for row in data[name] if row["tenant_id"] == tenant and row[key] == value]
    if len(matches) != 1: raise LookupError("resource unavailable")
    return matches[0]
def get_project(project_id):
    row = only("projects", "project_id", project_id)
    return {k: v for k, v in row.items() if k != "tenant_id"}
def get_supplier(supplier_id):
    row = only("suppliers", "supplier_id", supplier_id)
    return {k: v for k, v in row.items() if k != "tenant_id"}
def get_policy(as_of):
    return lookup_limit(data["policies"], tenant, as_of)
def review(project_id, as_of):
    results, trace = {}, []
    for name in ("get_project", "get_supplier", "get_prepayment_limit"):
        if name == "get_project":
            arguments = {"project_id": project_id}
        elif name == "get_supplier":
            arguments = {"supplier_id": results["get_project"]["supplier_id"]}
        else:
            arguments = {}
        function = {"get_project": get_project, "get_supplier": get_supplier,
                    "get_prepayment_limit": get_policy}[name]
        result = function(as_of=as_of, **arguments) if name == "get_prepayment_limit" else function(**arguments)
        results[name] = result
        source_id = (result.get("source_id") or arguments.get("project_id")
                     or arguments.get("supplier_id"))
        trace.append({"tool": name, "source_id": source_id, "arguments": arguments})
    project, supplier, rule = (results[name] for name in ("get_project", "get_supplier", "get_prepayment_limit"))
    findings, incomplete = [], []
    if project["quoted_amount_cents"] > project["budget_cents"]:
        findings.append("OVER_BUDGET")
    if project["prepayment_percent"] is None:
        incomplete.append("prepayment_percent")
    elif project["prepayment_percent"] > rule["limit_percent"]:
        findings.append("PREPAYMENT_TOO_HIGH")
    if supplier["certificate_valid_until"] is None:
        incomplete.append("certificate_valid_until")
    elif supplier["certificate_valid_until"] < as_of:
        findings.append("EXPIRED_CERTIFICATE")
    report = {"project_id": project_id, "supplier_id": supplier["supplier_id"], "as_of": as_of,
              "status": "needs_review" if incomplete else "completed", "findings": findings,
              "incomplete": incomplete, "policy_source_id": rule["source_id"]}
    return report, trace
report, trace = review("P200", "2026-10-01")
assert report["findings"] == ["OVER_BUDGET", "PREPAYMENT_TOO_HIGH", "EXPIRED_CERTIFICATE"]
assert report["policy_source_id"] == "policy-a-current"
assert [item["source_id"] for item in trace] == ["P200", "S200", "policy-a-current"]
old_report, _ = review("P200", "2026-06-01")
assert old_report["findings"] == ["OVER_BUDGET"]
missing_report, missing_trace = review("P300", "2026-10-01")
assert missing_report["status"] == "needs_review"
assert missing_report["incomplete"] == ["prepayment_percent", "certificate_valid_until"]
assert [item["source_id"] for item in missing_trace] == ["P300", "S300", "policy-a-current"]
print(json.dumps({"report": report, "trace": trace}, ensure_ascii=False))
```

预期输出包含三项风险和依次执行的三个工具，轨迹中的来源ID分别为P200、S200和制度来源。若最终文本碰巧正确但轨迹缺工具证据，工具使用仍判失败。把日期改为2026-06-01，应使用旧制度且证书有效，只剩超预算；把项目改为P300，应动态查询其供应商S300，预付款与证书为空并进入`needs_review`。

#### 案例推进：把固定三调用换成最小注册表与决策循环

S26B按固定顺序执行三个调用，步骤已知时够用；要体现“模型提议、程序决定”，最小改法是把工具放进注册表，每轮由模型按已有观察提出一个调用。下面复用同一数据与工具函数，脚本替身按观察结果决定下一步，接真实模型时只替换`scripted_model`。

```python
# study-example: S26D
import json
from practice.enterprise_ai.policy_agent import lookup_limit
from practice.enterprise_ai.retrieval_baseline import DATA

tenant, as_of = "tenant-a", "2026-10-01"
data = {name: json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
        for name in ("projects", "suppliers", "policies")}

def only(name, key, value):
    matches = [row for row in data[name] if row["tenant_id"] == tenant and row[key] == value]
    if len(matches) != 1:
        raise LookupError("resource unavailable")
    return {k: v for k, v in matches[0].items() if k != "tenant_id"}

REGISTRY = {
    "get_project": (("project_id",), lambda a: only("projects", "project_id", a["project_id"])),
    "get_supplier": (("supplier_id",), lambda a: only("suppliers", "supplier_id", a["supplier_id"])),
    "get_prepayment_limit": ((), lambda a: lookup_limit(data["policies"], tenant, as_of)),
}

def scripted_model(observed):
    if "get_project" not in observed:
        return {"type": "tool_call", "name": "get_project", "arguments": {"project_id": "P200"}}
    if "get_supplier" not in observed:
        return {"type": "tool_call", "name": "get_supplier",
                "arguments": {"supplier_id": observed["get_project"]["supplier_id"]}}
    if "get_prepayment_limit" not in observed:
        return {"type": "tool_call", "name": "get_prepayment_limit", "arguments": {}}
    return {"type": "final"}

def run_loop(model, max_steps=4):
    observed, trace = {}, []
    for _ in range(max_steps):
        decision = model(observed)
        if decision["type"] == "final":
            return observed, trace
        name, arguments = decision["name"], decision["arguments"]
        if name not in REGISTRY or set(arguments) != set(REGISTRY[name][0]):
            raise ValueError("unknown tool or invalid arguments")
        observed[name] = REGISTRY[name][1](arguments)
        trace.append({"tool": name, "arguments": arguments})
    raise RuntimeError("step budget exhausted")

observed, trace = run_loop(scripted_model)
assert [item["tool"] for item in trace] == ["get_project", "get_supplier", "get_prepayment_limit"]
assert observed["get_project"]["supplier_id"] == "S200"
assert observed["get_prepayment_limit"]["source_id"] == "policy-a-current"
try:
    run_loop(lambda o: {"type": "tool_call", "name": "submit_review", "arguments": {}})
except ValueError:
    pass
else:
    raise AssertionError("unknown tool must fail before execution")
print(json.dumps({"trace": [item["tool"] for item in trace]}, ensure_ascii=False))
```

`S26D` 的预期输出为 `{"trace": ["get_project", "get_supplier", "get_prepayment_limit"]}`。每轮先查注册表与参数集合再执行，结果回填后才决定下一步；轨迹验收与S26B一致：三个工具依次真实执行、来源可回查P200/S200/policy-a-current，未知工具（如写动作`submit_review`）在执行前失败且零调用。边界是参数值类型、租户授权与步数/时限预算仍按第24章`execute_tool`与`run`的契约检查，本探针只演示注册表、决策与轨迹；报告结论仍由确定性规则复算，不由循环本身给出。

#### 案例推进：第二步，把报告放进受批准的写入动作

以下直接调用仓库的[审批接收方](../../../practice/learning_projects/approval_reference.py)和[恢复参考](../../../practice/learning_projects/resume_reference.py)。`approved_hash`是可信批准边界的输入，示例本身不实现登录、签发或撤销。

```python
# study-example: S26C
from contextlib import closing
from pathlib import Path
import json, sqlite3
from tempfile import TemporaryDirectory
from practice.learning_projects import resume_reference as resume
def effect_count(path):
    if not path.exists(): return 0
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT count(*) FROM effects").fetchone()[0]
def rejected(call):
    try:
        call()
    except PermissionError: return
    raise AssertionError("unapproved or stale write must fail")

with TemporaryDirectory() as directory:
    tasks, effects = Path(directory) / "tasks.sqlite", Path(directory) / "effects.sqlite"
    scope = {"tenant_id": "tenant-a", "task_id": "R1"}
    send = lambda version, **kw: resume.resume(tasks, effects, expected_version=version, **scope, **kw)
    approve = lambda task: resume.approve(tasks, expected_version=task["version"], expected_hash=task["payload_hash"], **scope)
    payload = {"project_id": "P200", "version": 1, "findings": ["OVER_BUDGET", "PREPAYMENT_TOO_HIGH", "EXPIRED_CERTIFICATE"]}
    task = resume.prepare(tasks, payload=payload, **scope)
    rejected(lambda: send(1))
    assert effect_count(effects) == 0
    task = approve(task)
    changed = resume.change_payload(tasks, expected_version=1,
                                    payload={**payload, "version": 2}, **scope)
    assert changed["approved_hash"] is None
    rejected(lambda: send(2))
    assert effect_count(effects) == 0
    approve(changed)
    try:
        send(2, fail_after_commit=True)
    except RuntimeError as error:
        assert "after commit" in str(error)
    else:
        raise AssertionError("lost reply must be injected")
    receipt = send(2)
    assert send(2) == receipt and effect_count(effects) == 1
    status = resume.load(tasks, **scope)["status"]
    print(json.dumps({"status": status, "business_effects": effect_count(effects)}, ensure_ascii=False))
```

预期输出为`completed`和1次业务效果。恢复必须核对接收方账本；只把本地状态改成completed不能证明写入正确。

#### 案例推进：第三步，用故障记录决定下一步复杂度

保留正常、缺资料、历史日期、越权、未知工具、批准拒绝、改载荷和失回执八类记录。只有确实需要跨进程共享或专家分工时，才进入第27–28章；它们不是ProcureAgent主路径的前置。

## 5. 动手练习

### 本章累计任务：组合受控审查

在同一份P200请求上完成确定性基线、采购工具循环和审批恢复。保留`report.json`、`trace.jsonl`、任务状态与效果账本；用P300证明缺资料不伪造通过，用失回执证明恢复不增加效果。旧订单契约继续通过，采购工具使用独立注册表。真实模型、LangGraph跨进程恢复和真实远端分别记录验证范围，不能用离线替身结果代替。

## 6. 验收与自测

逐题核对三个证据。**结果**看 P200 三项风险和 P300 缺件。**轨迹**看工具、参数、来源和调用先后，未知工具应零执行。可允许多种合法顺序，审批必须先于写入。**效果**看改载荷后零写入、原键恢复后只有一份效果。报告、轨迹与效果都需要原始记录。

### 先为一个真实工具建立可重复的版本比较

```powershell
uv run --frozen python -m practice.enterprise_ai.policy_agent --compare --trials 2
```

命令固定三道日期题、工具和评分规则。每次尝试输出 `case_id`、`trial`、`passed` 和 `trace`，每种提示另有一行汇总。替身预期均为 `6/6`，用于核对执行器和评分器的接线。

实际评测同时保留**尝试通过率**与**同题全过率**。三道题各跑两次，分别通过 2 次、2 次、1 次，则尝试通过率为 `5/6`，同题全过率为 `2/3`。按 `case_id` 汇总可定位到第三题。超时或失败的尝试也计入分母。两版提示使用相同题集和重复次数，再从失败轨迹里找第一处异常。[Agent 评测中的 pass^k](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) · [真实模型与用量记录](项目-评测与故障演练.md)

### 6.1 先预测，再查看参考推导

`completed`是否等于“采购合规”？

<details>
<summary>完成预测后查看解释</summary>

不等于。它只表示当前约定的检查执行完毕。缺资料需要复核，预设风险需要处置，真实写入还要核对业务效果；这些结论不能互相替代。

</details>

## 7. 面试问答与迁移

**问：远端已经提交但本地没有回执，为什么不能直接换一个动作键重试？**
答：新键会绕过接收方去重，可能产生第二次效果。应先冻结载荷，用原租户和动作键查询或同键同载荷重试；接收方不支持这些契约时，保留未知状态并对账或交人工处理。
**问：审批通过后修改报告，或用户取消等待，分别意味着什么？**
答：修改报告使原批准失效，必须重新批准；取消本地等待只停止本地调度，不保证已经发出的远端写入停止，仍需查询动作状态和实际效果。

## 8. 本章小结与参考

- 主线是“可信事实 → 工具轨迹 → 确定性结论 → 批准与效果核对”，不是堆叠框架。
- P200用于完整正例，P300用于缺资料反例；日期变化必须重新选择制度版本。
- 审批绑定载荷，幂等绑定租户与动作键，恢复核对真实效果，三者缺一不可。
- 第27–28章按需选修；没有共享或分工问题时，直接进入[第29章](../_附录-面试与简历/进阶29-原理面试：语言、工程与AI的追问.md)整理作品证据。

参考：[LangGraph持久化](https://docs.langchain.com/oss/python/langgraph/persistence)、[审批与幂等契约](../../../tests/learner/练习说明.md#审批与幂等契约)。框架版本以实践时的锁文件为准。

[上一章](../08-AI-Agent-框架与源码/进阶25-LangGraph、状态、Checkpoint与人工审核.md) · [下一章](../08-AI-Agent-框架与源码/进阶27-MCP与跨系统工具边界.md)

</details>
