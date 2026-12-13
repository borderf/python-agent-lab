---
courseOwned: true
---

# Day81 · 实战五　DocPilot

<!-- course-reading -->

### DocPilot 怎样证明答案来自正确版本？

只改一个日期，原来的答案就可能过期。用[练习题集](../../../practice/learning_projects/evaluation_cases.json)里的两道题检查这个边界。在仓库根目录运行下面的离线评测，输出文件名请选一个没用过的。

```sh
uv run --frozen python -m practice.learning_projects.evaluate --implementation practice.learning_projects.docpilot_reference --output .learning-labs/docpilot-first.json
```

先对照观察两个题号。`historical` 查询 6 月 30 日，应该命中 `a-old`。`current` 只换到 7 月 1 日，应该命中 `a-current`。打开各自的引用核对比例 30% 和 20%。再检查 `no_evidence`，它不应该获得一份看似相关的制度。

默认回答器直接摘录候选，适合验证筛选、排序和引用。把参考实现换成自己的模块后，用原题重跑，逐题看第一次不同发生在哪里。

### 读懂一条没通过的记录

假设 `historical` 和 `current` 都得到 20%，也都引用了 `a-current`。先把两个问题的日期并排放好。若 6 月 30 日的候选列表里已经有新版，错误出在版本筛选。若候选中只有旧版，最终答案却来自新版，应当检查生成时实际使用的文本和缓存。

再给自己的实现加一个很容易被忽略的检查，第一题跑完立刻跑第二题，然后交换顺序。如果只有第二个问题出错，就要考虑上次查询留下的状态。只单独运行每道题，往往看不出这类问题。

### 从两个版本写出第一条检索规则

先离开评测框架，用四份极小的资料确认规则。这里假定记录已经按日期解析，`stop` 是失效的第一天。

```python
from datetime import date

def candidates(records, team, day):
    return [code for owner, code, start, stop in records
            if owner == team and start <= day and (stop is None or day < stop)]

cut = date(2026, 7, 1)
start = date(2026, 1, 1)
records = [("甲", "a-old", start, cut), ("甲", "a-current", cut, None),
           ("乙", "b-current", cut, None), ("甲", "draft", date(2027, 1, 1), None)]
assert candidates(records, "甲", date(2026, 6, 30)) == ["a-old"]
assert candidates(records, "甲", cut) == ["a-current"]
assert candidates(records, "丙", cut) == []
```

把 `day < stop` 改成 `day <= stop`，第二条就会失败。此时错误发生在构造候选集合的阶段，换模型无法消除多出的一条旧记录。把比较符改回来，再把返回的编号接到真实资料的文本、切块和引用位置上。

