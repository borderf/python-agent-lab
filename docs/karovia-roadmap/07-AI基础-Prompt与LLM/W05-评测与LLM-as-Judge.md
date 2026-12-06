# W05 · 评测与 LLM-as-Judge

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W05-%E8%AF%84%E6%B5%8B%E4%B8%8ELLM-as-Judge.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 没有评测，你**改了 prompt 不知道是变好还是变坏**，调了 RAG 不知道命中率涨了还是跌了。这是产品化与玩具的分水岭。

---

## 0. 一句话警告

> "**It's not done until it's measured.**" — 你看 demo 觉得好，到生产 100 个用户里 30 个翻车，你都没法定位是哪轮改坏的。

---

<!-- course-supplement: 0. 一句话警告 -->
### 本节原理 0

**评测分数只有在样本、标准与运行条件明确时才有解释。** 固定题集上的改善证明系统在这批输入上发生变化，不能直接推广到所有用户和未来资料。模型、提示、数据与评分器都应记录版本，失败结果也应保留。

例如总体正确率提高，但越权题从全拒绝变成偶尔泄露，不能用平均分抵消这个关键回归。先设定任务成功条件及不能突破的护栏，再比较一般收益、延迟和成本。

上线判断还需知道真实任务分布与严重失败代价。离线分数是证据的一部分，配合受控试用与持续回归，才形成可复审的决策；一次通过不构成永久保证。


<!-- /course-supplement -->

## 1. 评测三难

任何评测都要在三角里取舍：

```
        覆盖（cover all cases）
           /\
          /  \
         /    \
        /      \
   客观 ────── 成本
```

- **想全覆盖** → 数据集巨大 → 贵
- **想客观** → 自动指标 → 但语义指标差
- **想便宜** → 样本少 → 不全

实践方案：**人工小样本 + 自动指标 + LLM-judge** 三层。

---

<!-- course-supplement: 1. 评测三难 -->
### 本节原理 1

**开放任务评测同时面对答案多样性、标签不确定性和输入分布变化。** 同一结论可以有多种正确措辞，逐字匹配会错判；人工对“足够完整”的理解也可能不同，需要把标准细分到可观察条件。

可以分别评结构合法、关键事实、引用支持、合理拒答和动作效果。若把它们混成一个分数，就可能无法区分格式错与事实错，也不知道修哪个阶段最有效。标注规则应有正反例与争议处理。

资料和用户任务变化还会使旧题集代表性下降。定期补入实际失败，但保留稳定回归集，并将新分布上的结果单独报告，避免题目换了以后仍把两个总分当成同一测量。


<!-- /course-supplement -->

## 2. 离线 vs 在线

| | 离线 | 在线 |
|---|---|---|
| 时机 | 上线前 | 上线后 |
| 数据 | 固定 eval set | 真实流量 |
| 指标 | 准确率/Pass@k | 用户 👍👎、停留 |
| 工具 | Promptfoo / Ragas | LangSmith / Helicone / 自建 |

二者都要做，**先离线把 prompt 钉住，再上线收真实信号反哺**。

---

<!-- course-supplement: 2. 离线 vs 在线 -->
### 本节原理 2

**离线评测强调可重复对照，在线评测强调真实使用中的任务结果。** 离线固定资料、问题与配置，便于比较一个因素的变化；线上输入更接近实际，却同时受用户熟练度、时段、材料规模和系统负载影响。

两者可以形成闭环：离线先阻止已知回归，小范围试用观察任务完成和复核工时，再把新的失败脱敏后回补题集。线上成功不能只看回答被点击或复制，还应观察用户是否真正完成目标。

发布前定义可接受阈值与观察窗口，避免看见一个有利数字就停止实验。对于高代价错误，即使数量少也应单独记录，不能完全交给总体均值表达。


<!-- /course-supplement -->

## 3. 评测数据集构建

### 3.1 黄金法则：手工编 30-50 个真实任务

**别用模型生成 eval**（你在用模型考自己）。

每条至少包含：

```yaml
- id: q01
  input: "公司年假怎么算？"
  category: 政策类
  expected_keywords: ["工龄", "10天", "15天"]
  expected_doc_id: "员工手册-3.2"
  difficulty: easy
  notes: "新员工最常问"
```

### 3.2 必须包含的边缘 case

- **超长输入**（>10K token）
- **中英混排**
- **歧义问题**（"老王是谁"，多个老王）
- **应该拒答**的问题（敏感、超域）
- **多步推理**
- **故意错误前提**（"如何治愈感冒？" — 应说"无法治愈，只能缓解"）

### 3.3 ground truth 怎么来

