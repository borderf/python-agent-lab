# 第02章　Tokenizer：模型看到的不是字

[上一章](01-从文本到行为.md) · [全书目录](教材目录.md) · [下一章](03-Embedding.md)

## 1. 学习目标与前置知识

能解释为什么字符数不等于token数，跟着一个小例子理解BPE怎样合并片段，并用目标模型的分词工具检查上下文占用和计费数量。前置：第1章。

**本章从这里开始：** 同一个“预付款”在中文里是 3 个汉字，在某个 tokenizer 里可能是 1 个 token，也可能是 2–4 个 token；同一段文字换模型，token 数、上下文占用和费用都变了。为什么不能按字数估算？

## 2. 基础知识讲解

### 2.1 token 是“词表里的编号”

模型不直接处理字符串，而是处理整数编号。tokenizer 做两件事：

1. 把文本切成 token 序列；
2. 把每个 token 映射为词表 ID。

```text
"预付款上限" -> ["预", "付款", "上限"] -> [1234, 5678, 9012]
```

切法由 tokenizer 的词表和合并规则决定，不由“一个汉字=一个 token”决定。不同模型有自己的词表，ID 不能跨模型复用。

### 2.2 BPE：从字符开始，合并高频片段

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

### 2.3 字节级 BPE 与多语言

现代模型常用 **byte-level BPE**：先把 UTF-8 字节映射到可打印字符，再在字节序列上合并。好处是任何 Unicode 文本都能表示，不会出现“未登录字符”；代价是一个汉字可能占多个 token。

先分清字节与 token：汉字“预”的 UTF-8 是 3 个字节 `E9 A2 84`，字符数是 1；但 byte-level BPE 可能把其中一段与相邻字节合并，所以既不能断言它恰好是 3 个 token，也不能按 1 个汉字算 1 个 token。 Emoji 也可能由多个 UTF-8 字节组成。可验证结果只有“编码过程不因未见字符失败”，具体 token 数仍要运行目标 tokenizer。

- 英文常见词可能 1 个 token；
- 中文常见词可能 1–2 个 token，生僻字更多；
- emoji、代码符号、空格/换行可能被单独切分；
- 数字常被拆成多位片段，精确计算不能靠模型“心算”。

### 2.4 特殊 token

对话模型还有特殊 token/标记，例如：

- 系统/用户/助手角色边界；
- 序列开始/结束；
- 工具调用开始/结束；
- 填充 token。

这些 token 参与训练和协议解析，但通常不显示给用户。自己拼接消息时要用服务规定的协议，不要手写特殊 token 字符串。

最小预算例：正文 100 token，消息模板可能加角色/边界标记。若目标 tokenizer 实测整套消息为 108 token，预算就要按 108 而不是 100；输出预算还要另算。把特殊标记当普通正文重复粘贴，可能让协议解析错位；截断时误删结束标记，也可能让工具调用或回答无法正常结束。

### 2.5 上下文窗口与计费

上下文窗口是 **token 数**上限，不是字符数。输入 + 输出 + 工具结果 + 历史都占额度。费用通常按输入/输出 token 分别计价，缓存命中、批处理、模型版本会影响单价。

估算时：

```text
中文：约 1–2 token/汉字（随 tokenizer 与词变化）
英文：约 0.75–1.3 token/单词
代码/符号：可能比自然语言更碎
```

这些只是量级，不是合同；真实计数用目标模型的 tokenizer。长文档要先分块/检索，而不是整篇塞入。

## 3. 原理讲解与推导

### 3.1 为什么 token 不是“语义单位”

token 是统计压缩的单位，不是词法/句法单位。一个 token 可能跨词边界，也可能只是半个词；模型通过上下文和位置来组合它们。因此“token 数”不能直接当“信息量”或“事实数量”。

### 3.2 为什么同一句话换模型 token 数会变

词表大小、合并规则、是否 byte-level、训练语料语言比例都不同。同一段中文在 A 模型可能是 100 token，在 B 模型可能是 140 token；上下文窗口和费用要按各自 tokenizer 算。

### 3.3 截断的边界

按 token 截断可能把一个词/多字节字符/工具参数切断。对话历史要保留系统约束、当前任务和证据；长文用分块 + 检索 + 引用，不要只截前 N 个 token。

