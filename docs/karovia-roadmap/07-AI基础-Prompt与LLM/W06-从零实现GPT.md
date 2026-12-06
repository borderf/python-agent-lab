# W06 · 从零实现 GPT

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W06-%E4%BB%8E%E9%9B%B6%E5%AE%9E%E7%8E%B0GPT.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 这一周是**整章的终极挑战**：你将不再把 LLM 当黑盒，而是亲手把 Transformer 的每一个齿轮拼起来。完成它，你看 Claude / GPT 的眼神都不一样了。

---

## 0. 为什么必须从零写一遍

读 100 篇 RAG 综述不如自己训出一个 GPT 的那个下午。原因：

1. **建立心智模型**：调 prompt、做 RAG、写 Agent，本质都基于"模型怎么看 token"的直觉
2. **去神秘化**：Transformer 加起来 200 行代码，没那么玄
3. **求职资本**：项目+博客比 leetcode 抢眼

不是要你训 GPT-5，而是把"小莎士比亚 GPT"训出来——它会写"To be or not to be"风的废话，但**每一行代码你都懂**。

---

<!-- course-supplement: 0. 为什么必须从零写一遍 -->
### 本节原理 0

**从零实现的学习目标是什么**

小模型便于观察每个张量和梯度，质量与规模有限。固定小批数据和随机种子，先让形状、损失与生成闭环成立。每次改变一个结构再观察，不要把训练文本复述当作业务理解已经正确。
<!-- /course-supplement -->

## 1. 神经网络 10 分钟速览

> 已学过可跳。

### 1.1 神经元

输入 x，权重 w，偏置 b，激活 σ：

```
y = σ(w·x + b)
```

### 1.2 层

把 N 个神经元堆一起 = 一层；堆 L 层 = 深度网络。

### 1.3 训练 = 找 w

定义 **损失** L（预测与真值差距），对 w 求梯度（链式法则 = 反向传播），用 **优化器**（SGD / Adam）沿负梯度更新 w。

```
w ← w - lr × ∂L/∂w
```

数据反复喂进来 → loss 一步步降 → 模型学会任务。

---

<!-- course-supplement: 1. 神经网络 10 分钟速览 -->
### 本节原理 1

**梯度怎样推动概率变大**

两个 logits 都为零，目标为第一类，softmax 概率各 0.5，交叉熵约 0.693。对 logits 的梯度是 p−y，即 (−0.5,0.5)。以学习率 0.2 更新为 (0.1,−0.1)，目标概率约 0.550，损失约 0.598。真实网络还要沿链式法则将梯度传给共享参数。
<!-- /course-supplement -->

## 2. PyTorch 最小集

```python
import torch, torch.nn as nn

# 1. tensor
x = torch.tensor([1.0, 2, 3], requires_grad=True)

# 2. autograd
y = (x ** 2).sum()
y.backward()
print(x.grad)   # tensor([2., 4., 6.])

# 3. nn.Module
class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc = nn.Linear(3, 1)
    def forward(self, x): return self.fc(x)

# 4. optimizer
net = Net()
opt = torch.optim.AdamW(net.parameters(), lr=1e-3)
loss_fn = nn.MSELoss()

for _ in range(100):
    pred = net(torch.randn(8, 3))
    loss = loss_fn(pred, torch.zeros(8, 1))
    opt.zero_grad(); loss.backward(); opt.step()
```

知道这五样（tensor / autograd / nn.Module / optimizer / loss）就够入门。

---

<!-- course-supplement: 2. PyTorch 最小集 -->
### 本节原理 2

**张量形状怎样决定广播是否正确**

批量 B、长度 T、通道 C 分别表示样本、位置和表示维度。加位置向量时只在批量维广播，损失层则要把类别维与标签位置对齐。很多错误仍能广播成功，先写每个轴的含义再核对小样本逐格计算。
<!-- /course-supplement -->

## 3. 数据：tinyshakespeare

```bash
curl -O https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt
```

约 1MB，全是莎翁戏剧。我们让模型学会接龙。

```python
text = open("input.txt").read()
print(text[:200])
```

---

<!-- course-supplement: 3. 数据：tinyshakespeare -->
### 本节原理 3

**训练目标为什么要错开一位**

输入 token t₀…tₙ₋₁，目标是 t₁…tₙ。每个位置预测后继，验证集须来自未用于调参的独立片段。随机抽重叠窗口会让训练与验证共享大量文本，损失看似改善但独立性不足。
<!-- /course-supplement -->

## 4. Tokenizer：先字符级，再 BPE

### 4.1 字符级（最简单）

```python
chars = sorted(set(text))
vocab = {c:i for i,c in enumerate(chars)}
ivocab = {i:c for c,i in vocab.items()}

encode = lambda s: [vocab[c] for c in s]
decode = lambda l: "".join(ivocab[i] for i in l)
```

vocab 大约 65 个字符。

### 4.2 BPE（GPT 用的）

字符级太长（"hello" = 5 token），效率低。BPE 把高频字符对**合并**：

```
初始：h e l l o
统计："l l" 频率最高 → 合并为 "ll"
新序列：h e ll o
继续统计：合并最高频对……
```

可以用 `tiktoken` 直接看 GPT 的 tokenizer：

```python
import tiktoken
enc = tiktoken.get_encoding("cl100k_base")
print(enc.encode("hello world"))  # [15339, 1917]
```

第六周教程**先用字符级**通关，最后选做章节再写 BPE。

---

<!-- course-supplement: 4. Tokenizer：先字符级，再 BPE -->
### 本节原理 4

**tokenizer 怎样决定词表和序列长度**

字符级实现简单，但长文本需要更多位置；BPE 把常见片段合并，词表变大、序列可能缩短。嵌入矩阵行数与输出类别数都要匹配词表。token ID 映射改变时，权重行的含义也改变。
<!-- /course-supplement -->

## 5. Embedding 层

把整数 token id 映射成 d 维稠密向量：

```python
emb = nn.Embedding(vocab_size, n_embd)
ids = torch.tensor([5, 12, 7])
print(emb(ids).shape)   # (3, n_embd)
```

理解：每个 token 学到一个"语义向量"。

---

<!-- course-supplement: 5. Embedding 层 -->
### 本节原理 5

**嵌入查表如何接到梯度**

词表 V、表示维 C 的矩阵按 ID 取对应行，得到 B×T×C。相同 ID 在不同样本共享同一行，梯度会累积到该行；经过上下文层后，同一 token 的表示才依位置和上下文变化。索引值本身不是可连续求导的语义坐标。
<!-- /course-supplement -->

## 6. Self-Attention 核心

> 这是 Transformer 的灵魂，必懂。

### 6.1 直觉

读到 "The bank raised rates"，你想搞清 bank 是哪个 bank，会**回头看上下文**。Attention 让每个 token **看其他 token，并加权融合信息**。

### 6.2 公式

对每个 token 学 3 个投影：

- Q (query)：我要找什么
- K (key)：我能被什么找到
- V (value)：我携带什么信息

```
Attention(Q,K,V) = softmax(Q K^T / √d_k) V
```

`Q K^T` 衡量每对 token 相似度；除 √d_k 防数值过大；softmax 转概率；乘 V 加权聚合。

### 6.3 PyTorch 实现（单头）

```python
class SelfAttention(nn.Module):
    def __init__(self, n_embd, head_size, block_size):
        super().__init__()
        self.q = nn.Linear(n_embd, head_size, bias=False)
        self.k = nn.Linear(n_embd, head_size, bias=False)
        self.v = nn.Linear(n_embd, head_size, bias=False)
        self.register_buffer("mask",
            torch.tril(torch.ones(block_size, block_size)))
        self.head_size = head_size

    def forward(self, x):
        B, T, C = x.shape
        Q, K, V = self.q(x), self.k(x), self.v(x)
        att = Q @ K.transpose(-2, -1) / self.head_size**0.5
        att = att.masked_fill(self.mask[:T,:T] == 0, float("-inf"))
        att = att.softmax(-1)
        return att @ V
```

注意 `tril` 下三角 mask = **causal mask**：第 t 个 token 只能看 0..t，不能偷看未来。

---

<!-- course-supplement: 6. Self-Attention 核心 -->
### 本节原理 6

**注意力怎样一步步混合值**

QKᵀ 产生每个查询对每个键的分数，除以 √dₖ，先屏蔽未来位置，再按行 softmax，最后乘 V。若两个权重为 0.75、0.25，值为 (4,0)、(0,8)，输出为 (3,2)。掩码在归一化前影响可见集合，乘权重后直接置零会破坏权重和。

#### 从分数矩阵算出两个位置的输出

取单头、dₖ=1，两个查询为 1、2，两个键为 1、0，V₁=(4,0)、V₂=(0,8)。点积得到分数行 (1,0)、(2,0)。因果掩码禁止第一个位置读取第二个位置，所以第一行变成 (1,−∞)，softmax 为 (1,0)，输出 (4,0)。第二行无需屏蔽，权重约为 (0.881,0.119)，输出约为 (3.523,0.954)。

```python
from math import exp, isclose

weights = [1 / (1 + exp(-2)), exp(-2) / (1 + exp(-2))]
output = [weights[0] * 4, weights[1] * 8]
assert isclose(sum(weights), 1)
assert isclose(output[0], 3.5231883119, abs_tol=1e-9)
assert isclose(output[1], 0.9536233762, abs_tol=1e-9)
print([round(value, 3) for value in output])
```