- 文档类：人工标"答案应来自 doc X 第 Y 页"
- 数学类：直接写答案
- 主观类：写一份**参考答案 + 评分 rubric**

---

<!-- course-supplement: 3. 评测数据集构建 -->
### 本节原理 3

**题集要先定义测量单位和分层，再收集题目。** 对制度问答，可按正常、旧版、边界日、越权、无证据和依赖失败分组；每题记录来源、适用范围、必要证据及正确结局，不能只写一段参考答案。

开发集用于调提示和策略，保留集用于阶段性判断。若同一原文生成的近似改写分别进入两边，仍可能造成泄漏；切分需要考虑来源、模板和业务对象，而不只是随机打散问题文本。

难度和实际频率也要分别理解：为了验证边界故意提高难题比例有价值，但不能把这批题的准确率直接当作真实用户平均表现。报告中说明抽样与权重，才知道分数代表谁。


<!-- /course-supplement -->

## 4. 自动指标（便宜但局限）

### 4.1 字符串匹配

```python
def contains(answer, keywords):
    return all(k in answer for k in keywords)
```

够用在"必须包含某关键词"场景。

### 4.2 正则

```python
import re
def has_phone(ans):
    return bool(re.search(r"1[3-9]\d{9}", ans))
```

### 4.3 数值比较

```python
def near(actual, expected, tol=0.05):
    return abs(actual - expected) / abs(expected) < tol
```

### 4.4 JSON Schema 校验

```python
from jsonschema import validate
validate(instance=json.loads(out), schema=expected_schema)
```

### 4.5 BLEU / ROUGE 局限

适合机器翻译/摘要的**词重叠**度，**完全不能反映语义**。"今天天气好"和"今日气候不错"BLEU 极低但语义同。**别拿 BLEU 当主指标**。

---

<!-- course-supplement: 4. 自动指标（便宜但局限） -->
### 本节原理 4

**指标的分子、分母和聚合方式决定它回答的问题。** 对每题的相关来源集合 `R` 与前 k 个候选 `C`，召回为 `|R∩C|/|R|`，精确率为 `|R∩C|/|C|`；无相关来源题需要另定规则，不能直接除以零。

甲题一条相关且命中，乙题四条只命中一条，逐题平均召回为 `(1+1/4)/2 = 62.5%`；合并来源后为 `2/5 = 40%`。前者每题同权，后者每条来源同权，没有脱离任务的唯一正确聚合。

MRR 关注首个相关结果的倒数名次，并不衡量所有必要证据是否齐全。文本相似指标也不等于事实支持。使用任何总分前，先用两三道手算题核对定义，再看它能否发现你关心的真实失败。

#### 两种召回平均的差异如何产生

```python
cases = [(1, 1), (1, 4)]  # (retrieved relevant, total relevant)
macro = sum(hit / total for hit, total in cases) / len(cases)
micro = sum(hit for hit, _ in cases) / sum(total for _, total in cases)
assert macro == 0.625
assert micro == 0.4
print(macro, micro)
```

输出 `0.625 0.4`。逐题平均把每道问题权重设为相同，合并计数让需要更多来源的题占更大权重。若真实任务必须同时找齐四条依据，第二题仅召回一条还应记为任务不完整。指标选择应先写清用户需要独立完成什么，再选相应的分母和通过门槛。


### 深入精讲：评测与面试：怎样证明有效

<!-- lesson-begin: ai-foundations-08 -->

#### AI08 · 1. 学习目标与前置知识

能为实际任务选指标，用固定问题比较前后版本，并保留一批不参与调参的题检查是否真的改善。会检查模型评分器的偏差，再把项目证据组织成有定义、原理、例子和限制的面试回答。前置：第1–7章。

**本章从这里开始：** 新模型在演示里“明显更好”，上线后用户投诉更多。是模型变差，还是评测题泄漏、指标选错、只看平均分、没看失败类型？

#### AI08 · 2. 基础知识讲解

##### AI08 · 2.1 困惑度（perplexity）

先把一段已知文本交给模型，看它给每个真实的下一个token分配了多少概率。如果它经常把真实token排得更可能，语言建模损失通常更低。困惑度（Perplexity）是从这种损失换算出的指标，公式如下；它检查的是文本预测，不是直接给业务答案打分：

```text
loss = -1/N * Σ_i log P(token_i | context)
perplexity = exp(loss)
```

三个真实 token 的概率为 0.9、0.5、0.1 时，`loss=-(ln0.9+ln0.5+ln0.1)/3≈1.034`，困惑度 `exp(1.034)≈2.81`。预期困惑度不小于 1；它的直觉是“平均每个位置约在 2.81 个候选间犹豫”，不是“答对 1/2.81”。

