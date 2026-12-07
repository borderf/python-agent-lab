# W01 · LLM 全景与 API

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W01-LLM%E5%85%A8%E6%99%AF%E4%B8%8EAPI.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“原理深挖”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 一句话：**LLM 是一台"读完前文就猜下一个字"的超级机器**。把这个直觉刻进脑子，后面所有玄学（Prompt、RAG、Agent）都能落回到地面。

---

## 原理主线（先读这里）

本章 11 个原理深挖按 5 个阶段递进，后一阶段复用前一阶段的结论；每块末尾的"对应基础知识"标明承接与下一步。

| 阶段 | 回答的问题 | 深挖（建议阅读顺序） |
| --- | --- | --- |
| 1 生成与训练 | 回答怎样逐 token 生成？训练与推理各改什么？ | [自回归生成：条件概率的链式分解](#原理深挖-1--自回归生成条件概率的链式分解) → [训练改参数，推理用参数](#原理深挖-2--训练改参数推理用参数) |
| 2 选型与部署 | 选哪个模型？在哪里跑、要多少内存？ | [选型看任务约束与总成本，不是排行榜](#原理深挖-3--选型看任务约束与总成本不是排行榜) → [开放权重、开源与本地部署是三个维度](#原理深挖-4--开放权重开源与本地部署是三个维度) → [本地推理链路与聊天模板](#原理深挖-9--本地推理链路与聊天模板) |
| 3 消息与输入 | 请求怎样拼装？图片和 PDF 怎样进入模型？ | [消息结构、无状态接口与重试退避](#原理深挖-5--消息结构无状态接口与重试退避) → [多模态输入：内容块与解析边界](#原理深挖-6--多模态输入内容块与解析边界) |
| 4 计费与缓存 | 账单怎样算？前缀缓存为什么能省钱？ | [token 计费与上下文预算](#原理深挖-7--token-计费与上下文预算) → [前缀缓存：复用计算，不是复用答案](#原理深挖-8--前缀缓存复用计算不是复用答案) |
| 5 验收与落地 | 结果何时可信？聊天状态怎样管理？ | [调用结果是候选，不是已核验的事实](#原理深挖-0--调用结果是候选不是已核验的事实) → [流式累积与历史提交](#原理深挖-10--流式累积与历史提交) |

阶段 2 的本地链路复用阶段 1"推理用参数"的结论与深挖 4 的内存算术，阶段 4 的计费与缓存建立在阶段 3"无状态、历史重发"之上，阶段 5 把前面所有机制收成验收与状态规则。阅读顺序与编号有两处不同：深挖 9 提前紧跟深挖 4，深挖 0 殿后作为深挖 10 的验收判据。

---

## 0. 写在前面：本周学完你能做什么

- 能向同事用大白话解释"LLM 是什么 / 怎么训出来的"
- 知道 2026 年主流模型分别擅长什么、贵不贵、上下文多大
- 能用 Anthropic API 写出**流式 + 多轮 + 切模型 + prompt cache** 的命令行聊天工具
- 能在自己的 Mac 上用 Ollama 跑本地 Llama 4
- 看见账单不慌，能用 tokenizer 反推一段对话花了多少钱

---

<!-- course-supplement: 0. 写在前面：本周学完你能做什么 -->
### 原理深挖 0 · 调用结果是候选，不是已核验的事实

**问题**：清单说学完能"写出聊天工具、估算账单"，可 API 返回 200、屏幕出现流畅回答就算成功吗？回答恰好是合法 JSON，就能直接喂给业务系统吗？

**机制推导**：一次调用要拆成四个独立判断。**传输成功**：HTTP 200 只说明拿到响应，不承诺内容质量。**生成完整**：`stop_reason` 说明生成为何停下——`end_turn` 是自然说完，`max_tokens` 是被上限硬截断，前半段再流畅也是半成品。**结构可解析**：要求 JSON 就必须真的用解析器解析，截断文本会在这步失败。**内容可信**：解析成功不代表数字正确，模型可能复述训练时记住的旧制度，要对照当前资料核验。四层各有补救：传输失败重试、截断提高输出上限或拆分任务、解析失败收紧格式约束、内容错误补检索证据；压成一个"成功"布尔值，出问题就不知道修哪层。所以最小学习成果是一份**可回放的记录**：问题与资料、请求条件、原始响应、解析结果、接受或拒绝的原因——换模型、改提示时沿同一份记录比较，才知道改善发生在哪里。

**对照实验**：离线模拟"截断、完整、结构正确但内容过期"三种响应，分别独立验收。

```python
import json

def evaluate(resp, policy):
    record = {"stop_reason": resp["stop_reason"], "raw": resp["text"]}
    if resp["stop_reason"] != "end_turn":
        record.update(accepted=False, reason="生成未正常结束")
        return record
    try:
        data = json.loads(resp["text"])
    except json.JSONDecodeError:
        record.update(accepted=False, reason="JSON 解析失败")
        return record
    record["accepted"] = True
    record["content_ok"] = data.get("amount") == policy["amount"]
    record["reason"] = "结构完整"
    return record

policy = {"amount": 20}
cases = {
    "截断": {"stop_reason": "max_tokens", "text": '{"amount": 20, "note": "预付款上限'},
    "完整": {"stop_reason": "end_turn", "text": '{"amount": 20}'},
    "过期": {"stop_reason": "end_turn", "text": '{"amount": 30}'},
}
for name, resp in cases.items():
    r = evaluate(resp, policy)
    print(name, "→ 接受:", r["accepted"], "| 原因:", r["reason"],
          "| 内容核对:", r.get("content_ok", "未到达"))
assert evaluate(cases["截断"], policy)["accepted"] is False
assert evaluate(cases["完整"], policy)["content_ok"] is True
assert evaluate(cases["过期"], policy)["accepted"] is True
assert evaluate(cases["过期"], policy)["content_ok"] is False
```

```text
截断 → 接受: False | 原因: 生成未正常结束 | 内容核对: 未到达
完整 → 接受: True | 原因: 结构完整 | 内容核对: True
过期 → 接受: True | 原因: 结构完整 | 内容核对: False
```

截断在完整性层被拒；过期响应结构通过、内容核对失败——两种"失败"在不同层，记录保留原始文本，随时回放定位。

**边界与常见误解**：语气自信是训练目标的产物，不是事实证据；但截断也别一律当垃圾——头脑风暴里半成品可能有价值，验收标准由业务定义，不由 HTTP 状态码定义。传输层失败（429/529）有专门重试策略（见 5.8 节），别和内容校验混在一个 try 里。

**对应基础知识**：对应本章深入精讲 AI01 · 2.5〈系统边界为什么必须存在〉；本块立下的验收纪律，深挖 10 会落成聊天 CLI 的历史提交规则。


<!-- /course-supplement -->

## 1. LLM 是什么：5 分钟建立心智模型

### 1.1 一句话定义

> **LLM (Large Language Model) = 给定一串 token，预测下一个 token 概率分布的神经网络。**

### 1.2 类比：写作接龙的天才学生

想象一个从小读完了整个互联网的学生，你给他半句话"今天天气真"，他立刻知道接"好"的概率 70%、"差"的概率 20%、"热"的概率 10%……然后他从这个分布里**采样**一个词，写出来，再把这个词加回去，继续猜下一个。

ChatGPT、Claude、Gemini 本质都在做这件事。

### 1.3 为什么"只是猜下一个词"能涌现智能？

因为要把"猜下一个词"做到极致，模型必须**学会**：
- 语法（不然句子不通）
- 事实（不然下一个词错）
- 推理（不然解不了"小明有 3 个苹果……"）
- 风格（不然不像人写的）

规模一上去，这些能力**涌现 (emergence)**。这就是 Scaling Law 的魔法。

---

<!-- course-supplement: 1. LLM 是什么：5 分钟建立心智模型 -->
### 原理深挖 1 · 自回归生成：条件概率的链式分解

**问题**：几百字回答怎么从"一次猜一个字"变出来？同一问题问两次答案为什么不同——模型不是固定的吗？

**机制推导**：关键在**自回归**（用自己的输出当下一步输入）：每步给定上下文，输出词表上的概率分布。链式法则把整段输出的联合概率分解为 `P(y₁|输入) × P(y₂|输入,y₁) × … × P(yₙ|输入,y₁…yₙ₋₁)`，每步都是**条件概率**，条件为"输入加已生成的全部 token"；生成即倒着执行分解：采样一个 token、追加进上下文、再算下一个分布，循环到结束。这解释两个现象：一是**路径依赖**，首步选"预"还是"退"，后续分布条件就不同，小偏差沿链放大，分析错误回答先找"第一个失去依据的断言"；二是**随机性来源**，参数固定但"从分布里选一个"是抽签，低概率候选也可能中选，多次调用结果不同是抽签不同，非模型变了。还要分清两种记忆：训练把规律压进**参数**，改提示、加检索文本不更新参数，只改变本次条件；上下文资料是**工作记忆**，调用结束即消失。实际单位是 token，不保证等于字或词。

**对照实验**：用字典当"玩具模型"，亲手走两条生成路径。

```python
model = {
    (): {"预": 0.6, "退": 0.4},
    ("预",): {"付": 0.9, "款": 0.1},
    ("退",): {"款": 0.8, "还": 0.2},
    ("预", "付"): {"款": 1.0},
    ("退", "款"): {"。": 1.0},
}

def generate(path):
    context = ()
    prob = 1.0
    for token in path:
        prob *= model[context][token]   # 链式法则：条件概率逐步相乘
        context = context + (token,)    # 选中的 token 追加回上下文
    return context, prob

ctx_a, p_a = generate(("预", "付", "款"))
ctx_b, p_b = generate(("退", "款", "。"))
print("路径A:", "".join(ctx_a), "概率:", round(p_a, 3))
print("路径B:", "".join(ctx_b), "概率:", round(p_b, 3))
assert abs(p_a - 0.6 * 0.9 * 1.0) < 1e-12
assert abs(p_b - 0.4 * 0.8 * 1.0) < 1e-12
assert model[("预",)] != model[("退",)]  # 首步不同，后续分布就不同
```

```text
路径A: 预付款 概率: 0.54
路径B: 退款。 概率: 0.32
```

两条路径共享同一"模型"，首步不同第二步分布就不同；路径概率恰等于各步条件概率之积。

**边界与常见误解**：概率高只表示"在此上下文下更可能"，不表示"事实为真"，训练数据里常见的错误说法同样拿高概率；温度、top-k、top-p 改变"怎么选"，不改变承载的知识，调温度治不了幻觉。真实词表几万到几十万项，这里只是玩具；softmax 数值例子见深入精讲。

**对应基础知识**：对应本章深入精讲 AI01 · 2.1〈模型不是"查数据库"，而是逐步预测〉与 AI01 · 3.1〈为什么"预测下一个 token"能表现成理解〉；温度与采样的数值实验见深入精讲 AI01 · 4.1。下一步：深挖 2 解释训练改了什么。

### 深入精讲：一张地图：从文本到行为

<!-- lesson-begin: ai-foundations-01 -->

#### AI01 · 1. 学习目标与前置知识

能沿一次回答说明：文本怎样变成模型输入，模型怎样为下一个片段打分、选出片段并继续生成；还要分清训练怎样改变模型，应用程序又要补哪些检查。前置：会基本编程；不要求微积分。

**本章从这里开始：** 用户输入“预付款上限是多少”，模型输出一段流畅回答。中间发生了什么？如果回答错了，是 tokenizer、模型参数、上下文、采样还是检索的问题？这一章先给一张可定位故障的地图。

#### AI01 · 2. 基础知识讲解

##### AI01 · 2.1 模型不是“查数据库”，而是逐步预测

先把生成过程拆成重复的小步骤：模型读到已有文本，为可能接在后面的各个token计算概率，按解码规则选出一个，接到文本后面，再预测下一个。token是模型处理文本的片段，下一章专门解释怎样切分。这样依赖前面内容、逐步生成后面内容的方式，叫**自回归生成**。

```text
输入：查询 预付款 上限 是 多少
预测：下一 token 概率分布
选择：？ -> “预”
追加：查询 预付款 上限 是 多少 预
再预测：下一个 token -> “付”
...
```

“回答”是很多次小预测拼起来的序列，不是一次性从知识库取出完整句子。这解释了三个现象：

- 输出可以很流畅，但事实可能错；
- 同一问题多次调用可能不同（采样）；
- 上下文里给什么证据，会直接影响下一步概率。

##### AI01 · 2.2 五层地图

| 层 | 回答的问题 | 典型失败 |
| --- | --- | --- |
| Tokenizer | 文本被切成什么单位？ | 中文/代码 token 数估算错、特殊字符异常 |
| 表示/Embedding | 每个 token 变成什么向量？ | 把 token 向量当成句子语义向量 |
| Transformer | 上下文怎样互相影响？ | 长文定位差、注意力被无关内容分散 |
| 输出/采样 | 下一个 token 怎样选？ | 温度/截断设置导致重复或跑偏 |
| 系统边界 | 证据、权限、工具、评测 | RAG 没召回、越权、指标选错 |

先按“改了哪里”区分方法：训练调整模型内部的参数；推理通常保持参数不变，处理本次输入；RAG把检索出的资料加入本次输入；微调则再次训练一部分或全部参数。排查问题时，先说明需要补的是当前资料，还是模型的回答行为，再决定改哪一部分。

##### AI01 · 2.3 一个最小概率例子

softmax 的定义是：先把每个 logit 变成正数，再除以所有正数的总和。

```text
p_i = exp(z_i) / Σ_j exp(z_j)
```

假设下一个 token 的 logits 为 `“预”=2.0、 “付”=1.0、 “退”=0.0`。直接代入：

```text
exp(2)=7.389，exp(1)=2.718，exp(0)=1，总和=11.107
p(预)=7.389/11.107≈0.665
p(付)=2.718/11.107≈0.245
p(退)=1/11.107≈0.090
```

预期三者相加为 1。温度 0.5 时代入 `z_i/T`，得到 `4、2、0`，分布约为 `0.867/0.117/0.016`；温度 2 时得到 `1、0.5、0`，分布约为 `0.506/0.307/0.186`。同一组 logits 下，前者更集中，后者更平坦。

- 贪心解码选概率最高的“预”；
- 按分布采样可能选“付”；
- 对原始分布 top-k=2，只保留“预”“付”，重新归一化为约 `0.731/0.269/0`；
- top-p=0.9 也保留“预”“付”，因为累计到 0.910 才达到阈值。

概率高只表示“在这个上下文下更可能”，不表示“事实为真”。模型可能对错误内容给出高概率，因为训练数据里这种说法常见。边界：候选集合为空、温度写成 0、或把温度当事实校验，都会让这段计算失去意义；本章的 `distribution` 用大于 0 的温度，生产服务再说明 0 的贪心语义。

##### AI01 · 2.4 训练与推理不是一回事

| 阶段 | 做什么 | 改变什么 |
| --- | --- | --- |
| 预训练 | 大量文本上预测下一 token | 参数 |
| SFT | 用示例教“怎样回答任务” | 参数（或部分参数） |
| RLHF/DPO | 用偏好让输出更符合人类选择 | 参数/策略 |
| 推理 | 用固定参数处理当前输入 | 不改变参数 |
| RAG | 把检索证据放进上下文 | 不改变参数 |
| 提示 | 改变指令/示例/格式 | 不改变参数 |

面试里常见的错误是把“模型不知道新政策”直接归因于“需要微调”。如果知识每天变化，RAG 通常更合适；如果是固定格式/风格/任务行为，SFT 或提示可能更合适；如果是基础能力不足，才考虑更大模型或训练。

##### AI01 · 2.5 系统边界为什么必须存在

模型优化的是“下一个 token 的预测”，不是“事实正确”“有权访问”“操作可回滚”。所以系统要补：

- 检索与引用：给事实来源；
- 权限与租户：在检索/执行前过滤；
- 工具审批与幂等：写操作不能只靠模型判断；
- 评测：用独立数据证明有效，而不是看一次演示。

#### AI01 · 3. 原理讲解与推导

##### AI01 · 3.1 为什么“预测下一个 token”能表现成理解

为了预测后续文字，模型会学习利用上下文中的语法、词义、人物关系和常见任务模式。注意力负责让当前位置组合其他位置的信息，前馈层继续变换这些表示，多层处理后再预测输出。这能形成很强的语言与任务能力，但训练得到的统计规律，并不等于一份能逐条查证的事实数据库。

##### AI01 · 3.2 上下文是“工作记忆”，不是永久记忆

本次输入、历史消息、检索证据、工具结果都占上下文窗口。窗口是 token 上限，不是字符上限；超出后要截断、摘要或检索。窗口变大不等于模型能同等可靠地使用每个位置，长上下文仍有定位和“中间遗忘”问题。

设窗口 8192，系统提示 400、历史 1200、当前问题 100、证据 5600、输出预算 800，总计 8100，只剩 92 token 余量。预期是“勉强放得下但不安全”；若工具再返回 200 token 就超限。应把证据缩到与问题直接相关的 2–3 段，而不是无声砍掉末尾证据。这里只演示预算算术，真实计数仍由目标 tokenizer 给出。

把同一个问题问两次。第一次附上两句制度摘录，第二次只发问题，并关闭应用补历史的功能。模型第二次仍可能给出相同词句，这也可能来自参数中的一般规律。要验证应用是否真的传入历史或检索结果，看请求里的实际消息，再核对出处。

##### AI01 · 3.3 参数记忆与非参数记忆

- **参数记忆**：训练时压进权重的知识，更新慢、难溯源、可能过时。
- **非参数记忆**：检索库、数据库、文件，更新快、可引用、可权限控制。

RAG 把非参数记忆放进上下文；微调把行为/知识写进参数。两者可以组合，但要先问“更新频率、可追溯性、权限、成本”四个约束。

用同一需求代入：制度每周可能变化，需要引用且按租户授权，四项分别指向外部检索、可引用、可过滤、按本次检索计费；因此优先 RAG。若公司只要求固定 JSON 格式、制度不变，才更偏向提示或 SFT。边界：RAG 不能补基础推理能力，微调也不能让参数自动获得实时权限。

##### AI01 · 一次预测如何变成一段话

设首步选到“预”，下一步的分布以已经包含“预”的上下文为条件。整段路径的概率由各步条件概率相乘，前一步选了别的词，后面的分布也会改变。因此首处偏差可以沿生成链放大。分析一段错误回答时，先标出第一个失去依据的断言。

#### AI01 · 4. 示例与逐步走查

##### AI01 · 4.1 温度改变的到底是哪一步

```python
# runnable
import math

logits = {"预": 2.0, "付": 1.0, "退": 0.0}

def distribution(logits, temperature=1.0):
    if temperature <= 0:
        raise ValueError("temperature 必须大于 0")
    scaled = {token: value / temperature for token, value in logits.items()}
    maximum = max(scaled.values())
    exps = {token: math.exp(value - maximum) for token, value in scaled.items()}
    total = sum(exps.values())
    return {token: value / total for token, value in exps.items()}

print("输入:", logits)
for temperature in (0.5, 1.0, 2.0):
    probabilities = distribution(logits, temperature)
    print("中间结果:", {"temperature": temperature, "probabilities": probabilities})
print("输出:", "低温选预；采样可能选付；高温候选更分散")
assert abs(sum(distribution(logits).values()) - 1) < 1e-12
assert distribution(logits, 0.5)["预"] > distribution(logits, 2.0)["预"]
```

模型输出的是 logits，不是概率；softmax 才把 logits 变成概率。温度不改变客观事实，也不保证提升事实性；但它改变生成分布，因此**可能改变本次生成的答案是否正确**。温度小于 1 更集中，大于 1 更分散。减最大值只防止 `exp` 溢出，不改变最终比例。

逐步检查：

1. 输入被 tokenizer 切成 token；
2. 每个 token 变成向量，进入 Transformer；
3. 最后一层输出词表上的 logits；
4. softmax + 温度/截断得到采样分布；
5. 选中的 token 追加回上下文，继续下一轮。

##### AI01 · 4.2 把一次失败定位到层

以“制度已改成 20%，回答却是 30%”为例，先记录每层可观察的中间结果：输入日期是否为 2026-07-01；token 预算是否保住证据句；检索候选是否有新版 B；上下文是否真的含 B；输出是否引用 B。若引用 B 却答 30%，首个失真层至少已缩小到生成/校验，而不能只凭最终文字怪 tokenizer。

| 操作 | 预期结果 | 定位证据 |
| --- | --- | --- |
| 保持模型不变，把正确原文直接放进上下文 | 回答应能使用 20% | 仍答错说明生成/组织需继续查 |
| 恢复自动检索，但记录候选 ID | 当前日期、当前租户应召回 B | 没有 B 时查召回/过滤 |
| 固定候选 B，只检查引用 | 引用文本应含 20% | 引用存在但答 30% 是忠实性失败 |

#### AI01 · 5. 练习

##### AI01 · 练习一：跟写

用三个候选 token 和不同 temperature（0.2、1、2）手算 softmax 分布，说明哪个更集中、哪个更平坦。完成标准：三组概率各约为 1，0.2 的最大概率高于 1，1 又高于 2，并与第 4 节 0.5 的结果连成趋势。

##### AI01 · 练习二：改造

给上面的 `distribution` 增加 top-k：只保留概率最高的 k 个候选，重新归一化。说明 k=1 与贪心解码的关系。完成标准：k=2 后第三项为 0，前两项和为 1；k=1 时最高项为 1。若并列最高，先写清平局规则，不能把字典顺序当成天然语义顺序。

##### AI01 · 练习三：独立

选一个你熟悉的 AI 应用失败案例，画五层地图，标出“首个失真层”和“为什么不是其他层”。例如：回答引用了旧制度，是检索层、上下文层还是模型层？完成标准：至少给两层中间证据，并设计一个只改一层的对照实验。

#### AI01 · 6. 验收与自测

**行为验收：** 能画出自回归循环；能解释 token/概率/采样/上下文/参数各在哪一层；能说出一个“模型没错但系统错”的例子。

**原理验收：** 能说明“预测下一 token”为什么能表现成理解，以及它的边界；能区分参数记忆与非参数记忆。

**操作：** 固定 logits `[2,1,0]`，分别运行温度 0.5/1/2，再把正确证据直接放入上下文。**预期：** 分布从集中变平坦；有正确证据时回答应能引用 20%。**证据：** 保留三组概率、候选来源 ID 和最终引用；概率表证明采样设置生效，引用文本证明证据进入上下文，两者不能互相替代。

##### AI01 · 6.1 先预测，再查看解释

temperature=0 是否保证同一问题每次输出完全一致？

<details>
<summary>完成预测后查看解释</summary>

不保证。temperature=0 通常等价于贪心/近似确定性解码，但跨模型版本、硬件、批处理、数值精度和服务端实现仍可能不同；系统提示、上下文和工具结果变化也会改变输出。要可复现，需要固定模型版本、参数、输入和评测口径。

</details>

#### AI01 · 7. 面试问答与参考回答

**问：大模型生成回答的本质是什么？**

自回归地预测下一个 token：根据已有上下文输出词表上的概率分布，选一个 token 追加，再继续。回答是多次预测拼成的序列，不是从知识库一次取出。

**问：为什么模型会“胡说”？**

训练目标是预测概率，不是保证事实；参数记忆可能过时/缺失，上下文可能没有证据，采样会选到低概率内容。系统要用检索、引用、校验和评测补事实边界。

**问：RAG、微调、提示各改哪一层？**

RAG 改上下文（外部证据），提示改指令/示例，微调改参数/行为；知识频繁更新优先 RAG，固定格式/行为可考虑微调，基础能力不足才考虑更大模型/训练。

#### AI01 · 8. 本章小结与参考

##### AI01 · 8.1 一页知识地图

**本章主问题：** 从用户输入到一段流畅回答，中间经过哪几层，答错时该去哪一层找原因？

**一条主线：**

```text
输入文本 → 切 token → 向量/注意力 → logits → 温度+截断采样 → 拼成回答
```

**三个关键词：** 自回归、五层地图、参数与上下文——自回归决定回答是逐 token 拼出来的，五层地图决定先定位哪一层，参数/上下文的区分决定该训练还是该检索。

**最容易错：**

- 把回答当成一次性从知识库取出，忘了它是逐 token 采样拼成的序列；
- 用温度调事实：概率高只说明在这个上下文下更可能，不说明为真；
- 把“模型不知道新政策”直接归因于微调，而知识高频更新应先考虑 RAG；
- 只盯着模型，不补检索、权限、审批和评测这些系统边界。

**与前后章：** 上一章（导读）只给学习方法和章节链，不碰模型内部；下一章要拆开地图第一层——文本究竟怎样被切成 token。

**学完应能：**

- 画出一次调用的自回归循环，标出 token、logits、softmax 与采样位置；
- 用五层地图给一个真实失败案例定位首个失真层，并说明为什么不是其他层；
- 区分参数记忆与非参数记忆，判断一个需求该改参数、改上下文还是改提示；
- 解释 temperature 为什么改变本次答案却不修复事实。

##### AI01 · 8.2 参考与后续学习

参考：[Attention Is All You Need](https://arxiv.org/abs/1706.03762)、[Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165)、[Anthropic: Context Engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)。

<!-- lesson-end -->
<!-- /course-supplement -->

## 2. 训练流程速览：从乱码到 ChatGPT

```
原始互联网文本 (15T tokens)
     │ Pretrain（无监督，下一个词预测）
     ▼
基础模型 (Base Model) — 会接龙但不会聊天
     │ SFT（监督微调，给"指令-回答"对）
     ▼
指令模型 (Instruct Model) — 会聊天但有时不听话
     │ RLHF / DPO（用人类偏好对齐）
     ▼
对齐后模型 (Chat Model) — 你在用的 Claude/GPT
```

| 阶段 | 数据 | 算力 | 时间 |
|---|---|---|---|
| Pretrain | 万亿 tokens | 数千 H100，数月 | 占 99% 成本 |
| SFT | 数万-数百万对话 | 几十张卡，几天 | 教礼貌 |
| RLHF/DPO | 数万人类偏好 | 同上 | 教价值观 |

记一句：**Pretrain 决定了"知道多少"，后训练决定了"听不听话"**。

---

<!-- course-supplement: 2. 训练流程速览：从乱码到 ChatGPT -->
### 原理深挖 2 · 训练改参数，推理用参数

**问题**：Pretrain→SFT→RLHF 各阶段改了什么？模型答错，是不是"还没学会"，该再训一遍？

**机制推导**：模型的"知识与习惯"全存在**参数**（神经网络里海量可调的数值）里。三阶段本质相同：定义目标函数，在数据上算梯度、更新参数；区别只在目标与数据——预训练以"预测下一个 token"为目标，在万亿 token 文本上学一般规律，占 99% 成本；SFT 用"指令-回答"对教怎样回答；RLHF/DPO 用人类偏好调整行为倾向。目标不同，能改善的就不同，这就是"知道多少"与"听不听话"的分界。**推理**则参数冻结：改提示、加检索证据（RAG）、换系统指令都不触碰参数，只改变本次预测的条件。排查规则：缺**当前证据**（制度昨天刚改）优先改检索——参数不可能知道训练截止后的事；**输出习惯**不对（格式总错）先加结构约束与校验，必要时才 SFT；**基础能力**不足才考虑更大模型或继续训练。训练代价高，收益必须用同一份保留题集证明；损失下降只意味着更好拟合目标，不等价于业务事实可靠。

**对照实验**：用单参数玩具模型，把"训练改参数"和"推理用参数"拆开验证。

```python
w = 0.0
x, y = 2.0, 6.0  # 目标规律 y = 3x，玩具模型要学出 w = 3

def train_step(w, x, y, lr=0.1):
    pred = w * x
    grad = 2 * (pred - y) * x      # 平方损失对 w 的梯度
    return w - lr * grad           # 沿梯度反方向更新参数

def infer(w, x):
    return w * x                   # 推理：只读参数，不写参数

before = w
print("推理结果:", infer(w, x), "参数:", w)
assert w == before                 # 推理调用前后参数纹丝不动
for step in range(3):
    w = train_step(w, x, y)
    print(f"第{step + 1}步训练后 w = {w:.3f}, 预测 = {infer(w, x):.3f}")
assert w != before
frozen = w
infer(frozen, x)                   # 换输入再推理，参数依然不变
assert frozen == w
```

```text
推理结果: 0.0 参数: 0.0
第1步训练后 w = 2.400, 预测 = 4.800
第2步训练后 w = 2.880, 预测 = 5.760
第3步训练后 w = 2.976, 预测 = 5.952
```

三步训练让 w 逼近目标 3；推理无论多少次、换什么输入，w 都不变——区别就在这行断言里。

**边界与常见误解**：知识高频更新时 RAG 通常比微调合适——检索库即时更新、可引用、可按权限过滤，参数更新慢、难溯源、可能过时；"答得礼貌"不等于"核验过事实"，偏好优化调的是倾向，不是真伪。玩具只有一个参数，真实训练有数十亿参数，但"目标决定能改善什么"的骨架一致。

**对应基础知识**：对应本章深入精讲 AI01 · 2.4〈训练与推理不是一回事〉与 AI01 · 3.3〈参数记忆与非参数记忆〉。承接深挖 1 的参数/工作记忆之分；下一步：深挖 3 用约束思维做选型。


<!-- /course-supplement -->

## 3. 2026 主流模型现状（重要！背下来）

> 截至 2026 年 6 月，下面是真实在用的旗舰阵容。

### 3.1 Claude（Anthropic）— 代码与 Agent 之王

| 模型 | 定位 | 上下文 | 特点 |
|---|---|---|---|
| **Claude Opus 4.5** | 最强旗舰 | 1M | 长任务规划、复杂代码 |
| **Claude Sonnet 4.5** | 主力 | 1M | 性价比之王，extended thinking |
| **Claude Haiku 4.5** | 小快灵 | 200K | 高频调用、便宜快 |

亮点：1M 上下文、Tool Use 稳定、prompt caching 省钱、computer use。

### 3.2 OpenAI

| 模型 | 定位 | 备注 |
|---|---|---|
| **GPT-5** | 旗舰 | 通用强 |
| **GPT-4.5** | 上一代主力 | 仍在大量产品中 |
| **o3 / o4** | 推理系列 | 数学/代码题霸 |

### 3.3 Google Gemini 2.5

- **Pro**：多模态最强（视频原生）
- **Flash**：超长上下文 + 极便宜

### 3.4 开源阵营

| 模型 | 厂家 | 特点 |
|---|---|---|
| **Llama 4** | Meta | 开源旗舰，本地可跑 |
| **DeepSeek V3 / R1** | DeepSeek | 推理强 + 价格屠夫 |
| **Qwen 3** | 阿里 | 中文最强开源 |

### 3.5 选型矩阵

| 场景 | 推荐 |
|---|---|
| 写代码 / Agent | Claude Sonnet 4.5 |
| 极致便宜批处理 | Haiku 4.5 / DeepSeek V3 |
| 多模态视频 | Gemini 2.5 Pro |
| 离线 / 数据敏感 | Llama 4 本地 |
| 中文创作 | Qwen 3 / Claude |
| 数学题 | o4 / DeepSeek R1 |

**比较维度**：上下文、价格（input/output）、速度（tok/s）、推理能力、Tool Use 稳定性、多模态、是否开源。

---

<!-- course-supplement: 3. 2026 主流模型现状（重要！背下来） -->
### 原理深挖 3 · 选型看任务约束与总成本，不是排行榜

**问题**：选型矩阵为什么不能背下来一劳永逸？便宜模型单价只有旗舰几分之一，为什么整体成本可能更高？

**机制推导**：先看清表里数字：**上下文长度**是输入加输出的规模上限，不保证长文任意位置都准确（存在"中间遗忘"）；**基准成绩**只反映相应题集与配置，换题集、换采样参数名次就变；**价格**只是总成本的一个因子。排行是特定时刻的快照，任务约束才是稳定的——选型从约束出发：先列**硬约束**（结构化输出、工具调用稳定性、多模态、延迟上限、数据合规），不满足直接出局；再对候选用**同一任务集**比较，记录逐题结果而不是看一次演示。关键一步是算**总成本**：每个成功任务的期望成本 = 期望调用次数 × 单价 + 期望失败次数 × 复核成本。失败率够高时后一项占大头，便宜模型反而更贵——单价表只展示了第一项。最后留**可重跑的记录**：模型标识、端点、参数、日期、逐题结果；版本与价格持续变化，要学的是可重跑的选型方法，不是背型号。

**对照实验**：用期望值算"便宜但不稳"和"贵但稳"的总成本。

```python
def total_cost(price, success_rate, review_cost, tasks=1000):
    attempts = tasks / success_rate      # 期望调用次数
    api_cost = attempts * price
    failed = attempts - tasks            # 最终仍需人工兜底的次数
    return api_cost + failed * review_cost

cheap = total_cost(price=1.0, success_rate=0.6, review_cost=5.0)
strong = total_cost(price=3.0, success_rate=0.95, review_cost=5.0)
print(f"便宜模型总成本: {cheap:.1f}")
print(f"贵模型总成本: {strong:.1f}")
assert cheap > strong                    # 单价低 3 倍，总成本反而更高
```

```text
便宜模型总成本: 5000.0
贵模型总成本: 3421.1
```

便宜模型 API 费用确实低，但 666 次失败的人工兜底把总成本推到 5000，反超贵模型的 3421——只看单价表就会选错。

**边界与常见误解**：基准成绩别直接外推到自己的任务，题集污染与评测口径会让分数虚高；"1M 上下文"不等于"塞进一整本书效果一样"，窗口大小与长文利用是两回事。成功率与复核成本是假设值，要在自己任务集上实测；"背下来"只为熟悉格局，决策仍回到约束与实测。

**对应基础知识**：对应本章深入精讲 AI01 · 2.2〈五层地图〉的系统边界层；token 单价与费用公式见原理深挖 7；开放权重与闭源 API 的区分见原理深挖 4。


<!-- /course-supplement -->

## 4. 闭源 vs 开源 vs 本地

| | 闭源 API | 开源 API | 本地 (Ollama) |
|---|---|---|---|
| 质量 | 最强 | 中-强 | 弱-中 |
| 成本 | 按 token | 按 token / 自建 | 一次电费 |
| 隐私 | 数据出境 | 看供应商 | 100% 本地 |
| 延迟 | 网络 | 网络 | 取决于硬件 |
| 适合 | 产品上线 | 国内合规 | 学习/原型 |

---

<!-- course-supplement: 4. 闭源 vs 开源 vs 本地 -->
### 原理深挖 4 · 开放权重、开源与本地部署是三个维度

**问题**：能下载权重就算"开源"吗？本地跑数据就一定不出机器？为什么 8B 模型 16G 内存能跑，70B 要 64G+？

**机制推导**：三个概念常被混用：**开放权重**指能下载参数文件自己运行；**开放源码**还要求训练代码、数据与完整许可公开——多数"开源模型"实际只开放权重；**本地部署**是运行位置的选择，与前两者正交，开放权重既能本地跑也能走云端 API。不能用一个标签推断系统性质，许可与部署条件要分别核对。再算内存账：权重下限 = 参数量 × 每参数字节数，8B 参数 fp16（每参数 2 字节）约 14.9 GiB，int8 量化减半、int4 再减半——这解释了 16G/64G 门槛。但运行时还要保存 **KV 缓存**（注意力为已生成 token 缓存的中间结果，随上下文增长）、临时张量与框架开销，"权重减半"不等于"整机需求减半"，更不能按位数比例推算同倍提速；量化可能损失精度，速度要在具体任务上测。最后看数据流：本地只把模型计算移进自己环境，日志、遥测、权重下载与外部工具仍可能联网，"100% 本地"仅指推理计算本身；云端则引入请求容量、供应方变更与数据处理约束。

**对照实验**：算 8B 模型不同精度的权重占用，再叠加运行时开销。

```python
params = 8_000_000_000
def weight_gb(bits):
    return params * bits / 8 / 1024**3   # 位数 → 字节 → GiB

fp16, int8, int4 = weight_gb(16), weight_gb(8), weight_gb(4)
print(f"fp16 权重: {fp16:.2f} GiB")
print(f"int8 权重: {int8:.2f} GiB")
print(f"int4 权重: {int4:.2f} GiB")
assert fp16 > int8 > int4
kv_cache_gb = 2.0                        # KV 缓存等运行时开销（示意值）
total_int4 = int4 + kv_cache_gb
print(f"int4 + 运行时开销: {total_int4:.2f} GiB")
assert total_int4 > int4                 # 权重之外还有开销
assert abs(fp16 / int4 - 4.0) < 1e-9     # 权重差 4 倍，整机需求不是
```

```text
fp16 权重: 14.90 GiB
int8 权重: 7.45 GiB
int4 权重: 3.73 GiB
int4 + 运行时开销: 5.73 GiB
```

fp16 权重就占 14.90 GiB，几乎吃满 16G 机器；int4 后权重 3.73 GiB，加运行时开销整机 5.73 GiB——不是 fp16 的四分之一。

**边界与常见误解**：能下载权重不等于可随意商用，部分许可限制月活或使用场景；本地跑也不是零成本，电费、折旧与运维都是账。比较质量先固定任务再测，别直接比不同量化、硬件下的同一模型；具体型号按当前权重与许可核对。

**对应基础知识**：字节与字符的区分见本章深入精讲 AI02 · 2.3〈字节级 BPE 与多语言〉；本地推理链路与聊天模板见原理深挖 9；选型方法见原理深挖 3。


<!-- /course-supplement -->

## 5. Anthropic API 完整教程

### 5.1 申请 API key

1. 打开 console.anthropic.com → 注册
2. Billing 充值（最低 5 美元）
3. API Keys → Create Key → 复制 `sk-ant-xxx`
4. 写进 `~/.zshrc`：

```bash
export ANTHROPIC_API_KEY="sk-ant-xxx"
```

### 5.2 安装 SDK

```bash
pip install anthropic
```

### 5.3 第一个请求

```python
from anthropic import Anthropic

client = Anthropic()  # 自动读 ANTHROPIC_API_KEY

resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[
        {"role": "user", "content": "用一句话解释 LLM"}
    ],
)
print(resp.content[0].text)
```

### 5.4 messages 接口三种角色

```python
messages = [
    {"role": "user", "content": "你好"},          # 用户
    {"role": "assistant", "content": "您好！"},    # 模型上一轮
    {"role": "user", "content": "讲个笑话"},
]

resp = client.messages.create(
    model="claude-sonnet-4-5",
    system="你是一位幽默的相声演员，回答都用包袱。",  # ← system 单独传
    max_tokens=512,
    messages=messages,
)
```

注意：**system 不放在 messages 里**，是顶级参数。

### 5.5 关键参数

| 参数 | 作用 | 建议 |
|---|---|---|
| `temperature` | 0=确定，1=随机 | 代码/事实 0，创作 0.7 |
| `top_p` | 核采样 | 一般保持默认 |
| `max_tokens` | 最长输出 | 设上限，防失控 |
| `stop_sequences` | 遇到就停 | 自定义边界 |

### 5.6 流式输出（SSE）

```python
with client.messages.stream(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "写一首关于秋天的诗"}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

底层是 Server-Sent Events，每个 `event: content_block_delta` 携带一片 token。

### 5.7 Extended Thinking（推理模式）

Sonnet 4.5 支持显式"先想再答"：

```python
resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=8192,
    thinking={"type": "enabled", "budget_tokens": 4000},
    messages=[{"role": "user", "content": "证明根号 2 是无理数"}],
)
for block in resp.content:
    if block.type == "thinking":
        print("【思考】", block.thinking)
    elif block.type == "text":
        print("【回答】", block.text)
```

`budget_tokens` 是模型可以"在脑子里写草稿"的预算。

### 5.8 错误处理

| 状态码 | 含义 | 处理 |
|---|---|---|
| 400 | 请求格式错 | 修代码 |
| 401 | key 错 | 检查 env |
| 429 | 速率限制 | 退避重试 |
| 529 | 服务器忙 | 退避重试 |

```python
import time, anthropic
def call_with_retry(fn, max_try=5):
    for i in range(max_try):
        try:
            return fn()
        except (anthropic.RateLimitError, anthropic.APIStatusError) as e:
            if e.status_code in (429, 529) and i < max_try - 1:
                time.sleep(2 ** i)
                continue
            raise
```

---

<!-- course-supplement: 5. Anthropic API 完整教程 -->
### 原理深挖 5 · 消息结构、无状态接口与重试退避

**问题**：模型似乎"记得"上一轮，为什么历史还要塞进 messages 重发？system 为什么单独传？429 为什么要等 1、2、4 秒而不是立刻重试？

**机制推导**：聊天 API 是**无状态**的：服务端不保存对话，每次请求都是独立预测；"记忆"完全来自应用把历史重新作为输入发送——模型以完整消息序列为条件生成下一轮（正是深挖 1 的条件概率），没发送的本地记录不会成为上下文。每条消息带 `role` 与 `content`：assistant 历史被当成"我之前说过的话"，user 是"对方现在的要求"，条件作用不同；system 是贯穿对话的全局约束，协议把它作为顶级参数与逐轮对话分开。响应同样结构化：内容可含文本、思考、工具调用等块，结束原因说明生成为何停下；流式（SSE）单个事件未必含完整文本或工具参数，要按协议累积、终止后校验，不能收到一块就当完整业务结果。重试从错误语义推导：400/401 是请求本身的错，重试不会变对，要修代码；429/529 是"服务器忙"，立刻重试只会更忙，所以**指数退避**——第 i 次失败后等 2⁰、2¹、2²…秒，给恢复时间，也避免客户端同时涌回；设上限，超限抛异常。

**对照实验**：离线拼装请求结构，再用假 sleep 模拟"失败两次后成功"，验证退避序列。

```python
system = "你是一位幽默的相声演员。"
history = [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "您好！"},
    {"role": "user", "content": "讲个笑话"},
]
request = {"model": "claude-sonnet-4-5", "system": system,
           "max_tokens": 512, "messages": history}
assert all(m["role"] != "system" for m in request["messages"])
assert request["system"] == system

slept = []
def fake_sleep(seconds):
    slept.append(seconds)              # 记录等待时长，不真的睡

class FakeRateLimit(Exception):
    status_code = 429

def call_with_retry(fn, max_try=5, sleep=fake_sleep):
    for i in range(max_try):
        try:
            return fn()
        except FakeRateLimit:
            if i < max_try - 1:
                sleep(2 ** i)          # 指数退避：1, 2, 4, 8...
                continue
            raise

attempts = {"n": 0}
def flaky():
    attempts["n"] += 1
    if attempts["n"] < 3:
        raise FakeRateLimit()
    return "ok"

result = call_with_retry(flaky)
print("结果:", result, "尝试次数:", attempts["n"], "退避序列:", slept)
assert result == "ok" and slept == [1, 2]
```

```text
结果: ok 尝试次数: 3 退避序列: [1, 2]
```

第一条断言钉住"system 不在 messages 里"；退避序列 `[1, 2]` 正是 2⁰、2¹——第三次成功，不再等待。

**边界与常见误解**：SDK 调用成功不等于内容处理正确，升级 SDK 要用固定的脚本化响应检查解析；把 system 塞进 messages 不会获得同等效果，可能被拒绝或当普通消息。退避只对瞬时错误有效，写操作还要考虑幂等，不能盲目重试；工具调用块 W03 展开。

**对应基础知识**：对应本章深入精讲 AI01 · 2.5〈系统边界为什么必须存在〉；消息怎样被切成 token、角色边界标记的作用见深入精讲 AI02 · 2.4〈特殊 token〉。下一步：深挖 6 看内容块怎样承载图片与 PDF。


<!-- /course-supplement -->

## 6. 多模态：图片与 PDF

### 6.1 图片输入

```python
import base64, httpx
img = base64.standard_b64encode(httpx.get("https://...").content).decode()
resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[{
        "role": "user",
        "content": [
            {"type": "image", "source": {"type": "base64",
             "media_type": "image/jpeg", "data": img}},
            {"type": "text", "text": "图里有几只猫？"},
        ],
    }],
)
```

### 6.2 PDF 输入

```python
{"type": "document", "source": {"type": "base64",
 "media_type": "application/pdf", "data": pdf_b64}}
```

Claude 会把 PDF 当成"图 + 文"理解，长 PDF 自动分页。

---

<!-- course-supplement: 6. 多模态：图片与 PDF -->
### 原理深挖 6 · 多模态输入：内容块与解析边界

**问题**：图片为什么要编成 base64 塞进内容块，而不是传文件名？扫描版 PDF 肉眼有字，为什么提取可能是空的，模型还得出"没有相关条款"？

**机制推导**：messages 传输的是**结构化内容块**：content 可以是列表，每块声明类型（text/image/document）与来源，输入管线按块做不同转换——文本走 tokenizer，图片经尺寸处理、分块与视觉编码变成视觉 token，PDF 按页解析成文本层加页面图像。所以"能接受某格式"不代表"每页都被正确解释"：扫描页没有文本层，文本提取就是空。base64 是把任意字节用可打印 ASCII 表示的传输编码：每 3 字节编成 4 字符，体积膨胀约三分之一；它解决"二进制怎样安全放进 JSON"，与理解无关——文件字节数不能推算上下文占用与费用，视觉 token 按内部规则计算，没有简单换算。由此推出证据纪律：关键数值要能回到具体页或区域，分别核对识别文本、字段位置与结论——表格识别错误可能把金额与主语分离，文字通顺证明不了对应正确；读不出的材料保留失败状态，"未识别到文本"是输入失败，"没有相关条款"是内容结论，不能划等号。

**对照实验**：验证 base64 往返与膨胀，拼装内容块，模拟扫描页的提取状态。

```python
import base64

raw = b"\xff\xd8fake-jpeg-bytes"       # 17 字节的假图片数据
encoded = base64.standard_b64encode(raw).decode()
assert base64.b64decode(encoded) == raw  # 编码往返无损
print(f"原始字节: {len(raw)}, base64 字符: {len(encoded)}")

content = [
    {"type": "image", "source": {"type": "base64",
     "media_type": "image/jpeg", "data": encoded}},
    {"type": "text", "text": "图里有几只猫？"},
]
assert [b["type"] for b in content] == ["image", "text"]

pages = {1: "预付款上限为合同额的 20%。", 2: ""}  # 第2页是扫描件，文本层为空
def extract(page_text):
    if not page_text.strip():
        return {"status": "unreadable", "text": ""}
    return {"status": "ok", "text": page_text}

results = {p: extract(t) for p, t in pages.items()}
assert results[2]["status"] == "unreadable"
print("第2页状态:", results[2]["status"], "→ 不能推断「没有相关条款」")
```

```text
原始字节: 17, base64 字符: 24
第2页状态: unreadable → 不能推断「没有相关条款」
```

17 字节编码后 24 字符（膨胀约三分之一），解码分毫不差；第 2 页提取为空被标记 unreadable，而不是当成"这页没有条款"。

**边界与常见误解**：别用文件大小估图片费用，分辨率高的小文件也可能拆出大量视觉 token；PDF"打开成功"不等于每页被读到，加密、损坏、纯扫描页各有各的失败方式。内容块顺序也有意义，多图时注明每个问题指向哪张图；完整方法在进阶 19 展开。

**对应基础知识**：字节与字符的区分见本章深入精讲 AI02 · 2.3〈字节级 BPE 与多语言〉；"候选结果必须核验"的纪律见原理深挖 0。


<!-- /course-supplement -->

## 7. Tokenizer 与成本

### 7.1 BPE 速览

LLM 不直接看字符，先把文本切成 **token**（一段子词）。Claude/GPT 用 BPE 算法：高频组合合并成一个 id。

经验值（英文）：1 token ≈ 0.75 词；（中文）：1 字 ≈ 1.5-2 token。

### 7.2 算 token

```python
# Anthropic 提供 count_tokens
n = client.messages.count_tokens(
    model="claude-sonnet-4-5",
    messages=[{"role": "user", "content": "你好"}],
)
print(n.input_tokens)
```

### 7.3 成本心算公式

```
成本 = input_tokens × 单价_in + output_tokens × 单价_out
       - cached_tokens × (1 - 0.1)   # 命中缓存只收 10%
```

每次调用前估一估，月底就不会被账单吓到。

---

<!-- course-supplement: 7. Tokenizer 与成本 -->
### 原理深挖 7 · token 计费与上下文预算

**问题**：既然有"1 汉字 ≈ 1.5–2 token"的经验值，为什么还不能按字数估账单？问题只有十几个字，费用大头为什么常在输出？多轮对话为什么越聊越贵？

**机制推导**：tokenizer 定义文本与整数序列的映射：常见片段合并成一个 token，生僻文本拆成更多片段，中文、代码、空白的行为都依赖具体 tokenizer（BPE 合并见下方深入精讲）。所以字符数只能给量级估计——同一句话换模型 token 数就变，真实计数用 `count_tokens` 或响应的用量字段。成本公式从计价规则直接推出：输入 I、输出 O 个 token，每百万单价 pᵢ、pₒ，基础费用 `(I×pᵢ + O×pₒ)/10⁶`。注意两个不对称：输出单价通常是输入的数倍，问题再短、回答一长就是输出项占大头；**输入每轮都要重发**——API 无状态（深挖 5），第 n 轮输入 = 之前全部对话 + 本轮问题，输入成本随轮数加速累积。截断历史能省钱但改变可用信息，应先记录实际用量再决定摘要、检索或缓存。上下文窗口同样按 token 计：输入、输出、工具结果、历史都占额度；预算先给系统约束、当前问题和预计输出留空间，再给历史与证据分配余量——一次估算不能同时当长度上限、语义完整性和成本的证明。

**对照实验**：用公式算单次费用，再模拟三轮对话，看历史重发怎样累积成本。

```python
def cost(input_tokens, output_tokens, p_in=3.0, p_out=15.0):
    return (input_tokens * p_in + output_tokens * p_out) / 1_000_000

single = cost(1000, 500)
print(f"单次调用: {single:.6f} 美元")
assert abs(single - (1000 * 3 + 500 * 15) / 1e6) < 1e-12

history_tokens = 0
total = 0.0
turns = [("问题一", 100, 200), ("问题二", 120, 250), ("问题三", 110, 300)]
for name, q, a in turns:
    input_tokens = history_tokens + q    # 历史 + 本轮问题一起重发
    total += cost(input_tokens, a)
    history_tokens += q + a
    print(f"{name}: 输入 {input_tokens}, 累计历史 {history_tokens}")
naive = sum(cost(q, a) for _, q, a in turns)
print(f"三轮总成本: {total:.6f} 美元")
print(f"若不重发历史: {naive:.6f} 美元")
assert total > naive                     # 历史重发让输入成本累积
```

```text
单次调用: 0.010500 美元
问题一: 输入 100, 累计历史 300
问题二: 输入 420, 累计历史 670
问题三: 输入 780, 累计历史 1080
三轮总成本: 0.015150 美元
若不重发历史: 0.012240 美元
```

三轮输入从 100 涨到 420 再到 780；总成本 0.015150 高于"只算本轮"的 0.012240，差值就是被重发的历史。

**边界与常见误解**：别用 `len(text)` 当 token 数；按 token 硬截断可能切断证据句或工具参数——JSON 尾部 `"limit":20}` 从中间截断，20 可能变成 2。缓存命中、批处理、模型版本都影响实际单价，公式只是基础项；经验值是量级，不是合同。

**对应基础知识**：对应本章深入精讲 AI02 · 2.2〈BPE：从字符开始，合并高频片段〉与 AI02 · 3.3〈截断的边界〉；窗口预算的完整算例见深入精讲 AI02 · 4；前缀缓存省钱见原理深挖 8。

### 深入精讲：Tokenizer：模型看到的不是字

<!-- lesson-begin: ai-foundations-02 -->

#### AI02 · 1. 学习目标与前置知识

能解释为什么字符数不等于token数，跟着一个小例子理解BPE怎样合并片段，并用目标模型的分词工具检查上下文占用和计费数量。前置：第1章。

**本章从这里开始：** 同一个“预付款”在中文里是 3 个汉字，在某个 tokenizer 里可能是 1 个 token，也可能是 2–4 个 token；同一段文字换模型，token 数、上下文占用和费用都变了。为什么不能按字数估算？

#### AI02 · 2. 基础知识讲解

##### AI02 · 2.1 token 是“词表里的编号”

模型不直接处理字符串，而是处理整数编号。tokenizer 做两件事：

1. 把文本切成 token 序列；
2. 把每个 token 映射为词表 ID。

```text
"预付款上限" -> ["预", "付款", "上限"] -> [1234, 5678, 9012]
```

切法由 tokenizer 的词表和合并规则决定，不由“一个汉字=一个 token”决定。不同模型有自己的词表，ID 不能跨模型复用。

##### AI02 · 2.2 BPE：从字符开始，合并高频片段

BPE（Byte Pair Encoding）的直觉：

1. 初始把文本拆成最小单位（字节或字符）；
2. 统计相邻单位对的出现频率；
3. 把最高频的一对合并成新 token；
4. 重复，直到词表达到目标大小。

玩具例子（为看清合并，暂时省略词尾边界符号）：

```text
语料：low lower lowest
初始：l o w | l o w e r | l o w e s t，共 14 个符号
第1轮：l+o 出现3次，o+w 出现3次；按“首次出现优先”的玩具平局规则选 l+o
合并后：lo w | lo w e r | lo w e s t，共 11 个符号
第2轮：lo+w 出现3次，合并为 low
结果：low | low e r | low e s t，共 8 个符号
```

用这两条规则编码 `lowest`，得到 `["low", "e", "s", "t"]`，共 4 个 token。**预期结果不是“所有词都变成一个 token”**，而是常见前缀被压缩、剩余片段仍可表示。训练合并规则时频率来自语料；规则固定后编码新文本，只应用合并，不重新统计频率。常见词/词根会变成更长的 token，生僻词被拆成多个片段。这样词表有限，又能表示任意文本；代价是 token 数不固定。

这里要区分“训练合并规则”和“使用已训练好的规则编码”。训练时若多对并列最高频，应固定语料处理顺序与平局选择规则；玩具实现可以约定字典序，但不能把某一种选择当成所有BPE的统一规定。例如[subword-nmt作者实现](https://github.com/rsennrich/subword-nmt/blob/master/subword_nmt/learn_bpe.py)按频率、pair取最大值，并列时取字典序较大的一对。训练完成后，给定同一套词表、合并规则和预处理，通常不再重新统计训练语料的频率，而是据这些规则编码；不能把训练的平局问题说成每次编码都随机。

##### AI02 · 2.3 字节级 BPE 与多语言

现代模型常用 **byte-level BPE**：先把 UTF-8 字节映射到可打印字符，再在字节序列上合并。好处是任何 Unicode 文本都能表示，不会出现“未登录字符”；代价是一个汉字可能占多个 token。

先分清字节与 token：汉字“预”的 UTF-8 是 3 个字节 `E9 A2 84`，字符数是 1；但 byte-level BPE 可能把其中一段与相邻字节合并，所以既不能断言它恰好是 3 个 token，也不能按 1 个汉字算 1 个 token。 Emoji 也可能由多个 UTF-8 字节组成。可验证结果只有“编码过程不因未见字符失败”，具体 token 数仍要运行目标 tokenizer。

- 英文常见词可能 1 个 token；
- 中文常见词可能 1–2 个 token，生僻字更多；
- emoji、代码符号、空格/换行可能被单独切分；
- 数字常被拆成多位片段，精确计算不能靠模型“心算”。

##### AI02 · 2.4 特殊 token

对话模型还有特殊 token/标记，例如：

- 系统/用户/助手角色边界；
- 序列开始/结束；
- 工具调用开始/结束；
- 填充 token。

这些 token 参与训练和协议解析，但通常不显示给用户。自己拼接消息时要用服务规定的协议，不要手写特殊 token 字符串。

最小预算例：正文 100 token，消息模板可能加角色/边界标记。若目标 tokenizer 实测整套消息为 108 token，预算就要按 108 而不是 100；输出预算还要另算。把特殊标记当普通正文重复粘贴，可能让协议解析错位；截断时误删结束标记，也可能让工具调用或回答无法正常结束。

##### AI02 · 2.5 上下文窗口与计费

上下文窗口是 **token 数**上限，不是字符数。输入 + 输出 + 工具结果 + 历史都占额度。费用通常按输入/输出 token 分别计价，缓存命中、批处理、模型版本会影响单价。

估算时：

```text
中文：约 1–2 token/汉字（随 tokenizer 与词变化）
英文：约 0.75–1.3 token/单词
代码/符号：可能比自然语言更碎
```

这些只是量级，不是合同；真实计数用目标模型的 tokenizer。长文档要先分块/检索，而不是整篇塞入。

#### AI02 · 3. 原理讲解与推导

##### AI02 · 3.1 为什么 token 不是“语义单位”

token 是统计压缩的单位，不是词法/句法单位。一个 token 可能跨词边界，也可能只是半个词；模型通过上下文和位置来组合它们。因此“token 数”不能直接当“信息量”或“事实数量”。

##### AI02 · 3.2 为什么同一句话换模型 token 数会变

词表大小、合并规则、是否 byte-level、训练语料语言比例都不同。同一段中文在 A 模型可能是 100 token，在 B 模型可能是 140 token；上下文窗口和费用要按各自 tokenizer 算。

##### AI02 · 3.3 截断的边界

按 token 截断可能把一个词/多字节字符/工具参数切断。对话历史要保留系统约束、当前任务和证据；长文用分块 + 检索 + 引用，不要只截前 N 个 token。

反例：工具回包 JSON 尾部是 `"limit":20}`，若从中间截断，不仅字段读不出，还可能把 `20` 截成 `2`。先按完整消息/工具结果分块，再按 token 预算选择；必须硬截时记录被丢弃的 span，并把任务标为待复核，不能伪装成完整输入。

预算先为系统约束、当前问题和预计输出留出空间，再给历史与证据分配余量。假设上限 4096 token，约束、问题和保留输出共占 1096，剩下的输入预算是 3000。优先删早期重复对话，保留当前引用依赖的证据，最后按实际 tokenizer 复算。

##### AI02 · 同一段话究竟能放进多少证据

假设上下文上限 1000 token，指令、问题和消息格式共占 180，预留回答 220，可用证据预算只剩 600。若按字符数截到 600，遇到不同语言或代码仍可能超预算。先用目标模型的 tokenizer 计算每段长度，截掉证据时保留来源边界，避免留下半条条件。

#### AI02 · 4. 示例与逐步走查

```python
# runnable
from collections import Counter

words = ["low", "lower", "lowest"]
units = [list(word) for word in words]
merges = []
print("输入:", words)
for _ in range(2):
    pairs = [tuple(word[i:i + 2]) for word in units for i in range(len(word) - 1)]
    counts = Counter(pairs)
    pair = max(counts, key=counts.get)  # 并列时取首次出现，教学用固定规则
    merges.append(pair)
    for word in units:
        i = 0
        merged = []
        while i < len(word):
            if i + 1 < len(word) and (word[i], word[i + 1]) == pair:
                merged.append("".join(pair))
                i += 2
            else:
                merged.append(word[i])
                i += 1
        word[:] = merged
    print("中间结果:", {"merge": pair, "symbols": units})

def encode(word):
    result = list(word)
    for pair in merges:
        i = 0
        merged = []
        while i < len(result):
            if i + 1 < len(result) and (result[i], result[i + 1]) == pair:
                merged.append("".join(pair))
                i += 2
            else:
                merged.append(result[i])
                i += 1
        result = merged
    return result

tokens = encode("lowest")
print("输出:", {"tokens": tokens, "count": len(tokens)})
assert merges == [("l", "o"), ("lo", "w")]
assert tokens == ["low", "e", "s", "t"]

window, system, history, output_budget, reserve = 8192, 500, 2000, 1000, 200
evidence_budget = window - system - history - output_budget - reserve
print("预算:", {"剩余": window - system - history - output_budget, "证据可用": evidence_budget})
assert evidence_budget == 4492
```

运行后，合并序列应为 `l+o→lo`、`lo+w→low`，`lowest` 编码为 4 段。预算例子里，8192 减固定开销后剩 4692 token，再留 200 安全余量，证据最多用 4492。**余量不是模型能力，而是给模板差异、工具回包和估算误差留的空间。**

逐步检查：

1. 先用目标模型 tokenizer 计数，不用 `len(text)`；
2. 检查是否包含特殊 token/消息模板开销；
3. 输入 + 预期输出 + 工具结果是否超窗口；
4. 超限时选择分块/摘要/检索，不要无声截断证据；
5. 记录 tokenizer/模型版本，换版本后重算。

#### AI02 · 5. 练习

##### AI02 · 练习一：跟写

取一段中英文混合文本，用两个不同 tokenizer 计数，比较差异；找出一个“汉字被拆成多个 token”的例子。完成标准：记录模型/tokenizer 版本、原文、ID 列表与总数；只写“中文更多”而没有 ID 证据不算完成。

##### AI02 · 练习二：改造

给定 8k token 窗口、系统提示 500、历史 2k、输出预算 1k，剩余给检索证据多少？说明为什么要留余量。完成标准：先得 4692；若留 200 余量，证据预算 4492。说明余量用于模板、工具结果和估算误差，不能拿余量继续塞正文。

##### AI02 · 练习三：独立

写一个 `fit_context` 函数：按 token 预算裁剪历史，但保留系统约束、最近任务和引用 ID；说明裁剪顺序和不可裁剪项。完成标准：超限时优先删最旧且无引用历史；系统约束被删或引用 ID 丢失应报错/待复核，而不是静默返回。

#### AI02 · 6. 验收与自测

**行为验收：** 能用目标 tokenizer 计数；能解释中英文/代码差异；能设计不切断证据的上下文裁剪。

**原理验收：** 能讲 BPE 合并过程；能说明 token 与字符/单词/语义单位的区别；能说出特殊 token 的作用。

**操作：** 运行玩具 BPE，并用目标 tokenizer 对同一段中英文重新计数。**预期：** `lowest` 变成 4 段，8192 窗口的示意证据预算为 4492；真实模型计数可以不同。**证据：** 保存每轮合并对、编码 ID 和输入/输出/模板 token 分项，而不是只记录一个总字数。

##### AI02 · 6.1 先预测，再查看解释

两个模型都支持 128k 上下文，能否把同一份 100k 字中文文档直接塞进去，效果一样？

<details>
<summary>完成预测后查看解释</summary>

不能假定。字符数不等于 token 数，中文可能超过窗口；即使都在窗口内，长上下文定位、注意力分配和“中间遗忘”也会影响效果。应分块/检索/引用，并用目标模型实测。

</details>

#### AI02 · 7. 面试问答与参考回答

**问：token 和字符、单词有什么区别？**

token 是模型词表里的离散单位，由 tokenizer 决定；字符是文本单位，单词是语言学单位。一个 token 可能是一个字、一个词片段或一个字节序列。

**问：BPE 的基本思想？**

从最小单位开始，反复合并最高频相邻对，扩充词表；常见片段变长，生僻内容拆成多个 token，从而用有限词表表示任意文本。

**问：为什么不能按字数估算上下文和费用？**

不同 tokenizer 的切分不同，中文、代码、符号、空格都可能变化；上下文和计费按 token 计，必须用目标模型 tokenizer 实测。

#### AI02 · 8. 本章小结与参考

##### AI02 · 8.1 一页知识地图

**本章主问题：** 同一段中文，为什么换一个模型，token 数、窗口占用和费用就都变了？

**一条主线：**

```text
文本 → UTF-8 字节 → 高频对合并（BPE）→ 词表 ID → 窗口预算与计费
```

**三个关键词：** 词表、BPE、token 预算——词表决定切成什么，BPE 决定词表怎样长出来，token 预算决定上下文和费用怎么算。

**最容易错：**

- 用 `len(text)` 或汉字个数估 token，中文一个字可能 1–2 个 token，代码和 emoji 更碎；
- 以为“一个汉字就是一个 token”或 token 是语义单位，其实它可能跨词边界；
- 按 token 硬截断，把证据句、工具参数或多字节字符切断；
- 手写特殊 token 字符串拼消息，绕开服务规定的消息协议。

**与前后章：** 上一章给出五层地图，本章只回答第一层“文本怎样变成编号”；下一章把这些编号换成向量，问“编号怎样带上语义”。

**学完应能：**

- 用目标模型 tokenizer 实测一段中英混排文本，解释它和字数估算差多少；
- 复述 BPE 从字符/字节起步、反复合并最高频相邻对的过程；
- 给定窗口与系统提示等固定开销，算出留给检索证据的 token 预算；
- 设计一次不切断系统约束和证据的上下文裁剪。

##### AI02 · 8.2 参考与后续学习

参考：[Neural Machine Translation with Byte-Level BPE](https://arxiv.org/abs/1909.03341)、[OpenAI Tokenizer](https://platform.openai.com/tokenizer)、[Hugging Face Tokenizers](https://huggingface.co/docs/tokenizers)。

<!-- lesson-end -->
<!-- /course-supplement -->

## 8. Prompt Caching（重点！能省 90%）

如果你的 system prompt 很长（比如塞了一本说明书），每次都重传太浪费。Anthropic 让你**缓存前缀**：

```python
resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    system=[
        {"type": "text", "text": "You are a helpful assistant."},
        {"type": "text", "text": LONG_DOC,
         "cache_control": {"type": "ephemeral"}},   # ← 缓存这一段
    ],
    messages=[{"role": "user", "content": "总结第三章"}],
)
```

第一次写入贵 25%，之后 5 分钟内命中只收 10%。RAG / Agent / 长 system 必开。

---

<!-- course-supplement: 8. Prompt Caching（重点！能省 90%） -->
### 原理深挖 8 · 前缀缓存：复用计算，不是复用答案

**问题**：prompt cache 缓存的到底是什么——同一问题问两次会直接返回上次答案吗？为什么第一次贵 25%？system 改一个字为什么全不命中？

**机制推导**：推理时前缀每个 token 都要经过 Transformer 各层的注意力计算，产生中间结果（KV 缓存），生成后续 token 时反复引用。两次请求前缀**逐字节一致**，这部分中间计算就可复用，不必重算几千个 token 的注意力——prompt caching 缓存的是**已处理的前缀状态**，不是答案：问题仍要计算，输出仍逐 token 生成，内容验证不会消失。计费规则由此推出：写入有存储与管理开销，首次按 1.25 倍计费；命中跳过前缀计算，只收 0.1 倍；缓存有有效期（示例 5 分钟），过期重新写入。命中要求前缀完全一致，改一个字就不命中——所以稳定内容放前面、易变的问题放后面，让前缀尽可能长且不变。划不划算用算术推导：前缀长 L、调用 n 次，不缓存 n×L×单价，缓存 1.25×L + (n−1)×0.1×L（略去问题部分）；n=1 反而亏，n 越大省越多，极限趋近 90%——"最多省 90%"是渐近上限，不是任意请求的承诺。验证先看缓存用量字段，再用固定前缀多次请求实测。[缓存条件](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

**对照实验**：用字典模拟前缀缓存，比较"同一前缀调用 5 次"与"前缀被改动"的账单。

```python
class PrefixCache:
    def __init__(self):
        self.store = {}
    def bill(self, prefix, tokens, base_price=1.0):
        if prefix in self.store:
            return tokens * base_price * 0.1, "hit"    # 命中只收 10%
        self.store[prefix] = True
        return tokens * base_price * 1.25, "write"     # 首次写入贵 25%