输出 `[3.523, 0.954]`。保持 Q、K 不变，只交换两条 V，权重仍相同但输出改变。若先对未屏蔽的第一行 softmax 再简单置零，剩余权重约 0.731，会把输出缩成 (2.924,0)。这两个反例分别定位「传递的内容」与「可见位置参与归一化」的作用。[PyTorch 注意力接口](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)


### 深入精讲：Transformer：注意力怎样组合上下文

<!-- lesson-begin: ai-foundations-04 -->

#### AI04 · 1. 学习目标与前置知识

能跟着一个小例子说明：当前位置怎样给其他位置分配权重，再组合它们的信息。先理解Q/K/V、softmax和因果掩码，之后再学习多头、位置信息及其余网络层怎样配合。前置：第3章；会点积和指数即可。

**本章从这里开始：** “苹果”在“苹果手机”和“吃苹果”里含义不同。模型怎样让当前位置读取上下文，而不是孤立地看每个 token？

#### AI04 · 2. 基础知识讲解

##### AI04 · 2.1 一句话版本

Transformer 的一层大致做两件事：

1. **注意力**：先计算当前位置与其他可见位置的匹配程度，再给它们分配权重，最后按权重组合信息。下面用Q、K、V分别表示查询、匹配依据与实际被组合的内容。
2. **前馈网络**：注意力组合好信息后，再对各个位置的表示做一次非线性变换，继续提取特征。这里“独立”指各位置分别应用这一步，不是说它们此前没有读取上下文。

先掌握这两步，再补其他部分：残差让变换前的信息也能继续传下去，归一化调整数值尺度，位置信息帮助区分顺序。把这样的处理重复多层，就得到用于后续预测的上下文表示。

##### AI04 · 2.2 Q/K/V 是什么

先为同一个位置准备三种用途的向量：**Q（Query）**用来查询当前需要什么信息，**K（Key）**用来与查询计算匹配分数，**V（Value）**是在匹配后实际参与加权组合的内容。这只是帮助理解分工的说法，不代表每个数都有可读的含义。

计算上，把输入表示`X`分别乘三个可训练矩阵，得到Q、K、V。若有`n`个token，每个输入向量有`d`个数，`X`就是`n × d`的矩阵。本例 n=3、d=2，取 X 为下面的三个行向量，并令三个投影矩阵都为 2×2 单位矩阵，则 Q=K=V=X，形状仍是 3×2；单位矩阵只用于看清形状，真实投影会改变数值。

```text
X  = [[1,0],[0,1],[1,1]]
Q = X W_Q
K = X W_K
V = X W_V
```

- Query：当前位置“想找什么”；
- Key：每个位置“能被怎样匹配”；
- Value：每个位置“提供什么内容”。

Q/K/V 都是训练得到的投影，不是人类规则；“注意力权重大”也不等于“这个 token 对结论最重要”。

##### AI04 · 2.3 缩放点积注意力

```text
scores = Q K^T / sqrt(d_k)
masked = mask(scores)          # 因果模型遮住未来位置
weights = softmax(masked, 行)
output = weights V
```

`QK^T`先得到各位置之间的匹配分数，除以`sqrt(d_k)`用来控制这些分数的尺度。随后逐行做softmax，把每一行分数变成非负、总和为1的权重，再按这些权重组合V。这里的权重回答“这次怎样组合信息”，并不是结论正确的概率。

小例子（2 维，3 个 token）：

```text
Q = [[1,0],[0,1],[1,1]]
K = 同上
V = [[10,0],[0,10],[10,10]]
```

`QK^T` 的第一行是 `[1,0,1]`：查询 1 与三个键的未缩放点积。因为 `d_k=2`，缩放后为 `[0.707,0,0.707]`。softmax 的指数是 `[2.028,1,2.028]`，除以总和 5.056，得到 `[0.401,0.198,0.401]`；乘 V 后输出 `[8.022,5.989]`。**无掩码时**第 3 个位置也能贡献。

若加因果掩码，未来位置分数变成负无穷：第 1 个位置只能看自己，权重 `[1,0,0]`，输出 `[10,0]`；第 2 个位置的可见分数是 `[0,0.707]`，权重约为 `[0.330,0.670,0]`，输出约为 `[3.302,6.698]`。第 4 节代码运行的是无掩码版本，因此第一行应与 `[0.401,0.198,0.401]` 对应，不能与因果版本混用。完整计算见 [Python 教材附录I](../01-Python-从零到源码/Python-附录I-AI原理与复杂任务实验.md)。

##### AI04 · 2.4 多头注意力

把 d 维拆成 h 个头，每个头有自己的 Q/K/V 投影，分别做注意力，再拼接、乘输出投影。若 d=4、h=2，每个头 d_k=2；两个输出各为 n×2，拼成 n×4，再乘 4×4 的 W_O 回到 n×4。头数翻倍不会自动让信息翻倍，只是提供多组可学习的匹配方式。

```text
head_i = Attention(Q_i, K_i, V_i)
MultiHead = Concat(head_1,...,head_h) W_O
```

不同头可以关注不同模式（局部、指代、语法、位置等），但“每个头有可解释的单一功能”通常是过度简化。

##### AI04 · 2.5 因果掩码

自回归语言模型不能看到未来 token，否则训练时就是“抄答案”。掩码把未来位置的分数设为负无穷，softmax 后权重为 0。训练和推理都必须保持这个方向。

位置 2 的因果注意力只能给位置 1、2 分配权重。位置 3 即使和当前查询的点积最高，也要先在 softmax 前屏蔽，再在可用位置之间分配概率。掩码若在 softmax 后才把位置 3 的权重置零，剩余权重还需重新归一化。这个小例能区分屏蔽位置与删掉输入数据。

##### AI04 · 2.6 位置信息

注意力本身对顺序不敏感（打乱 token 只改变对应行），所以需要位置信息：

- 正弦/余弦绝对位置编码；
- 可学习位置 embedding；
- RoPE（旋转位置编码）等相对位置方法，常见于现代开源模型。

位置编码让模型区分“A 在 B 前”与“B 在 A 前”；长上下文外推仍是研究/工程问题。

最小观察：输入两行 `X_A=[1,0]`、`X_B=[0,1]`，交换行顺序后，纯注意力的输出也会按同样顺序交换；没有位置信号时，“A 在 B 前”和“B 在 A 前”得到同一组表示。若任务是判断“先批准后付款”，这个顺序差异不能丢。

##### AI04 · 2.7 残差、归一化与前馈层

```text
x = x + Attention(Norm(x))     # pre-norm 常见写法
x = x + FFN(Norm(x))
FFN(x) = activation(x W1 + b1) W2 + b2
```

- 残差让梯度更容易穿过深层；
- LayerNorm 稳定每层分布；
- FFN 对每个位置独立变换，常比注意力有更多参数；
- 多层堆叠逐步形成更抽象的表示。

残差的最小代入：某位置 x=`[1,2]`，注意力子层输出增量 `[-0.5,0.5]`，相加后为 `[0.5,2.5]`，原信息仍以 `[1,2]` 的形式保留。若子层学成接近 0，残差至少让输出接近输入，深层不必每层从头重建全部信息。边界：残差不能修复错误证据，只是让信息与梯度更容易传播。

##### AI04 · 2.8 输出层

最后一层 hidden state 乘词表投影，得到每个 token 的 logits，再 softmax 成下一个 token 的概率。很多模型共享输入 embedding 与输出投影（权重 tying），但不是所有模型都如此。

若 hidden state 为 `[1,0]`，词表投影矩阵三行是 `[2,0]、[1,0]、[0,0]`，输出 logits 就是 `[2,1,0]`；代入 softmax 得到约 `[0.665,0.245,0.090]`。这解释了第 01/06 章的三候选分数怎样从网络末端产生；投影矩阵是训练参数，不是预设的答案表。

#### AI04 · 3. 原理讲解与推导

##### AI04 · 3.1 复杂度

序列长度 n、维度 d，先分开看“矩阵形状、计算量、存储量”：

- Q、K、V 各是 n×d；
- 单头分数矩阵 `QK^T` 的形状是 n×n，元素数是 n²；
- 计算这个分数矩阵约需 O(n²d) 次乘加；
- 如果显式保存每个头的分数矩阵，存储约 O(h·n²) 个数值（h 为头数）；实际实现可能不物化完整矩阵，或用分块/FlashAttention 降低峰值显存；
- 前馈层约 O(n·d²)；
- KV cache 每层保存历史 K/V，约 O(n·d) 个数值（乘层数、批大小和并发）。

因此不能把“分数矩阵 n² 个元素”和“计算量 O(n²d)”记成同一个公式。上下文翻倍时，n² 的元素数和计算量都约四倍，这是长上下文昂贵的主因之一；具体显存还受头数、层数、是否保存、是否分块和实现影响。

代入 n=4096、d=4096：单层单头分数矩阵有 `4096×4096=16,777,216` 个元素；计算 `QK^T` 约需 `4096×4096×4096≈68.7×10^9` 次乘加。若只按单头口径保存 32 层，元素总数为 `32×16,777,216=536,870,912`，FP16 约 1 GiB；若 32 层、32 头都显式保存，则再乘 32，为 `17,179,869,184` 个元素，FP16 约 32 GiB。n 变 8192 时，分数矩阵元素数、`QK^T` 计算量和显式分数存储量都约乘 4，但 FFN 的 O(n·d²) 只随 n 翻倍。

**缩放、掩码、softmax 不是一件事**：缩放调整分数数值尺度，掩码决定哪些位置可见（例如因果模型不能看未来），softmax 把可见分数归一化成权重。漏掉缩放会训练不稳，漏掉因果掩码会让训练“看到答案”，二者不能用同一个开关代替。