反例：工具回包 JSON 尾部是 `"limit":20}`，若从中间截断，不仅字段读不出，还可能把 `20` 截成 `2`。先按完整消息/工具结果分块，再按 token 预算选择；必须硬截时记录被丢弃的 span，并把任务标为待复核，不能伪装成完整输入。

预算先为系统约束、当前问题和预计输出留出空间，再给历史与证据分配余量。假设上限 4096 token，约束、问题和保留输出共占 1096，剩下的输入预算是 3000。优先删早期重复对话，保留当前引用依赖的证据，最后按实际 tokenizer 复算。

### 同一段话究竟能放进多少证据

假设上下文上限 1000 token，指令、问题和消息格式共占 180，预留回答 220，可用证据预算只剩 600。若按字符数截到 600，遇到不同语言或代码仍可能超预算。先用目标模型的 tokenizer 计算每段长度，截掉证据时保留来源边界，避免留下半条条件。

## 4. 示例与逐步走查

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

## 5. 练习

### 练习一：跟写

取一段中英文混合文本，用两个不同 tokenizer 计数，比较差异；找出一个“汉字被拆成多个 token”的例子。完成标准：记录模型/tokenizer 版本、原文、ID 列表与总数；只写“中文更多”而没有 ID 证据不算完成。

### 练习二：改造

给定 8k token 窗口、系统提示 500、历史 2k、输出预算 1k，剩余给检索证据多少？说明为什么要留余量。完成标准：先得 4692；若留 200 余量，证据预算 4492。说明余量用于模板、工具结果和估算误差，不能拿余量继续塞正文。

### 练习三：独立

写一个 `fit_context` 函数：按 token 预算裁剪历史，但保留系统约束、最近任务和引用 ID；说明裁剪顺序和不可裁剪项。完成标准：超限时优先删最旧且无引用历史；系统约束被删或引用 ID 丢失应报错/待复核，而不是静默返回。

## 6. 验收与自测

**行为验收：** 能用目标 tokenizer 计数；能解释中英文/代码差异；能设计不切断证据的上下文裁剪。

**原理验收：** 能讲 BPE 合并过程；能说明 token 与字符/单词/语义单位的区别；能说出特殊 token 的作用。

**操作：** 运行玩具 BPE，并用目标 tokenizer 对同一段中英文重新计数。**预期：** `lowest` 变成 4 段，8192 窗口的示意证据预算为 4492；真实模型计数可以不同。**证据：** 保存每轮合并对、编码 ID 和输入/输出/模板 token 分项，而不是只记录一个总字数。

### 6.1 先预测，再查看解释

两个模型都支持 128k 上下文，能否把同一份 100k 字中文文档直接塞进去，效果一样？

<details>
<summary>完成预测后查看解释</summary>

不能假定。字符数不等于 token 数，中文可能超过窗口；即使都在窗口内，长上下文定位、注意力分配和“中间遗忘”也会影响效果。应分块/检索/引用，并用目标模型实测。

</details>

## 7. 面试问答与参考回答

**问：token 和字符、单词有什么区别？**

token 是模型词表里的离散单位，由 tokenizer 决定；字符是文本单位，单词是语言学单位。一个 token 可能是一个字、一个词片段或一个字节序列。

**问：BPE 的基本思想？**

从最小单位开始，反复合并最高频相邻对，扩充词表；常见片段变长，生僻内容拆成多个 token，从而用有限词表表示任意文本。

**问：为什么不能按字数估算上下文和费用？**

不同 tokenizer 的切分不同，中文、代码、符号、空格都可能变化；上下文和计费按 token 计，必须用目标模型 tokenizer 实测。

## 8. 本章小结与参考

### 8.1 一页知识地图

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

### 8.2 参考与后续学习

参考：[Neural Machine Translation with Byte-Level BPE](https://arxiv.org/abs/1909.03341)、[OpenAI Tokenizer](https://platform.openai.com/tokenizer)、[Hugging Face Tokenizers](https://huggingface.co/docs/tokenizers)。

[上一章](01-从文本到行为.md) · [全书目录](教材目录.md) · [下一章](03-Embedding.md)
