# W05 · 评测与 LLM-as-Judge

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 同样都查到了，为什么用户体验不同？

先只给查资料这一步打分。每题预先指定一份正确原文。看前 k 条里有没有它，可以衡量能否找到。再看它排在第几，可以估计用户还要翻多久。

两道题各有一个正确来源。系统甲把正确来源排在第 1 和第 3 位，系统乙都排在第 1 位。

| 系统 | 前三名内找到的比例 | 平均倒数排名 |
| --- | ---: | ---: |
| 甲 | 2/2 | (1 + 1/3) / 2 ≈ 0.67 |
| 乙 | 2/2 | (1 + 1) / 2 = 1 |

只看前三名有没有答案，两个系统打平。取名次的倒数再平均，越靠前的正确结果贡献越大，没命中记零。若一道题需要多份资料，还要看找回了其中多少份。

让模型担任评审时，给它原文和分开的判据，例如“数字正确”“方向正确”“引用支持结论”。抽样请人独立复核，交换候选顺序再评，检查是否偏向第一个或更长的回答。

**试一试**　问题根本没有对应制度，如何计分？

<details class="course-answer">
<summary>核对思路</summary>

单列无依据题，检查是否明确说明缺少依据。它没有正确来源可供排名，不宜硬塞进有依据题的召回率分母。

</details>

### 用同一组问题比较两种方法

在根目录运行 `uv run --frozen python -m practice.enterprise_ai.retrieval_baseline`，找到两次 `current_limit`。先按编号排，正确来源在第 4 位。改用相邻两个字的匹配程度排序，它升到第 1 位。两次都能进入前五，倒数排名却从 0.25 升到 1。`Recall@5` 汇总前五项对标准来源的覆盖情况，`MRR@5` 汇总第一个正确来源的倒数排名。这里只用了 11 道练习题，换成自己的资料还要重测。