独立实现时从[准备资料](#42-步骤16让资料成为可靠输入)开始，接着做[检索与排序](#43-步骤712先限制范围再排序)，最后检查[回答和证据](#44-步骤1320让模型成为受检验的候选来源)。每次只替换一层，用[学习者测试](../../../tests/learner/练习说明.md)核对自己的实现。

### 课后练习

**试一试**　候选名单正确，能证明模型概括得好吗？

<details class="course-answer">
<summary>核对思路</summary>

还没有测到这个能力。默认运行用的是固定摘录函数。接上真实模型后还要核对原句是否支持最终结论。

</details>

**阶段验收**　用自己的检索函数重跑 historical、current 和 no_evidence。逐题记录候选、选中版本和引用，标出与参考实现首次不同的位置。

<!-- /course-reading -->

<details class="course-reference">
<summary>项目详解 · 实战五　DocPilot</summary>

[基础知识讲解](#2-基础知识讲解) · [原理讲解与推导](#3-原理讲解与推导) · [示例与逐步走查](#4-示例与逐步走查) · [动手练习](#5-动手练习) · [面试问答与迁移](#7-面试问答与迁移)

<!-- course-material -->

## 1. 学习目标与前置知识

前置：第15–22章，重点补第16–17章的幂等、故障恢复与测试边界。把前文组合成可演示、可评测的DocPilot。

**本章任务卡**

- **接收：** 第19章已写入的步骤1–6规范化与分块、第20章的步骤7–12过滤检索（同一份`learner_docpilot.py`），以及第21–22章的逐题评测口径。
- **只新增：** 补齐步骤13–20的引用回答核心，再以适配器接HTTP与持久化。
- **交付：** `learner_docpilot.py`、20步契约结果、HTTP请求记录和可重启查询的持久化适配器。
- **验收：** 四段代码依次拼接通过20步契约；HTTP不重写业务；换租户、日期和新资料仍正确；来源打开与查询继续受权限约束。

**承接与本章主线：** 同一份原文依次经过规范化、索引、过滤、检索和回答。任何失败都沿中间产物定位，不先换模型。完成查证型核心后，需要执行动作再进入第24章。

**本章从这里开始：** 用户上传文档、提问并核对来源。每个中间对象都带身份和定位，才能解释答案属于谁、依据在哪一版。

## 2. 基础知识讲解

### 2.1 用中间对象连接全链路

[对应原理 3.1 中间对象为什么要携带可追溯身份](#31-中间对象为什么要携带可追溯身份)


Document保存来源、租户、版本、权限与生效区间；Chunk保存正文片段、稳定ID和偏移；Citation把回答连回本次证据。字段抽取与证据问答都先限定文档类型、用户范围、日期和失败行为。

模块边界可划为输入规范化、索引构建、过滤检索、回答校验四个纯核心，HTTP/仓储/模型通过适配器注入；核心不读环境变量、不发请求，适配器不复制排序与引用规则。这样20步契约可离线跑，替换持久化时仍能复用同一行为基线；若业务函数开始直接依赖框架请求对象，迁移条件就已改变。
一次查询保留身份、候选、实际上下文、回答和引用。最终文本错误时，依次检查解析、版本过滤、召回排序与生成使用证据，找第一个分叉。可观察清单至少记录request_id、语料/索引/模型版本、过滤前后数量、候选ID与分数、实际上下文ID、引用和失败阶段；文本可按权限截断或脱敏，但定位标识与计数必须能关联，不能只留最终答案。

#### 案例推进：让来源身份贯穿数据流

用户问“预付款上限”，先确认文档属于当前租户且当日有效，再进入排名。chunk_id包含租户、来源、版本和起点，引用才能回到特定位置；偏移是规范化文本的码点位置，不是PDF页码。

### 2.2 按可运行版本推进

[对应原理 3.2 按可运行版本推进如何降低故障定位成本](#32-按可运行版本推进如何降低故障定位成本)


采用[项目装配页的D1–D4](项目-从实验到项目交付.md#docpilot-采用同一套版本顺序)：D1用字面检索完成可过滤问答；D2接数据库、HTTP接口、引用与反馈；D3换真实模型和向量；D4完成部署、故障与用户验收。

每版保留同一组回归。新增组件必须说明解决哪类失败，不在第一版同时部署模型、向量库、数据库和界面。

需求追踪要落到20步，不只写“检索完成”：下列分组中的每个步骤都保留输入、预期、实际结果和契约编号；新增需求先映射到某步的正例或反例，不能悄悄改通过标准。

| 步骤 | 需求与验收证据 | 步骤 | 需求与验收证据 |
| --- | --- | --- | --- |
| 1–2 | 七字段严格校验、日期与左闭右开区间 | 12 | 确定性同分排序与独立副本 |
| 3–4 | 稳定chunk_id、规范化文本码点偏移 | 13–14 | 仅传本次证据副本、无证据不调用模型 |
| 5–6 | 可重复索引、同版本重复与内容冲突 | 15–18 | 结构、引用范围、逐字quote、去重与复核标记 |
| 7–8 | 可信租户与业务日期过滤 | 19–20 | 模型异常不吞、快照隔离、跨请求无残留 |
| 9–11 | 字符二元组基线、正整数limit、无公共词项返回空 | 汇总 | 20项独立通过，失败能回到对应步骤 |

#### 案例推进：先完成最小核心，再接外部系统

本章四段累计代码只使用标准库：等长分块与字符二元组检索是可手算基线，不冒充语义检索。先通过20步契约，再用适配器替换模型或存储，业务函数签名不变。

### 2.3 交付必须包含证据与限制

[对应原理 3.3 交付材料应该能重建哪一次结果](#33-交付材料应该能重建哪一次结果)


启动说明、固定题集、数据与模型版本、逐题结果、失败复现和已知限制都是交付物。演示正常、无证据、历史版本和越权四类请求，不只播放成功聊天。

索引是派生数据，更新、重建和版本映射要可复现。异步导入需要可查询状态，不能让浏览器无限等待；界面可以后加，服务与契约先稳定。

#### 案例推进：用失败演示解释架构

展示一条正常请求的文档、块、候选、答案与引用，再制造旧版排前或解析错误，沿中间产物定位并重跑。未支持格式、真实语义检索和部署能力要明确标为尚未验证。

失败矩阵应固定复现输入、注入点和预期安全行为，不只记录“回答不好”：

| 失败 | 首要观察 | 验收边界 |
| --- | --- | --- |
| 解析缺失/重复 | 原文→Document→Chunk的数量与偏移 | 不静默吞错，同版本冲突可定位 |
| 权限/版本过滤错误 | 过滤前后ID与身份、日期 | 越权结果为零，不能靠后置删除掩盖 |
| 检索漏召回/旧版靠前 | 候选池、分数、版本与标准证据位置 | 先修过滤或召回，再谈重排 |
| 引用存在但不支持结论 | quote所在块与结论中的数值、条件 | 位置通过仍判语义失败 |
| 模型异常/坏结构/超时 | 原异常、输出结构与错误映射 | 不伪造答案，不吞异常或无限重试 |
| 重启/并发更新 | 提交版本、查询快照、索引版本 | 不串请求，不用永久缓存掩盖新资料 |

演示证据是一条可复跑的批次：命令与环境、固定请求、各阶段产物、20步结果、HTTP状态及重启前后查询。截图只辅助说明，不能替代原始输出；正常、无证据、旧版、越权与故障至少各一条，并明确哪些尚未验证。

验证一条引用可按三个操作走。用 `source_id + version` 取回得到授权的同版资料，再用本版本的偏移恢复原句，最后核对原句能否推出这次结论。能定位但找错版本、能定位且同版但缺少适用条件，分别记录，回到各自失败的步骤修复。

### 2.4 用三条请求走查版本、租户与引用边界

[对应原理 3.4 按请求区分错版本、越权与引用无依据](#34-按请求区分错版本越权与引用无依据)


在接入HTTP前，先用一份三文档小数据回答“过滤到底排除了谁”。输入是来源列表、可信租户和业务日期；步骤是按租户与左闭右开区间过滤，再为每个片段保留稳定ID和码点偏移；输出是本次可见片段及可回查的引用位置。

```python
import json

documents = [
    {"tenant": "a", "source": "policy", "version": "v1", "valid_from": "2026-01-01",
     "valid_to": "2026-07-01", "text": "预付款上限30%。"},
    {"tenant": "a", "source": "policy", "version": "v2", "valid_from": "2026-07-01",
     "valid_to": None, "text": "预付款上限20%。"},
    {"tenant": "b", "source": "policy", "version": "v2", "valid_from": "2026-07-01",
     "valid_to": None, "text": "预付款上限10%。"},
]

def visible_chunks(rows, tenant, as_of):
    result = []
    for row in rows:
        if row["tenant"] != tenant:
            continue
        if row["valid_from"] > as_of or (row["valid_to"] is not None and as_of >= row["valid_to"]):
            continue
        result.append({"chunk_id": f'{row["tenant"]}:{row["source"]}:{row["version"]}:0',
                       "version": row["version"], "text": row["text"], "start": 0,
                       "end": len(row["text"])})
    return sorted(result, key=lambda item: item["chunk_id"])

def locate(evidence, chunk_id, quote):
    item = next((row for row in evidence if row["chunk_id"] == chunk_id), None)
    if item is None:
        raise ValueError("引用不在本次证据中")
    start = item["text"].find(quote)
    if start < 0:
        raise ValueError("引文不在来源正文中")
    return {"source_id": "policy", "version": item["version"],
            "start": item["start"] + start, "end": item["start"] + start + len(quote)}

current = visible_chunks(documents, "a", "2026-07-01")
assert [item["version"] for item in current] == ["v2"]
assert visible_chunks(documents, "a", "2026-06-30")[0]["version"] == "v1"
assert visible_chunks(documents, "b", "2026-07-01")[0]["text"] == "预付款上限10%。"
assert visible_chunks(documents, "c", "2026-07-01") == []
citation = locate(current, "a:policy:v2:0", "20%")
assert citation == {"source_id": "policy", "version": "v2", "start": 5, "end": 8}
print(json.dumps({"visible": [item["chunk_id"] for item in current], "citation": citation},
                 ensure_ascii=False, sort_keys=True))
```

预期`visible`只有`a:policy:v2:0`，引用为`policy/v2`且`start=5,end=8`。三个断言分别验证生效日切换、另一租户使用自己的数据和未知租户返回空。失败分界也很清楚：列表为空先查租户/日期；ID存在但quote找不到，是引用校验失败，不能改成模糊匹配后放过。码点偏移只对规范化文本有效，接PDF时必须另做页码映射。

**判定对错：** 7月1日只见v2、6月30日只见v1、跨租户不串用且越界引用报错，才算通过；只在最终回答里删除越权文本不算通过。

## 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

### 3.1 中间对象为什么要携带可追溯身份

原文、块、候选、引用要能逐个反向指到来源与版本。若块只保存短文本，两个来源内容一样时无法判断引用用了哪一份，后续也无法重新确认权限。

把租户、来源、版本与偏移绑定成可复查的标识。核对同一问题从搜索结果回切到原文，而非只看摘要措辞。

[回看 2.1 用中间对象连接全链路](#21-用中间对象连接全链路) · [继续 2.2 按可运行版本推进](#22-按可运行版本推进)

### 3.2 按可运行版本推进如何降低故障定位成本

先让规范化与切块有固定输出，再加入过滤和排序，最后接模型校验与服务。每次沿同一题保存中间结果。若一步失败，可用前一步产物独立复现。

暂时用固定回调复述证据能隔离模型差异。引入真实模型后仍保留离线契约，再补语义、延迟和成本观察。

[回看 2.2 按可运行版本推进](#22-按可运行版本推进) · [继续 2.3 交付必须包含证据与限制](#23-交付必须包含证据与限制)

### 3.3 交付材料应该能重建哪一次结果

题集、导入脚本、索引版本与执行命令共同决定一次可复查结果。只保存截图，无法说明筛选是否真实连接服务，也无法在重启后复验。

标明每项证据来自离线回调、真实 HTTP、实际模型还是人工核验。每个结论要能找到同版本的测试或观察。

[回看 2.3 交付必须包含证据与限制](#23-交付必须包含证据与限制) · [继续 2.4 用三条请求走查版本、租户与引用边界](#24-用三条请求走查版本租户与引用边界)

### 3.4 按请求区分错版本、越权与引用无依据

先用旧日期和边界日查相同来源，边界日应只出现新版。再以另一个合法租户身份查询相同问题，检查候选不混用。最后提出同租户资料外的问题，看拒答与调用数。

如果候选正确但模型上下文错，查装配；上下文正确而引用错，查回答和校验。三个请求分别改变一个条件，定位时保持其他条件相同。

[回看 2.4 用三条请求走查版本、租户与引用边界](#24-用三条请求走查版本租户与引用边界) · [第 4 节综合走查](#4-示例与逐步走查)

## 4. 示例与逐步走查

### 4.1 在已有产物上补齐步骤13–20

继续第19–20章的 `learner_docpilot.py`：步骤1–6规范化与分块、步骤7–12过滤检索应已在文件中，本章补齐步骤13–20的引用回答。4.2–4.3列出前12步完整代码供对照巩固，已实现的部分以自己的模块为准，不必重写。四段累计代码依次写入同一文件，后段调用前段函数，不能当作独立示例。统一问题是“预付款比例是多少”，统一检查租户a在2026-07-01的可见证据。

先回归前12步，再从步骤13逐步推进到20：

```powershell
uv run --frozen python -m pytest tests/learner/contract_docpilot.py --learner-module learner_docpilot --through-step 12 -q
```

较后步骤显示deselected，不是通过。参考模块只能证明验收器可用，自己的完成证据必须保留实际模块名。[完整契约与失败定位](../../../tests/learner/练习说明.md)

### 4.2 步骤1–6：让资料成为可靠输入

步骤1规范化七字段并拒绝额外字段；步骤2把日期规范成YYYY-MM-DD，区间为左闭右开。步骤3–6建立稳定片段身份、码点偏移、可重复索引，并区分同版本重复与内容冲突。

```python
from copy import deepcopy
from datetime import date
import json

def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be nonempty text")
    return value.strip()

def _date(value):
    if not isinstance(value, str):
        raise ValueError("date must be ISO text")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("date must use YYYY-MM-DD")
    return value

def normalize_document(raw):
    fields = {"source_id", "tenant_id", "version", "title", "text", "valid_from", "valid_to"}
    if not isinstance(raw, dict) or set(raw) != fields:
        raise ValueError("unexpected document fields")
    result = {key: _text(raw[key], key) for key in fields - {"valid_from", "valid_to"}}
    result["valid_from"] = _date(raw["valid_from"])
    result["valid_to"] = None if raw["valid_to"] is None else _date(raw["valid_to"])
    if result["valid_to"] is not None and result["valid_to"] <= result["valid_from"]:
        raise ValueError("invalid validity interval")
    return result
```

`chunk_chars`必须是1以上的真正整数，布尔值拒绝。相同租户、来源、版本和内容只建一次；不同内容报错，不覆盖成“最新”。不同租户允许同名来源。

```python
def build_index(documents, chunk_chars=120):
    if type(chunk_chars) is not int or chunk_chars < 1:
        raise ValueError("chunk_chars must be a positive integer")
    sources = {}
    for raw in documents:
        document = normalize_document(raw)
        key = (document["tenant_id"], document["source_id"], document["version"])
        if key in sources and sources[key] != document:
            raise ValueError("same source version has different content")
        sources[key] = document
    chunks = []
    for key, document in sorted(sources.items()):
        for start in range(0, len(document["text"]), chunk_chars):
            end = min(start + chunk_chars, len(document["text"]))
            # JSON encoding avoids collisions caused by delimiters inside IDs.
            chunk_id = json.dumps([*key, start], ensure_ascii=False, separators=(",", ":"))
            chunks.append({**document, "text": document["text"][start:end],
                           "start": start, "end": end, "chunk_id": chunk_id})
    return chunks
```

### 4.3 步骤7–12：先限制范围，再排序

步骤7–8先按可信租户和业务日期过滤；步骤9用问题与标题、正文的公共字符二元组数打分；步骤10把limit限制为1–10的整数。无公共词项返回空，不凑满Top-K。步骤12同分按来源、版本、起点排序，并返回独立副本。

```python
def _terms(text):
    normalized = "".join(text.lower().split())
    return {normalized[i:i + 2] for i in range(len(normalized) - 1)}

def search(index, question, *, tenant_id, as_of, limit=3):
    question = _text(question, "question")
    tenant_id = _text(tenant_id, "tenant_id")
    as_of = _date(as_of)
    if len(question) < 2 or type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("question too short or limit outside 1..10")
    query_terms = _terms(question)
    scored = []
    for chunk in index:
        if chunk["tenant_id"] != tenant_id:
            continue
        if chunk["valid_from"] > as_of or (chunk["valid_to"] is not None and as_of >= chunk["valid_to"]):
            continue
        score = len(query_terms & _terms(chunk["title"] + chunk["text"]))
        if score:
            scored.append((score, chunk))
    scored.sort(key=lambda row: (-row[0], row[1]["source_id"], row[1]["version"], row[1]["start"]))
    return [deepcopy(chunk) for _, chunk in scored[:limit]]
```

先画“过滤前→过滤后→排名→截断”。如果本租户结果消失，先查它是否在截断前被错误排除，不要马上换模型。

### 4.4 步骤13–20：让模型成为受检验的候选来源

步骤13只把本次可见证据副本交给 `model(question, evidence)`；步骤14无证据时不调用模型，直接返回待复核。步骤15–18严格检查候选结构、本次引用、逐字quote、重复项和复核标记。步骤19保留可信快照并上抛模型异常；步骤20交替查询不同租户与日期，检查没有跨请求残留。

```python
def answer(index, question, *, tenant_id, as_of, model):
    evidence = search(index, question, tenant_id=tenant_id, as_of=as_of)
    if not evidence:
        return {"answer": "当前可访问资料中没有找到依据。", "citations": [], "needs_review": True}
    # Keep the trusted evidence independent of a callback's mutable arguments.
    generated = model(question, deepcopy(evidence))
    if not isinstance(generated, dict) or set(generated) != {"answer", "citations", "needs_review"}:
        raise ValueError("unexpected answer fields")
    text = _text(generated["answer"], "answer")
    if type(generated["needs_review"]) is not bool or not isinstance(generated["citations"], list):
        raise ValueError("invalid review flag or citations")
    by_id = {chunk["chunk_id"]: chunk for chunk in evidence}
    citations, seen = [], set()
    for citation in generated["citations"]:
        if not isinstance(citation, dict) or set(citation) != {"chunk_id", "quote"}:
            raise ValueError("unexpected citation fields")
        chunk_id, quote = citation["chunk_id"], citation["quote"]
        if not isinstance(chunk_id, str) or chunk_id not in by_id:
            raise ValueError("citation outside evidence")
        if not isinstance(quote, str) or not quote.strip() or quote not in by_id[chunk_id]["text"]:
            raise ValueError("quote absent from source")
        if (chunk_id, quote) in seen:
            raise ValueError("duplicate citation")
        seen.add((chunk_id, quote))
        chunk = by_id[chunk_id]
        quote_start = chunk["text"].find(quote)
        citations.append({**citation, "source_id": chunk["source_id"], "version": chunk["version"],
                          "start": chunk["start"], "end": chunk["end"],
                          "quote_start": chunk["start"] + quote_start,
                          "quote_end": chunk["start"] + quote_start + len(quote)})
    if not citations and not generated["needs_review"]:
        raise ValueError("uncited answer must require review")
    return {"answer": text, "citations": citations, "needs_review": generated["needs_review"]}
```

20步通过只证明输入输出与失败分支符合约定，不证明真实语义检索、引用支持结论、HTTP入口认证或生产性能。输出中的 `start/end` 是整个命中 chunk 在规范化文档里的区间；`quote_start/quote_end` 才是逐字引用片段的位置。二者都按码点计数，所以原文切片 `document["text"][quote_start:quote_end]` 应恰好等于 quote。消费方需要展示高亮时使用后者，需要回看完整上下文时使用前者。

### 4.5 将同一个核心接到HTTP，而不是重写业务

先通过自己的20步契约，再设置模块名并启动同一HTTP工厂：

```powershell
uv sync --frozen --group web --inexact
$env:LEARNER_MODULE = 'learner_docpilot'
uv run --frozen --group web uvicorn practice.learning_projects.service:create_app --factory --host 127.0.0.1 --port 8011
```

打开 `http://127.0.0.1:8011/docs`，用教学令牌demo-a或demo-b向 `/api/questions` 发送question“预付款”和as_of“2026-07-01”。换历史日期与另一令牌核对结果。请求体不允许自报tenant_id；该切片使用内存索引和替身，重启会重建，不是完整登录系统。

[HTTP适配器](../../../practice/learning_projects/service.py)只处理请求模型、可信教学身份和错误映射：超时504、坏模型输出502、无证据是正常复核结果。业务仍调用自己的四个函数。接真实模型时重新跑同一组行为，不把模式切换藏进默认回退。

### 4.6 把同一核心接到持久化

数据库保存已提交原文事实，适配器负责字段映射，核心继续负责规范化、索引、检索和回答。先跑[6步持久化契约](../../../tests/learner/练习说明.md)，再把核心与适配器同时注入HTTP工厂；参考D2不会自动导入你的四个函数。

迁移按五步推进：

1. 保持20步函数签名并通过原契约；仓储从[起始签名](../../../practice/learning_projects/persistence_starter.py)实现。
2. 查询先按可信租户读取已提交原文，再调用注入核心的 `build_index` 和 `search`；不能启动时读一次后永久缓存。
3. 上传执行“校验→持久提交→返回来源与版本”。当前每次查询重建，生产版本化索引与失效策略另行测量。
4. 写入后不重启查询，再重启查询，核对日期、租户和引用；新来源立即可见。
5. 再接来源打开、反馈、真实模型、向量和部署。来源打开重新授权，不能凭chunk_id直接返回原文。

[项目装配：把20步核心带到持久服务](项目-从实验到项目交付.md#把20步核心带到持久服务) · [项目里程碑与交付检查](../01-Python-从零到源码/Python-附录E-项目里程碑与交付检查.md)

## 5. 动手练习

### 本章累计任务：补齐步骤13–20并完成适配

先回归第19–20章的步骤1–12，再按4.4补齐步骤13–20，通过20步契约；用一份新资料和另一组日期重做。再按4.5接HTTP、按4.6接持久化，保存正常、无证据、旧版、越权和重启后的查询记录。

**未通过时怎样定位：** 参考基线通过不是自己的证据；引用位置正确不证明语义支持；内存HTTP通过不证明持久化；教学令牌不是真实登录。

**带到下一步：** 查证型任务可在此交付；需要选择并执行工具时进入第24章。

## 6. 验收与自测

**验收命令与产物：** 运行 `uv run --frozen python -m pytest tests/learner/contract_docpilot.py --learner-module learner_docpilot -q`，应20项通过；运行2.4探针，确认7月1日仅见v2、6月30日仅见v1，引用偏移为5–8。再交付一条HTTP正常请求、一条越权请求和一条持久化写入后重启仍可查的记录。

**判定对错：** 契约、日期边界、租户隔离和引用定位分别通过才通过；最终文本删掉越权内容但候选仍串租户，不通过。

<details>
<summary>完成预测后查看解释</summary>

最终答案错了，首先应该换更大模型吗？先沿解析、权限过滤、召回、排序、上下文和生成定位，判断证据在哪一步丢失或误用。只有证据支持模型瓶颈时，换模型才是可检验的改进。

</details>

## 7. 面试问答与迁移

**问：怎样证明DocPilot不是硬编码演示？** 换一份首次见到且有权使用的资料，改变租户和日期，保留中间产物与逐题结果；再演示无证据和越权。固定正常问答不能证明迁移能力。

**问：20步契约证明了什么？** 它证明核心的字段、过滤、排序、引用和异常分支符合约定。真实检索质量、引用语义支持、入口认证、持久化和生产性能仍需分别验收。

**换条件自测：** 保持问题不变，只把业务日期从6月30日改成7月1日，解释为何来源从30%切到20%；再换租户，确认没有串用上一请求范围。

## 8. 本章小结与参考

- 来源、租户、版本和定位贯穿每个中间对象。
- 先过滤再排序，引用只能来自本次可见证据。
- 四段累计代码组成一个核心，HTTP与持久化通过适配器复用它。
- 契约、语义评分、认证和部署分别提供证据，不能互相代替。

第22章的评测口径落到真实请求；本章交付查证型作品，第24章再增加受控工具动作。

官方参考：[Docling](https://docling-project.github.io/docling/)。动态框架版本以实际锁文件为准。

[上一章](../07-AI基础-Prompt与LLM/进阶22-AI评测、提示注入、追踪与成本.md) · [下一章](../08-AI-Agent-框架与源码/进阶24-ToolCalling与手写AgentLoop.md)

</details>
