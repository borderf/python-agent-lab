---
courseOwned: true
---

# Day76.2 · 向量库与模型版本

<!-- course-reading -->

### 向量库换了模型，旧文档还能直接搜吗？

两个向量都有两个数，能直接比较吗？同一个词，在旧模型里是 `(1, 0)`，在新模型里可能是 `(0, 1)`。它们的点积是零。长度相同，并不说明两套坐标的含义相同。

给索引记录模型版本、切分规则和资料版本。升级时用新模型重新编码文档，再让同一批问题分别走新旧检索，比较正确来源是否进入前几名。切换流量时让查询模型和索引一起切换。

再做一次隔离实验。把三份制度的文字都改成完全相同，查询仍应按团队和日期只留下合格记录。这样能把权限过滤和相似度排序分开检查。

### 向量库里记录的是什么

把索引缩小成一个字典。假设模型升级后两根坐标轴交换了位置。文档内容完全没变。

```python
old_index = {"音乐": (1, 0), "电影": (0, 1)}
new_index = {"音乐": (0, 1), "电影": (1, 0)}

def nearest(query, index):
    def score(name):
        return sum(a * b for a, b in zip(query, index[name], strict=True))
    return max(index, key=score)

print(nearest((0, 1), old_index))
print(nearest((0, 1), new_index))
```

如果查询来自新模型，它表达的是音乐。第一次拿它查旧索引，却找到了电影，分数甚至是满分。检查维数只能发现形状不一样，查不出这里的含义变化。

实际迁移时，给每份索引记下模型和版本。先让新查询走新索引，与旧查询走旧索引的结果逐题比较。需要回退时也让两者一起回退。

### 先排前两名，还是先找可见记录

```python
rows = [("乙", "B1", 0.99), ("乙", "B2", 0.92), ("甲", "A1", 0.86)]
ranked = sorted(rows, key=lambda row: row[2], reverse=True)
print([code for team, code, score in ranked[:2] if team == "甲"])
allowed = [row for row in rows if row[0] == "甲"]
print([row[1] for row in sorted(allowed, key=lambda row: row[2], reverse=True)[:2]])
```

第一种得到空数组，第二种找到 A1。即使最后都没有把乙的文档展示给甲，前一种算法也让无关记录占满了名额。真实索引应把身份、业务日期和有效版本的限制传进候选检索，并在引用前复核。这里排序的是假设的分数，目的是把过滤顺序单独拿出来验证。

### 课后练习

**试一试**　相同问题、不同团队，能否共用最终搜索结果的缓存？

<details class="course-answer">
<summary>核对思路</summary>

只有可见范围和版本等条件都一致时才有复用基础。通常要隔离结果，并在打开引用时再次核对当前权限。

</details>

**独立练习**

故意把查询模型版本和索引版本设成不同值。程序应拒绝混用或明确选择兼容索引。切回旧索引后重跑一条已知问题。

<!-- /course-reading -->

<details class="course-reference">
<summary>项目详解 · 向量库与模型版本</summary>