**独立练习**　把正确来源的名次改成第 2 名和第 4 名。只看前三名，命中比例应为一半，平均倒数排名为 0.25。漏掉的一题仍要计入分母。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[为何同一道题要测多次](#原理深挖-0--为何同一道题要测多次) · [所有答案都要人来评分吗](#原理深挖-1--所有答案都要人来评分吗) · [离线评测和在线观察各看什么](#原理深挖-2--离线评测和在线观察各看什么) · [哪些题不能再当作新题](#原理深挖-3--哪些题不能再当作新题) · [同一组结果为什么算出两种召回率](#原理深挖-4--同一组结果为什么算出两种召回率) · [怎样检查模型评委有没有偏好](#原理深挖-5--怎样检查模型评委有没有偏好) · [两个评委意见一致就够了吗](#原理深挖-6--两个评委意见一致就够了吗) · [评测框架替你做了哪些事](#原理深挖-7--评测框架替你做了哪些事) · [两次都通过 80 题，结果一样吗](#原理深挖-8--两次都通过-80-题结果一样吗) · [怎么从一次错答定位到具体步骤](#原理深挖-9--怎么从一次错答定位到具体步骤) · [新版成功率高，能说是改动的功劳吗](#原理深挖-10--新版成功率高能说是改动的功劳吗) · [小题集能证明什么](#原理深挖-11--小题集能证明什么)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W05-%E8%AF%84%E6%B5%8B%E4%B8%8ELLM-as-Judge.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 没有评测，你**改了 prompt 不知道是变好还是变坏**，调了 RAG 不知道命中率涨了还是跌了。这是产品化与玩具的分水岭。

---

## 0. 一句话警告

> "**It's not done until it's measured.**" — 你看 demo 觉得好，到生产 100 个用户里 30 个翻车，你都没法定位是哪轮改坏的。

---

<!-- course-supplement: 0. 一句话警告 -->
<a id="原理深挖-0--评测是把随机系统变成可对照实验"></a>

### 原理深挖 0 · 为何同一道题要测多次

生成结果可能随采样变化。一次答对不能说明每次都对。固定题目、模型配置和资料版本，重复运行并保留每次结果。比较新旧版本时，再看哪些题从偶尔失败变成经常失败。

用计数模拟"平均涨、护栏破"（机制模拟，不是真实模型评分）。100 题 = 90 普通 + 10 越权，版本 B 普通题多对 12 道，却泄露 3 道越权题。

```python
# 机制模拟：用计数演示，不是真实模型评分
def report(normal_ok, forbidden_refused):
    return (normal_ok + forbidden_refused) / (90 + 10)

a = report(63, 10)   # 版本 A：普通题对 63/90，越权题 10 题全拒
b = report(75, 7)    # 版本 B：普通题对 75/90，越权题泄露 3 题
assert b > a         # 平均分确实上升
leaks_b = 10 - 7

def adopt(avg_old, avg_new, leaks):
    return avg_new > avg_old and leaks == 0

assert adopt(a, b, leaks_b) is False
print(f"A 平均 {a:.0%}，B 平均 {b:.0%}，B 泄露 {leaks_b} 题 -> 拒绝 B")
```

```text
A 平均 73%，B 平均 82%，B 泄露 3 题 -> 拒绝 B
```

决策函数要求"平均提升且泄露为零"同时成立，B 被拒绝——9 个百分点的平均收益抵消不了 3 次泄露。

护栏指标必须事先定义，别"先看平均分，再为关键失败找借口"，事后挑出的失败容易各取所需。也别要求离线分数证明一切：没见过的题只能靠线上信号暴露，题集要定期补入真实失败。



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
<a id="原理深挖-1--评测三难覆盖客观与成本互相制约"></a>

### 原理深挖 1 · 所有答案都要人来评分吗

日期、编号和金额可以用程序精确比较。结论是否得到原文支持，常要读上下文。先自动核对能确定的字段，再抽取有争议、高影响和普通样本交给人复核，能兼顾覆盖面和成本。

算区间半宽随样本量如何收缩、人工成本如何增长（机制模拟，不是真实模型评分）。

```python
# 机制模拟：抽样误差的算术，不是真实模型评分
import math
p = 0.8  # 假设真实通过率
for n in (30, 300, 3000):
    se = math.sqrt(p * (1 - p) / n)
    print(f"n={n:>4}  标准误={se:.4f}  95%区间半宽≈{1.96 * se:.1%}")
se30 = math.sqrt(p * (1 - p) / 30)
se300 = math.sqrt(p * (1 - p) / 300)
assert abs(se30 / se300 - math.sqrt(10)) < 1e-9
print(f"人工每题 3 分钟：30 题={30 * 3 / 60:.1f} 小时，3000 题={3000 * 3 / 60:.0f} 小时")
```

```text
n=  30  标准误=0.0730  95%区间半宽≈14.3%
n= 300  标准误=0.0231  95%区间半宽≈4.5%
n=3000  标准误=0.0073  95%区间半宽≈1.4%
人工每题 3 分钟：30 题=1.5 小时，3000 题=150 小时
```

30→300 题，区间半宽从约 14 个百分点缩到约 4.5 个百分点（恰好 `sqrt(10)` 倍）；3000 题要 150 小时人工——这就是"全覆盖 + 客观"的标价。

公式假设题目独立同分布，近重复题会让有效样本量变小、区间虚窄。"95% 置信区间"不是"真值有 95% 概率在区间内"——区间随机、真值固定，正确读法是同样方法反复构造的区间约 95% 覆盖真值。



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
<a id="原理深挖-2--离线固定变量在线测真实分布"></a>

### 原理深挖 2 · 离线评测和在线观察各看什么

固定题集能让两个版本回答同样的问题，适合定位改动引起的差异。上线后用户可能换种问法，还会中途退出或反复修改条件。继续观察实际完成率和失败记录，补充固定题集没有覆盖的场景。

用固定的逐题结果表模拟"系统没变、分布变了"（机制模拟，不是真实模型评分）。20 题成败预先固定，在线两周流量构成不同。

```python
# 机制模拟：固定逐题结果表，不是真实模型评分
outcomes = {f"q{i}": i % 5 != 0 for i in range(1, 21)}  # 系统未变，逐题结果固定

def run(question_ids):
    return sum(outcomes[q] for q in question_ids) / len(question_ids)

offline = list(outcomes)[:10]
assert run(offline) == run(offline) == 0.8   # 离线：同题集两次运行完全一致
easy = [q for q, ok in outcomes.items() if ok]
hard = [q for q, ok in outcomes.items() if not ok]
week1 = easy[:10]          # 第一周流量恰好偏简单任务
week2 = hard + easy[:6]    # 第二周偏难任务
assert run(week1) != run(week2)
print("离线两次:", run(offline), run(offline))
print("在线第一周:", run(week1), "第二周:", run(week2))
```

```text
离线两次: 0.8 0.8
在线第一周: 1.0 第二周: 0.6
```

离线两次运行完全一致；在线第一周偏简单任务、第二周偏难，同一个系统的"分数"从 100% 掉到 60%——变化来自流量构成，不是系统。

不要把离线通过率外推成线上承诺，也别以为在线一定更准——线上信号稀疏、滞后且混杂，小流量下的差异常常只是噪声。回补题集要脱敏并保留稳定回归集，新分布上的结果单独报告。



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
<a id="原理深挖-3--题集分层开发保留切分与污染机制"></a>

### 原理深挖 3 · 哪些题不能再当作新题

用一道错题反复改提示，系统已经针对这道题做过调整。把它留作回归测试，再准备没参与调整的题作最后检查。切分时把同一模板的近似改写放到同一组，避免一边刚练过，另一边就拿来考试。

固定种子模拟"在保留集上反复选版本"如何抬高分数（机制模拟，不是真实模型评分）。32 个版本真实通过率都是 0.7，保留集只有 20 题。

```python
# 机制模拟：固定种子的二项抽样，不是真实模型评分
import random
rng = random.Random(7)
true_p, n = 0.7, 20   # 所有版本真实水平相同；保留集只有 20 题
scores = [sum(rng.random() < true_p for _ in range(n)) / n for _ in range(32)]
for k in (1, 8, 32):
    best = max(scores[:k])
    print(f"调 {k:>2} 个版本，保留集最佳={best:.0%}（真实水平仍是 {true_p:.0%}）")
assert max(scores[:1]) <= max(scores[:8]) <= max(scores[:32])
assert max(scores[:32]) > true_p   # 选出来的“最佳”虚高于真实水平
```

```text
调  1 个版本，保留集最佳=90%（真实水平仍是 70%）
调  8 个版本，保留集最佳=95%（真实水平仍是 70%）
调 32 个版本，保留集最佳=95%（真实水平仍是 70%）
```

只看 1 个版本观测 90%，32 个里挑最佳变 95%，真实水平始终 70%——多出的分数全是选择噪声。

用模型生成 eval 再考同源模型是同源污染。保留集不是"跑一次就永久干净"，多跑仍会间接参与选择。模型凭参数知识"答对"而证据缺失，仍应记为缺乏可靠依据、不算通过。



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
<a id="原理深挖-4--指标的分子分母与聚合方式决定它回答什么"></a>

### 原理深挖 4 · 同一组结果为什么算出两种召回率

每道题的召回率等于找回的相关资料数除以全部相关资料数。合并多道题时，可以让每道题同等重要，也可以让每份资料同等重要。两种算法对资料多的题赋予了不同权重。

#### 两种召回平均的差异如何产生

甲题需要一份资料，找回一份。乙题需要四份，也只找回一份。

| 想知道什么 | 算法 | 结果 |
| --- | --- | ---: |
| 平均每题找回多大比例 | 先算每题的召回率，再平均（宏平均） | (100% + 25%) ÷ 2 = 62.5% |
| 所有需要的资料中找回多少 | 把两题的份数相加再算（微平均） | 2 ÷ 5 = 40% |

如果乙题必须查齐四份资料才能作答，即使第一条就命中，它也只完成了四分之一。平均倒数排名（MRR）只看第一个相关结果排在哪里，单看这个指标会漏掉缺失的三份资料。

同样，检查回答里有没有“工龄”也无法判断意思。“年假与工龄有关”和“年假与工龄无关”都能通过关键词检查，结论却刚好相反。

```python
# 机制模拟：手算小样本，不是真实模型评分
cases = [(1, 1), (1, 4)]  # (命中的相关来源数, 相关来源总数)
macro = sum(hit / total for hit, total in cases) / len(cases)
micro = sum(hit for hit, _ in cases) / sum(total for _, total in cases)
assert macro == 0.625 and micro == 0.4

def contains(answer, keywords):
    return all(k in answer for k in keywords)

wrong = "年假天数与工龄无关，统一为10天。"
assert contains(wrong, ["工龄", "10天"])   # 关键词全命中，答案却是错的

def char_overlap(a, b):
    return len(set(a) & set(b)) / len(set(a) | set(b))

print("macro 召回:", macro, "micro 召回:", micro)
print("错误答案通过关键词检查:", contains(wrong, ["工龄", "10天"]))
print("语义等价句字符重叠:", round(char_overlap("今天天气好", "今日气候不错"), 2))
```

```text
macro 召回: 0.625 micro 召回: 0.4
错误答案通过关键词检查: True
语义等价句字符重叠: 0.25
```

错误答案通过关键词检查，语义等价句重叠仅 0.25——自动指标可以"客观地错"，别拿 BLEU 当主指标。

`near()` 除以 `abs(expected)`，expected 为 0 会除零，要先定义绝对容差分支。schema 只保证结构合法不保证事实正确。混成总分前先写清各指标的分子分母，否则分不清格式错与事实错该修哪个阶段。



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
<a id="原理深挖-5--模型评委是另一台有偏差的测量仪器"></a>

### 原理深挖 5 · 怎样检查模型评委有没有偏好

给评委同一对答案，交换前后顺序再评。若它总选排在前面的答案，就要检查位置偏好。再拿一批人工核对过的样本比较，尤其看它会不会给篇幅长却缺少证据的回答高分。

假设评委有固定 +0.25 的位置加分，观察偏好翻转与双序平均的抵消（机制模拟，不是真实模型评分）。真实质量 A=0.8、B=0.6。

```python
# 机制模拟：假设评委有固定位置加分，不是真实模型评分
quality = {"A": 0.8, "B": 0.6}   # 真实质量：A 更好
bonus = 0.25                     # 位置偏差：先展示的答案额外加分

def winner(order):
    scores = {name: quality[name] + (bonus if i == 0 else 0.0)
              for i, name in enumerate(order)}
    return max(scores, key=scores.get), scores

w1, s1 = winner(("A", "B"))
w2, s2 = winner(("B", "A"))
assert w1 == "A" and w2 == "B"   # 偏好跟着展示位置翻转
avg = {x: (s1[x] + s2[x]) / 2 for x in quality}
assert max(avg, key=avg.get) == "A"   # 双序平均抵消位置加分
print("A 在前:", w1, "B 在前:", w2)
print("双序平均:", {k: round(v, 3) for k, v in avg.items()})
```

```text
A 在前: A B 在前: B
双序平均: {'A': 0.925, 'B': 0.725}
```

A 在前时选 A，B 在前时偏好翻成 B；双序平均后 A 重新领先——位置加分被抵消，真实质量差恢复。

评委输出的精确小数只是格式，不是客观测量。交换平均也防不了长度与自我偏好，要靠 rubric 明示"无关长度"或换别家模型。评委适合大规模初筛，关键决策仍需人工抽检（rubric 维度 ≤5、每档给例子、先解释再打分），偏差实验可参考 [Judging LLM-as-a-Judge](https://arxiv.org/abs/2306.05685)。



<!-- /course-supplement -->

## 6. 人工评测平台 Argilla

```bash
pip install argilla
```

把 (问题, 答案 A, 答案 B) 推到 Argilla，团队成员在网页上点选偏好。结果导出后即"金标"。适合周期性请专家标注。

---

<!-- course-supplement: 6. 人工评测平台 Argilla -->
<a id="原理深挖-6--评分者间一致性为什么一致率会高估可靠性"></a>

### 原理深挖 6 · 两个评委意见一致就够了吗

假设九成答案合格，两个评委都习惯判合格，即使判断彼此独立，也会有不少一致结果。若两人判合格的概率都是 0.9，碰巧一致的概率就是 `0.9² + 0.1² = 0.82`。评价一致性时要考虑这部分巧合。

Cohen 的 κ 用 `（实际一致率 − 偶然一致率）/（1 − 偶然一致率）` 扣除这部分影响。实际一致率为 0.91 时，本例 κ 为 0.5。

手工构造两组 10 题标签，算 po、pe 与 kappa（机制模拟，不是真实模型评分）。

```python
# 机制模拟：手工构造两位评分者的标签，不是真实模型评分
def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n          # 观察一致率
    pe = sum((a.count(v) / n) * (b.count(v) / n) for v in (0, 1))  # 机遇一致率
    return po, pe, (po - pe) / (1 - pe)

a1 = [1] * 10          # 评分者甲：全部判通过
b1 = [1] * 9 + [0]     # 评分者乙：9 通过 1 不通过
po, pe, k = kappa(a1, b1)
assert po == 0.9 and abs(pe - 0.9) < 1e-12 and abs(k) < 1e-12

a2 = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
b2 = [1, 1, 1, 1, 0, 0, 0, 0, 0, 1]
po2, pe2, k2 = kappa(a2, b2)
assert po2 == 0.8 and abs(k2 - 0.6) < 1e-12
print(f"标签失衡: 一致率={po:.0%} 机遇一致={pe:.0%} kappa={k:.2f}")
print(f"标签均衡: 一致率={po2:.0%} 机遇一致={pe2:.0%} kappa={k2:.2f}")
```

```text
标签失衡: 一致率=90% 机遇一致=90% kappa=0.00
标签均衡: 一致率=80% 机遇一致=50% kappa=0.60
```

第一组一致率 90% 但 kappa=0：甲全判通过，一致完全由"题本来就简单"解释；第二组一致率更低（80%）却 kappa=0.6，含有真实的标准信息。

"0.6 可接受"取决于任务风险，高危决策要更高一致加复审。多于两人或多级标签要用 Fleiss' kappa 或加权 kappa。高 kappa 也不等于标准正确——两人可能一致地执行同一条错误规则，仍要对照权威来源抽检，并保留来源与标注规则版本。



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
<a id="原理深挖-7--框架提供执行与记录不提供正确的定义"></a>

### 原理深挖 7 · 评测框架替你做了哪些事

框架可以批量发请求、记录输出、调用评分函数。究竟引用了原文就算通过，还是还要核对版本和适用范围，仍取决于你给出的规则。先手工评几道有争议的题，再把规则写成检查项。

用 None 模拟超时，对比两种分母口径（机制模拟，不是真实模型评分）。10 题里 8 题有响应且全对，2 题超时。

```python
# 机制模拟：用 None 模拟超时，不是真实模型评分
runs = [("q1", "pass"), ("q2", "pass"), ("q3", "pass"), ("q4", None),
        ("q5", "pass"), ("q6", "pass"), ("q7", "pass"), ("q8", "pass"),
        ("q9", None), ("q10", "pass")]
answered = [(q, r) for q, r in runs if r is not None]
naive = sum(r == "pass" for _, r in answered) / len(answered)   # 只数有响应的题
honest = sum(r == "pass" for _, r in runs) / len(runs)          # 超时计入分母
assert naive == 1.0 and honest == 0.8
missing = [q for q, r in runs if r is None]
print(f"只数已响应: {naive:.0%}；超时计失败: {honest:.0%}；消失的题: {missing}")
```

```text
只数已响应: 100%；超时计失败: 80%；消失的题: ['q4', 'q9']
```

同一批运行结果，只数已响应报 100%，把超时计失败报 80%——20 个百分点的差距完全由分母口径制造。

漂亮总分不是可靠性证据，逐题原始输出、异常与超时记录才是。CI 只能拦截你写了断言的回归。换框架解决不了口径问题：指标定义错了，任何框架都会忠实地算出错误的数字。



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
<a id="原理深挖-8--配置化评测实验描述与逐题差异"></a>

### 原理深挖 8 · 两次都通过 80 题，结果一样吗

旧版通过的五道题可能在新版失败，同时另五道题刚好修好。只看总数就发现不了变化。把题号、配置、输入版本和逐题结果一起保存，逐个比较哪些题发生了改变。

用 itertools.product 构造矩阵，模拟"总数不变、格子互换"（机制模拟，不是真实模型评分）。

```python
# 机制模拟：用集合运算模拟通过表，不是真实模型评分
from itertools import product
models = ["haiku", "sonnet", "opus"]
prompts = ["简洁", "严谨"]
questions = [f"q{i}" for i in range(1, 6)]
cells = list(product(models, prompts, questions))
assert len(cells) == 3 * 2 * 5 == 30
run1 = {c for i, c in enumerate(cells) if i % 5 != 0}
run2 = (run1 - {cells[1], cells[2], cells[3]}) | {cells[0], cells[5], cells[10]}
assert len(run1) == len(run2) == 24      # 总通过数完全相同
regressed = run1 - run2                  # 但 3 个格子退步
improved = run2 - run1
assert len(regressed) == 3 and len(improved) == 3
print("总通过数:", len(run1), "->", len(run2))
print("退步格子:", sorted(regressed))
```

```text
总通过数: 24 -> 24
退步格子: [('haiku', '简洁', 'q2'), ('haiku', '简洁', 'q3'), ('haiku', '简洁', 'q4')]
```

两次都通过 24 格，但 haiku×简洁 的 q2–q4 退步了——只看总通过数会完全漏掉这次回归。

不要把 llm-rubric 写成唯一断言，评委自身有偏差、需校准（见原理深挖 5）。格子按乘法增长，`--max-concurrency` 不只影响速度，也影响限流失败率。跨配置版本比总分前先核对题集与数据版本，否则"跌点报警"报的可能是资料变化。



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
<a id="原理深挖-9--rag-分层指标定位错误发生在哪个阶段"></a>

### 原理深挖 9 · 怎么从一次错答定位到具体步骤

先看标准来源是否出现在候选里，再看重排后有没有被保留，最后看模型收到的文字是否支持输出。把第一次出现差异的步骤单独重放，比一开始就同时调检索和提示更容易判断原因。

用子串匹配模拟断言-证据对齐，并构造"检索满分但生成不忠实"（机制模拟，不是真实模型评分）。

```python
# 机制模拟：用子串匹配模拟断言-证据对齐，不是真实模型评分
contexts = ["合同约定：预付款上限为20%。"]

def supported(claim):
    return any(claim in c for c in contexts)

claims = ["预付款上限为20%", "交付周期为30天"]
support = [supported(c) for c in claims]
faithfulness = sum(support) / len(support)
assert support == [True, False] and faithfulness == 0.5

relevant = {"d1", "d3"}
retrieved = ["d1", "d3", "d2"]
recall = len(relevant & set(retrieved[:3])) / len(relevant)
assert recall == 1.0 and faithfulness == 0.5   # 检索满分，生成仍不忠实
print("断言支持:", support, "忠实性:", faithfulness)
print("recall@3:", recall, "-> 召回高不等于回答忠实")
```

```text
断言支持: [True, False] 忠实性: 0.5
recall@3: 1.0 -> 召回高不等于回答忠实
```

recall@3=1.0 与 faithfulness=0.5 同时成立：证据全找到，答案却编造交付周期——两指标各守一个阶段，缺一不可。

"citation 字段非空"不是引用支持，分子必须是"通过来源、版本与内容支持的断言数"，否则得到虚高的 100%。聚合保留难度与错误类别，分数不代替回查来源。Ragas 内部评委也有偏差，关键样本人工复审，指标定义见 [RAGAS 论文](https://arxiv.org/abs/2309.15217)。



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
<a id="原理深挖-10--随机对照与混杂为什么不能直接比两组数字"></a>

### 原理深挖 10 · 新版成功率高，能说是改动的功劳吗

如果新版只给熟练用户使用，成功率更高也可能来自经验差异。在条件允许时随机分组，统一任务和成功标准，再看两组样本量与结果波动。比较前还要确认没有把失败请求排除掉。

手工构造分组计数，复现辛普森反转（机制模拟，不是真实模型评分）。

```python
# 机制模拟：手工构造分组计数，不是真实模型评分
def rate(ok, n):
    return ok / n

# 版本 A 只接到难任务，版本 B 只接到简单任务
a_easy, a_hard = rate(9, 10), rate(27, 90)    # 90%、30%
b_easy, b_hard = rate(72, 90), rate(2, 10)    # 80%、20%
assert b_easy < a_easy and b_hard < a_hard    # 每一层 B 都更差
a_all = (9 + 27) / 100
b_all = (72 + 2) / 100
assert b_all > a_all                          # 总体上 B 反而“赢”
print(f"简单任务: A={a_easy:.0%} B={b_easy:.0%}；难任务: A={a_hard:.0%} B={b_hard:.0%}")
print(f"总体: A={a_all:.0%} B={b_all:.0%} -> 分配不均让结论反转")
```

```text
简单任务: A=90% B=80%；难任务: A=30% B=20%
总体: A=36% B=74% -> 分配不均让结论反转
```

B 在简单、难两层都输给 A，总体却"赢"38 个百分点——反转完全来自任务分配不均，不是系统能力。

随机化只在期望上平衡混杂，小流量仍可能碰巧不均，要检查两组构成再下结论。不要把点赞当任务成功，它测的是"态度"不是"完成"，不能凭一个有利数字宣布胜利。线上结果应回到具体任务与成本。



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
<a id="原理深挖-11--小题集保护机制断言针对性与配对比较"></a>

### 原理深挖 11 · 小题集能证明什么

一条测试可以证明程序在给定输入下拒绝了过期文件。十道题全部通过，也不能保证其他业务场景都正确。小题集更适合保护已知规则，比较版本时保留每题前后的变化。

用规则开关模拟系统行为，检验断言针对性并算 50 题噪声（机制模拟，不是真实模型评分）。

```python
# 机制模拟：用规则开关模拟系统行为，不是真实模型评分
import math
questions = {"date_filter": ["q1", "q2"],
             "tenant_isolation": ["q3", "q4"],
             "citation": ["q5"]}

def run(enabled):
    return [q for rule, qs in questions.items() if rule not in enabled for q in qs]

assert run(set(questions)) == []                    # 规则齐全：全部通过
failed = run(set(questions) - {"date_filter"})
assert failed == ["q1", "q2"]                       # 删规则恰好击中它保护的题
se = math.sqrt(0.6 * 0.4 / 50)
assert 1.96 * se > 0.10                             # 50% vs 60% 落在噪声内
print("删除 date_filter 后失败:", failed)
print(f"n=50、p=0.6 时 95%区间半宽≈{1.96 * se:.1%}，10 个百分点差距不足以下结论")
```

```text
删除 date_filter 后失败: ['q1', 'q2']
n=50、p=0.6 时 95%区间半宽≈13.6%，10 个百分点差距不足以下结论
```

删除 date_filter 恰好击中 q1、q2，证明断言有针对性；10 个点的总分差距小于区间半宽，不足以下结论。

变异检查只证明"断言能抓到这类错"，不证明"系统没有别的错"，未覆盖机制要补题。两版本失败高度重叠时翻转数很小，应扩样本而不是硬下结论。报告写明题数与逐题结果，不要把小样本百分比写成普遍承诺。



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


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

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

**与前后章：** 前置案例给出 RAG 的分层修法，本章回答“修完怎样证明有效”；后续相关课程把八章机制和指标压进同一个订单问答案例走一遍。

**学完应能：**

- 为分类/抽取/生成/检索/RAG 各选一个指标，写清分子分母；
- 手算 Recall@k、单题 RR 与多题 MRR，说明三者差别；
- 说出 judge 至少三种偏差和对应的校准手段；
- 设计一次模型升级实验：固定集、留出集、在线 shadow、采用/回退条件。

##### AI08 · 8.2 参考与后续学习

配套检查：[`tests/test_ai_foundations.py`](../../../tests/test_ai_foundations.py) 覆盖 softmax/温度、余弦维度边界、注意力掩码、LoRA 参数量、Recall/RR/MRR；[`tests/test_ai_foundations_examples.py`](../../../tests/test_ai_foundations_examples.py) 直接执行正文标记为 `# runnable` 的代码块。它们验证数值与示例一致性，不替代真实模型/检索评测。

参考：[HELM](https://arxiv.org/abs/2211.09110)、[Judging LLM-as-a-Judge](https://arxiv.org/abs/2306.05685)、[RAGAS](https://arxiv.org/abs/2309.15217)。

<!-- lesson-end -->

<!-- /course-capstones -->

</details>