cache = PrefixCache()
doc = "系统指令 + 5000 字说明书"
bills = [cache.bill(doc, 1000) for _ in range(5)]
print("前5次:", [kind for _, kind in bills])
assert bills[0][1] == "write" and all(k == "hit" for _, k in bills[1:])

amount, kind = cache.bill(doc + "（修订）", 1000)
print("前缀改动后:", kind)
assert kind == "write"                   # 前缀必须逐字节一致才命中

cached_total = sum(a for a, _ in bills)
plain_total = 5 * 1000 * 1.0
print(f"缓存总费用: {cached_total:.1f}, 不缓存: {plain_total:.1f}")
assert cached_total < plain_total
```

```text
前5次: ['write', 'hit', 'hit', 'hit', 'hit']
前缀改动后: write
缓存总费用: 1650.0, 不缓存: 5000.0
```

首次 write 花 1250，之后四次 hit 各 100，共 1650，是不缓存 5000 的 33%；前缀加两个字立刻重新 write——命中条件就是这么严格。

**边界与常见误解**：前缀缓存复用计算，应用层答案缓存复用结果，后者还要考虑租户、资料版本与授权，不能跨用户复用业务答案；时间戳、随机 ID 别放进前缀。命中不免除输出校验——答案仍是新生成的；最小长度、支持模型与有效期以官方文档为准。

**对应基础知识**：对应本章深入精讲 AI02 · 2.5〈上下文窗口与计费〉；token 计数与费用公式见原理深挖 7；API 无状态与消息结构见原理深挖 5。


<!-- /course-supplement -->

## 9. 用 Ollama 跑本地 Llama 4

```bash
brew install ollama
ollama serve &
ollama pull llama4
ollama run llama4 "你好"
```

也提供 OpenAI 兼容 API：

```python
from openai import OpenAI
local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
print(local.chat.completions.create(
    model="llama4",
    messages=[{"role": "user", "content": "你好"}],
).choices[0].message.content)
```

M2/M3 Mac 16G 跑 8B 模型流畅，70B 需要 64G+。

---

<!-- course-supplement: 9. 用 Ollama 跑本地 Llama 4 -->
### 原理深挖 9 · 本地推理链路与聊天模板

**问题**：四条命令就跑起来，但"下载成功"和"跑对"是两回事——为什么乱码、为什么不理对话格式？OpenAI 兼容 API 兼容了什么？测速度该记录哪些数？

**机制推导**：本地链路至少五环：**权重**（参数文件）、**tokenizer**（文本到编号）、**聊天模板**（把消息拼成训练预期格式的规则）、**推理引擎**（Ollama/llama.cpp）与**硬件**。模板最容易被忽略：训练时模型见到的是带"角色边界 + 结束标记"的输入（深入精讲 AI02 · 2.4 详解），推理须按同样格式拼消息；丢了边界，同样文字就变成不同输入，模型可能把对话当普通文本续写、无视系统指令。所以先固定标识与配置再比较输出，出错先查模板。OpenAI 兼容 API 兼容的是**接口形状**（请求/响应 JSON 结构），不是能力：代码没改不等于行为没变，质量、工具调用、参数支持都取决于本地模型。性能区分四个数：冷启动（加载权重）、首 token 延迟（预填充，随输入增长）、持续生成速度（解码，token/s）与峰值占用；权重之外还有 KV 缓存、临时张量与框架开销（算术见深挖 4），量化不能按位数推算同倍提速。记录覆盖短问句与长上下文两种负载，瓶颈不同。

**对照实验**：用字符串模拟正确与错误的聊天模板，看同一消息怎样变成两种输入。

```python
messages = [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "您好！"},
    {"role": "user", "content": "讲个笑话"},
]

