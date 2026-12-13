---
courseOwned: true
---

# Day77 · 混合检索与重排

<!-- course-reading -->

### 两种检索分数差很多，怎样合并名单？

两位同学给资料排序，一位用百分制，一位用五分制。直接加分，谁说了算？把分数换成名次试试。下面两份名单分别来自关键词检索和向量检索。

```python
from collections import Counter

scores = Counter()
for ranking in [["A", "B", "C"], ["B", "D", "A"]]:
    for rank, doc in enumerate(ranking, 1):
        scores[doc] += 1 / (60 + rank)
print(scores.most_common())
```

这种做法叫倒数排名融合（RRF）。B 得到 `1/62 + 1/61`，A 得到 `1/61 + 1/63`，所以 B 稍高。常数 60 是本例的选择，越大，前后名次带来的单项差距越小。

接下来用更贵的模型逐对阅读问题和候选，重新排列少量结果。先比较正确来源有没有进候选，再比较重排后它离第一名多远。

### 手算一次 A 和 B 的分数

第一份名单里 A 排第一，第二份名单里 A 排第三。B 的两次名次分别为 2 和 1。把公式写开。

| 文档 | 关键词贡献 | 向量贡献 | 合计约为 |
| --- | ---: | ---: | ---: |
| A | 1/61 | 1/63 | 0.03227 |
| B | 1/62 | 1/61 | 0.03252 |
| C | 1/63 | 0 | 0.01587 |
| D | 0 | 1/62 | 0.01613 |

两份名单都给了 B 靠前的位置，最后 B 超过了 A。C 和 D 都只有一路贡献。换成只取每份名单的第一名，A 和 B 就会打平。可见截取多少候选也会影响融合结果。

融合后如果再用一个模型逐条比较问题和候选原文，这一步叫重排。它能改变现有候选的位置，没进候选集合的正确文档则没有机会被排到前面。

### 把检索和重排分别计分

```python
def compare(expected, candidates, reranked):
    if not set(reranked) <= set(candidates):
        raise ValueError("出现候选之外的文档")
    return expected in candidates, expected in reranked[:1]

print(compare("A", ["B", "A"], ["A", "B"]))
print(compare("A", ["B", "C"], ["C", "B"]))
print(compare("A", ["A", "B"], ["B", "A"]))
```

第一行两项都为真，第二行两项都为假，第三行先真后假。第二行要回头检查召回范围、切块或查询表达。第三行的证据已经入围，拿出 A 和 B 的具体段落，检查排序模型更偏好哪一条。只看最终答案，后两次都表现为没选中 A。

### 课后练习

**试一试**　两路都没找到正确条款，重排有用吗？

<details class="course-answer">
<summary>核对思路</summary>

只在现有名单内排序无法增加缺失条款。先查解析、切分、过滤和召回数量，再考虑排序模型。

</details>

**独立练习**

把第二份排名中的 B 换成 E。手算 B 少掉的分数，再与程序排序核对。若名次相同，写下固定的排序规则。

<!-- /course-reading -->

<details class="course-reference">
<summary>项目详解 · 混合检索与重排</summary>

