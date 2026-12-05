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

**分数在什么条件下能支持上线**

固定题集上的改善只说明该样本变化。上线还要看用户任务分布、严重失败与成本预算。保存版本、案例和阈值，给结果一条能重跑的命令，避免将一次均值当永久保证。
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

**难点为何同时来自答案和分布**

开放回答有多种等价表述，人工也会分歧，真实输入还会漂移。将结构、事实、引用、拒答和动作分别定义标准，再保留争议案例人工复审。一个总分很难解释到底修复了哪类问题。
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

**离线与在线观察怎样衔接**

离线题集可重复、便于对照，但未必代表真实输入。线上任务成功与复核工时更贴近使用，又受用户和资料变化影响。先离线找已知回归，再以受控试用记录新故障回补题集。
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

**题集如何防止边调边考**

开发集用于修改策略，保留集在决策节点评估，避免记住测试。按租户、日期、证据缺口和输入形态分层，脱敏后保留触发条件。对同一来源改写的近重复题，随机切分仍可能泄漏。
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

**指标为何需要给出分母**

甲题一条相关来源且命中，乙题四条只命中一条。逐题平均召回是 62.5%，合并来源后是 40%，二者给问题与来源不同权重。明确任务单位与无依据处理，才能解释版本变化。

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

**评委如何受到长度和顺序影响**

两个答案随机换左右顺序，固定评分规则与证据，观察结果是否翻转。更长文本可能显得更完整却含多项错断言，要逐项判断。模型评委先与人工标注做一致性核对，阈值不能凭自评分直接采用。
<!-- /course-supplement -->

## 6. 人工评测平台 Argilla

```bash
pip install argilla
```

把 (问题, 答案 A, 答案 B) 推到 Argilla，团队成员在网页上点选偏好。结果导出后即"金标"。适合周期性请专家标注。

---

<!-- course-supplement: 6. 人工评测平台 Argilla -->
### 本节原理 6

**标注系统如何留下争议原因**

让两位标注者独立评分，保存引用的原文和判定理由，再复审分歧。若总在同一种边界冲突，先修标注规则。平台只组织流程，可靠性来自一致的标准、材料和复审记录。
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

**框架选择怎样依据可复现输入**

看能否导入现有题集、保存逐题结果、使用替身和控制模型版本。框架本身不会定义正确答案。选一个实际失败案例，从输入追到评分与报告，检查中途异常是否被丢弃。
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

**配置评测怎样防止比较条件变化**

版本化提示、模型、参数与题集，给网络或生成预算相同限制。失败题也输出一行，用差异报告确认哪题改变。凭据用环境变量，报告中保存允许公开的标识和必要统计。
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

**RAG 指标如何定位流水线**

将可见资料、召回候选、最终上下文与答案分别保存。检索召回低先查过滤与候选，忠实性差再查生成。模型评指标受评委与提示影响，先与手算的小题对照再扩大样本。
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

**在线变化如何避免误归因**

用户熟练度、资料规模与时段会改变指标。实验前定义任务成功和护栏，随机分配或按条件对照，记录超时、拒绝与复核工时。中途只挑好看的指标会使决策失真。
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

**50 题怎样覆盖机制而非凑数量**

为每题标出保护的规则、正常预期与失败条件。成组覆盖旧版、边界日、越权、缺证据与工具失效。至少有一题能让删除过滤或丢弃错误记录的故障变红，题数才有可说明的意义。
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