def good_template(msgs):
    parts = ["<|system|>你是助教<|end|>"]
    for m in msgs:
        parts.append(f"<|{m['role']}|>{m['content']}<|end|>")
    parts.append("<|assistant|>")        # 提示模型：接下来轮到你说话
    return "".join(parts)

def broken_template(msgs):
    return "".join(m["content"] for m in msgs)  # 丢失全部角色边界

good, broken = good_template(messages), broken_template(messages)
print("正确模板:", good)
print("错误模板:", broken)
assert good != broken
assert "<|user|>" in good and "<|user|>" not in broken
assert good.endswith("<|assistant|>")
```

```text
正确模板: <|system|>你是助教<|end|><|user|>你好<|end|><|assistant|>您好！<|end|><|user|>讲个笑话<|end|><|assistant|>
错误模板: 你好您好！讲个笑话
```

正确模板保留角色边界，以 `<|assistant|>` 收尾提示模型接话；错误模板把三轮对话拼成连续文本，只能被当待续写的文章。

**边界与常见误解**：别手写特殊 token 拼消息，用自带的聊天模板；"本地跑"不等于数据不出机器，日志、遥测与外部工具仍可能联网（见深挖 4）。别只用短问句测速度，预填充与解码是两个瓶颈；型号按当前权重与许可核对。

**对应基础知识**：对应本章深入精讲 AI02 · 2.4〈特殊 token〉；开放权重与本地部署的区分、显存与运行时开销的算术见原理深挖 4。


<!-- /course-supplement -->

## 10. 实战：chat CLI

需求：命令行聊天，支持历史、流式、`/model` 切换、`/clear` 清空。

```python
# chat_cli.py
import os, sys
from anthropic import Anthropic