困惑度衡量“模型对这段文本有多惊讶”，适合比较同一 tokenizer/数据/口径下的语言建模；不能直接当业务正确率，也不能跨 tokenizer 随便比。

##### AI08 · 2.2 任务指标

| 任务 | 指标 | 注意 |
| --- | --- | --- |
| 分类 | accuracy/precision/recall/F1 | 类别不平衡看每类 |
| 抽取 | exact match/F1 | 字段粒度、规范化 |
| 生成 | 人工评分/LLM judge/通过率 | 评分标准、偏差 |
| 检索 | Recall@k/MRR/nDCG | 分母、相关性标注 |
| RAG 忠实性 | citation support/faithfulness | 引用是否支持结论 |
| 拒答 | 正确拒答率/误拒率 | 不能只看覆盖率 |

指标要写：分子、分母、样本来源、标注规则、置信区间。以 100 条分类样本为例：真实正类 10 条，模型预测正类 20 条，其中 8 条正确，则 TP=8、FP=12、FN=2、TN=78。准确率 `(8+78)/100=86%`，精确率 `8/20=40%`，召回率 `8/10=80%`，F1 `2×0.4×0.8/(0.4+0.8)≈0.533`。全部预测为负也能得到 90% 准确率，却没有任何正类召回，所以类别不平衡不能只看 accuracy。平均值会掩盖长尾/高危错误。

##### AI08 · 2.3 检索指标

- **Recall@k**：相关文档有多少进了前 k；
- **RR（reciprocal rank）**：单道题第一个相关结果的排名倒数；
- **MRR（mean reciprocal rank）**：多道题 RR 的平均；
- **nDCG**：考虑排序位置和相关性等级。

Recall 高但答案差，可能是排序/上下文/生成问题；Recall 低时，如果答案必须有检索依据，证据缺失会构成瓶颈，但模型仍可能凭参数知识“答对”，只是缺乏可靠依据。先固定 k 和相关性标注，再比较。

把公式写成数字：某题相关文档为 `{d1,d3}`，前 3 个召回为 `[d1,d2,d3]`，Recall@3=`2/2=1`；前 1 个只召回 d1，Recall@1=`1/2=0.5`。若列表是 `[d2,d1,d3]`，第一个相关结果在第 2 位，单题 RR=`1/2=0.5`。两题 RR 分别为 1 和 0.5，MRR=`(1+0.5)/2=0.75`。边界：没有相关标注时 Recall 的分母为 0，应报告“不适用/待复核”，不能硬算成 1。

##### AI08 · 2.4 忠实性与引用

“引用存在”不等于“支持结论”。检查：

- 引用文本是否包含结论所需信息；
- 是否断章取义/旧版本/越权来源；
- 多个引用是否互相冲突；
- 回答是否超出引用范围。

可用人工标注、规则检查（引文子串/来源 ID）、LLM judge 辅助，但不能把 judge 当唯一真相。

10 条回答中 8 条结论被引用支持，引用支持率为 `8/10=80%`；其中 1 条虽引用存在但使用旧版，仍应判失败。若把“citation 字段非空”当分子，会得到虚高的 100%。因此分子必须定义为“通过来源、版本和 claim 支持的条数”，分母是全部应引用回答，规则在评测前冻结。

##### AI08 · 2.5 LLM-as-judge 的偏差

- 位置偏差：偏好第一个/最后一个；
- 长度/格式偏差：更长、更 Markdown 的回答分高；
- 同源偏好：偏爱同家族模型；
- 提示敏感：评分标准措辞改变结果；
- 不稳定：同答案多次评分波动。

先请人给一小批题写清评分标准，再比较模型评委的结果是否一致。还可以交换两个答案的呈现顺序、比较多个评委，并统计与人工判断的差异。例如 25 题中评委与人工一致 18 题，一致率 `18/25=72%`；交换 A/B 后 6 题评分改变，就说明位置或稳定性需要进一步排查。这里的rubric就是具体评分规则，例如“事实正确、引用支持、没有遗漏关键限制”分别怎样判；关键决定仍需人工核对。

检验评审模型是否偏好位置，可把两份答案的展示顺序颠倒后再评分，并随机化样本的顺序。若胜负经常跟着展示位置变化，保存人工复核意见，暂缓把分数用作发布门槛。引用是否可定位可由程序检查，内容是否支持结论再交给相应评审。

##### AI08 · 2.6 数据泄漏与污染

训练数据可能包含评测题/答案；公开基准可能被刷。要保留**未参与调参的留出集**，检查近重复，记录数据来源和版本；上线后用真实流量做 shadow/A/B。