KV cache 复用历史 K/V，降低逐步生成时的重复计算，但缓存本身占显存，随上下文/并发增长。

##### AI04 · 3.2 注意力不是“解释”

权重表示“在这个头、这一层，查询怎样分配”，不等于因果重要性，也不等于人类可读的理由。用注意力做解释要非常谨慎，最好结合扰动/归因/评测。

##### AI04 · 3.3 为什么需要多层

一层注意力只能做一次组合；多层可以逐步构建指代、句法、语义和任务相关表示。深层网络的残差/归一化/初始化对训练稳定性很关键。

##### AI04 · 注意力输出如何混合两个位置

设一个位置对两个可见位置的注意力权重为 0.75 和 0.25，对应的值向量为 (4,0) 和 (0,8)，输出就是 (3,2)。权重来自查询与键的匹配，真正被加权传递的是值。若第二个位置位于因果掩码之外，它在 softmax 前被屏蔽，仅剩第一项时权重重新归一为 1。

###### AI04 · 把因果注意力算到每个输出位置

取两个位置、单头，查询和键的维数为 1。令 Q = (1, 2)，K = (1, 0)，值向量 V₁ = (4, 0)，V₂ = (0, 8)。每个位置的查询和两个键分别做点积，得到 2×2 分数矩阵。此处 √dₖ = 1，缩放前后相同。因果掩码只去掉第一行的第二项，因为位置 1 无法读到位置 2。

| 查询位置 | 掩码前分数 | 掩码后分数 | 按行 softmax 权重 | 加权后的值 |
| --- | --- | --- | --- | --- |
| 1 | (1, 0) | (1, −∞) | (1, 0) | (4, 0) |
| 2 | (2, 0) | (2, 0) | (约 0.881, 0.119) | (约 3.523, 0.954) |