[基础知识讲解](#2-基础知识讲解) · [原理讲解与推导](#3-原理讲解与推导) · [示例与逐步走查](#4-示例与逐步走查) · [动手练习](#5-动手练习) · [面试问答与迁移](#7-面试问答与迁移)

<!-- course-material -->

## 1. 学习目标与前置知识

前置：第20章。能用同一批问题比较关键词检索、向量检索、融合与重排，并把错误定位到具体阶段。

**本章任务卡**

- **接收：** 第20章的受权限过滤候选、索引与模型版本。
- **只新增：** 多路召回、按名次融合、候选重排与逐题指标。
- **交付：** 同一查询的四组结果，以及每题命中、首个相关位置、耗时和费用记录。
- **验收：** 语料、身份、日期、题集和候选预算相同；分母与相关粒度明确；能指出错误发生在召回、排序还是生成。

**承接与本章主线：** 先找正确来源，再调整来源顺序；新增组件必须用同题对照证明收益，并把记录交给第22–23章继续评测。

**本章从这里开始：** 向量检索可能漏掉制度编号，关键词检索可能不理解同义表达。混合方案值得尝试，但不能凭感觉宣布它更好。

## 2. 基础知识讲解

### 2.1 先为不同信号建立基线

[对应原理 3.1 为什么要保留两路原始结果](#31-为什么要保留两路原始结果)


关键词检索依赖词项匹配。BM25同时考虑词频、文档频率与长度归一化：常见词区分力弱，重复词收益逐渐饱和，长文档不会仅因词多而占优。中文检索还要固定实际分词器，不能直接照搬英文空格切分。

稠密向量擅长语义相近表达，但可能忽略精确编号。先用“制度POL-17写了什么”和“付款前最多能先付多少”分别观察两路结果，记录候选数、过滤条件和去重单位。改变候选范围本身就会改变召回，不能把所有变化都归给融合。

BM25可近似看成 `IDF(t) × tf × (k1+1)/(tf+k1×(1-b+b×文档长度/平均长度))`：`tf`是词频，`k1>0`控制重复词收益饱和，`b∈[0,1]`控制长度归一化；`b=0`不惩罚长文，`b=1`使用完整长度比例，IDF还受文档频率与实现平滑方式影响。它是排序公式而非“包含关键词就相关”的规则，词项加权、字段加权和平滑参数应在验证集调，不能只背默认值。
关键词与向量应各自保留过滤后的候选池，再明确并集、去重键与每路深度。设两路候选并集为C，最终Recall@K不会超过对C的召回；扩大池可能提高上限，却增加融合、重排和上下文成本。若标准证据不在C，先检查分词、向量、权限或候选深度，而不是先调RRF。

#### 案例推进：同一问题先看两路遗漏

固定租户、日期与Top-K，导出关键词和向量各自的前五来源。对每题标明“哪一路找到标准证据、哪一路漏掉、是否返回越权或旧版”。这张表是后续所有改进的起点。

### 2.2 RRF只整合排名

[对应原理 3.2 倒数排名怎样把不同尺度放在一起](#32-倒数排名怎样把不同尺度放在一起)


不同检索器的原始分数尺度可能不同，直接相加会偏向某一路。倒数排名融合RRF按 `1/(k+rank)` 累加，rank从1开始；同一路径内的重复来源先去重，避免重复占位。参数k、候选深度和并列规则都属于实验条件，不是固定真理。

`k`越大，前几名与后几名的贡献越接近；`k`越小越强调头部排名，但都可能受并列与池深影响。RRF默认各路等权，既不校准分差，也不知道相关程度；若某一路质量明显更差，可在验证集比较降权、配额或只用单路，不能把换权重误报为调k。
融合只能组合已经召回的候选。两条路径都没找到的证据，不会因为计算了融合分数而出现。

#### 案例推进：手算一次融合

A、B两路结果分别为 `["A","B"]` 与 `["B","C"]`。B获得两次贡献，排第一；A与C各一次，按名次分开。下一步再运行4.1的B21，确认实现与手算一致。

### 2.3 先定义答案与指标分母

[对应原理 3.3 指标怎样从每题标准答案得出](#33-指标怎样从每题标准答案得出)


每题固定允许访问的相关来源、业务日期和版本。按source_id还是chunk评分必须统一；同一来源多个chunk如何去重也要说明。

Recall@K看所需来源找回多少，Precision@K看返回项中相关多少，单题RR是第一个相关位置的倒数，多题RR求平均才是MRR。引用位置正确、引用支持结论、答案事实正确是三件事，不能用一个指标代替。

无答案题没有相关来源召回率的分母，应单列拒答表现，不能记成100%后混入平均分。

多证据或分级相关性可用nDCG@K：先算 `DCG@K=Σ rel_i/log2(i+1)`，再除以同批标注按相关性降序排列得到的理想DCG。`K≥1`，没有相关标注时为N/A；它同时惩罚相关项靠后和非相关项插队，但不能代替Recall。标注集要冻结题目、身份、日期、来源粒度和相关性等级，记录双人分歧与裁决理由；开发集调参后再一次性看保留集，避免反复查看保留集造成隐性过拟合。

```python
from math import log2

def ndcg_at_k(relevances, k):
    if type(k) is not int or k < 1:
        raise ValueError("k必须为正整数")
    if any(type(rel) not in (int, float) or rel < 0 for rel in relevances):
        raise ValueError("相关性等级必须为非负数")
    ranked = relevances[:k]
    ideal = sorted(relevances, reverse=True)[:k]
    dcg = sum(rel / log2(rank + 1) for rank, rel in enumerate(ranked, 1))
    idcg = sum(rel / log2(rank + 1) for rank, rel in enumerate(ideal, 1))
    return None if idcg == 0 else dcg / idcg

assert ndcg_at_k([3, 2, 0], 2) > ndcg_at_k([2, 3, 0], 2)
assert ndcg_at_k([0, 0], 2) is None
```

#### 案例推进：用分母理解指标

```python
# study-example: S21B
relevant = {"A", "B"}
retrieved = ["C", "A", "D"]
recall = len(set(retrieved[:3]) & relevant) / len(relevant)
precision = len(set(retrieved[:3]) & relevant) / 3
first_rank = next((i for i, item in enumerate(retrieved, 1) if item in relevant), None)
reciprocal_rank = 0 if first_rank is None else 1 / first_rank
def reciprocal(labels, ranked):
    first = next((i for i, item in enumerate(ranked, 1) if item in labels), None)
    return 0 if first is None else 1 / first
def mrr(pairs):
    if not pairs:
        raise ValueError("至少需要一道题")
    return sum(reciprocal(labels, ranked) for labels, ranked in pairs) / len(pairs)
assert recall == 0.5 and precision == 1/3 and reciprocal_rank == 0.5
assert mrr([({"A", "B"}, ["C", "A", "D"]), ({"E"}, ["E"])]) == 0.75
```

### 2.4 重排只处理已有候选

[对应原理 3.4 重排为什么只能在已召回的集合里改名次](#34-重排为什么只能在已召回的集合里改名次)


Reranker联合比较问题与候选，能调整顺序，也会增加计算与等待。正确证据若没进入候选，重排无法补回。候选数量、重排模型和总预算应一次只改变一个主要变量。

双塔向量检索分别编码问题与文档，可提前建索引；cross-encoder把问题与每个候选共同编码后打分，交互更强但不能替代大规模召回。它只重排传入的候选，受模型最大长度、截断策略、候选数和批量大小影响；长条款被截掉关键条件时，分数高也不代表证据完整。
逐题错误按解析、过滤、召回、排序、版本和生成分类。先修数量最多且可定位的一类，再跑保留题；少量题适合练习，不能外推成普遍提升。归因记录应包含首个失败阶段、预期与实际候选、标准证据所在位置及证据快照；同一题可有多因，但要固定首个可修复分叉，避免把生成错误记成召回错误。

#### 案例推进：把错误归到首个分叉

标准来源不在索引里，先查解析和权限过滤；在候选却掉出上下文，再查排序与截断；进入上下文仍答错，才检查生成是否误读证据。每一步都保留中间产物，避免直接更换模型。

第 1 条正确资料若只排在召回第 31 名，取 30 条候选的重排器看不到它。先记录召回候选里有没有正确来源，再比较它是否升到最终前 5 名。前一种失败要扩充或改召回，后一种才适合调重排。

### 2.5 用一张运行单验收融合与评测

[对应原理 3.5 运行单怎样控制多变量归因](#35-运行单怎样控制多变量归因)


不要把“融合完成”当成“评测通过”。固定问题“预付款比例上限是多少”，把两路候选、去重后的融合序列、标准来源和K值作为输入，逐阶段留下可比较的输出。

| 阶段 | 输入 | 处理步骤 | 输出 | 失败点与验收 |
| --- | --- | --- | --- | --- |
| 授权召回 | 租户、业务日期、两路原始排名 | 先过滤，再各路去重 | 两路可见候选 | 越权来源为零；过滤前后数量能对上 |
| 融合 | 两路可见排名、k | 按RRF累加，同分按ID | 完整融合序列 | 首项与手算一致；不把原始分数直接相加 |
| 截断 | 融合序列、K | 取前K个唯一来源 | 实际上下文候选 | 标准证据若在K外，归为排序/预算问题 |
| 评分 | 前K、相关集合 | 算Recall、Precision、RR并列出漏项 | 逐题指标与missing | 分母非零；无答案题另列，不能混入 |

下面的探针从已经融合的序列开始，避免重复实现B21。它同时暴露“总分看起来不错，但漏了一条证据”的情况：

```python
import json

def audit_ranking(ranked, relevant, k):
    if not isinstance(ranked, list) or not all(isinstance(item, str) and item for item in ranked):
        raise ValueError("ranked必须是非空来源ID列表")
    if not isinstance(relevant, set) or not relevant or not all(isinstance(item, str) for item in relevant):
        raise ValueError("relevant必须是非空来源ID集合")
    if type(k) is not int or not 1 <= k <= len(ranked):
        raise ValueError("K必须是1到候选数之间的整数")
    top = list(dict.fromkeys(ranked))[:k]
    hits = [item for item in top if item in relevant]
    missing = sorted(relevant - set(top))
    first = next((rank for rank, item in enumerate(top, 1) if item in relevant), None)
    return {"top": top, "hits": hits, "missing": missing,
            "recall": len(hits) / len(relevant), "precision": len(hits) / len(top),
            "reciprocal_rank": 0 if first is None else 1 / first}

result = audit_ranking(["OLD", "P200", "policy-a-current", "S200"],
                       {"P200", "policy-a-current", "S200"}, 3)
assert result["missing"] == ["S200"]
assert result["recall"] == 2 / 3 and result["precision"] == 2 / 3
assert result["reciprocal_rank"] == 1 / 2
print(json.dumps(result, ensure_ascii=False, sort_keys=True))
```

预期输出中`top`为`["OLD","P200","policy-a-current"]`，`missing`为`["S200"]`，Recall与Precision都是`2/3`，RR为`0.5`。`OLD`排第一说明旧版过滤或排序失败；若它已进入授权候选，就不能只调重排模型，先查版本过滤。K小于3时还要重新计算，不能沿用整池的分母。该探针只验证评分，不证明真实检索收益。

**判定对错：** 输出三项指标且列出`missing`才算完整；只报Recall、把无答案题记100%，或拿不同K的分数直接比较，均不通过。

### 2.6 向量索引参数：召回、延迟与内存的三个旋钮

[对应原理 3.6 为什么 ef 换召回有上限](#36-为什么-ef-换召回有上限)


近似最近邻索引用"少看一些候选"换速度，参数决定看多少、图建多密。HNSW 与 ivfflat 的旋钮含义不同，不能互相套用：

| 参数 | 索引 | 作用阶段 | 增大它的效果 | 代价 |
| --- | --- | --- | --- | --- |
| `m` | HNSW | 建索引 | 每个节点保留更多邻居，图更连通 | 内存与建索引时间 |
| `ef_construction` | HNSW | 建索引 | 建图时考察更多候选，边质量更高 | 建索引时间 |
| `ef_search` | HNSW | 查询 | 搜索束宽更大，召回更高 | 查询延迟 |
| `lists` | ivfflat | 建索引 | 聚类中心更多，每桶更小 | 需要更多训练数据 |
| `probes` | ivfflat | 查询 | 扫描更多桶，召回更高 | 查询延迟 |

调参必须用固定题集和暴力检索的标准答案做对照，一次只改一个参数（沿用 3.5 的运行单）。下面的模拟在 60 个点的近邻图上演示束宽效应：`ef` 是搜索时保留的候选束宽，访问节点数近似延迟成本，recall@3 对照暴力真值。这是机制模拟，真实 HNSW 的多层结构与跳数分布不同，但"束宽换召回、图质量定上限"的结论一致。

```python
import random, math
rng = random.Random(7)
pts = [(rng.random(), rng.random()) for _ in range(60)]
def dist(a, b): return math.hypot(a[0]-b[0], a[1]-b[1])
neighbors = []
for i, p in enumerate(pts):
    order = sorted((j for j in range(len(pts)) if j != i), key=lambda j: dist(p, pts[j]))
    neighbors.append(order[:4])
query = (0.5, 0.5)
truth = sorted(range(len(pts)), key=lambda j: dist(query, pts[j]))[:3]
def beam_search(ef):
    entry = 0
    candidates = [entry]
    best = [entry]
    visited = {entry}
    while candidates:
        c = min(candidates, key=lambda j: dist(query, pts[j]))
        candidates.remove(c)
        if len(best) >= ef and dist(query, pts[c]) > dist(query, pts[max(best, key=lambda j: dist(query, pts[j]))]):
            break
        for n in neighbors[c]:
            if n in visited: continue
            visited.add(n)
            if len(best) < ef or dist(query, pts[n]) < dist(query, pts[max(best, key=lambda j: dist(query, pts[j]))]):
                candidates.append(n)
                best.append(n)
                if len(best) > ef:
                    best.remove(max(best, key=lambda j: dist(query, pts[j])))
    top = sorted(best, key=lambda j: dist(query, pts[j]))[:3]
    return len(visited), len(set(top) & set(truth)) / 3
rows = [beam_search(ef) for ef in (1, 4, 16)]
assert rows[0][0] <= rows[1][0] <= rows[2][0]
assert rows[0][1] <= rows[1][1] <= rows[2][1]
for ef, (visits, recall) in zip((1, 4, 16), rows):
    print(f"ef={ef} 访问节点={visits} recall@3={recall:.2f}")
```

```text
ef=1 访问节点=11 recall@3=0.33
ef=4 访问节点=11 recall@3=0.67
ef=16 访问节点=20 recall@3=0.67
```

**判定对错：** 注意 ef 从 4 增到 16，访问成本几乎翻倍而召回停在 0.67——第三条真值邻居在这张图里从入口不可达。这说明继续加大 `ef_search` 已无收益，应回头改建索引参数（`m`、`ef_construction`）或换索引，而不是无限加查询预算。

## 3. 原理讲解与推导
按第 2 节的顺序解释每个知识点。可以读完一个基础小节，顺着小节下方的链接来这里推导，再返回下一项。

### 3.1 为什么要保留两路原始结果

关键词擅长编号和固定用语，向量适合语义近似。对同一道题分别记录候选和名次，才能知道互补发生在哪道题。只保存融合结果，会看不出某条证据是否本来在某一路就排很前。

让两个输入只变化编号或改写措辞，比较命中来源与时间，再决定是否值得增加一路召回。

[回看 2.1 先为不同信号建立基线](#21-先为不同信号建立基线) · [继续 2.2 RRF只整合排名](#22-rrf只整合排名)

### 3.2 倒数排名怎样把不同尺度放在一起

RRF 用 1/(k+rank) 把每个列表的名次转换为权重并加总，两个原始分值无需直接比较。设 k=60，甲只在一路排第一得 1/61，乙两路都排第二得 2/62，所以乙在融合中更靠前。

若正确来源入围前已在两路被截掉，它的分数为零。改变候选深度与改变 k 应各自对照，避免把两项变化归成一项收益。

[回看 2.2 RRF只整合排名](#22-rrf只整合排名) · [继续 2.3 先定义答案与指标分母](#23-先定义答案与指标分母)

### 3.3 指标怎样从每题标准答案得出

若某题有两条必要来源，前 k 命中一条，召回率为 1/2。首个相关来源排第 3，倒数排名为 1/3，但它没有说明第二条证据是否缺失。选择哪个指标应按是否需要多条证据。

无依据题与没有预期标签的题含义不同。前者用于评拒答，后者需要补标注；直接混入召回平均会改变分母。

[回看 2.3 先定义答案与指标分母](#23-先定义答案与指标分母) · [继续 2.4 重排只处理已有候选](#24-重排只处理已有候选)

### 3.4 重排为什么只能在已召回的集合里改名次

正解在关键词排第 4、向量排第 2。两路各只保留第一条时，重排器从没看到正解。若把召回扩大到 4，才有机会判断重排规则是否能把它送到前面。

分别保存过滤后集合、两路候选、重排后与最终上下文。看到正解从哪一级消失，再选择扩召回、改排序或调上下文预算。

[回看 2.4 重排只处理已有候选](#24-重排只处理已有候选) · [继续 2.5 用一张运行单验收融合与评测](#25-用一张运行单验收融合与评测)

### 3.5 运行单怎样控制多变量归因

一轮固定语料、题集、权限、展示条数，只改召回或排序其中一项，同时记录耗时与逐题差异。若新方案展示数更多，召回自然可能涨；用户要翻阅的负担也变了。

先比较在相同展示预算下修好了哪些题，再单独评估多展示的取舍，避免平均值掩盖某一类问题退步。

[回看 2.5 用一张运行单验收融合与评测](#25-用一张运行单验收融合与评测) · [第 4 节综合走查](#4-示例与逐步走查)

### 3.6 为什么 ef 换召回有上限

贪心搜索每步只走向离查询更近的邻居，可能停在局部最优：真值邻居在图上存在，但从入口出发没有一条"逐步变近"的路径通向它。束宽 `ef` 的作用是同时保留多个搜索前沿，降低被单个局部最优困住的概率——所以增大 ef 通常提高召回，但代价是访问更多节点（延迟）。

上限由图本身决定：`m` 太小或 `ef_construction` 太低时，关键边在建索引阶段就没建立，查询时无论束宽多大都走不到被孤立的区域。2.6 的实验里 ef=16 召回停在 0.67 正是这种情形。由此得到调参顺序：先用固定题集确认召回缺口，再区分"查询预算不足"（加 ef_search/probes 有效）与"图质量不足"（必须重建索引），两类失败的修复手段不可互换。

ivfflat 的对应逻辑是桶划分：`lists` 决定空间切分的粒度，`probes` 决定查询扫几个桶；真值落在未扫描的桶里时，加 probes 有效，但桶划分本身不合理（数据分布偏斜）时同样需要重建。内存、建索引时间、查询延迟、召回四者构成预算约束，运行单（3.5）保证每次只动一个变量。

[回看 2.6 向量索引参数：召回、延迟与内存的三个旋钮](#26-向量索引参数召回延迟与内存的三个旋钮) · [第 4 节综合走查](#4-示例与逐步走查)

## 4. 示例与逐步走查

### 4.1 同一查询：先融合，再逐题评测

对“付款前最多能先付多少”固定同一语料、租户与日期。先记录关键词和向量候选，再用下面的RRF融合；重排版只改变候选顺序，不改变授权范围。

```python
# book-example: B21
def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for position, source_id in enumerate(dict.fromkeys(ranking), 1):
            scores[source_id] = scores.get(source_id, 0) + 1/(k+position)
    return sorted(scores, key=lambda sid: (-scores[sid], sid))
assert rrf([["A","B"],["B","C"]])[0] == "B"
```

### 4.2 同一查询：判断收益来自哪一步

| 版本 | 记录 | 要回答的问题 |
| --- | --- | --- |
| 关键词 | 前K来源、Recall、RR | 精确词项是否足够 |
| 向量 | 前K来源、Recall、RR | 同义表达是否改善召回 |
| 融合 | 各路候选与融合结果 | 是否找回单路漏掉的证据 |
| 融合加重排 | 重排前后顺序、耗时与费用 | 正确证据是否已召回，只改善顺序 |

对每题同时检查引用是否支持结论。若质量提高但延迟或费用超过预算，仍可选择简单基线。返回全部来源也可能得到高Recall，却不证明排序有用。

### 把手算向量换成真实 embedding

先运行[离线对照](../09-综合实战-毕业项目/项目-评测与故障演练.md#先跑一个离线对照)，再按本机已安装模型运行 `uv run --frozen python -m practice.enterprise_ai.vector_compare --embed-model 模型标签`；增加 `--rerank-model 聊天模型标签` 可对照重排。最后用 `--split holdout` 检查保留题。记录模型标签、语料版本与候选预算，不能把进程内复用向量的耗时当作单次线上延迟。

## 5. 动手练习

### 本章累计任务：按题定位检索失败

选择同一查询，导出四组候选与标准来源，手算Recall和倒数排名。只改变一种召回或排序策略，保存每题变化，并说明错误位于过滤、召回、排序还是生成。

**未通过时怎样定位：** 重排找不回候选外来源；返回全部来源也能得到高召回；不同分母或粒度的分数不能直接比较。

**带到下一步：** 第22章把引用、事实、拒答、注入与成本纳入同一回归。

## 6. 验收与自测

**验收命令与产物：** 运行4.1代码块，确认融合首项为B；运行2.5探针，确认`missing=["S200"]`、Recall与Precision为`2/3`、RR为`0.5`。交付一张逐题表，包含四组前K、相关来源集合、Recall、RR、耗时和费用。至少检查一道无答案题与一道越权题，且它们不进入有答案题的召回分母。

**判定对错：** 两个探针输出一致且逐题表能定位漏项才通过；只给平均分、隐藏失败题或混用K与分母不通过。

<details>
<summary>完成预测后查看解释</summary>

如果某文档的十个相似块占满Top-K，文档级命中是否说明证据完整？不一定。重复块可能掩盖另一份必需证据，应固定去重粒度并检查多证据覆盖。

</details>

## 7. 面试问答与迁移

**问：Recall高而答案差，可能是什么原因？** 命中正确文件不等于取到正确条款，也不证明模型按证据作答。继续检查版本、候选截断、引用位置、语义支持与生成忠实性。

**问：Rerank能修复什么？** 只能在已召回候选中调整顺序。先提高候选覆盖，再比较重排的质量、延迟与成本；不能把漏召回问题交给重排。

**换条件自测：** 一题需要两条证据却只命中一条，按“命中任一来源”的成功率可为1，按来源Recall只有1/2。再用无答案题验证分母没有混用。

## 8. 本章小结与参考

- 固定题集、身份、日期、语料版本和候选预算，再比较检索组件。
- RRF整合排名，不直接比较原始分数；重复项先去重。
- 重排只调整已有候选，不能恢复上游漏召回。
- 逐题记录质量与代价，按错误首次发生的位置决定改进。

第20章提供可过滤候选，本章增加融合、重排与分阶段指标；第22章继续检查引用、事实、注入和成本。

官方参考：[Hybrid Queries](https://qdrant.tech/documentation/concepts/hybrid-queries/)。动态框架版本以实际锁文件为准。

[上一章](进阶20-RAG、Embedding、向量库与权限过滤.md) · [下一章](进阶22-AI评测、提示注入、追踪与成本.md)

</details>