100 道题可分成 60 道开发、20 道验证、20 道留出，三者 ID 不重叠；开发集改提示，验证集选方案，留出集只在方案冻结后跑一次。若同一题换个标点又留在两边，近重复泄漏仍会发生。边界：留出集跑过多次后也会间接参与选择，应限制查看次数并版本化。

##### AI08 · 2.7 实验设计

固定：模型版本、提示、工具、数据、参数、评测脚本；只改一个变量；同时看质量、延迟、成本、失败类型；给置信区间/样本量；预设采用/回退条件。

例如升级检索器，固定问题集、embedding、top-k=5、生成模型和提示，只换召回实现。采用条件可写为：Recall@3 不低于 0.80、引用支持率不低于 0.90、P95 延迟不增加 10%、越权召回为 0；任一高危条件失败就回退。样本仅 20 题时，0.80 到 0.85 可能只是 1 题差异，应同时报告题数和逐题结果。

#### AI08 · 3. 原理讲解与推导

##### AI08 · 3.1 指标是“对任务的近似”

没有任何单一指标等于“好用”。分类看错误类型，生成看事实/忠实/有用，系统看端到端任务完成。指标要能驱动决策：低于阈值回退，某类错误上升阻止发布。

##### AI08 · 3.2 离线与在线

离线固定集可复现、便宜，但可能不代表真实分布；在线 A/B 真实，但成本/风险高。先离线筛，再小流量在线验证；上线保留回滚。

##### AI08 · 3.3 面试答题结构

```text
定义：这个东西是什么
机制：它怎样工作/为什么有效
例子：一个小数字/项目例子
边界：什么时候失效
验证：用什么指标/实验证明
```

只背定义会在“为什么”“失败怎么办”追问中暴露；准备一个自己项目的失败案例。

##### AI08 · 为什么平均召回率要写明算法

甲题有 1 条相关来源且命中，乙题有 4 条且命中 1 条。先算每题再平均是 (1 + 1/4) / 2 = 62.5%，合并来源后是 2/5 = 40%。前者让每个问题权重相同，后者让每条相关来源权重相同。改版本前先确定产品想保护哪种任务。

#### AI08 · 4. 示例与逐步走查

```python
# runnable
import math

def recall_at_k(relevant, retrieved, k):
    if not relevant:
        raise ValueError("relevant 不能为空")
    hits = len(set(relevant) & set(retrieved[:k]))
    return hits / len(relevant)

def reciprocal_rank(relevant, retrieved):
    for index, item in enumerate(retrieved, 1):
        if item in relevant:
            return 1 / index
    return 0.0

def mrr(relevant_sets, retrieved_lists):
    if len(relevant_sets) != len(retrieved_lists) or not relevant_sets:
        raise ValueError("每题都要有标注与结果")
    return sum(
        reciprocal_rank(relevant, retrieved)
        for relevant, retrieved in zip(relevant_sets, retrieved_lists)
    ) / len(relevant_sets)

queries = [
    ({"d1", "d3"}, ["d1", "d2", "d3"]),  # RR = 1
    ({"d2"}, ["d1", "d2"]),              # RR = 1/2
]
rr_scores = [reciprocal_rank(relevant, retrieved) for relevant, retrieved in queries]
mean_rr = mrr([item[0] for item in queries], [item[1] for item in queries])
token_probabilities = [0.9, 0.5, 0.1]
perplexity = math.exp(sum(-math.log(p) for p in token_probabilities) / len(token_probabilities))
evidence = "预付款上限为20%。"
answers = ["20%", "30%"]
support = [answer in evidence for answer in answers]
citation_support_rate = sum(support) / len(support)
reordered_retrieved = ["d1", "d3", "d2"]
reordered_rr = reciprocal_rank(queries[1][0], reordered_retrieved)
reordered_mrr = mrr([queries[0][0], queries[1][0]], [queries[0][1], reordered_retrieved])
print("输入:", {"queries": [{"relevant": sorted(relevant), "retrieved": retrieved}
                             for relevant, retrieved in queries],
                "token_probabilities": token_probabilities, "evidence": evidence, "answers": answers})
print("中间结果:", {"rr_scores": rr_scores, "mean_rr": mean_rr, "support": support,
                    "d2_to_third": {"retrieved": reordered_retrieved, "rr": reordered_rr,
                                    "MRR": reordered_mrr}})
print("输出:", {"recall@3": recall_at_k({"d1", "d3"}, queries[0][1], 3), "MRR": mean_rr,
                "perplexity": perplexity, "accuracy_if_all_negative": 0.90})
print("反例:", "Recall@3=1 且答案30%，证据却写20%：召回高不等于回答正确")
print("指标:", {"recall@3": 1.0, "MRR": mean_rr, "citation_support_rate": citation_support_rate,
                "d2_to_third": {"recall@3": recall_at_k({"d2"}, reordered_retrieved, 3),
                                "RR": reordered_rr, "MRR": reordered_mrr}})
assert recall_at_k({"d1", "d3"}, ["d1", "d2", "d3"], 3) == 1.0
assert reciprocal_rank({"d1", "d3"}, ["d2", "d1", "d3"]) == 0.5
assert mrr([item[0] for item in queries], [item[1] for item in queries]) == 0.75
assert recall_at_k({"d2"}, reordered_retrieved, 3) == 1.0
assert reordered_rr == 1 / 3 and abs(reordered_mrr - 2 / 3) < 1e-12
assert abs(perplexity - 2.8114422176724974) < 1e-12
assert support == [True, False] and citation_support_rate == 0.5
```