第二行可以先把最大分数 2 从两个分数里减去，再算 exp(0) 与 exp(−2)，共同平移会保持比值并避免大分数直接取指数。若先做 softmax 再把第一行未来位置的权重直接置零，剩下约 0.731，输出只有 (2.924, 0)。这个反例说明掩码必须影响归一化。若固定 Q、K，只交换两个 V，权重不变但输出改变。要理解传递的信息，需要同时观察权重与值，而后续层还会继续处理这些表示。[Transformer 原始论文](https://arxiv.org/abs/1706.03762)

#### AI04 · 4. 示例与逐步走查

```python
# runnable
import math

def softmax(values):
    maximum = max(values)
    exps = [math.exp(value - maximum) for value in values]
    total = sum(exps)
    return [value / total for value in exps]

def attention(query, keys, values):
    scores = [sum(q * k for q, k in zip(query, key)) / math.sqrt(len(query)) for key in keys]
    weights = softmax(scores)
    output = [sum(weight * value[dim] for weight, value in zip(weights, values))
              for dim in range(len(values[0]))]
    return weights, output

q = [1.0, 0.0]
ks = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
vs = [[10.0, 0.0], [0.0, 10.0], [10.0, 10.0]]
weights, output = attention(q, ks, vs)
print("输入:", {"q": q, "keys": ks, "values": vs})
print("中间结果:", {"scores": [1 / math.sqrt(2), 0, 1 / math.sqrt(2)], "weights": weights})
print("输出:", {"weights": weights, "value": output})
assert abs(weights[0] - 0.4011120926797859) < 1e-12
assert abs(weights[2] - weights[0]) < 1e-12
assert abs(sum(weights) - 1) < 1e-12
assert abs(output[0] - 8.022241853595718) < 1e-12
assert abs(output[1] - 5.988879073202141) < 1e-12

causal_weights, causal_output = attention([0.0, 1.0], ks[:2], vs[:2])
print("因果第二行:", {"weights": causal_weights + [0.0], "value": causal_output})
assert abs(causal_output[0] - 3.302384506733431) < 1e-12
assert abs(causal_output[1] - 6.697615493266569) < 1e-12
```

逐步解释：

1. 点积算匹配分数：`[1,0,1]`；
2. 除以 `sqrt(2)` 缩放：`[0.707,0,0.707]`；
3. softmax 得到权重：`[0.401,0.198,0.401]`；
4. 权重乘 V 得到新表示：`[8.022,5.989]`；
5. 这是单头、无掩码的局部演示，不是完整 Transformer；代码随后只保留第 2 个位置的前两个键来复算因果版本，权重约为 `[0.330,0.670,0]`，加权输出约为 `[3.302,6.698]`。一般因果掩码仍应按练习一实现为“位置 i 只能看 0..i”。

#### AI04 · 5. 练习

##### AI04 · 练习一：跟写

给上面的 `attention` 加因果掩码：位置 i 只能看 0..i。手算 3 个位置的权重，检查第一行是否只有一个 1。完成标准：第一行 `[1,0,0]`，第二行约 `[0.330,0.670,0]`；未来权重必须为 0，且每行仍和为 1。

##### AI04 · 练习二：改造

实现 2 头注意力：把 2 维拆成两个 1 维头，分别计算后拼接；说明为什么真实多头不是简单重复。完成标准：每个头独立投影、缩放和 softmax，拼接后形状仍为 2 维；说明真实模型通常 d 远大于 h。

##### AI04 · 练习三：独立

估算：n=4096、d=4096、32 层时，注意力分数矩阵的元素数量；解释为什么长上下文需要分块/稀疏/缓存优化。完成标准：单层单头分数矩阵 `4096²=16,777,216` 个元素；32 层单头口径为 536,870,912 个、FP16 约 1 GiB；32 层、32 头都显式保存为 17,179,869,184 个、FP16 约 32 GiB。n 翻倍时元素与计算量约 4 倍，但不要把元素数直接写成乘加次数。

#### AI04 · 6. 验收与自测

**行为验收：** 能写出 Q/K/V 形状；能解释缩放、掩码、softmax 的作用；能手算 2–3 个 token 的权重。

**原理验收：** 能说明注意力复杂度、KV cache 的收益/代价；能解释为什么注意力权重不等于解释；能说出位置编码的必要性。

**操作：** 运行无掩码注意力，再仅给第 2 个位置保留前两个键。**预期：** 第一组权重约 `[0.401,0.198,0.401]`、输出约 `[8.022,5.989]`；第二组权重约 `[0.330,0.670,0]`、输出约 `[3.302,6.698]`，每组权重和为 1。**证据：** 保存缩放分数、掩码后的权重和加权 V；只打印最终 hidden state 无法区分缩放与掩码是否做对。

##### AI04 · 6.1 先预测，再查看解释

把输入 token 顺序打乱，但没有位置编码，Self-Attention 的输出会怎样？

<details>
<summary>完成预测后查看解释</summary>

注意力本身对排列等变：打乱输入，输出会按同样方式打乱；模型无法区分“A 在 B 前”与“B 在 A 前”。位置编码提供顺序信息，否则语言顺序任务会失效。

</details>

#### AI04 · 7. 面试问答与参考回答

**问：Self-Attention 的计算过程？**

输入投影得到 Q/K/V；Q 与 K 点积、缩放、掩码、softmax 得权重；权重乘 V 得输出；多头拼接后再投影。它让每个位置按匹配关系组合上下文。

**问：为什么要除以 sqrt(d_k)？**

维度增大时点积方差变大，softmax 容易饱和/梯度变小；缩放把分数控制在更稳定范围。它是训练稳定性的工程选择。

**问：Attention 权重能当解释吗？**

不能直接当因果解释。权重是特定头/层的分配，受多层、残差、多头和后续层影响；解释要结合扰动、归因和任务评测。

**问：长上下文为什么贵？**

注意力分数矩阵随 n² 增长，KV cache 随上下文/并发占显存；计算和内存都不是线性。分块、稀疏注意力、缓存和检索是不同层的优化。

#### AI04 · 8. 本章小结与参考

##### AI04 · 8.1 一页知识地图

**本章主问题：** “苹果”在“苹果手机”和“吃苹果”里意思不同，模型怎样让当前位置读到上下文？

**一条主线：**

```text
token 向量 → Q/K/V 投影 → 缩放点积+掩码+softmax → 加权 V → 残差/FFN 堆叠 → 上下文表示
```

**三个关键词：** Q/K/V、缩放点积注意力、位置——Q/K/V 给出三种角色，缩放点积注意力按匹配分配权重，位置信息补上注意力本身缺的顺序。

**最容易错：**

- 漏掉 `sqrt(d_k)` 缩放或因果掩码，让训练时“看到未来”；
- 把注意力权重当成因果解释或“最重要的 token”；
- 把分数矩阵 n² 个元素和 O(n²d) 计算量记成同一个公式；
- 以为没有位置编码也能分清“A 在 B 前”和“B 在 A 前”。

**与前后章：** 上一章给出 token 与句子向量，本章回答同一序列里这些向量怎样互相组合；下一章往前一步，问这些投影矩阵和参数最初怎样训练出来。

**学完应能：**

- 写出 Q/K/V 的形状，手算 2–3 个 token 的注意力权重；
- 说明缩放、掩码、softmax 各自解决什么问题；
- 解释多头、位置编码与残差/归一化在深层堆叠中的作用；
- 估算上下文翻倍时注意力计算量与 KV cache 的增长方向。

##### AI04 · 8.2 参考与后续学习

参考：[Attention Is All You Need](https://arxiv.org/abs/1706.03762)、[The Illustrated Transformer](https://jalammar.github.io/illustrated-transformer/)、[RoFormer](https://arxiv.org/abs/2104.09864)。

<!-- lesson-end -->

<!-- /course-supplement -->

## 7. Multi-Head Attention

把 d 维拆成 h 个 head 各看一部分，再拼起来：

```python
class MHA(nn.Module):
    def __init__(self, n_embd, n_head, block_size):
        super().__init__()
        head_size = n_embd // n_head
        self.heads = nn.ModuleList([
            SelfAttention(n_embd, head_size, block_size) for _ in range(n_head)])
        self.proj = nn.Linear(n_embd, n_embd)
    def forward(self, x):
        out = torch.cat([h(x) for h in self.heads], dim=-1)
        return self.proj(out)
```

每个 head 学不同关系（句法 / 共指 / 语义……），效果远好于单头。

---

<!-- course-supplement: 7. Multi-Head Attention -->
### 本节原理 7

**多头怎样改变投影而保持位置**

每头有独立投影，把通道分到多个子空间，每头产生相同位置数的结果，拼接后再经输出投影。多个头不等于给原输入做多份相同平均。写出 B×H×T×d 的各轴，检查转置与拼接是否把位置和头混淆。
<!-- /course-supplement -->

## 8. Position Embedding

Attention 本身**对顺序无感**（"猫咬狗" = "狗咬猫"），必须加位置信息。

### 8.1 绝对位置 (GPT-2)

```python
pos_emb = nn.Embedding(block_size, n_embd)
x = tok_emb + pos_emb(torch.arange(T))
```

### 8.2 相对 / RoPE (LLaMA / Claude)

把 Q、K 旋转一个与位置相关的角度，自然带相对位置信息，且能外推到更长序列。简化版：

```python
def rope(x, pos):
    d = x.size(-1); half = d // 2
    freq = 1 / (10000 ** (torch.arange(0, half) / half))
    angle = pos[:, None] * freq[None, :]
    cos, sin = angle.cos(), angle.sin()
    x1, x2 = x[..., :half], x[..., half:]
    return torch.cat([x1*cos - x2*sin, x1*sin + x2*cos], -1)
```

入门先用绝对位置，跑通后再换 RoPE。

---

<!-- course-supplement: 8. Position Embedding -->
### 本节原理 8

**位置表示为何对顺序重要**

没有位置信息时，纯注意力对输入排列存在相应的等变关系，无法仅靠词内容辨别许多顺序差别。绝对位置加到表示，旋转位置则改变 Q/K 的相对关系。训练与推理使用的位置范围和偏移必须一致，缓存续接时尤其要核对。
<!-- /course-supplement -->

## 9. Feed Forward + LayerNorm + 残差

```python
class FFN(nn.Module):
    def __init__(self, n_embd):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_embd, 4*n_embd),
            nn.GELU(),
            nn.Linear(4*n_embd, n_embd),
        )
    def forward(self, x): return self.net(x)
```

Block 把它们组合：

```python
class Block(nn.Module):
    def __init__(self, n_embd, n_head, block_size):
        super().__init__()
        self.ln1 = nn.LayerNorm(n_embd)
        self.attn = MHA(n_embd, n_head, block_size)
        self.ln2 = nn.LayerNorm(n_embd)
        self.ffn = FFN(n_embd)
    def forward(self, x):
        x = x + self.attn(self.ln1(x))   # 残差
        x = x + self.ffn(self.ln2(x))
        return x
```

**Pre-LN** 写法（先 norm 再 sublayer），训练稳定性好。

---

<!-- course-supplement: 9. Feed Forward + LayerNorm + 残差 -->
### 本节原理 9

**残差与归一化如何影响优化路径**

残差让输入可以直接沿相加路径向后传递，层归一化按每个位置的特征维调整尺度，前馈网络通常逐位置作非线性变换。归一化放在子层前后形成不同结构，不能只凭模块名称认定相同。先检查归一化轴，再比较损失与梯度。
<!-- /course-supplement -->

## 10. 完整 GPT 模型

```python
class GPT(nn.Module):
    def __init__(self, vocab_size, n_embd=192, n_head=6, n_layer=6, block_size=128):
        super().__init__()
        self.block_size = block_size
        self.tok_emb = nn.Embedding(vocab_size, n_embd)
        self.pos_emb = nn.Embedding(block_size, n_embd)
        self.blocks = nn.Sequential(*[
            Block(n_embd, n_head, block_size) for _ in range(n_layer)])
        self.ln_f = nn.LayerNorm(n_embd)
        self.head = nn.Linear(n_embd, vocab_size, bias=False)

    def forward(self, idx, targets=None):
        B, T = idx.shape
        x = self.tok_emb(idx) + self.pos_emb(torch.arange(T, device=idx.device))
        x = self.blocks(x); x = self.ln_f(x)
        logits = self.head(x)
        loss = None
        if targets is not None:
            loss = nn.functional.cross_entropy(
                logits.view(-1, logits.size(-1)), targets.view(-1))
        return logits, loss

    @torch.no_grad()
    def generate(self, idx, max_new=200, temperature=1.0, top_k=None):
        for _ in range(max_new):
            idx_cond = idx[:, -self.block_size:]
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :] / temperature
            if top_k:
                v, _ = torch.topk(logits, top_k)
                logits[logits < v[:, [-1]]] = -float("inf")
            probs = logits.softmax(-1)
            nxt = torch.multinomial(probs, 1)
            idx = torch.cat((idx, nxt), 1)
        return idx
```

---

<!-- course-supplement: 10. 完整 GPT 模型 -->
### 本节原理 10

**完整模型怎样对齐预测与损失**

嵌入后是 T 个位置的表示，输出投影给每位置 V 个 logits。交叉熵将每个位置的目标 ID 与对应一行比较，训练时能并行评所有位置；因果掩码保证每位置无法偷看未来。生成时需逐次追加。
<!-- /course-supplement -->

## 11. 训练循环

```python
import torch
data = torch.tensor(encode(text), dtype=torch.long)
n = int(0.9 * len(data))
train_data, val_data = data[:n], data[n:]

block_size, batch_size = 128, 64
device = "mps" if torch.backends.mps.is_available() else "cpu"

def get_batch(split):
    src = train_data if split == "train" else val_data
    ix = torch.randint(len(src) - block_size - 1, (batch_size,))
    x = torch.stack([src[i:i+block_size] for i in ix])
    y = torch.stack([src[i+1:i+1+block_size] for i in ix])
    return x.to(device), y.to(device)

model = GPT(vocab_size=len(chars), block_size=block_size).to(device)
opt = torch.optim.AdamW(model.parameters(), lr=3e-4)

for step in range(5000):
    xb, yb = get_batch("train")
    _, loss = model(xb, yb)
    opt.zero_grad(set_to_none=True); loss.backward(); opt.step()
    if step % 500 == 0:
        with torch.no_grad():
            xv, yv = get_batch("val")
            _, vloss = model(xv, yv)
        print(f"step {step}: train {loss.item():.3f}  val {vloss.item():.3f}")

# 生成
ctx = torch.zeros((1,1), dtype=torch.long, device=device)
print(decode(model.generate(ctx, 500)[0].tolist()))
```

M1/M2 Mac MPS 上约 **10-20 分钟**能训到 loss ~1.5，输出已有莎翁味儿：

```
ROMEO:
That stay'd to break the field and the fortune
Of Lancaster the doom which my brother...
```

---

<!-- course-supplement: 11. 训练循环 -->
### 本节原理 11

**训练循环为什么要清梯度**

常规训练先清梯度、前向、算损失、反向，再更新参数。不清会累积多个批次，可能是有意梯度累积，也可能无意改变有效步长。评估关闭梯度记录，dropout 等层切换到评估行为。保存优化器和步数才便于恢复训练。


### 深入精讲：训练：从下一个 token 到人类偏好

<!-- lesson-begin: ai-foundations-05 -->

#### AI05 · 1. 学习目标与前置知识

能解释训练怎样根据预测错误调整参数，再区分预训练、示例式微调（SFT）、偏好训练和LoRA分别改什么。面对实际问题时，先判断缺的是资料、回答方式还是能力，再选择提示、检索、微调或换模型。前置：第1–4章。

**本章从这里开始：** 模型“知道”很多知识，却不会按公司格式回答；或者回答风格不合适。应该再训练吗？训练改变的是参数，参数不是知识库；先分清“缺事实、缺行为、缺能力”。

#### AI05 · 2. 基础知识讲解

##### AI05 · 2.1 预训练：把下一 token 预测做到极致

先给模型一段已有文本，并用训练文本中真实接下来的token作为本次目标。模型会给各个候选token分配概率：给真实目标的概率越低，这次预测应受的惩罚就越大。训练用一个数表示这种惩罚，叫**损失**；这里采用目标token概率的负对数：

```text
loss = -log P(正确 token | 上下文)
```

正确 token 的概率为 0.8 时，`loss=-ln(0.8)≈0.223`；概率降到 0.2 时，`loss=-ln(0.2)≈1.609`。**预期：概率越低，损失越大。** 若三个位置的概率分别是 0.9、0.5、0.1，平均损失为 `(0.105+0.693+2.303)/3≈1.034`。平均 Loss 低仍可能藏着 0.1 这种困难样本，所以要继续看逐题错误。

一段文本中的多个位置都可以这样预测，再把损失汇总或取平均。反向传播计算损失对各参数的变化率，称为梯度；优化器据此调整参数。反复处理大量训练样本后，模型逐渐学到更有助于预测的语言模式与关联。

关键点：

- 训练目标是预测，不是“保证事实正确”；
- 数据规模、质量、去重、配比影响能力；
- 训练损失低不等于业务任务好；
- 训练数据有时间截止，知识会过时。

##### AI05 · 2.2 梯度与优化器直觉

先把梯度理解为当前参数附近的局部变化信息：参数稍微改变，损失倾向怎样变化。优化器利用它安排下一步更新。实际还要设定每步调整多大（学习率）、每次用多少样本（批大小）等；Adam/AdamW、warmup和权重衰减是进一步控制更新过程的工具，下面直接展开。

不需要手推反向传播，但要能解释：

- 梯度爆炸/消失会让训练不稳；
- 残差、归一化、合理初始化有帮助；
- 小数据微调容易过拟合；
- 训练/验证/测试要分开，不能用评测题训练。

标量直觉：`L(w)=(w-1)²` 在 w=3 时梯度为 4；学习率 0.1 使 w 更新为 2.6，损失从 4 降到 2.56。学习率 2 却使 w=-5、损失升到 36。梯度的符号告诉你局部往哪边走，学习率决定走多远。

**SGD只看当前梯度；Adam多看历史梯度。** Adam为每个参数维护一阶矩 `m`（梯度的指数移动平均）和二阶矩 `v`（梯度平方的指数移动平均），默认衰减率常为0.9与0.999。更新时先修正小样本起步造成的偏差，再计算方向与步长，常见形式是：

```text
m_t = β1*m_(t-1) + (1-β1)*g_t
v_t = β2*v_(t-1) + (1-β2)*g_t²
m_hat = m_t / (1-β1^t)，v_hat = v_t / (1-β2^t)
w_t = w_(t-1) - η*m_hat / (sqrt(v_hat) + ε)
```

`m`平滑方向，`v`按梯度尺度缩放步长，`ε`防止分母为0。**AdamW在Adam的自适应更新之外，对参数直接做解耦权重衰减**：`w ← w*(1-η*λ)-η*...`。它约束参数幅度，不等于“把大梯度裁小”；梯度裁剪是另一项安全阀。

**warmup**让学习率从较小值在若干步内升到目标值，之后可再衰减。它常用于大批次训练的早期，避免第一步更新过猛；不是所有任务都必须用。看一个从 w=3 开始的极简 AdamW 两步手算：梯度按上面的 `L(w)=(w-1)²` 实时计算，省略 Adam 的偏差修正，只用于看清机制。

```python
w, m, v, eta, decay = 3.0, 0.0, 0.0, 0.1, 0.01
rows = []
for step in range(1, 3):
    gradient = 2 * (w - 1)
    m = 0.9 * m + 0.1 * gradient
    v = 0.999 * v + 0.001 * gradient ** 2
    w = w * (1 - eta * decay) - eta * m / (v ** 0.5 + 1e-8)
    rows.append((step, round(gradient, 4), round(m, 4), round(v, 6), round(w, 4), round((w - 1) ** 2, 4)))
print(rows)
```

输出为 `[(1, 4.0, 0.4, 0.016, 2.6808, 2.825), (2, 3.3615, 0.6962, 0.027284, 2.2566, 1.5791)]`。每行依次是步数、当前梯度、`m`、`v`、`w`、损失。第一步方向由当前梯度主导，损失从4降到约2.825；第二步梯度随 w 靠近1而降到约3.3615，二阶矩变大后步长继续被自适应缩放，损失降到约1.579。若采用warmup，可把这两步的学习率设为0.05、0.1；若关闭衰减，只需把`decay`设为0。真实模型参数众多，还需 AdamW、裁剪和 warmup 控制更新。

##### AI05 · 2.3 缩放定律与数据质量

经验上，模型能力随参数量、数据量、计算量增加而提升，但有边际收益，且受数据质量/重复/配比影响。缩放定律是趋势/预算工具，不是“参数量翻倍，业务指标必翻倍”。

数据工作常比模型结构更影响结果：去重、清洗、授权、标注一致性、难例覆盖、防泄漏。

##### AI05 · 2.4 SFT：教“怎样回答任务”

监督微调（SFT）用“输入→理想输出”的示例继续训练：

```text
用户：把这段制度总结成三条
助手：1... 2... 3...
```

训练损失通常只计算助手回答 token：系统、用户和提示部分用标签掩码置为忽略，否则模型会被训练去复述输入。具体掩码由训练框架和对话模板决定，不能只凭“把整段文本喂进去”假设损失口径正确。

它主要塑造行为/格式/任务模式，也能注入少量领域知识，但：

- 示例质量比数量重要；
- 覆盖边界/拒答/不确定；
- 训练题不能和评测题重叠；
- 事实更新仍优先检索。

最小数据设计：60 条正常格式、20 条字段缺失、10 条应拒答、10 条错误格式纠正，共 100 条；按 80/10/10 分训练/验证/测试并检查 ID 不重叠。验证集看 JSON schema 通过率，测试集看事实与拒答，不能只用“训练损失下降”证明格式学会。

##### AI05 · 2.5 RLHF 与 DPO

人类偏好训练让模型更偏向“人类更喜欢的回答”：

- **RLHF**：训练奖励模型，再用强化学习（如 PPO）优化策略；流程复杂，需防奖励黑客。
- **DPO**：直接用偏好对（chosen/rejected）优化，不需要单独奖励模型和 RL 循环；更简单，但仍需高质量偏好数据。

偏好训练优化的是“被偏好的概率”，不自动保证事实正确；偏好标注者的偏差会进入模型。

最小偏好对：同一问题下 chosen 是“依据 B，上限20%”，rejected 是“上限30%”。DPO 直接利用这对样本提高 chosen 相对 rejected 的概率；RLHF 还要先学奖励，再用策略优化。两者都不会自动核对 B 是否有效，所以偏好集也必须包含事实错误、旧版和拒答边界。

##### AI05 · 2.6 LoRA：低秩更新

全量微调更新所有参数。LoRA 冻结原权重 `W`，只训练两个小矩阵 `A`、`B`，用 `ΔW = B A` 近似更新：

```text
W' = W + (alpha/r) B A
```

若 W 是 `d_out × d_in`，A 是 `r × d_in`，B 是 `d_out × r`，r 远小于 d 时，可训练参数显著减少。以 4096×4096、r=8 为例，全量为 16,777,216，LoRA 只训练 65,536，比例 `65536/16777216≈0.0039=0.39%`。但：

- 前向仍要加载原模型；
- 激活/优化器状态仍占显存；
- 低秩限制可能不适合所有任务；
- 量化 + LoRA 的组合要明确量化哪部分。

LoRA 把权重更新写成两个低秩矩阵的乘积。假设某层权重为 `1024×1024`，秩取 8，两个矩阵总共需要 `1024×8 + 8×1024 = 16384` 个可训练参数。原权重仍用于前向计算。上线时记录基座和适配器版本，核对部署使用的基座是否与微调时一致。

##### AI05 · 2.7 灾难性遗忘与数据配比

只在窄领域微调，可能让通用能力退化。常见做法是混入通用数据、保留基线评测、早停、低学习率、适配器；但不存在“绝不遗忘”的保证。

最小观察：微调前领域格式通过率 70%、通用指令通过率 90%；微调后分别 92%、82%，说明领域提升 22 个百分点，通用下降 8 个百分点。是否采用要看业务阈值，不能只报领域分数。可尝试混入通用数据或降低学习率，再用同一留出集比较，避免“修了格式却坏了拒答”。

#### AI05 · 3. 原理讲解与推导

##### AI05 · 3.1 训练目标与业务目标不是同一个

下一 token 损失优化“像训练数据一样预测”，业务要的是“事实正确、引用可靠、权限合规、延迟可接受”。所以训练后必须用独立任务评测；损失下降不能替代业务验收。

##### AI05 · 3.2 预训练/SFT/偏好训练的分工

| 阶段 | 数据 | 主要改变 |
| --- | --- | --- |
| 预训练 | 大规模无标注文本 | 语言/世界知识/基础能力 |
| SFT | 任务示例 | 指令遵循、格式、行为 |
| 偏好训练 | chosen/rejected 对 | 风格、有用性、安全性偏好 |
| LoRA | 小规模任务数据 | 低成本适配 |

##### AI05 · 3.3 什么时候不该微调

- 知识每天变：优先 RAG；
- 只是格式/角色：提示 + 结构化输出可能够；
- 数据不足/授权不清：先补数据治理；
- 基础能力不足：微调小模型通常补不上，换更大模型/工具更直接；
- 需要可追溯：参数记忆不可引用，RAG 更合适。

##### AI05 · 为什么一次很自信的错误代价大

目标 token 的负对数似然为 −ln p。给正确 token 的概率从 0.5 降到 0.01，这个位置的损失约从 0.69 增至 4.61。训练更新沿梯度调整共享参数，影响许多上下文；生产系统改一条生效日期，却期望只影响满足条件的查询。两类更新有不同的作用范围。

**把损失再向后推一层。** 设候选只有 A、B，模型输出的两个分数（logits）都是 0，目标是 A。softmax 给出 p = (0.5, 0.5)，单位置损失 L = −ln p(A) ≈ 0.693。把它改写为 L = log(exp(zA) + exp(zB)) − zA，分别求导，可得对两个分数的梯度为 (p(A) − 1, p(B)) = (−0.5, 0.5)。两个分量之和为零，因为一起平移两个分数不会改变 softmax。

用学习率 0.2 直接更新这两个分数，得到 (0.1, −0.1)，A 的概率约为 0.550，损失降到约 0.598。这里故意把分数当成两个可独立调整的参数，以隔离损失函数的作用。真实网络中分数由共享参数产生，梯度还要乘上各分数对参数的导数并跨位置累积。某一个位置的目标概率上升，不能据此推出另一份制度上的事实正确率也上升。

#### AI05 · 4. 示例与逐步走查

##### AI05 · 4.1 三个位置的平均损失

```python
# runnable
from math import log

def cross_entropy(probability_of_target):
    if not 0 < probability_of_target <= 1:
        raise ValueError("概率必须在 (0,1]")
    return -log(probability_of_target)

probabilities = [0.9, 0.5, 0.1]
losses = [cross_entropy(p) for p in probabilities]
average_loss = sum(losses) / len(losses)
print("输入:", probabilities)
print("中间结果:", {"losses": losses})
print("输出:", {"average_loss": average_loss, "p=0.8": cross_entropy(0.8), "p=0.2": cross_entropy(0.2)})
assert cross_entropy(0.8) < cross_entropy(0.2)
assert abs(average_loss - 1.033697596403939) < 1e-12
```

逐步解释：

1. 模型输出词表分布；
2. 取正确 token 的概率；
3. 负对数得到损失；三个位置约为 `0.105/0.693/2.303`；
4. 反向传播求梯度；
5. 优化器更新参数；
6. 在验证集看是否真的变好。

##### AI05 · 4.2 从损失走到一次参数更新

用一个标量玩具说明优化器，不把它当作神经网络反向传播。设 `L(w)=(w-1)²`，`w=3` 时损失为 4，梯度 `2(w-1)=4`；学习率 0.1 时更新 `w←3-0.1×4=2.6`，新损失 `(2.6-1)²=2.56`。预期损失下降。若学习率写成 2，新 w 变成 -5，损失反而升到 36，这说明“有梯度”不保证乱设学习率也能稳定训练。

LoRA 也可用形状核对：4096×4096 的 W 有 16,777,216 个参数；秩 r=8 时 A 是 8×4096、B 是 4096×8，只训练 `8×4096+4096×8=65,536` 个参数，约为全量的 0.39%。它省的是可训练参数，不等于总显存也降到 0.39%。

#### AI05 · 5. 练习

##### AI05 · 练习一：跟写

给定三个样本的正确 token 概率 0.9、0.5、0.1，算平均负对数损失；说明为什么平均损失低不代表每个样本都好。完成标准：逐项为 0.105/0.693/2.303，平均约 1.034，并指出 0.1 的样本单点损失最高。

##### AI05 · 练习二：改造

为一个“固定 JSON 格式”的需求设计 SFT 数据：正例、边界、拒答、坏格式；说明为什么不能只用正常样本。完成标准：四类各至少 2 条，ID 与验证/测试集不重叠；坏格式要转成符合 schema 的输出或明确拒答，不能只靠自然语言要求。

##### AI05 · 练习三：独立

比较“RAG / 提示 / SFT / LoRA”四种方案：知识更新频率、可追溯性、数据需求、成本、失败模式各写一行，给出你的选型。完成标准：至少用“频率更新的知识”和“固定输出格式”两个需求分别选型，并给可验证的成功/回退指标。

#### AI05 · 6. 验收与自测

**行为验收：** 能解释损失/梯度/优化器的作用；能区分预训练/SFT/偏好训练；能说出 LoRA 省什么、不省什么。

**原理验收：** 能说明训练目标与业务目标的差异；能判断一个需求不该微调的理由；能解释灾难性遗忘和数据泄漏。

**操作：** 计算 0.9/0.5/0.1 的平均损失，并在标量损失上以学习率 0.1 更新一次。**预期：** 平均损失约 1.034，w 从 3 变 2.6、损失从 4 降为 2.56。**证据：** 逐位置损失、梯度、更新前后参数与独立验证指标都要保留；训练损失单独下降不算业务验收。

##### AI05 · 6.1 先预测，再查看解释

SFT 训练损失降到很低，能否说明模型在真实任务上一定更好？

<details>
<summary>完成预测后查看解释</summary>

不能。训练损失只说明拟合训练样本；可能过拟合、数据泄漏、评测分布不同，或业务要求（引用/权限/拒答）未被损失覆盖。必须用独立验证/测试集和业务指标评估。

</details>

#### AI05 · 7. 面试问答与参考回答

**问：预训练和微调的区别？**

预训练用大规模文本学习下一 token 预测，形成基础能力；微调用任务/偏好数据继续训练，改变行为/格式/部分知识。微调不是知识库更新的默认方案。

**问：LoRA 为什么省参数？**

它冻结原权重，只训练低秩矩阵 A/B 表示增量，r 远小于维度时可训练参数大幅减少；但原模型、激活和优化器状态仍占资源，效果需评测。

**问：RLHF 和 DPO 的区别？**

RLHF 通常训练奖励模型再用 RL 优化策略；DPO 直接用偏好对优化，流程更简单。两者都依赖偏好数据质量，都不自动保证事实正确。

#### AI05 · 8. 本章小结与参考

##### AI05 · 8.1 一页知识地图

**本章主问题：** 模型“知道”很多却不会按公司格式回答，该改提示、改检索，还是真的去训练？

**一条主线：**

```text
大规模文本 → 下一 token 损失/梯度更新 → 预训练 → SFT/偏好训练 → 参数与行为改变
```

**三个关键词：** 损失、三阶段、LoRA——损失定义“往哪调”，三阶段决定“调什么”，LoRA 决定“用多少参数去调”。

**最容易错：**

- 把训练损失下降当成业务指标提升，跳过独立验证/测试集；
- 知识每天在变却先微调，而不是先做 RAG 和权限过滤；
- 以为 LoRA 省可训练参数就等于省显存、省时间、效果等同；
- 拿评测题当训练数据，或忽略窄领域微调的灾难性遗忘。

**与前后章：** 上一章讲清 Transformer 的结构与参数，本章回答这些参数怎样被训练出来；下一章转向反面——参数固定后，一次生成怎样采样、怎样省显存。

**学完应能：**

- 用负对数损失说明一个 token 概率变化对训练意味着什么；
- 区分预训练/SFT/偏好训练各改什么，说出 DPO 与 RLHF 的流程差别；
- 为一个需求在提示/RAG/SFT/LoRA 之间给出选型理由；
- 说明 LoRA 省什么不省什么，以及灾难性遗忘的常见缓解手段。

##### AI05 · 8.2 参考与后续学习

参考：[Training language models to follow instructions](https://arxiv.org/abs/2203.02155)、[LoRA](https://arxiv.org/abs/2106.09685)、[DPO](https://arxiv.org/abs/2305.18290)。

<!-- lesson-end -->

<!-- /course-supplement -->

## 12. 生成策略

| 方法 | 说明 |
|---|---|
| **贪心** | 每步取最大概率，重复严重 |
| **temperature** | <1 更确定，>1 更随机 |
| **top-k** | 只在概率前 k 中采样 |
| **top-p (nucleus)** | 累计概率到 p 内采样，更自适应 |

实战：`temperature=0.8, top_k=200` 是常用组合。

---

<!-- course-supplement: 12. 生成策略 -->
### 本节原理 12

**采样怎样改变路径而不更新知识**

temperature 调整 logits 分布锐度，top-k 或 top-p 截掉一部分候选后再采样。贪心更确定仍可产生错误。固定上下文和种子用于对照策略，分别记录结束条件、重复与事实支持。
<!-- /course-supplement -->

## 13. 跟着两本"圣经"

### 13.1 nanoGPT (Karpathy)

仓库：`karpathy/nanoGPT`。一个 ~300 行 Python 实现 GPT-2 复现。**所有概念**都看得见摸得着。建议把 `model.py` 抄一遍。

### 13.2 LLMs-from-scratch (Sebastian Raschka)

仓库：`rasbt/LLMs-from-scratch`。**章节式教学**（含 BPE、SFT、LoRA、DPO），中文社区翻译多。和本周联动学最佳。

---

<!-- course-supplement: 13. 跟着两本"圣经" -->
### 本节原理 13

**参考实现如何用于验证**

用同一个小输入，比较张量形状、mask、loss 与梯度，先对齐每个中间值再扩规模。教材代码使用的框架版本不同可能影响 API 和默认值，按当前官方说明核对。记录自己能推导的机制，避免只得到一份能跑的长代码。
<!-- /course-supplement -->

## 14. 推理优化简介（了解即可）

| 技术 | 一句话 |
|---|---|
| **KV Cache** | 推理时缓存历史 K/V，避免重复计算 |
| **Flash Attention** | IO 感知的 attention 实现，2-4× 提速 |
| **量化 (GGUF / AWQ / GPTQ)** | 把 fp16 压成 int4，内存降 4× |
| **PagedAttention (vLLM)** | 像 OS 分页一样管理 KV，吞吐 ↑↑ |
| **Speculative Decoding** | 小模型先猜，大模型批量校验 |

llama.cpp + GGUF 让 70B 模型在你笔记本上跑成为可能。

---

<!-- course-supplement: 14. 推理优化简介（了解即可） -->
### 本节原理 14

**KV 缓存到底省去了什么**

保留历史位置的 K/V，生成下一个 token 时无需重算所有旧位置的投影，但仍要用新 Q 读取历史。缓存规模近似 2×批量×长度×层数×KV头数×头维度×每数值字节。批量和长度一起增长会迅速占内存。


### 深入精讲：推理：采样、KV cache 与成本

<!-- lesson-begin: ai-foundations-06 -->

#### AI06 · 1. 学习目标与前置知识

能说明模型怎样从候选分数中选出下一个token，比较温度等解码设置；再沿“先处理输入、后逐步生成”的顺序，理解KV缓存、量化和批处理怎样影响等待时间与资源。前置：第1、4章。

**本章从这里开始：** 同一模型、同一提示，为什么有时回答稳定、有时发散？为什么首 token 很慢、后面很快？为什么量化后显存降了，质量可能没明显降，也可能明显降？

#### AI06 · 2. 基础知识讲解

##### AI06 · 2.1 从 logits 到 token

词表中的每个候选token，都会得到一个实数分数，这些分数叫**logits**。分数本身还不是概率：可能为负，也不要求总和为1。softmax把整组分数转换成非负、总和为1的概率：

```text
p_i = exp(z_i) / sum_j exp(z_j)
```

取 `z=[2,1,0]`，代入后 `exp(z)=[7.389,2.718,1]`，总和 11.107，所以概率约为 `[0.665,0.245,0.090]`。预期概率非负且总和为 1。实现先减最大值 `[0,-1,-2]` 再 exp，比例不变，但能避免大 logit 溢出。

应用通常还会调整候选的选择方式：温度缩放改变分数之间的差距，top-k或top-p限制参与选择的候选范围，最后再采样。可以先沿“分数→概率→选一个token”理解，再分别观察各个参数改变了哪一步。

##### AI06 · 2.2 解码策略

| 策略 | 做什么 | 特点 |
| --- | --- | --- |
| greedy | 每步选最高概率 | 稳定、易重复、缺少多样性 |
| beam search | 保留多个候选序列 | 质量可能更好，成本高，开放对话不一定合适 |
| temperature | 缩放 logits | <1 更尖锐，>1 更平坦；不改变事实 |
| top-k | 只保留前 k 个候选 | 限制长尾，k 难统一 |
| top-p | 保留累计概率 ≥p 的最小集合 | 动态候选数，常用 |
| repetition penalty | 惩罚重复 token | 缓解复读，可能伤害必要重复 |

`temperature=0` 通常近似贪心，但不保证跨版本/硬件完全复现。

##### AI06 · 2.3 小数字例子

候选概率 `0.6/0.3/0.1`（这里先看未加温度的概率）：

- 贪心总选 0.6；
- 按分布采样，约 60% 选第一个；
- top-k=2 保留前两个并归一化为 `2/3、1/3、0`；
- top-k=1 等价贪心；
- top-p=0.9 保留 0.6+0.3，去掉 0.1；若阈值改为 0.85，也保留使累计概率首次达到/超过阈值的最小集合，即前两项，再归一化。

温度 0.5 会让 0.6 对应的 logit 相对差距扩大，因此它更占优。注意应用顺序通常是**先温度缩放，再截断，最后采样**；不能拿温度前的 0.6/0.3/0.1 直接代替温度后的候选概率。边界：top-k 大于候选数时等于不截断，top-p=1 也应保留全部非零概率候选。

练习还会比较分布的熵。对离散概率 `p_i`，熵定义为 `H=-Σ p_i ln p_i`，单位是 nats；若用 `log2` 则单位是 bits。它衡量分布的不确定性：概率越集中熵越低，越平坦熵越高。它不同于第5章的交叉熵，交叉熵还需要真实目标分布或正确 token。

##### AI06 · 2.4 prefill 与 decode

一次生成分两段：

- **prefill**：先处理输入的prompt，为历史位置计算并保存K/V。输入较长时，这一步通常更费时，会影响用户等到第一个token的时间（TTFT）；排队等环节也可能影响TTFT。
- **decode**：开始输出后，逐步计算新token，并复用已保存的历史K/V。用户看到后续token逐段出现，这部分的速度常用每输出token耗时（TPOT）等指标观察。

```text
prefill: 输入 n 个 token -> 并行计算 -> 首 token
decode: 新 token + 历史 KV -> 下一个 token -> ...
```

输入越长，prefill 越贵；输出越长，decode 越久。流式界面看到的“逐字出现”就是 decode 过程。

设一次请求 prefill 800 ms，平均每个输出 token 40 ms，生成 20 个 token：TTFT 约 800 ms，且已经包含首 token；首 token 之后还有 19 个间隔属于 decode，约 `19×40=760 ms`，总时长约 `800+760=1560 ms`，TPOT 约 40 ms。不要把首 token 再算一次 `20×40`。这里忽略排队、网络和工具调用。若输入 token 翻倍，不能只凭这个玩具式线性关系断言 TTFT 精确翻倍，但方向是 prefill 更贵；若输出翻倍，串行 decode 时间会增加。

记录一次流式生成时，分别标出发送请求、首个内容 token 到达、最后一个到达。准备两组，只改变输入长度和只改变生成长度。前一组通常更能暴露预填充与排队成本，后一组更容易看到逐步解码的成本。把总时长拆开读，再讨论应该缩短输入还是输出。

##### AI06 · 2.5 KV cache

生成下一个token时，还需要用到历史位置的K和V。如果每一步都重算，会重复做很多工作。**KV cache**就是把这些历史结果保存下来，新生成一个token时再补入它的K/V。省掉重复计算的代价是占用显存，下面估算它要保存多少数据：

```text
KV bytes ≈ 2（K和V） × 层数 × KV头数 × 每头维度
           × 序列长度 × 批大小 × 每元素字节数
```

例如 32 层、8 个 KV 头、每头 128 维、4096 token、FP16（2 字节）、批大小 1：

```text
2 × 32 × 8 × 128 × 4096 × 2 ≈ 512 MiB
```

逐项代入：`2×32×8×128=65,536`，再乘 4096 得 268,435,456 个元素，FP16 每元素 2 字节，即 536,870,912 字节 = 512 MiB。**预期：序列长度或批大小单独翻倍，缓存约翻倍；两者都翻倍则约变 4 倍。** 这还没算激活、临时缓冲和并发请求。

**KV 头数不一定等于注意力头数**：MQA 让所有查询头共享一组 K/V，GQA 让若干查询头共享一组 K/V，目的都是减少缓存和带宽；具体收益取决于模型结构与实现。缓存大小随层数、KV 头数、上下文、批大小和并发增长，是长上下文/高并发的主要显存成本之一。

前缀复用（prefix cache）只在“相同模型、相同前缀 token、相同 KV 配置”等条件成立时有效；它不是业务长期记忆，也不能跨模型/跨版本直接复用。请求结束通常释放缓存；多轮对话要重新发送或保存必要历史，不能假设服务端替你永久记住。缓存命中率是性能指标，不是事实正确性或权限的证明。

##### AI06 · 2.6 量化与批处理

- **权重量化**：用更低比特存权重，降显存/带宽；
- **激活/KV 量化**：进一步省资源，但更易影响精度；
- **批处理**：把多请求一起算，提高吞吐，但可能增加单请求延迟/显存；
- **投机解码**：小模型草稿 + 大模型验证，可能加速，但依赖实现/负载。

量化效果取决于方法、硬件、模型和任务；不能只看“4bit”标签承诺质量。

最小形状账：70 亿参数若理想地按 4 bit 存权重，权重本体约 `7×10^9×4/8=3.5 GB`；再加量化元数据、KV cache、激活和运行时缓冲，总显存会更高。质量边界可用固定题观察：量化前 100 题答对 86 题，量化后答对 83 题，下降 3 个百分点；是否可接受要按业务阈值，而不是看权重变小就判定无损。批处理同样可能提高吞吐却恶化单请求 P95，第 3.3 节用数字说明。

#### AI06 · 3. 原理讲解与推导

##### AI06 · 3.1 为什么首 token 慢、后续快

prefill 要处理整段输入并建立缓存；decode 每步只处理一个 token（加缓存），单步计算小，但串行、受内存带宽和采样开销影响。长输入 TTFT 高，长输出总时长高。

##### AI06 · 3.2 为什么温度不修复事实

温度只改变分布形状/采样随机性；它不改变客观事实，也不保证提升事实性，但会改变本次生成的答案，可能让原本“碰巧答对”的采样变成答错，反之亦然。如果模型对错误答案给高概率，降低温度只会更稳定地重复错误；事实要靠检索、工具、校验和评测。

##### AI06 · 3.3 吞吐 vs 延迟

批处理提高 GPU 利用率/吞吐，但请求要排队，单请求延迟可能变差。SLO 要分别定义 TTFT、TPOT、P95/P99，而不是只看平均吞吐。

用两组示意测量：批大小 1 时吞吐 20 请求/秒、P95 首 token 1.2 秒；批大小 4 时吞吐 60 请求/秒、P95 首 token 2.8 秒。吞吐变成 3 倍，但 P95 恶化 1.6 秒。若业务 SLO 是 P95≤2 秒，这组配置不能采用；可减小批大小、限制排队或扩容。数字只用于说明取舍，真实结果必须在相同负载下测量。

##### AI06 · 增大批次为何能提高吞吐却拖慢首字

若服务器多等 30 毫秒凑齐一批，再共同执行预填充，就有机会提高设备利用率。先到的请求却额外等待了 30 毫秒。分别量排队、首 token 延迟和后续 token 间隔，才看得出收益给了谁。输出每秒 token 数也要注明是整批还是单请求。

**估算 KV 缓存，而非只数参数。** 每层须为历史 token 保存键和值。设批量 B、已缓存长度 T、层数 L、每层 KV 头数 H、每头维度 d，每个数占 b 字节，在各序列等长、各层保留完整历史的假设下，缓存约为 2 × B × T × L × H × d × b 字节。前面的 2 表示 K 与 V 两份。使用分组查询注意力时，代入 KV 头数，查询头数可以更大。

取 B=1、T=4096、L=32、H=8、d=128、b=2，结果是 536870912 字节，即 512 MiB。把批量增到 4，缓存约为 2 GiB，模型权重本身可以共享。缓存复用了旧 token 的 K/V，生成新 token 时仍要读取历史来计算注意力；因此节省重复计算的同时，也引入随上下文增长的内存和带宽成本。分页、滑动窗口、量化与填充策略会改变实际占用，估算不含权重、临时激活和分配器开销。

#### AI06 · 4. 示例与逐步走查

```python
# runnable
import math

def softmax_with_temperature(logits, temperature=1.0):
    if temperature <= 0:
        raise ValueError("temperature 必须大于 0")
    scaled = [value / temperature for value in logits]
    maximum = max(scaled)
    exps = [math.exp(value - maximum) for value in scaled]
    total = sum(exps)
    return [value / total for value in exps]

def top_p(probabilities, threshold):
    if not 0 < threshold <= 1:
        raise ValueError("top-p 必须在 (0,1]")
    order = sorted(range(len(probabilities)), key=probabilities.__getitem__, reverse=True)
    kept, cumulative = [], 0.0
    for index in order:
        kept.append(index)
        cumulative += probabilities[index]
        if cumulative >= threshold:
            break
    total = sum(probabilities[index] for index in kept)
    result = [0.0] * len(probabilities)
    for index in kept:
        result[index] = probabilities[index] / total
    return result

logits = [2.0, 1.0, 0.0]
probabilities = softmax_with_temperature(logits)
print("输入:", {"logits": logits, "top_p": 0.9})
for temperature in (0.5, 1.0, 2.0):
    print("中间结果:", {"temperature": temperature, "probabilities": softmax_with_temperature(logits, temperature)})
truncated = top_p(probabilities, 0.9)
kv_mib = 2 * 32 * 8 * 128 * 4096 * 1 * 2 / (1024 ** 2)
print("输出:", {"top_p_result": truncated, "kv_cache_MiB": kv_mib,
                "latency_ms": {"TTFT": 800, "TPOT": 40, "total_20_tokens": 800 + 19 * 40}})
assert abs(sum(truncated) - 1) < 1e-12
assert truncated[2] == 0
assert abs(truncated[0] - 0.7310585786300049) < 1e-12
assert kv_mib == 512
```

逐步解释：

1. logits 先除温度；
2. 减最大值只为数值稳定；
3. exp/归一化得概率；
4. 温度低→分布尖；温度高→分布平；
5. top-p 保留累计达到 0.9 的最小集合，前两项累计约 0.910，所以去掉第三项并重新归一化；
6. 采样还要随机数；本块不采样，因此结果确定，可重复核对。

#### AI06 · 5. 练习

##### AI06 · 练习一：跟写

对 logits `[2,1,0]` 计算 temperature=0.5/1/2 的分布，比较熵/最大值。完成标准：最大概率约 0.867/0.665/0.506，熵约 0.441/0.832/1.020；温度越高熵越大，三者概率和均为 1。

##### AI06 · 练习二：改造

实现 top-p：按概率降序累加，保留累计达到 p 的最小集合，重新归一化；说明 p=1 与不截断的关系。完成标准：对 `[2,1,0]`、温度 1、p=0.9，结果约为 `[0.731,0.269,0]`；p=1 保留全部候选，概率不变。

##### AI06 · 练习三：独立

为流式问答定义 TTFT、TPOT、P95 三个指标；给出一个“批处理提高吞吐但恶化 P95”的场景和取舍。完成标准：TTFT 从请求发出到首 token，TPOT 为输出阶段平均每 token 时间；P95 按延迟升序取第 95 百分位附近，不能用平均值代替。

#### AI06 · 6. 验收与自测

**行为验收：** 能解释 logits/softmax/温度/截断；能区分 prefill/decode；能估算 KV cache 随上下文/并发的增长方向。

**原理验收：** 能说明温度为什么不修复事实；能解释量化/批处理的收益与风险；能定义 TTFT/TPOT。

**操作：** 对 `[2,1,0]` 运行温度与 top-p，再代入 KV 公式和 20 token 延迟账。**预期：** top-p=0.9 去掉第三项，缓存为 512 MiB，示意 TTFT/TPOT/总时长为 800/40/1560 ms（首 token 已含在 TTFT，decode 只算其余 19 个间隔）。**证据：** 保存概率、保留候选索引、缓存分项和延迟分项；不能把缓存命中或低温度当作事实正确证明。

##### AI06 · 6.1 先预测，再查看解释

temperature 从 1 调到 0.1，幻觉会消失吗？

<details>
<summary>完成预测后查看解释</summary>

不会必然消失。温度降低减少采样随机性，让高概率 token 更稳定；如果模型本身对错误内容给高概率，低温度只会更稳定地输出错误。幻觉要靠证据、工具、校验和评测治理。

</details>

#### AI06 · 7. 面试问答与参考回答

**问：temperature、top-k、top-p 的区别？**

温度缩放整个分布；top-k 固定保留前 k 个；top-p 按累计概率保留动态集合。它们都改变采样候选/形状，不改变模型事实能力。

**问：prefill 和 decode 有什么区别？**

prefill 并行处理输入、建立 KV cache，决定首 token 延迟；decode 逐步生成、复用缓存，决定每 token 时间。两者成本随输入/输出长度变化。

**问：KV cache 为什么省时间又费显存？**

它复用历史 K/V，避免每步重算旧 token；但缓存随层数、上下文、并发增长，长上下文/高并发会吃显存。

#### AI06 · 8. 本章小结与参考

##### AI06 · 8.1 一页知识地图

**本章主问题：** 同一模型同一提示，为什么有时稳定有时发散，首 token 又为什么明显更慢？

**一条主线：**

```text
prompt → prefill 并行计算并建 KV cache → 逐 token decode → logits/温度/截断采样 → 流式输出
```

**三个关键词：** 采样、prefill/decode、KV cache——采样决定这一步选哪个 token，prefill/decode 把延迟分成两段，KV cache 用显存换掉重复计算。

**最容易错：**

- 以为调低 temperature 或设 0 就能消除幻觉、保证跨环境复现；
- 把 top-k 和 top-p 混为一谈：固定个数 vs 累计概率的动态集合；
- 把 KV cache 当服务端永久记忆，多轮对话不重发必要历史；
- 只看平均吞吐，不分别定义 TTFT、TPOT 和 P95/P99。

**与前后章：** 上一章产出训练好的参数，本章回答固定参数下每次生成怎样发生、成本落在哪；下一章处理结果不可靠，把证据从参数搬到上下文。

**学完应能：**

- 从 logits 算出不同温度下的分布，说明分布怎样变尖、变平；
- 实现 top-p 截断，说明 p=1 与不截断的关系；
- 区分 prefill 与 decode，解释首 token 慢、后续 token 快；
- 估算 KV cache 随层数/上下文/并发的增长，并为流式问答定 TTFT、TPOT。

##### AI06 · 8.2 参考与后续学习

参考：[The Curious Case of Neural Text Degeneration](https://arxiv.org/abs/1904.09751)、[Fast Inference from Transformers via Speculative Decoding](https://arxiv.org/abs/2211.17192)、[vLLM/PagedAttention](https://arxiv.org/abs/2309.06180)。

<!-- lesson-end -->

<!-- /course-supplement -->

## 15. 实战交付

完成清单：

1. **跑通**字符级小 GPT，loss < 1.5
2. **可视化** loss 曲线（matplotlib / wandb）
3. **生成 500 字莎翁腔**
4. **加 dropout** 看过拟合改善
5. **换 RoPE**，对比效果
6. **写 5000 字博客**：《我从零实现了一个 GPT》
   - 结构：动机 → Transformer 拆解 → 关键代码截图 → loss 曲线 → 生成样例 → 踩过的坑 → 我学到了什么
   - 发布到 GitHub Pages / 掘金 / 知乎

---

<!-- course-supplement: 15. 实战交付 -->
### 本节原理 15

**交付如何证明理解了完整过程**

提交一个可复现小模型，保留输入 ID、某层形状、一次 mask 输出、损失与一小段生成。改未来位置 token，前面位置的输出应在同条件下保持一致；这是因果屏蔽的一项直接反例检验。
<!-- /course-supplement -->

## 16. 练习

1. **数据替换**：用《红楼梦》训中文小 GPT
2. **加 SFT**：手工编 100 对"指令-回答"，让模型听话
3. **加 LoRA**：只训低秩矩阵，省 10× 显存
4. **加 KV Cache**：让 generate 速度翻倍
5. **跑 Karpathy 的 GPT-2 复现**：扩到 124M 参数

---

## 17. Checklist

- [ ] PyTorch 五件套熟练
- [ ] 能口述 Q/K/V/softmax/causal mask
- [ ] 多头、残差、LayerNorm、FFN 全写过
- [ ] 绝对位置 + RoPE 都试过
- [ ] tinyshakespeare loss < 1.5
- [ ] 生成莎翁腔输出
- [ ] 至少 4 种解码策略实验过
- [ ] nanoGPT 阅读 + 注释
- [ ] LLMs-from-scratch 至少跑完前 5 章
- [ ] 推理优化 5 个名词能解释
- [ ] 5000 字博客发布

---

## 18. 第 07 章总结

到这里，你已经：

- **W01** 知道 LLM 是什么、市场上有什么、怎么调 API
- **W02** 能用 prompt 精确控制模型
- **W03** 让模型动手做事（Tool Use）
- **W04** 给模型外接知识库（RAG）
- **W05** 能科学地评测 LLM 应用
- **W06** 从零实现了 Transformer，建立了终极心智模型

下一章 **08 Agent 系统** 将把这一切组合起来：让 LLM **自己规划、自己用工具、自己反思** —— 而你已经站在了最坚实的基础上。