MODELS = {
    "1": "claude-haiku-4-5",
    "2": "claude-sonnet-4-5",
    "3": "claude-opus-4-5",
}

def main():
    client = Anthropic()
    model = MODELS["2"]
    history = []
    system = "你是一位耐心的中文助教。"
    print(f"模型 {model}，输入 /help 查看命令")
    while True:
        try:
            user = input("\n你> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user:
            continue
        if user.startswith("/"):
            cmd, *arg = user.split(maxsplit=1)
            if cmd == "/help":
                print("/model 1|2|3  /clear  /quit"); continue
            if cmd == "/model" and arg and arg[0] in MODELS:
                model = MODELS[arg[0]]; print("已切到", model); continue
            if cmd == "/clear":
                history = []; print("历史已清空"); continue
            if cmd == "/quit":
                break
            print("未知命令"); continue

        history.append({"role": "user", "content": user})
        print("AI> ", end="", flush=True)
        with client.messages.stream(
            model=model, max_tokens=1024, system=system, messages=history,
        ) as stream:
            chunks = []
            for t in stream.text_stream:
                print(t, end="", flush=True); chunks.append(t)
        history.append({"role": "assistant", "content": "".join(chunks)})

if __name__ == "__main__":
    main()
```

跑：`python chat_cli.py`，体验流式吐字。

---

<!-- course-supplement: 10. 实战：chat CLI -->
### 原理深挖 10 · 流式累积与历史提交

**问题**：`history.append` 为什么写在流式循环结束之后，不能边收边 append？半段回答进了历史，下一轮会怎样？`/clear` 清掉的是什么？

**机制推导**：chat CLI 是**有状态的应用**，核心状态是 history；结合 API 无状态（深挖 5）得到状态机：提交 → 建立请求（历史 + 新问题）→ 接收流 → 暂存显示 → **只有正常终止并通过校验，才把完整结果提交进历史**。关键在最后一步：单个 delta 只是碎片，带正常结束原因的终止事件才说明生成完成。边收边 append，中断、取消或达长度限制时半成品就进了历史；下一轮模型把半段回答当成"我完整说过的话"，错误沿对话链传播——正是自回归条件依赖（深挖 1）在应用层的体现。所以区分三种终态：**完成**（提交）、**失败**（不提交，可重试）、**取消**（决定是否保留草稿）；屏幕是草稿，进历史的才是定稿。中断本地显示不保证供应方停止计算或计费。历史随轮数增长（费用见深挖 7），要有裁剪或摘要策略；`/clear` 清空列表，下一次请求不带历史，本地日志可保留；退出时关闭客户端和流。测试用脚本化事件复现"正常、半途失败、工具请求、取消"，比一次顺畅演示更能说明边界。

**对照实验**：用事件列表模拟正常流与中断流，验证"只有正常终止才提交"。

```python
def run_turn(events, history):
    chunks = []
    for kind, value in events:
        if kind == "delta":
            chunks.append(value)           # 只累积，不提交
        elif kind == "stop":
            if value == "end_turn":
                history.append({"role": "assistant",
                                "content": "".join(chunks)})
                return "committed"
            return "rejected:" + value     # 截断等异常终止
        elif kind == "error":
            return "failed"                # 半段草稿不进历史
    return "failed"

history = [{"role": "user", "content": "讲个笑话"}]
ok = run_turn([("delta", "好"), ("delta", "的"), ("stop", "end_turn")], history)
print("正常流:", ok, "历史条数:", len(history))
assert ok == "committed" and history[-1]["content"] == "好的"

before = len(history)
bad = run_turn([("delta", "半段"), ("error", "connection")], history)
print("中断流:", bad, "历史条数:", len(history))
assert bad == "failed" and len(history) == before

history.clear()                            # /clear：下一轮不带历史
assert history == []
```

```text
正常流: committed 历史条数: 2
中断流: failed 历史条数: 2
```

正常流把"好的"提交进历史；中断流只留草稿"半段"，历史条数纹丝不动——下一轮上下文不被污染。

**边界与常见误解**：屏幕显示完不等于生成完成；用户取消不等于服务端不计费。裁剪历史须记录丢弃了什么；工具请求事件（结束原因 tool_use）既非完成也非失败，要执行工具回传结果继续，W03 展开。

**对应基础知识**：对应本章深入精讲 AI01 · 2.5〈系统边界为什么必须存在〉；候选结果与事实的区分见原理深挖 0；历史重发的成本见原理深挖 7。


<!-- /course-supplement -->

## 11. 练习

1. 把上面 CLI 加上 `/save filename.md`，把对话存成 Markdown。
2. 给 system prompt 加一段 5000 字的"使用手册"，开 prompt cache，比较 1/2/10 次调用账单。
3. 写一个脚本：读取一张图（图里是手写算式），调 Sonnet 4.5 算出结果。
4. 在 Ollama 上跑 Llama 4，让它和 Claude Haiku 回答同一个问题，肉眼对比。
5. 用 `count_tokens` 估算一份 100 页 PDF 塞进 1M 上下文要花多少钱。

---

## 12. Checklist

- [ ] 能说清 Pretrain / SFT / RLHF 三阶段
- [ ] 能背出 2026 年 5 家主流厂商的旗舰名字
- [ ] API Key 已配好，第一个请求跑通
- [ ] system / user / assistant 三角色不混
- [ ] 流式输出能跑
- [ ] Extended thinking 至少试过一次
- [ ] 知道 429 / 529 怎么处理
- [ ] 多模态（图 + PDF）至少各试一次
- [ ] 用 count_tokens 算过一次成本
- [ ] prompt caching 能正确写 cache_control
- [ ] Ollama 本地跑通一个开源模型
- [ ] chat CLI 完成且支持流式 + 切模型

读完这一周，你已经站在 LLM 应用开发的起跑线上。下一周我们让 Prompt 从"能用"变成"好用"。