逐步解释：

1. Recall 只看“有没有进前 k”，不看顺序；
2. `reciprocal_rank` 是**一道题**的 RR；
3. `mrr` 对多道题取平均；单题值不能叫 MRR；
4. 两者都不能说明生成答案是否忠实；指标要配合逐题失败分析。
5. 把第二题的 d2 从第2降到第3，Recall@3仍为1，但该题RR变为1/3，两题MRR由0.75变为2/3；若仍答30%，引用支持检查为False。

仓库的 `practice/enterprise_ai/retrieval_baseline.py` 已按逐题计算 `recall_scores` / `reciprocal_ranks` 再取平均，可用它核对同一个口径。

#### AI08 · 5. 练习

##### AI08 · 练习一：跟写

给 10 个问题标注相关文档，计算 Recall@3 与 MRR；至少找两个“Recall 高但答案差”的例子。完成标准：逐题记录相关集合、前 k ID、Recall 与 RR，再平均；两个失败例子分别指向排序/上下文和生成/忠实性。

##### AI08 · 练习二：改造

为 LLM judge 写一个 rubric：事实性、引用支持、完整性、拒绝不当；交换 A/B 顺序，比较评分是否稳定。完成标准：每维有 0/1/2 分定义和反例；报告顺序翻转前后改变评分的题数及人工一致率。

##### AI08 · 练习三：独立

设计一次模型升级实验：固定集、留出集、在线 shadow、采用/回退条件；列出质量、延迟、成本、失败类型四类证据。完成标准：只改模型版本，其他条件固定；采用条件同时包含质量阈值与高危错误不增加，回退条件在实验前写好。

#### AI08 · 6. 验收与自测

**行为验收：** 能算 Recall@k/MRR；能解释困惑度边界；能设计固定集/留出集；能说出 judge 的至少三种偏差。

**原理验收：** 能说明指标的分母/偏差；能区分离线/在线；能用五段式回答一个 AI 面试题。

**操作：** 运行两题检索指标，再把第二题相关项 d2 从第2降到第3位（`["d1","d3","d2"]`），并把该题答案改成30%。**预期：** 原 MRR 0.75；d2 降序后 Recall@3 仍为1、RR 变为1/3、两题 MRR 为2/3；答30%时引用支持为False。**证据：** 保留相关集合、排序列表、RR 分项、困惑度和逐题失败；没有分母与标注规则的指标数字不验收。

##### AI08 · 6.1 先预测，再查看解释

新模型平均分提高 2%，能否直接上线？

<details>
<summary>完成预测后查看解释</summary>

不能。要看样本量/置信区间、是否同一测试集、是否数据泄漏、关键失败类型是否增加、延迟/成本、线上分布是否一致。平均分提高可能伴随高危错误或长尾退化，需预设采用/回退条件。

</details>

#### AI08 · 7. 面试问答与参考回答

**问：困惑度和业务准确率有什么区别？**

困惑度衡量语言模型对 token 的预测概率，适合同口径语言建模比较；业务准确率要按任务/标注/用户目标定义，两者不能互相替代。

**问：Recall@k 高为什么答案还差？**

召回只说明相关文档进了前 k；排序、上下文选择、生成忠实性、引用和权限仍可能错。要分层评测，不要只看一个指标。

**问：LLM-as-judge 能替代人工吗？**

不能完全替代。它有位置/长度/同源/提示偏差和不稳定性；适合大规模初筛，关键决策要人工校准/抽检，并报告一致性。

#### AI08 · 8. 本章小结与参考

##### AI08 · 8.1 一页知识地图

**本章主问题：** 新模型演示里“明显更好”、上线后投诉更多，怎样用指标证明它到底变没变好？

**一条主线：**

```text
业务问题 → 选指标（困惑度/任务/检索/忠实性）→ 固定集+留出集 → 对照实验 → 采用或回退
```