[基础知识讲解](#2-基础知识讲解) · [原理讲解与推导](#3-原理讲解与推导) · [示例与逐步走查](#4-示例与逐步走查) · [动手练习](#5-动手练习) · [面试问答与迁移](#7-面试问答与迁移)

<!-- course-material -->

## 1. 学习目标与前置知识

能为订单服务建立先取证再回答的检索链路，并保证旧版、跨租户和无证据结果不进入答案。前置：第18章的模型边界、第19章的来源与字段证据。

| 任务卡 | 内容 |
| --- | --- |
| 接收上一章产物 | 带租户、版本、有效期和定位的文档页面与字段产物 |
| 本章只新增什么 | 切块、关键词与向量检索、权限过滤、索引代次和拒答 |
| 交付什么 | 授权检索基线、真实Embedding对照或未配置说明、带来源定位的查询结果 |
| 怎样验收 | 当前版可见，旧版与租户外资料不进候选；无证据返回空候选，拒答与不调用模型在第23章验收 |

**本章从这里开始：** 用户问当前预付款上限，语料里同时有旧制度、新制度和另一租户制度。RAG先找有权且适用的原文，再让模型组织答案；相似度不能替代授权。

## 2. 基础知识讲解

### 2.1 RAG分开离线准备与在线查询

[对应原理 3.1 为什么离线产物要带上查询时才能用的事实](#31-为什么离线产物要带上查询时才能用的事实)


离线准备读取文档、切成块并保存来源元数据，再建立关键词或向量索引。在线查询先确定身份与业务日期，从可见范围中找相关块，交给模型生成带引用答案。

切块应保留标题、段落和条件，避免把“上限20%”与适用对象、例外拆开。少量重叠能缓解边界断裂，也会增加重复与成本。每块保存`chunk_id`、`source_id`、版本、租户、有效期和原文位置。

**切块大小是语义与预算的折中：**
- 字符数和token数不是同一尺度；先从标题、段落和条款等语义边界切分，再用固定题集评估大小，而不是追求统一长度。
- overlap过小可能切断条件，过大则重复证据并挤占top-k名额；重叠不能修复错误的阅读顺序或表格结构。
- 上下文预算要同时预留系统约束、问题、历史和生成空间；块变小会增加块数，块变大则可能降低单块相关性。

#### 案例推进：先跑没有模型的检索链路

固定问题“当前预付款上限是多少”，只导出候选来源与定位。确认旧版和另一租户都不在候选里，再接模型；这样检索错误不会被生成结果掩盖。

切块的最小例子先按条款边界，而不是硬切字符。每个块保留标题、正文和来源元数据，预期输出显示两块都没有把适用条件拆丢。

```python
sections = [
    {"title": "预付款", "paragraphs": ["适用于A租户。", "当前上限为20%。"]},
    {"title": "例外", "paragraphs": ["经批准的框架订单除外。"]},
]

chunks = []
for section in sections:
    chunks.append({
        "chunk_id": f"policy-{len(chunks) + 1}",
        "source_id": "policy-v2",
        "text": section["title"] + "：" + "".join(section["paragraphs"]),
    })

print(len(chunks))
for chunk in chunks:
    print(chunk["chunk_id"], chunk["text"])
```

预期输出为 `2`，以及 `policy-1 预付款：适用于A租户。当前上限为20%。` 和 `policy-2 例外：经批准的框架订单除外。`。执行过程把同一条款的标题与段落合并，再附加稳定来源；边界是段落本身被错误解析或条件跨页时，仍需第19章的页面证据，不能靠 overlap 伪造缺失内容。

### 2.2 Embedding与向量库分工不同

[对应原理 3.2 向量模型和索引如何共同决定比较关系](#32-向量模型和索引如何共同决定比较关系)


Embedding模型把问题与文本转成兼容向量，余弦相似度比较方向，点积还受长度影响。查询与文档向量必须处于可比较的向量空间，并保持维度与归一化约定；同一模型是本书基线，非对称检索也可以使用分别训练但经验证兼容的查询/文档编码器。同维度的两个模型通常也不共享向量空间。

向量库保存向量与payload，并按相似度查找。近似最近邻可能漏掉正确资料，要用小语料精确结果检查召回。向量分数高只表示表示空间中接近，不证明事实、版本或权限正确。

**相似度与召回各有边界：**
- L2归一化把向量变为单位长度后，余弦相似度等于点积；点积本身受长度影响，零向量没有可靠方向，应拒绝或单独处理。
- 原始点积、余弦分数和距离不能跨模型或归一化约定直接比较；阈值也必须用当前编码器与题集校准。
- HNSW、IVF等ANN方法用近似图或粗聚类缩小搜索范围，召回受数据分布、索引参数和过滤条件影响，不保证精确top-k。
- 小语料用全量精确搜索作基线，比较ANN与精确top-k的一致性；真正的语义Recall@k还需要人工或可信标注的相关集合，不能把“与精确结果相同”当作相关性金标准。

#### 案例推进：换模型必须换索引或分开集合

把编码器从A换成B后，不能把旧向量与新问题向量混算。记录模型标签、维度、归一化、分块和来源版本，建立新索引并回归，再切换查询入口。

相似度的区别可以用两个二维向量直接算：方向相同但长度不同的向量，余弦相似度仍为 1，点积却受长度影响。

```python
from math import sqrt

def cosine(left, right):
    denominator = sqrt(sum(x * x for x in left)) * sqrt(sum(y * y for y in right))
    if not denominator:
        raise ValueError("zero vector")
    return sum(x * y for x, y in zip(left, right)) / denominator

query = [1.0, 0.0]
short, long = [1.0, 0.0], [2.0, 0.0]
print("cosine", cosine(query, short), cosine(query, long))
print("dot", sum(x * y for x, y in zip(query, short)),
      sum(x * y for x, y in zip(query, long)))
try:
    cosine(query, [0.0, 0.0])
except ValueError as exc:
    print("zero", str(exc))
```

预期输出为 `cosine 1.0 1.0`、`dot 1.0 2.0`、`zero zero vector`。执行过程先算向量范数再除点积；零向量没有方向，必须拒绝。边界是查询与文档必须来自兼容空间，这个探针没有检查维度和模型标签，真实索引还要把这些写入元数据。

替换 embedding 模型时，为新向量建立单独的索引版本，等固定题集和重建检查通过后再切换。两个模型即使向量维度相同，也可能形成不同的表示空间。查询向量和资料向量都用同一版本生成，在追踪里记录模型与索引版本。

### 2.3 权限与版本先限制候选，再排名

[对应原理 3.3 过滤与截断为什么不能交换](#33-过滤与截断为什么不能交换)


服务端从可信身份得到租户，不能接受模型或用户参数任意改写。按业务日期选择生效来源，再执行检索与排序；如果先取全库top-k再过滤，别人的资料可能挤掉本应返回的证据。

有效区间采用明确端点规则，例如`valid_from <= as_of < valid_to`。历史查询按授权业务条件选择日期，不取消身份过滤。所有检索分支都使用同一可见范围，不能让模型先看到不可见材料再要求保密。

**候选前过滤要成为可执行的访问边界：**
- 把租户、权限范围和生效日期存入可过滤元数据，并用服务端身份构造条件；用户参数只能缩小范围，不能扩大范围。
- 向量库可能内部超取候选再过滤，但必须保证不可见材料不参与最终排名、上下文、引用或结果数量泄露。
- 权限服务不可用或过滤条件无法构造时应失败关闭，不能退回全库检索；撤权后的旧索引与缓存同样适用。

#### 案例推进：把越权材料放在最高分位置

手工让另一租户向量与问题完全相同，仍应在候选生成前排除。最终答案、引用、模型上下文和日志都不得出现该来源；只隐藏页面上的结果不算隔离。

把最高分材料故意设为旧版和另一租户，可以直接看到过滤顺序的结果。日期规则采用 `valid_from <= as_of < valid_to`。

```python
as_of = "2026-01-01"
rows = [
    {"id": "other", "tenant": "b", "valid_from": "2025-01-01", "valid_to": None, "score": 1.0},
    {"id": "old", "tenant": "a", "valid_from": "2024-01-01", "valid_to": "2026-01-01", "score": 0.99},
    {"id": "current", "tenant": "a", "valid_from": "2025-06-01", "valid_to": None, "score": 0.80},
]

def visible(row):
    return (row["tenant"] == "a" and row["valid_from"] <= as_of
            and (row["valid_to"] is None or as_of < row["valid_to"]))

candidates = [row for row in rows if visible(row)]
print("before-rank", [row["id"] for row in candidates])
print("top1", max(candidates, key=lambda row: row["score"])["id"])
```

预期输出为 `before-rank ['current']` 和 `top1 current`。执行过程先用可信租户与业务日期过滤，再排序；旧版在 `valid_to` 当天失效，另一租户即使分数为 1 也不进入候选。边界是权限服务不可用时必须失败关闭，不能把 `visible` 改成恒真；用户参数只能缩小可见集合。

### 2.4 更新、删除和无证据都是正常路径

[对应原理 3.4 知识更新要把任意一次读取绑定到一个版本](#34-知识更新要把任意一次读取绑定到一个版本)


索引是原文的派生产物。文档更新时用稳定来源ID识别同一制度，用业务版本区分内容，用索引代次区分构建产物。新代次验证完成后才切换；失败构建不能覆盖可用代次。

删除或撤权后，候选、上下文、引用和缓存都不得继续返回旧内容。缓存键至少包含租户、权限范围、问题、业务日期和知识代次。没有依据、依据冲突或只有过期版本时，明确说明缺口，不调用模型编造答案。

**让索引生命周期支持安全切换：**
- 新代次按不可变集合构建并校验块数、来源与召回，通过发布指针原子切换；全局快照模式下一次查询只读一个快照代次，避免新旧块混排。下面的概念模型按文档维护活动代次，因此不同文档可以处于不同代次。
- 重建失败时保留旧代次供回退，但回退不能恢复已撤权或已删除的内容。
- 删除先撤销在线可见性，再清理物理块、倒排项与向量；缓存按权限范围和代次失效，不能只依赖TTL。
- 后台清理异步时，可见性过滤必须同步生效；缓存删除失败要重试并告警，不能把源文件删除等同于彻底不可见。

#### 案例推进：发布指针必须包含租户

两个租户可以有同名`doc_id`。发布、可见性和删除都以`(tenant_id, doc_id)`为作用域；同代次同内容可幂等重试，同代次不同内容必须冲突。

缓存键也必须显式包含权限与代次。下面只比较键是否变化，不实现缓存存储。

```python
def cache_key(tenant, scopes, question, as_of, generation):
    return tenant, tuple(sorted(scopes)), question, as_of, generation

base = cache_key("a", ["read"], "当前上限", "2026-01-01", "g2")
new_generation = cache_key("a", ["read"], "当前上限", "2026-01-01", "g3")
revoked = cache_key("a", [], "当前上限", "2026-01-01", "g2")
print("generation-changes-key", base != new_generation)
print("permission-changes-key", base != revoked)
```

预期输出为 `generation-changes-key True` 和 `permission-changes-key True`。执行过程把租户、权限范围、问题、业务日期与代次全部放入键；边界是键变化只避免误命中，撤权还必须让在线过滤立即生效，不能等缓存 TTL 到期。

## 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

### 3.1 为什么离线产物要带上查询时才能用的事实

资料导入时可以先规范化、切块和向量化，但查询者身份、业务日期和当前发布版本到查询时才确定。切块若丢掉有效期、来源和租户，线上无法正确过滤和引用。

先验收一份索引的元数据，再用两个日期查询同一问题。只验向量生成成功，无法证明线上可用。

[回看 2.1 RAG分开离线准备与在线查询](#21-rag分开离线准备与在线查询) · [继续 2.2 Embedding与向量库分工不同](#22-embedding与向量库分工不同)

### 3.2 向量模型和索引如何共同决定比较关系

模型将输入变成某个向量空间中的表示，索引负责存放并按指定度量近似查找。新旧模型即使维数相同，也未必共享坐标含义。切换时应一起版本化模型、索引和度量。

拿小样本手算点积或余弦，与精确检索核对近似索引的召回。度量差异、近似参数和业务过滤分别改变哪一级结果。[Embedding 原理](W04-RAG完整实现.md#深入精讲embedding把语义变成向量)

[回看 2.2 Embedding与向量库分工不同](#22-embedding与向量库分工不同) · [继续 2.3 权限与版本先限制候选，再排名](#23-权限与版本先限制候选再排名)

### 3.3 过滤与截断为什么不能交换

三个全局候选按分数为别组 0.99、本组旧版 0.95、本组当前版 0.75。若先取前二再查权限和日期，结果为空。先确定可见集合，当前版反而排第一。算分、数据可见与回答资格是不同谓词。

验证候选和送入模型的上下文都只含允许的资料。没有证据时可明确拒答，还能断言模型调用次数为零。

下方把 top-k 设为 1。先截取则第一项因失效被滤掉，结果为 []。先过滤只剩当前租户的有效项，结果为 ['current']。

```python
# theory-example: P20C
ranked = [
    {"id": "old", "tenant": "a", "current": False},
    {"id": "other", "tenant": "b", "current": True},
    {"id": "irrelevant", "tenant": "a", "current": False},
    {"id": "current", "tenant": "a", "current": True},
]

def eligible(row):
    return row["tenant"] == "a" and row["current"]

after = [row["id"] for row in ranked[:1] if eligible(row)]
before = [row["id"] for row in [row for row in ranked if eligible(row)][:1]]
print("top-k-then-filter", after)
print("filter-then-top-k", before)
```

[回看 2.3 权限与版本先限制候选，再排名](#23-权限与版本先限制候选再排名) · [继续 2.4 更新、删除和无证据都是正常路径](#24-更新删除和无证据都是正常路径)

### 3.4 知识更新要把任意一次读取绑定到一个版本

新索引在后台构建时，当前请求仍读旧代次。准备完成后切换发布指针，新请求再取新代次。读取中途重新取指针可能造成候选在旧索引、正文来自新索引。

用租户与代次标识贯穿搜索和原文打开。删除还要处理缓存与派生字段；模拟切换前后一笔请求分别得到一致的一套证据。

[回看 2.4 更新、删除和无证据都是正常路径](#24-更新删除和无证据都是正常路径) · [第 4 节综合走查](#4-示例与逐步走查)

## 4. 示例与逐步走查

### 4.1 第一步：用手工向量验证先过滤再评分

```python
# book-example: B20
from math import sqrt

def cosine(left, right):
    if len(left) != len(right):
        raise ValueError("vector dimensions differ")
    denominator = sqrt(sum(x*x for x in left))*sqrt(sum(y*y for y in right))
    if not denominator:
        raise ValueError("zero vector")
    return sum(x*y for x,y in zip(left,right))/denominator

rows = [{"id":"A","tenant":"a","vector":[1,0]},
        {"id":"B","tenant":"b","vector":[1,0]}]
visible = [row for row in rows if row["tenant"] == "a"]
ranked = sorted(visible, key=lambda row: cosine([1,0], row["vector"]), reverse=True)
assert [row["id"] for row in ranked] == ["A"]
```

A和B与问题的余弦分数都是1，但B不在当前租户候选内。真实检索还要检查有效期、来源身份和维度；手工向量只解释评分与过滤顺序。`B20` 的预期结果是排序列表仅含 `A`，断言通过且控制台无输出；执行过程先按租户生成 `visible`，再对可见行算余弦并排序。

### 4.2 第二步：用代次和租户作用域发布新制度

```python
# study-example: S20B
rows = []
active = {}

def publish(doc_id, generation, texts, tenant):
    key = (tenant, doc_id)
    draft = [{"doc_id": doc_id, "generation": generation, "tenant": tenant,
              "chunk": i, "text": text} for i, text in enumerate(texts)]
    if not draft or any(not row["text"].strip() for row in draft):
        raise ValueError("无效构建不能发布")
    existing = [row for row in rows if row["tenant"] == tenant
                and row["doc_id"] == doc_id and row["generation"] == generation]
    if existing:
        if [row["text"] for row in existing] != [row["text"] for row in draft]:
            raise ValueError("同代次不同内容必须冲突")
        return "unchanged"
    rows.extend(draft)
    active[key] = generation
    return "published"

def visible(tenant):
    return [row for row in rows if row["tenant"] == tenant
            and active.get((row["tenant"], row["doc_id"])) == row["generation"]]

assert publish("policy", "g1", ["上限30%"], "a") == "published"
assert publish("policy", "g2", ["上限20%"], "a") == "published"
assert [row["text"] for row in visible("a")] == ["上限20%"]
assert publish("policy", "g2", ["上限20%"], "a") == "unchanged"
try:
    publish("policy", "g2", ["上限25%"], "a")
except ValueError:
    pass
else:
    raise AssertionError("同代次不同内容应冲突")
assert publish("same", "g1", ["A租户30%"], "a") == "published"
assert publish("same", "g1", ["B租户50%"], "b") == "published"
assert publish("same", "g2", ["B租户40%"], "b") == "published"
assert [row["text"] for row in visible("a")] == ["上限20%", "A租户30%"]
assert [row["text"] for row in visible("b")] == ["B租户40%"]
try:
    publish("policy", "g3", [""], "a")
except ValueError:
    pass
else:
    raise AssertionError("空块不能发布")
assert [row["text"] for row in visible("a")] == ["上限20%", "A租户30%"]
active.pop(("a", "policy"))
assert [row["text"] for row in visible("a")] == ["A租户30%"]
assert len(rows) == 5
```

这是单进程概念模型，不是数据库并发实现。旧行逻辑隐藏后仍物理存在，真实系统必须让所有在线入口不可见；块数减少时还要删除旧尾块，并使相关缓存失效。业务版本说明制度何时生效，索引代次说明哪次构建正在使用，两者不能混为一个字段。`S20B` 的预期结果是 a 租户可见文本从 30% 切到 20%，同代次同内容返回 `unchanged`，同代次 25% 冲突，b 租户独立切到 40%，空块不发布，删除发布指针后 a 只剩 30%，物理行数仍为 5；断言通过且控制台无输出。

### 把手算向量换成真实 Embedding

**第三步：** 保持第19章来源、租户和日期过滤不变，只替换编码与索引。先用`ollama list`确认本机已有嵌入模型，再设置`EMBED_MODEL`；缺失时脚本应报错，不能把离线基线称为真实向量结果。

```powershell
if ([string]::IsNullOrWhiteSpace($env:EMBED_MODEL)) { throw "未配置EMBED_MODEL，本次没有调用真实Embedding" }
uv run --frozen python -m practice.enterprise_ai.vector_compare --embed-model $env:EMBED_MODEL
```

保存模型标签、语料版本、可见候选和关键词/向量排名。问题与文档用同一编码器，检查向量数量、有限值和非零范数；同维度不代表兼容。未启动服务或未配置模型时，结论写“真实Embedding待验”，不能声称调用成功。

## 5. 动手练习

### 本章累计任务：完成订单政策的授权检索

继续DocPilot契约第7–12步：先按租户与日期过滤，再排名、限制数量、处理空结果和稳定并列。接上真实Embedding做一次同条件对照，保存候选、排名与无证据案例；引用与模型上下文随第23章的answer一起验收。

**未通过时怎样定位：** 先top-k后过滤会让他人资料挤占候选；相似度不证明事实；quote存在不排除旧版或不支持结论。先检查可见集合，再检查召回、排序与生成。

**带到下一步：** 第21章用固定题集比较关键词、向量、融合和重排，判断改动究竟改善哪一层。

## 6. 验收与自测

**验收命令：** 在仓库根目录运行DocPilot契约前12步：第1–6步回归第19章产物，第7–12步检查过滤、排名、limit与独立副本。引用位置与无证据不调用模型属于第13–20步，在第23章验收；本命令不评价真实语义质量。

```powershell
uv run --frozen python -m pytest tests/learner/contract_docpilot.py --learner-module learner_docpilot --through-step 12 -q
```

第13–20步显示deselected，不是通过。该命令不替代第5节的真实Embedding对照记录，也不评价语义质量；未配置模型时只记录离线基线通过。

### 6.1 先预测，再查看参考推导

为什么相似度最高的旧制度不能回答“当前上限”？

<details>
<summary>完成预测后查看解释</summary>

相似度描述表示空间中的接近，不能证明时间适用性或访问权限。先按可信身份和生效日期形成候选，再排名与生成；答案只能引用实际使用的当前版本。

</details>

### 6.2 用操作、预期结果与证据验收

| 操作 | 预期结果 | 证据 |
| --- | --- | --- |
| 放入旧版、另一租户和当前版材料 | 候选只含当前授权版，越权材料不进入上下文 | 可见集合、top-k 与引用 |
| 查询无证据或仅过期版本 | 可见候选为空，不凑满Top-K | 空结果记录；拒答与调用计数在第23章验收 |
| 发布新代次并改变权限；配置真实 Embedding | 新代次可见、缓存键变化；未配置则明确待验 | 代次记录、缓存键与模型标签 |

## 7. 面试问答与迁移

**问：相似度高为什么答案仍可能错？** 旧版、另一租户或条件相反的条款都可能高分。先校验候选资格，再评估相关性与证据支持；提高阈值不能修复授权错误。

**问：换Embedding模型后怎样维护索引？** 建立可识别的新代次，记录模型、维度、归一化与来源版本，回归后切换并准备回退。回退也必须遵守当前撤权与删除。

**问：无证据时为什么不应让模型“尽量回答”？** 没有可见依据时，任何确定答案都缺少来源。应返回证据不足、空引用和待复核状态；精确订单金额仍由确定性计算提供。

## 8. 本章小结与参考

- 离线准备与在线查询分开，切块保留条件并绑定来源定位。
- Embedding负责编码，向量库负责存储与查找，两者都必须记录兼容约定。
- 权限与日期先限制候选，再排名；越权内容不能先进入模型。
- 代次、租户作用域、删除与缓存失效共同保证旧内容不可见。
- 无证据、冲突和过期版本分别反馈，不用流畅回答填补缺口。

句子Embedding、对比学习和训练目标选读[AI基础原理册的Embedding章](W04-RAG完整实现.md#深入精讲embedding把语义变成向量)。下一章用固定题集评价检索改动。

[上一章](进阶19-文档解析、字段抽取与证据定位.md) · [下一章](进阶21-混合检索、重排与RAG评测.md)

</details>