**三个关键词：** 指标口径、留出集、LLM-as-judge——口径决定数字的含义，留出集防泄漏，judge 只适合初筛、必须校准。

**最容易错：**

- 拿困惑度或单一平均分当业务正确率，忽略高危错误和长尾；
- 用调参用过的题当测试集，或忽略训练数据污染；
- 把 LLM-as-judge 当唯一真相，不交换顺序、不给 rubric、不看一致性；
- 只跑离线固定集就上线，没有小流量在线验证和回退条件。

**与前后章：** 上一章给出 RAG 的分层修法，本章回答“修完怎样证明有效”；下一章把八章机制和指标压进同一个订单问答案例走一遍。

**学完应能：**

- 为分类/抽取/生成/检索/RAG 各选一个指标，写清分子分母；
- 手算 Recall@k、单题 RR 与多题 MRR，说明三者差别；
- 说出 judge 至少三种偏差和对应的校准手段；
- 设计一次模型升级实验：固定集、留出集、在线 shadow、采用/回退条件。

##### AI08 · 8.2 参考与后续学习

配套检查：[`tests/test_ai_foundations.py`](../../../tests/test_ai_foundations.py) 覆盖 softmax/温度、余弦维度边界、注意力掩码、LoRA 参数量、Recall/RR/MRR；[`tests/test_ai_foundations_examples.py`](../../../tests/test_ai_foundations_examples.py) 直接执行正文标记为 `# runnable` 的代码块。它们验证数值与示例一致性，不替代真实模型/检索评测。

参考：[HELM](https://arxiv.org/abs/2211.09110)、[Judging LLM-as-a-Judge](https://arxiv.org/abs/2306.05685)、[RAGAS](https://arxiv.org/abs/2309.15217)。

<!-- lesson-end -->
<!-- /course-supplement -->

## 5. LLM-as-a-Judge（核心武器）

### 5.1 直接打分（reference-free）

```
你是公正的评估员。
请按以下维度给回答打 1-5 分：
- 准确性
- 完整性
- 简洁性

问题：{q}
回答：{a}

输出 JSON：{"准确":n,"完整":n,"简洁":n,"理由":"..."}
```

### 5.2 对照参考答案（reference-based）

```
请比较"模型答案"和"参考答案"的语义一致性，
打 1-5 分（5 = 完全等价，1 = 完全不同）。
```

### 5.3 Pairwise 比较（最稳）

```
给定问题与两个回答 A、B，选出更好的一个。
回答必须为 A / B / Tie。
```

Pairwise 比绝对打分**信噪比高**得多，是 Chatbot Arena 的做法。

### 5.4 Rubric 设计要点

- 维度 ≤ 5 个
- 每分必须有**举例**
- 让 judge **先解释再打分**（CoT）
- 用强模型当 judge（Sonnet 4.5+）

### 5.5 Judge 偏见与防御

| 偏见 | 表现 | 防御 |
|---|---|---|
| 位置偏差 | 偏爱 A 或 B | 同对随机翻转两次取平均 |
| 长度偏差 | 偏爱长答 | rubric 明示"无关长度" |
| 自我偏好 | judge 偏爱自家模型 | 用别家模型当 judge |
| 风格偏差 | 偏爱 markdown | rubric 明示 |

---

<!-- course-supplement: 5. LLM-as-a-Judge（核心武器） -->
### 本节原理 5

**模型评委本质上是另一套有误差的测量器。** 它受到评分提示、可见证据、答案长度与顺序影响，不能因为输出一个精确小数就认为测量客观。评分标准应拆成明确问题，并要求关联证据和判定理由。

成对比较时交换左右顺序，观察偏好是否明显翻转；对简短正确答案与冗长含错答案做对照，检查是否偏爱长度。先与独立人工标注的小样本比较，再校准阈值，保留争议项复审。

被评答案也可能含诱导评委的文字，应作为数据隔离处理。评委模型、提示和配置变化后，旧分数未必能直接比较；自动评分节省人工，不会消除标签定义与测量误差。


<!-- /course-supplement -->

## 6. 人工评测平台 Argilla

```bash
pip install argilla
```

把 (问题, 答案 A, 答案 B) 推到 Argilla，团队成员在网页上点选偏好。结果导出后即"金标"。适合周期性请专家标注。

---

<!-- course-supplement: 6. 人工评测平台 Argilla -->
### 本节原理 6

**标注平台组织工作，可靠标签仍来自标准与复审。** 两位标注者应尽可能独立评价同一题，记录结论、证据和理由；只显示已有分数再让另一人确认，会使意见相互影响，降低独立性。

分歧集中在哪类题，往往能揭示标准不清：例如引用部分支持是否算通过、拒答是否过度保守。先修订定义与示例，再重新标注相关样本，而不是只用多数投票掩盖歧义。

数据中保留来源版本、标注规则版本和复审结果。平台名称不能替代质量说明，导出的每个标签都应能解释由谁按什么规则得出，以及哪些案例仍有争议。


<!-- /course-supplement -->

## 7. 评测框架对比

| 工具 | 定位 | 强项 |
|---|---|---|
| **Promptfoo** | 轻量 yaml-driven | 多模型对比、CI 集成 |
| **Inspect** (UK AISI) | 严肃科研 | 多步 agent 评测 |
| **Ragas** | RAG 专用 | 忠实度/相关度内置 |
| **DeepEval** | pytest 风格 | 写测试用例方式 |
| **LangSmith** | 在线一体 | trace + eval |

---

<!-- course-supplement: 7. 评测框架对比 -->
### 本节原理 7

**评测框架提供执行、记录与报告能力，不自动定义“正确”。** 选型时检查能否导入现有题集、运行确定性断言、保存逐题原始输出、接入模型评委，并保留异常与超时。只展示漂亮总分可能隐藏大量失效路径。

拿一条实际失败题走完整流程：输入如何传递、响应如何解析、评分在哪里发生、网络失败是否仍有一行结果。若缺少这些信息，后续回归很难解释。

框架适配与业务标准分开维护，同一题的手算或人工结论应能校准自动结果。先把最小链路跑透，再扩大样本；不要因框架默认某指标就把它当成当前项目的主要成功标准。


<!-- /course-supplement -->

## 8. Promptfoo 上手

### 8.1 安装

```bash
npm i -g promptfoo
```

### 8.2 配置 promptfooconfig.yaml

```yaml
prompts:
  - "你是简洁的助手。问题：{{q}}"
  - "你是严谨的助手，先列要点再回答。问题：{{q}}"

providers:
  - anthropic:messages:claude-haiku-4-5
  - anthropic:messages:claude-sonnet-4-5
  - openai:chat:gpt-5

tests:
  - vars: { q: "公司年假怎么算？" }
    assert:
      - type: contains
        value: "工龄"
      - type: llm-rubric
        value: "回答应清晰说明天数与工龄关系"

  - vars: { q: "12345 × 6789 = ?" }
    assert:
      - type: equals
        value: "83810205"
```

### 8.3 跑

```bash
promptfoo eval
promptfoo view   # 浏览器看可视化报表
```

立刻看到**3 模型 × 5 题 × 2 prompt 版本**的胜负矩阵。

### 8.4 CI 集成

```yaml
# .github/workflows/eval.yml
- run: promptfoo eval --max-concurrency 4
- run: promptfoo eval --share   # 生成可分享报告链接
```

每次 PR 改 prompt 自动跑，跌点即报警。

---

<!-- course-supplement: 8. Promptfoo 上手 -->
### 本节原理 8

**配置化评测让输入、版本与断言成为可重复的实验描述。** Promptfoo 等工具可组织多个提示和模型，但配置还需固定数据、参数、预算与评分规则。模板变量若来自不同资料版本，比较就混入了额外变化。

精确字段、schema 和权限检查适合确定性断言；语义支持可能需要人工或经校准的评委。不要用一个宽松关键词命中就判定整段回答正确，也不要让失败请求从报告中消失。

保存可公开的配置版本与逐题差异，凭据从环境取得。报告中区分新通过、退步、持续失败与运行异常，使修改能够对应具体机制，而不是只看总通过数。


<!-- /course-supplement -->

## 9. Ragas（RAG 专用）

```python
from ragas import evaluate
from ragas.metrics import (faithfulness, answer_relevancy,
                           context_precision, context_recall)

result = evaluate(
    dataset,           # 含 question, answer, contexts, ground_truth
    metrics=[faithfulness, answer_relevancy,
             context_precision, context_recall],
)
print(result)
```

四大指标：
- **faithfulness**：答案中事实是否都来自 context
- **answer_relevancy**：答案是否切题
- **context_precision**：检索的 context 中有多少是有用的
- **context_recall**：金标信息是否都被检索到

---

<!-- course-supplement: 9. Ragas（RAG 专用） -->
### 本节原理 9

**RAG 指标要对应真实记录的阶段，不能从最终答案反推所有中间状态。** 保存检索前可见资料、初始候选、最终上下文与答案，才能分别评召回与忠实性。若正确证据根本未进上下文，生成器忠实拒答可能是合理行为。

模型评估的“忠实性”仍依赖评委如何拆分断言与匹配证据。先给出一段包含正确事实、错误数值和无依据扩展的短答案，人工逐项标注，再检查框架是否得到相近结论。

聚合时保留题目难度与错误类别，特别关注无依据、日期与权限。分数用于定位和比较，不代替回查真实来源；自动评价本身也应版本化并接受反例检验。


<!-- /course-supplement -->

## 10. 在线评测

### 10.1 显式信号

每条回答下加 👍👎 + 可选填理由。汇到表里：

```sql
CREATE TABLE feedback (
    id text, prompt text, response text,
    rating int, reason text, model text, ts timestamp);
```

### 10.2 隐式信号

- 用户**有没有继续追问**（满意度高 → 不追问 / 满意度低 → 反复改问）
- **复制率**（回答被复制说明有用）
- **停留时间**

### 10.3 A/B 测试

```python
def route(user_id):
    return "A" if hash(user_id) % 2 == 0 else "B"
```

两组 prompt 各跑一周，比较 👍 率、复制率、追问率。**一次只改一个变量**，否则归因失败。

---

<!-- course-supplement: 10. 在线评测 -->
### 本节原理 10

**在线实验需要尽量分开系统变化与人群变化。** 随机分配或合理的分层对照，可以减少用户熟练度、材料规模等混杂；若新版本只给更容易的用户使用，任务成功率提高并不能证明模型改善。

预先定义主要指标、护栏和观察窗口，保留超时、拒绝、放弃和人工接管。中途反复查看许多指标并只汇报有利结果，会增加误判。使用事件单位也要一致，按请求计数与按用户任务计数会给出不同结论。

对重大错误提供可追溯个案，对一般波动考虑样本量与不确定性。线上结果应回到具体任务与成本，而不是仅凭点赞或平均响应时间判断产品价值。


<!-- /course-supplement -->

## 11. 实战：你的项目 50 题 eval set

> 拿 W04 做的 RAG 系统当试验品。

### 11.1 数据集

```yaml
# eval.yaml
tests:
  - vars: { q: "新员工年假几天？" }
    assert:
      - type: contains-any
        value: ["5天", "5 天"]
      - type: llm-rubric
        value: "答案必须基于员工手册第 3 章；找不到应说'未提及'"
  # … 49 more
```

至少覆盖：

| 类型 | 数量 |
|---|---|
| 直接事实 | 15 |
| 多文档综合 | 10 |
| 数值计算 | 5 |
| 应该拒答 | 5 |
| 多轮上下文 | 5 |
| 中英混合 | 5 |
| 长输入 | 5 |

### 11.2 跑出对比报告

```bash
# 试 3 种 RAG 配置
RAG_CONFIG=plain promptfoo eval --output plain.json
RAG_CONFIG=hybrid promptfoo eval --output hybrid.json
RAG_CONFIG=hybrid+rerank promptfoo eval --output rerank.json
```

把胜率画成柱状图，写进 README，团队评审看一眼即懂。

---

<!-- course-supplement: 11. 实战：你的项目 50 题 eval set -->
### 本节原理 11

**五十题的价值在于覆盖机制，不在于数量本身足以证明上线。** 为每题标出它保护的规则：日期过滤、租户隔离、引用支持、无证据拒答或工具错误传播。删除对应规则后，应至少有相关题失败，才能说明断言有针对性。

小题集的比例会波动，例如二十五题成功与三十题成功只是五题差异，还需看这五题是否代表真实任务、是否有严重退步。不要把小样本百分比写成稳定的普遍性能承诺。

比较版本时采用同题配对，保留每题从成功到失败或反向改变的记录；新增真实失败再分层补充。完成一轮评测后，能说明首个失效位置与下一步验证，比只交一个总分更有学习价值。


<!-- /course-supplement -->

## 12. 练习

1. 把你 W04 的 RAG 数据集做满 50 题
2. 用 Promptfoo 对比 Haiku / Sonnet / Opus 三模型 × 2 prompt
3. 写一个 LLM-judge，pairwise 评 100 对样本，统计位置偏差
4. 给 chat CLI 加 👍👎 + 写到 SQLite
5. 用 Ragas 出一份 RAG 报告并改善其中最差的指标

---

## 13. Checklist

- [ ] 离线 eval set ≥ 50 题，含边缘 case
- [ ] 5 种自动指标（contains/regex/数值/schema/exact）至少各用一种
- [ ] LLM-judge 至少做 pairwise + rubric
- [ ] 知道并防御 4 种 judge 偏见
- [ ] Promptfoo 跑出 3 模型对比报表
- [ ] Ragas 跑出 RAG 4 指标
- [ ] 在线 👍👎 收集已部署
- [ ] 至少做过一次 A/B 测试
- [ ] eval 已经接进 CI

下一周是终极硬仗：从零实现一个 GPT，建立你的 LLM 终极心智模型。
