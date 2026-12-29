# 59 从零实现 GPT 与 Transformer 原理

> 模型、检索与评测　·　深入　·　本课焦点：验证注意力看不到未来　·　首轮约 3 小时，精读约 7 小时

## 引子 · GPT 看着无所不能，核心动作其实只有一个

你跟 ChatGPT 或 Claude 聊天，它能写代码、改病句、做推理，感觉像一个住在电脑里的全能大脑。但拆开最底层，GPT 每一次前向计算**只做一件事**：给它一串已经出现的 token，它吐出下一个位置可能是词表里每个 token 的概率分布（比如 `"VPN"` 0.4、`"报销"` 0.3、`" 超时"` 0.1……），然后选其中一个接在末尾，再算下一个。

听起来简单得让人失望？真正神奇的是：**这么简单的“猜下一个字”任务，只要模型足够深、参数足够多、训练数据足够丰富，就会涌现出理解和推理能力。** 而你要理解它，不需要先啃一学期高等数学——只需要像拼积木一样追问：每一层积木是因为上一层的什么“不够用”而被加上去的？

这节课我们就沿着这条“不够用”的链条走：模型只认数字所以要有 Tokenizer → 数字本身没有语义所以要有 Embedding → 单个词的向量不懂上下文所以要有 Self-Attention → 词与词匹配深一层不够细所以拆成 Multi-Head → 注意力不懂先后顺序所以加位置编码 → 十几层网络叠起来容易训崩所以要残差、LayerNorm 和 FFN → 最后串成完整 GPT，用纯 Python 亲手跑一次**损失真实下降的训练**和**自回归生成**。所有核心算法块都不依赖 GPU 和第三方库，你在本机就能直接跑通验证。

**学到什么程度**　能跟踪注意力张量的形状、因果遮罩和训练标签。高性能算子实现按目标岗位选读。

## 第 1 步 · 先 10 分钟搞懂神经网络到底在干什么

抛开所有黑话，神经网络就是一台**拥有大量旋钮（参数，也叫权重）的复杂函数**：

- **输入**进来，先经过一层“加权求和 + 加偏置”，再过一个**非线性函数**（比如 ReLU：负数变 0，正数原样保留；或者 GELU），得到中间结果，再喂给下一层。为什么要非线性？因为如果层与层之间只做加权和（`y = W2*(W1*x) = (W2*W1)*x`），乘到最后还是一次矩阵乘法，叠 100 层也只等价于 1 层线性变换，永远学不会“拐弯”的规律。
- 怎么知道现在旋钮拧得好不好？用一个**损失函数（Loss）**把“模型预测”和“标准答案”之间的差距压成**一个数字**：差距越大损失越大，完全猜中损失接近 0。
- 怎么调这几亿个旋钮让损失变小？靠**梯度（Gradient）**：对每个参数问一句“如果把当前参数稍微调大一点点，损失会变大还是变小、变化多快？”梯度就是那个变化率方向。**反向传播（Backpropagation）**就是利用微积分的链式法则，从最后一层的损失开始，把“责任”高效地分摊回每一层的每个参数——不用为几亿参数逐个做数值试验，一次前向加一次反向就把所有梯度算出来了。
- **优化器**（最基础的 SGD，主流的 AdamW）拿到梯度后，朝**梯度的反方向**把参数挪一小步：`参数 = 参数 - 学习率 × 梯度`（学习率太大一步迈过头来回震荡，太小走得慢）。这个循环跑成千上万次，就是“训练”。

PyTorch 在这件事里的角色，就是帮你把这三件苦力活自动化：用 `torch.Tensor` 装多维数组并用底层 C++/CUDA 加速矩阵运算；你只管写前向计算，`loss.backward()` 自动用链式法则把所有参数的梯度存进 `.grad`；`torch.optim.AdamW(model.parameters(), lr=...)` 负责按梯度更新参数并维护动量。本课仓库虚拟环境未强制安装 torch（CPU 训练也慢），下面我们把所有核心机制用**纯 Python 列表**手写一遍——没有框架遮蔽，你反而看得最清楚。

## 第 2 步 · Tokenizer 怎样把文本变成编号

上一课是三个分数对应三个选项。现在把选项换成整个词表里的候选 token，每个位置都要为“下一个 token 是谁”给出一排分数。读到代码时跟住两件事，输入编号怎样变成一排数，预测时又怎样把分数变成概率。

神经网络的输入只能是数字向量。第一步自然是把文字变成一串整数编号（token id）。怎么切？最直接的两种想法都有硬伤：

- **按词切（word-level）**：英文按空格分，遇到没见过的生词（或中文/代码变量名）只能标成 `<unk>`（未知词），词表动辄几十万，越涨越大。
- **按单个字符/字节切（char-level / byte-level）**：词表极小（256 个基础字节 + 少量特殊符号就永远不会遇到未知字！），但序列变得超长——一篇 1000 字的文档要切成 3000–5000 个字符，上下文窗口和计算量成倍增加，模型还得自己费劲把偏旁部首拼成词。

主流的折中方案叫 **BPE（Byte Pair Encoding，字节对编码）**，核心思想一句话就能说清：**从最小的单位（字符或字节）开始，把语料里出现频率最高的相邻对反复合并成新词，直到词表大小达到目标（比如 5 万或 20 万）为止。**

来亲手跑一遍这个合并过程，15 行纯 Python 就能实现：

```python
from collections import Counter

# 假设初始语料里 4 个词出现频次不同，每个词已经拆成单字符列表
# 用贴近英文 BPE 的例子：train 系词频繁出现，t/r/a/i/n 逐步合成
corpus = ["train"] * 6 + ["trains"] * 4 + ["trainee"] * 2 + ["rain"] * 1

def to_vocab(texts):
    return {tuple(t): n for t, n in ((w, c) for w, c in Counter(texts).items())}

vocab_counts = Counter()
for w in ["train"] * 6 + ["trains"] * 4 + ["trainee"] * 2 + ["rain"]:
    vocab_counts[tuple(w)] += 1

for step in range(4):
    # 统计所有相邻字符对的加权频次
    pairs = Counter()
    for word, freq in vocab_counts.items():
        for a, b in zip(word, word[1:]):
            pairs[(a, b)] += freq
    best_pair, count = pairs.most_common(1)[0]
    # 把语料里所有 best_pair 相邻处合并
    merged_vocab = Counter()
    for word, freq in vocab_counts.items():
        out = []
        i = 0
        while i < len(word):
            if i < len(word) - 1 and (word[i], word[i+1]) == best_pair:
                out.append(word[i] + word[i+1])
                i += 2
            else:
                out.append(word[i])
                i += 1
        merged_vocab[tuple(out)] += freq
    vocab_counts = merged_vocab
    print(f"第 {step+1} 轮合并 {best_pair}（出现 {count} 次）→ 当前分词：", list(vocab_counts.keys())[:3])
```

看懂这个过程，你就能明白工业界 tokenizer（GPT 系列用的 tiktoken、开源用的 HuggingFace `tokenizers`）的几个重要事实：

- 常见词（如 `" the"`、`"function"`）被合并成**1 个 token**，罕见词或拼错词会被拆成几个子词碎片——所以**永远不会 OOV（词表外未知词）**，遇到中文生僻字或 emoji 也能用字节级 BPE 兜底拆成字节。
- **token ≠ 字数，也 ≠ 英文单词数**：中文常见字有的 1 个字 1 个 token（好的现代模型词表大甚至 1 个词 1 token），生僻汉字可能被拆成 2–3 个 token；英文单词平均约 1.3 个 token；代码里的空格缩进和换行符也会占 token。**API 计费（按输入/输出 token 收费）和上下文长度限制（如 128K tokens）算的都是 token 数，不是字符数**——所以生产里估算上下文预算要用对应模型的 tokenizer（`tiktoken` / `transformers.AutoTokenizer`）实测，不要拿 `len(text)` 直接当 token 数。

## 第 3 步 · 整数编号只是门牌号，Embedding 才给词一张“意义坐标”

假设 tokenizer 把 `"猫"` 编成 1024，`"狗"` 编成 5873，`"微积分"` 编成 42。这几个整数本身没有任何大小含义：`1024 < 5873` 不代表猫比狗小，相减更没有意义，直接拿整数喂进神经网络会让模型误以为编号大小有关系。

所以第一层网络是一个 **Embedding 层**——它的本质就是一张**可以训练的二维查找表**（形状是 `[词表大小, 维度 d_model]`，比如 `[50000, 768]`）：

- 输入整数 `1024`，就去第 1024 行取出那 768 个浮点数作为 `"猫"` 的初始向量；
- 输出头的反向操作正好相反：最后模型内部向量要变成“词表里每个候选 token 的得分”，用一个形状为 `[d_model, 词表大小]` 的线性矩阵一乘，就得到每个 token 的原始分数（**logits**，未归一化的分数）。很多 GPT 实现会让输出矩阵直接复用 Embedding 矩阵的转置（叫**权重绑定 tied embeddings**），既省参数又让“意思相近的词向量方向接近”这一性质首尾呼应。

`nn.Embedding(vocab_size, d_model)` 在 PyTorch 里做的是一个非常高效的查表操作（本质和列表 `table[token_id]` 一模一样，只是能把梯度传回表里对应的行去更新向量）。训练开始时这张表里的数字是**纯随机初始化**的——“猫”和“狗”一开始的向量一点都不接近；经过海量文本训练，经常出现在相似上下文里的词被梯度推着靠近， Embedding 空间里方向才慢慢有了“语义相近”的几何含义（第 56 课的向量检索模型也是这么训出来的）。

## 第 4 步 · 一句话里“它”指谁？—— Self-Attention 与 Q/K/V

有了 Embedding，句子 `"小明把书放进书包，因为它太重了"` 按字粒度就变成了 15 个向量排成一行。但这些向量此刻还是**各管各的**——每个向量只包含“这个词本身”的意思，并不知道上下文。

问题来了：“**它**”指的是“书”还是“书包”？要回答这个问题，第 12 个位置（`它`）必须**去读取前面其他位置的信息**，把相关的上下文融合进自己的向量里。Self-Attention（自注意力）干的就是这件事：**让每个位置都能按相关程度，从句子里的其他位置“取信息”。**

为了让“取信息”变得可训练，Transformer 给每个输入向量 `x` 配了三副不同的线性投影矩阵（`W_Q`、`W_K`、`W_V`），把同一个 `x` 投影成三个不同角色的向量：

- **Query（查询，`q = x @ W_Q`）**：**我在找什么？** 比如位置“它”的 Query 像是在喊：“我在找前面有没有一个名词、是一个物体。”
- **Key（键，`k = x @ W_K`）**：**我身上贴着什么标签、适合被谁找到？** “书”的 Key 像是写着：“我是一个可数的具体物体名词。”
- **Value（值，`v = x @ W_V`）**：**如果你决定关注我，我真正交给你什么信息内容？**

这三个角色拆开是关键设计：如果只用向量本身既当匹配标签又当传递内容，那“用来判断匹配的特征”和“拿来更新表示的特征”就捆死了；拆成 Q/K/V 三个投影矩阵后，模型可以通过训练分别学出“怎么匹配”和“匹配上之后传什么”。

算出每个位置的 Q、K、V 后，对一句话里的 `n` 个位置做注意力只有三步：

1. **算匹配分（打分矩阵）**：把每个位置的 Q 和所有位置的 K 做点积 `Q @ K^T`，得到一个 `n × n` 的矩阵：第 i 行第 j 列的分数代表“位置 i 觉得位置 j 跟自己有多相关”。
2. **缩放 + softmax 归一成权重**：把分数除以 `√d_k`（`d_k` 是每个头的 Key 向量维度），然后按行做 softmax（`exp(s) / Σexp(s)`），让每一行变成**总和为 1 的百分比权重**。
3. **按权重对 V 加权求和**：第 i 个位置的新表示 = `Σ (第 i 行权重_j × 位置 j 的 Value 向量)`。也就是谁权重高，谁的内容就更多地流进了位置 i。

**为什么一定要除以 `√d_k`？** 这是个非常容易被略过但极其关键的细节。假设 Q 和 K 的每个分量都是均值 0、方差 1 的独立随机数，那么它们的点积是 `d_k` 个乘积相加——**点积的方差会随维度线性增大到 `d_k`，标准差变成 `√d_k`**！比如 `d_k=64` 时点积标准差约 8，`d_k=1024` 时标准差约 32。而 softmax 的指数函数 `exp(x)` 对大的正数特别敏感：如果输入分数在 `-40 到 +40` 之间，最大那一项的 `exp(40)` 会把其他项的权重压得几乎为 0（接近 one-hot 分布），softmax 输出对输入的导数趋近于 0——**梯度消失**，权重矩阵训不动了！除以 `√d_k` 恰好把点积的方差重新拉回 1 附近，让 softmax 落在梯度比较灵敏的温和区间。

下面这段纯 Python 代码用 3 个 token、2 维向量亲手把这三步算出来（你可以逐行对照手算）：

```python
import math

# 3 个位置（token0, token1, token2），每个向量 2 维（方便手算）
X = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
# 简单起见令 Q = X、K = X、V = 下面的内容矩阵（实际中是 X 乘三个不同的可训练矩阵）
V = [[10.0, 0.0], [0.0, 10.0], [5.0, 5.0]]
d_k = 2

def softmax(row):
    m = max(row)                            # 减去最大值防 exp 溢出，softmax 数学结果不变
    exps = [math.exp(x - m) for x in row]
    s = sum(exps)
    return [e / s for e in exps]

n = len(X)
attn_weights = []
out = []
for i in range(n):
    raw_scores = [sum(a * b for a, b in zip(X[i], X[j])) / math.sqrt(d_k) for j in range(n)]
    w = softmax(raw_scores)
    attn_weights.append(w)
    # 用权重 w 对三行 V 做加权求和
    combined = [sum(w[j] * V[j][dim] for j in range(n)) for dim in range(len(V[0]))]
    out.append([round(x, 3) for x in combined])

for i, w in enumerate(attn_weights):
    print(f"位置 {i} 对三个位置的注意力权重：{[round(x, 3) for x in w]}，行和 = {sum(w):.3f}")
print("注意力加权汇总后的三个位置新向量：", out)
```

注意输出的新向量形状和输入一样是 `3 × 2`——Self-Attention 是**位置数不变、每个位置的内容被上下文更新**的操作。

## 第 5 步 · GPT 不能偷看未来 + 词序也很重要——因果掩码与位置编码

### 训练想并行算，但第 i 个位置绝不能看到答案

生成文本时是一个字一个字往外蹦的（写完 `今天` 才猜 `天气`）。训练时如果我们也像 RNN 那样一个字一个字串行喂，GPU 几千个核心只能干瞪眼，速度慢得没法训。所以训练时我们会**把整句话一次性并行喂进模型**。

可是一旦并行喂进去就出问题了：第 1 个位置的 Query 去打分时，它的 `K` 列表里已经包含了第 2、第 3 个位置的向量——如果第 1 个位置的训练目标是“预测第 2 个词”，而它直接通过注意力看到了第 2 个词的向量，那不就等于**考试抄答案**吗？训练时损失会低得离谱，真到推理时（后面没词可抄）立刻傻眼。

**Causal Mask（因果掩码 / 下三角掩码）** 就是用来堵这个漏洞的。它的做法不是把未来列删掉（删掉矩阵形状就对不齐了，没法并行算），而是：**在 softmax 之前，把所有“列号 j > 行号 i”（未来位置）的分数直接改成负无穷 `-inf`（代码里通常写 `-1e9` 这种极大负数）**。

为什么必须是 `-inf` 而不能改成 `0`？因为下一步要做 softmax：`exp(-inf) = 0`（或 `exp(-1e9) = 0`），所以未来位置分到的注意力权重**精确等于 0**，权重总和依然是 1；但如果你把分数改成 `0`，`exp(0) = 1`——未来位置照样分到正权重，照样偷看到未来信息！

亲手运行这段代码，看掩码前后的矩阵变化：

```python
import math

tokens = ["A", "B", "C"]
# 假设 3 个位置两两点积算出的原始分数矩阵（行=正在预测的位置，列=能读取的位置）
scores = [
    [2.0, 1.5, 0.5],
    [0.3, 1.8, 2.2],
    [1.1, 0.4, 1.9],
]

def softmax(row):
    m = max(row)
    exps = [math.exp(x - m) for x in row]
    s = sum(exps)
    return [e / s for e in exps]

masked_weights = []
for i in range(len(tokens)):
    # 只允许看 j <= i 的列，j > i 的设为负无穷
    row = [scores[i][j] if j <= i else float("-inf") for j in range(len(tokens))]
    masked_weights.append(softmax(row))
    allowed = tokens[:i + 1]                  # 第 0 行只能看 A，第 1 行能看 A,B，第 2 行能看 A,B,C
    print(f"位置 {i}（{tokens[i]}）允许看到的列：{''.join(allowed)}，softmax 权重：{[round(w, 3) for w in masked_weights[-1]]}")

# 对比：错误地把分数改成 0
wrong = []
for i in range(len(tokens)):
    row = [scores[i][j] if j <= i else 0.0 for j in range(len(tokens))]
    wrong.append(softmax(row))
print("错误地把未来分数设为 0 后，第 0 行分给 B、C 的权重：", [round(w, 3) for w in wrong[0][1:]], "（不为 0，未来泄漏了！）")
```

### 案例推演 · 先自己预测结果，再看演示

把行当作正在预测的位置，列当作能读取的位置。三行允许看到的列依次为 A、AB、ABC。对禁止的格子，在 softmax 前把分数设为负无穷，取指数后它们才变成零。若只把分数改成 0，指数仍是 1，未来信息就会漏进来。

### 注意力本身是个“脸盲”——必须注入位置编码

现在注意力算完了，可仔细想一想：如果把输入句子的 token 顺序打乱（比如把 `"狗 咬 人"` 换成 `"人 咬 狗"`），由于自注意力的点积和加权求和只看集合里有哪些向量，**它不区分谁排第 1 谁排第 2**——对模型来说输入只是一个被打乱的集合（数学上叫**置换等变/不变性**：把输入打乱，输出也只是对应位置跟着打乱，模型本身没有“先后顺序”的概念）。

但语言顺序当然重要！“人咬狗”和“狗咬人”完全不是一回事。所以要额外给每个位置的向量加上**位置信息（Position Embedding / Encoding）**：

- **正弦位置编码（原版 Transformer 方案）**：不给每个位置单独学一个向量，而是用一组不同频率的 `sin` 和 `cos` 函数，按位置编号 `pos` 直接算出一串固定的位置向量加到词向量上。不同位置得到一串像“条形码”一样独一无二、且相邻位置距离有规律的位置编码；模型还能通过相对偏移学到“距离我 3 个位置”的相对关系。
- **可学习位置 Embedding（GPT-2 方案）**：像词 Embedding 一样建一张 `[最大上下文长度, d_model]` 的位置表，第 `pos` 个位置直接查表加进去。简单直接，但训练时没见过超长位置的话外推受限。
- **RoPE（旋转位置编码，现代 Llama/Qwen 等主流开源模型常用）**：不直接把位置向量“加”到词向量上，而是把 Q 和 K 向量看成二维平面上的箭头，**按位置 `pos` 把它们旋转 `pos × θ` 角度**。神奇之处在于：两个箭头旋转后再做点积，点积结果只取决于它们的**相对距离差 `(m - n)`** 而不是绝对位置——模型天然学到相对位置关系，长上下文外推能力也更好（现代模型还有 YaRN 等扩展手段把训练 8K 的上下文拉长到 128K）。这里理解到“RoPE 通过旋转角度把相对距离编码进 Q/K 点积”就够了。

### 原理精讲 · Embedding 与注意力：信息如何流动

Embedding 矩阵是一个形状为 `[词表大小, 隐藏维度 d_model]` 的二维数组。输入 token ID `i` 就是取矩阵第 `i` 行得到一个向量——**Embedding 层本质上是一次可训练的查表（Look-up Table）**。语义相近的 token 在训练后向量方向可能相近，但这不是保证数学对称的公理，最终表现由下游任务训练目标塑造。

#### Self-Attention：每个位置按相关性汇聚上下文

对序列中每个位置的输入向量 `x`，模型学出三组线性投影矩阵 `W_Q, W_K, W_V`，算出：
- Query（查询）`Q = X W_Q`：我在找什么信息？
- Key（键）`K = X W_K`：我能提供什么标签供别人检索？
- Value（值）`V = X W_V`：如果你关注我，我实际贡献给你的内容向量是什么？

注意力公式：
`Attention(Q, K, V) = softmax((Q K^T) / √d_k + Mask) V`

拆开三个设计，每一步都有明确原因：

1. **先算一行匹配分数**。取问题向量 `q = [1,0]`，两个键 `k₁ = [1,0]`、`k₂ = [2,2]`。逐项相乘再求和，得到 1 和 2。第一个键方向更接近，第二个却得分更高，因为 `q·k = ‖q‖‖k‖cosθ`，模长也会改变结果。
2. **把分数变成权重**。这里键的维度是 2，两项除以 √2 后约为 0.707 和 1.414。取指数再除以总和，权重约为 0.33 和 0.67。假如对应的值向量是 `[3,0]` 和 `[0,3]`，这个头输出的加权和约为 `[0.99,2.01]`。键决定怎样分配权重，真正被混合的是值向量。

   为什么要除以 `√d_k`？在各分量近似独立、均值为零、方差为 1 的简化假设下，一个乘积项的方差为 1，累加 d_k 项后方差约为 d_k，标准差就变成 √d_k。除掉这个量可以减少维度增长导致的分数过度分散。否则 softmax 更容易把概率集中在一项上，其他位置得到的梯度就很小。
3. **因果掩码（Causal Mask）**：GPT 类自回归模型只能看当前位置及之前的位置，未来位置的分数在 softmax 前加上 `-∞`（数值上用极小负数如 `-1e9`），softmax 后权重为 0。这保证训练时可以并行计算整个序列每个位置的预测，而不会偷看答案里的下一个词。

#### 多头注意力、FFN 与位置编码

- **多头注意力（Multi-Head Attention）**：把 `d_model` 维拆成 `h` 个头（或采用 GQA：多个 Query 头共享一组 Key/Value 头），各自在不同子空间学注意力模式（有的关注指代、有的关注句法、有的关注格式括号配对），最后拼接投影。GQA/MQA 的价值主要在**减少 KV Cache 占用**。
- **前馈网络 FFN** 对每个位置分别应用同一组参数。普通双层写法是 `W₂ · 激活(W₁x + b₁) + b₂`。第一层把当前位置映射到中间特征，非线性激活后第二层再映回原维度。若去掉激活，两次线性变换加偏置仍可合成一次仿射变换。跨位置的信息交换由前面的注意力完成。
- **残差连接与归一化**。以 Pre-LN 为例，输出为 `x + Sublayer(LN(x))`。如果子层暂时输出零，原输入仍能沿加法路径传下去。求导时也会有一条恒等路径，这有助于优化深层网络，仍需控制学习率和数值稳定性。
- **旋转位置编码 RoPE**。先想二维平面。把位置 m 的查询旋转 mθ，把位置 n 的键旋转 nθ。两者一起平移一个位置，就都多转 θ，相对夹角保持不变。因而点积中的位置因素取决于相对位移，内容向量仍决定基础匹配程度。实际实现把向量分成多对分量，用不同频率重复这个操作。

## 第 6 步 · 一组 Q/K/V 只能盯一种关系——Multi-Head Attention

单头注意力算一次加权平均，只能学出一种“关注模式”。可一句话里同时存在好几种关系需要抓：

- 指代关系：代词“它”该盯着前面的哪个名词？
- 局部语法搭配：形容词该修饰它前面的哪个名词（如“红色的车”）？
- 句法边界与长程依赖：句首的主语和句尾的动词怎么呼应？标点符号在哪里断开？

**Multi-Head Attention（多头注意力）** 的思路是：**与其把 d_model（比如 768 维）的一大组 Q/K/V 混在一起只能算一种模式，不如把它切成 `h` 份（比如切成 12 个头，每个头 `d_k = 64` 维），每个头独立用自己的小投影矩阵算一遍注意力，最后把 12 个头的输出首尾拼接（concat）回 768 维，再乘一个输出投影矩阵 `W_O` 融合一下。**

为什么要切维度而不是把每个头都做成 768 维？**为了控制总计算量不变。** 12 个头各算 64 维的点积，总计算量 `12 × (n×n×64) = n²×768`，跟单头 768 维几乎一样；但你同时得到了 12 套不同的子空间特征表达。训练之后，不同的头会自然分工——有的头高权重连向指代对象，有的头连向最近的标点，有的头连向句首主语。

下面这段代码演示“切成 2 个头 → 各自独立算注意力 → 拼接回原维度”的维度流转：

```python
import math
# 假设 d_model = 4，切成 num_heads = 2 个头，每头 d_k = 2
tokens_vec = [
    [1.0, 0.0, 0.2, 0.1],   # token 0
    [0.0, 1.0, 0.9, 0.1],   # token 1
    [1.0, 1.0, 0.1, 0.8],   # token 2
]
d_model = 4
num_heads = 2
d_k = d_model // num_heads

def softmax(row):
    m = max(row)
    exps = [math.exp(x - m) for x in row]
    return [e / sum(exps) for e in exps]

# 演示：第 0 个头的 V 只取每个 token 的前 2 维，第 1 个头的 V 只取后 2 维
head_outputs = []
for h in range(num_heads):
    start, end = h * d_k, (h + 1) * d_k
    sub = [t[start:end] for t in tokens_vec]         # 切出这个头负责的子空间
    h_out = []
    for i in range(len(sub)):
        scores = [sum(a * b for a, b in zip(sub[i], sub[j])) / (d_k ** 0.5) for j in range(len(sub))]
        w = softmax(scores)
        h_out.append([sum(w[j] * sub[j][d] for j in range(len(sub))) for d in range(d_k)])
    head_outputs.append(h_out)

# 把每个位置的 2 个头输出拼接回 d_model = 4 维（实际后面还会乘输出矩阵 W_O 混合）
merged = [[val for h in range(num_heads) for val in head_outputs[h][pos]] for pos in range(3)]
print("各头输出维度：", [len(head_outputs[0][0])] * num_heads, "→ 拼接后每个位置维度：", len(merged[0]))
```

## 第 7 步 · 叠 12 层网络不塌方的三件法宝——残差、LayerNorm、FFN

一个 GPT 模型通常不是一个注意力块，而是把同一种 **Transformer Block** 叠上 12 层、32 层甚至 80 层。真把简单函数一层层叠这么深，马上会遇到两个致命问题：

1. **信息被反复改写、原始信息丢了，梯度也难传回去**：如果每层都把输入彻底替换成 `Block(x)`，传到第 20 层时，第 1 层的原始词信息早就被冲淡了；反向传播时链式法则连乘 20 次导数（很多导数小于 1），传到最底层的梯度已经变成接近 0 的小数（梯度消失）。
2. **数值尺度越来越歪**：几十层加权求和下来，有些维度的数值变成几千几万，有些接近零，激活值分布每层都在漂移，训练极不稳定。

三件法宝专门治这两个病，它们在每个 Transformer Block 里的组装顺序（现代 LLM 常用 **Pre-LN**，即先做 LayerNorm 再进子层）长这样：

```text
输入 x
  ├──→ LayerNorm ──→ Multi-Head Attention ──→（＋）──→ LayerNorm ──→ FFN ──→（＋）──→ 输出
  │                                          ↑                                      ↑
  └────────────── 残差直连（x 原样加回来）──────┘       x1 ───── 残差直连 ──────────────┘
```

- **残差连接（Residual Connection，`y = x + Sublayer(LayerNorm(x))`）**：给信息修一条**高速公路直达车道**。子层（注意力或 FFN）不用承担“从零重构全部信息”的重担，只需要学一个“增量修正（残差）”加到原来的 `x` 上；学不到有用东西时令增量接近 0 就行（退化成恒等映射，层数加深也不会更差）。反向传播时梯度也可以顺着这条“加法直通车”几乎无损地传回浅层。
- **LayerNorm（层归一化）**：注意它跟 BatchNorm 的区别——BatchNorm 是跨 batch 样本归一化（batch 小就不稳，变长序列更麻烦），而 **LayerNorm 是在每一个 token 自己的向量维度内部**做归一化：算出这个 token 的 `d_model` 个数字的均值 μ 和方差 σ²，把每个数字变成 `(x - μ) / √(σ² + ε)`，再乘一个可学习的缩放 `γ` 加平移 `β`。这样每个 token 的特征分布始终被拉回稳定的均值 0、方差 1 区间，序列多长、batch 多大都不影响。LLaMA 等现代模型用更精简的 **RMSNorm**（只缩放均方根不减均值，少算一步更快）。
- **Feed Forward Network（FFN，前馈网络）**：注意力负责**在位置之间搬运信息**，FFN 负责**在每个位置内部加工信息**——它由两个线性变换加一个非线性激活组成，通常先把维度从 `d_model` 升到 4 倍（如 768 → 3072），过非线性激活（现代模型多用 SwiGLU/GeLU，门控激活还能让部分特征通道选择性打开），再降回 `d_model`。有研究认为模型记住的大量事实知识（“法国首都是哪里”“某种库怎么 import”）很大程度上就存在这些 FFN 权重里。

用 15 行纯 Python 实现 RMSNorm/LayerNorm + 残差的核心逻辑，验证“维度保持不变、均值方差归位”：

```python
import math

x = [2.0, 10.0, -4.0, 12.0]        # 某个 token 经过多层后偏移很大的特征向量

# LayerNorm：算均值 μ 和方差 σ²
mean = sum(x) / len(x)
var = sum((v - mean) ** 2 for v in x) / len(x)
normed = [(v - mean) / math.sqrt(var + 1e-5) for v in x]  # γ=1, β=0
print(f"LayerNorm 后：均值={sum(normed)/len(normed):.4f}，方差={sum(v*v for v in normed)/len(normed):.4f}")

# 残差连接：子层（这里用简单的 *0.1 缩放模拟一个微小的修正量）只产增量，原信息 x 保留
sublayer_out = [v * 0.1 for v in normed]
residual_out = [orig + delta for orig, delta in zip(x, sublayer_out)]
print("残差输出长度（维度不变）：", len(residual_out), "| 结果：", [round(v, 3) for v in residual_out])
```

## 第 8 步 · 把积木拼成完整 GPT，并亲手让“损失”降下来

现在把整条数据流串起来。一个 GPT 模型收到 `n` 个 token 后，完整前向过程是：

```text
token ids [n]
   │  查 Embedding 表 (+ 位置信息或注意力内 RoPE)
   ▼
向量矩阵 X [n, d_model]
   │  重复 N 层 Transformer Block（Pre-LN → 多头带掩码注意力 → 残差 → LayerNorm → FFN → 残差）
   ▼
最终 LayerNorm → 线性输出头（乘 [d_model, vocab_size] 矩阵）
   ▼
logits 矩阵 [n, vocab_size] —— 每个位置对所有候选下一个 token 的未归一化打分
   │  每个位置 logits 过 softmax
   ▼
概率矩阵 [n, vocab_size] —— 与「真实下一个 token」算交叉熵损失！
```

**训练时最容易写错的一个地方来了：目标（label）必须和输入错开一位（shift）。** 比如真实文本是四个 token `A B C D`：

- 喂给模型的输入 `input_ids` 是前 3 个：`[A, B, C]`；
- 模型在这 3 个位置上要预测的目标 `target_ids` 依次是 **`[B, C, D]`**！
  - 位置 0（看到 `A`）→ 应该预测 `B`；
  - 位置 1（看到 `A B`）→ 应该预测 `C`；
  - 位置 2（看到 `A B C`）→ 应该预测 `D`。

如果把 `target_ids` 也写成 `[A, B, C]`（忘了错一位），那么位置 0 的理想答案就变成了 `A`——**模型只需学会把当前看到的词原样复述一遍，损失就会降到极低，而且因果掩码完全正常你也挑不出错！**（PyTorch 封装的因果语言模型如 `LlamaForCausalLM` 内部会自动帮你做 `logits[:, :-1]` 和 `labels[:, 1:]` 的移位；但如果你像本课标题那样从零手写训练循环，这个移位必须自己写对。）

### 原理推演 · 遮住未来位置后，为什么训练损失仍可能低得可疑？

把 A、B、C、D 切成输入 A、B、C，监督目标依次是 B、C、D。第一行可以读取 A，应该预测 B。若误把 A、B、C 同时当作逐位置目标，模型只需学会复述当前位置，即使遮罩完全正确也会得到很低的损失。手写损失时检查错位一次，使用封装好的因果语言模型时再确认内部是否已经移位，避免多移一格。

接下来是最硬核也最好玩的部分：**我们用纯 Python（不用任何深度学习框架）写出一个真正的最小语言模型，并跑一个完整的“前向 → 交叉熵损失 → 反向求梯度 → 更新参数”训练循环。** 为了能用几行代码把精确梯度写清楚，我们先用**单层的 bigram 模型**（只看前一个 token 猜下一个 token，权重就是一个 `4 × 4` 的矩阵 `W`）来学序列 `"ABCD"` 的循环规律：

推导一步梯度（你会发现公式美得出奇）：对交叉熵损失 `L = -log(P[target])` 关于 logits 向量里的每个分量 `logit_j` 求导，微积分算出来的结果简化为——

> **第 j 个候选词的梯度 = `模型预测概率 P[j] - 正确答案独热向量[j]`**（正确答案位置是 1，其余全是 0）。

也就是说，**梯度就是“预测概率减去真实答案”**：模型给错误选项的概率高了，梯度为正，更新时 `W -= lr × 梯度` 就把它的分数往下压；给正确选项的概率低了（`P - 1 < 0`），更新时就把它的分数往上抬。深度网络的反向传播无非是把同一个信号通过链式法则继续往 Embedding 和中间各层传下去，PyTorch 的 `loss.backward()` 自动干的就是这件事。

下面 45 行代码完全可运行，你会亲眼看着 Loss 一路往下掉，最后模型只凭学到的矩阵自己“续写”出规律：

```python
import math, random

vocab = ["A", "B", "C", "D"]
stoi = {ch: i for i, ch in enumerate(vocab)}
random.seed(42)

# 可训练参数：4×4 权重矩阵 W（大模型里这是多层层矩阵与 Embedding 的复合，梯度规律一样）
W = [[random.gauss(0, 0.01) for _ in range(4)] for _ in range(4)]

# 训练样本来自序列 A B C D A B C D ...：输入 A B C D，监督目标错位一位为 B C D A
input_chars = ["A", "B", "C", "D"]
target_chars = ["B", "C", "D", "A"]
samples = [(stoi[x], stoi[y]) for x, y in zip(input_chars, target_chars)]

def softmax(logits):
    m = max(logits)
    exps = [math.exp(v - m) for v in logits]
    return [e / sum(exps) for e in exps]

lr = 0.5
for epoch in range(1, 61):
    # 1. 前向：算每个样本的 logits、概率与交叉熵损失
    probs_list = []
    loss = 0.0
    for x, y in samples:
        p = softmax(W[x])
        probs_list.append(p)
        loss += -math.log(p[y])             # 交叉熵 = -log(正确答案的概率)
    loss /= len(samples)

    # 2. 反向（精确解析梯度 dL/dW = P - one_hot(y)）并 SGD 更新参数
    grad = [[0.0] * 4 for _ in range(4)]
    for (x, y), p in zip(samples, probs_list):
        for j in range(4):
            grad[x][j] += (p[j] - (1.0 if j == y else 0.0)) / len(samples)
    for i in range(4):
        for j in range(4):
            W[i][j] -= lr * grad[i][j]

    if epoch in (1, 5, 20, 60):
        print(f"第 {epoch:2d} 轮 Loss = {loss:.4f}")

# 3. 自回归生成：从 A 开始，每次把刚生成的 token 拼回上下文喂进去
cur = stoi["A"]
generated = [vocab[cur]]
for _ in range(9):
    nxt = max(range(4), key=lambda j: W[cur][j])    # greedy：选当前概率最大的 token
    generated.append(vocab[nxt])
    cur = nxt
print("训练后模型自回归生成：", " → ".join(generated))
```

跑完你会看到 Loss 从 `1.39`（4 个词随机猜，初始概率接近 1/4，`ln(4) ≈ 1.386`）一路掉到 `0.13` 左右（再训更多轮还会更低），并且输入 `A` 能循环生成 `A → B → C → D → A ...`！**你刚刚在纯 Python 里亲手实现了一次真正的神经网络训练。** 把这里的 `W[x]`（单层查表打分）换成 `Embedding + N×(注意力 + FFN)` 算出的 logits，再把参数更新交给 PyTorch 的 `loss.backward()` 和 `AdamW`，其余训练骨架**一字不差就是这个结构**：

真实的训练循环在 PyTorch 里长这样（理解每一步对应上面哪一步即可，配好 GPU/CPU torch 环境即可运行）：

```python
# PyTorch 训练循环骨架对照（仓库未装 torch 时此块不执行也能读懂；装了 torch 的设备可直接运行）
import importlib.util
if importlib.util.find_spec("torch") is None:
    print("当前环境未安装 torch：上面纯 Python 手写版已经完整演示了同样的训练五步。")
else:
    import torch, torch.nn as nn
    torch.manual_seed(0)
    model = nn.Embedding(4, 16)                 # 示意：真实模型是完整 Transformer
    head = nn.Linear(16, 4)
    opt = torch.optim.AdamW(list(model.parameters()) + list(head.parameters()), lr=1e-3)
    batch_x = torch.tensor([[0, 1, 2]])         # 输入 [A, B, C]
    batch_y = torch.tensor([[1, 2, 3]])         # 目标 [B, C, D]（错位一位）
    for step in range(3):
        logits = head(model(batch_x))           # [batch, seq_len, vocab]
        loss = nn.functional.cross_entropy(logits.view(-1, 4), batch_y.view(-1))  # 摊平后逐位算交叉熵；错位一位已在构造 batch_x/batch_y 时手动完成
        opt.zero_grad()                         # 清空上一轮累积在 .grad 里的梯度
        loss.backward()                         # 反向传播：自动算出所有参数 .grad
        opt.step()                              # 优化器按梯度更新参数
        print("torch step:", step, "loss:", round(loss.item(), 4))
```

数据层面原课提到的 tinyshakespeare（莎士比亚小文本）只是提供了一小段真实的字符序列供你数 token 和切训练样本；本课全部代码用微型序列演示同样原理，不依赖下载外部数据集。真正训练 LLM 时的大批量做法是：把很长的文本 token 流切成很多长度为 `block_size`（上下文窗口）的片段，输入取 `chunk[:-1]`、目标取 `chunk[1:]`，一次并行喂一批（mini-batch）片段算平均交叉熵。

## 第 9 步 · 模型训练好了，推理时怎么生成、怎么提速？

### 生成策略：Greedy、Temperature 与 Top-k

训练完成后，模型每个位置输出的是一个 **logits 向量**（未归一化分数，比如 `[2.5, 1.2, 0.1, -0.4]`），要变成实际选哪个 token，有几种策略：

- **Greedy（贪心解码）**：每步直接选概率最大的那个 token（`argmax`）。给定完全相同的 logits 时确定、可复现（但硬件、批大小、浮点归约顺序会让 logits 有微小差异，极接近的候选可能翻转）；坏处是容易陷入重复死循环（“我觉得我觉得我觉得……”），或者永远只走最保险的大路货表达。注意：用 argmax 时不用先算 softmax——因为 softmax 是单调递增变换，logits 最大的那个算完 exp 概率还是最大，直接比 logits 更省一步计算。
- **Temperature（温度缩放）**：在算 softmax 之前先把 logits 除以温度 `T`：`softmax(logits / T)`。**注意是除，不是把概率乘 T！**
  - `T < 1`（如 0.3）：拉大高分与低分的差距，分布更尖锐，模型更保守、更确定（写代码、事实问答常用低温度）。
  - `T = 1`：原始分布不变。
  - `T > 1`（如 1.5）：把分布拉平，原本概率低的小词也有机会被抽中，输出更发散、更有“创意”（也更胡说八道）；`T → 0` 极限就是 Greedy。
- **Top-k 采样**：先用 softmax 算概率，但**只保留概率最高的前 k 个候选**（其余候选概率直接砍掉设 0，再在剩下的里面重新归一化后随机抽样）。这能挡住 logits 长尾里那一堆稀奇古怪的生僻词，同时保留头部候选里的随机性（常与 `temperature=0.7~1.0` 搭配；现代 API 也常用 **Top-p / nucleus sampling**：只保留累计概率刚好达到阈值 `p`（如 0.95）的最小候选集合，候选数量随分布形状动态伸缩——比固定 Top-k 更聪明）。

用代码实测同一组 logits 在不同温度与 Top-k 下的抽样分布差异：

```python
import math, random

logits = [2.0, 1.6, 1.2, 0.2, -0.5]    # 5 个候选 token 的原始分数

def softmax_temp(logits, temperature=1.0, top_k=None):
    scaled = [l / temperature for l in logits]
    # Top-k 过滤：只保留分数前 k 名的索引，其余设为负无穷
    if top_k is not None:
        top_ids = sorted(range(len(logits)), key=lambda i: -scaled[i])[:top_k]
        scaled = [scaled[i] if i in top_ids else float("-inf") for i in range(len(logits))]
    m = max(scaled)
    exps = [math.exp(x - m) for x in scaled]
    s = sum(exps)
    return [round(e / s, 3) for e in exps]

print("Greedy 会选的索引：", max(range(len(logits)), key=lambda i: logits[i]))
print("T=0.3（尖锐保守）概率：", softmax_temp(logits, temperature=0.3))
print("T=1.0（原始分布）概率：", softmax_temp(logits, temperature=1.0))
print("T=1.5（平坦发散）概率：", softmax_temp(logits, temperature=1.5))
print("T=1.0 且 Top-2 概率：", softmax_temp(logits, temperature=1.0, top_k=2))
```

自回归生成还有个边界参数叫 `max_new_tokens`（或 `max_tokens`）：模型本身**不知道什么时候该停**（除非训练数据里有结束符 `<EOS>`，模型学会了在合适位置给 `<EOS>` 打出高分概率）。所以推理代码一般循环两个终止条件：要么采样出了 `<EOS>` 特殊 token 立刻 break，要么生成的 token 数达到 `max_new_tokens` 硬上限强制截断——不设上限的话模型可能永远啰嗦下去，烧光 API 额度。

### 推理提速的命根子：KV Cache（键值缓存）

最后理解一个推理时最影响速度和显存的概念：**为什么有了 GPU，生成 1000 个 token 还是要一个一个串行蹦，不能并行？**

因为生成第 101 个 token 的输入里包含了第 100 个 token 的结果——**未来依赖未来，第 100 个没出来之前第 101 个根本喂不进去。** 这个逐 token 生成的过程叫 **解码（Decoding）阶段**（而一开始把用户 prompt 整段并行算完的过程叫 **预填充 Prefill 阶段**，预填充能并行所以很快）。

更细想解码阶段：第 100 步要算新 token 对前 99 个 token 的注意力，看起来要把前 99 个 token 全部重新跑一遍前面的 Embedding 和 12 层 Block？**不用！因为前 99 个 token 的输入没变，它们在每一层算出来的 K 向量和 V 向量也没变**（因果掩码保证了前面的 token 看不到后面的新 token，所以前面 token 的表示不受新增 token 影响！）。

既然前面 99 个位置的 K、V 每次都一样，我们为什么要每生成一个新 token 就把它们重算一遍？**把每一层已经算过的 K 和 V 缓存下来，新来 1 个 token 只算它自己的 K、V 追加到缓存末尾，然后让它用 Q 去和全部缓存的 K/V 算注意力即可！** 这就是 **KV Cache（KV 缓存）**。

用下面的小模拟看每步算 Q/K/V 的行数差距（缓存开启后每步只为 1 个新 token 投影 K/V，但注意力仍要和 `缓存长度` 个 K/V 做点积）：

```python
def simulate_kv_cache(n_new_tokens):
    kv_len = 4                            # prompt 已有 4 个 token 的 K/V 在缓存中（prefill 阶段算一次）
    proj_work_per_step = []
    attn_read_per_step = []
    for step in range(n_new_tokens):
        # 有 KV Cache：只需为新 token 投影 1 份新的 K 和 V，追加到缓存
        proj_work_per_step.append(1)
        kv_len += 1
        # 但当前 Q 要和缓存里全部 kv_len 个 K/V 做注意力（显存读取量随长度增长）
        attn_read_per_step.append(kv_len)
    # 对比不用缓存：第 s 步要把当前全部 kv_len 个 token 都重算一遍 K/V 投影
    print(f"生成 {n_new_tokens} 步：用 KV Cache 总共只需投影 {sum(proj_work_per_step)} 次新 K/V；")
    print(f"  而无缓存要重投影 {sum(range(4, 4 + n_new_tokens))} 次；每步注意力读取缓存长度依次为 {attn_read_per_step[:5]} ...")

simulate_kv_cache(5)
```

KV Cache 是**用显存换计算**：它让解码每一步省去重算历史前缀的巨大开销，但缓存本身要占显存——**序列越长、并发请求越多、层数和头数越大，KV Cache 占的显存就越大**（这也是大模型服务容量规划的核心瓶颈：GPU 显存不只装着模型权重，还装着所有在跑请求的 KV Cache，估算时要把每个请求实际保留的上下文长度算进去）。

## 主线小结 · 一张全景图与三条认知

```text
原始文本 "VPN 报销"
  → Tokenizer 切成 id：[1532, 882, 41]（BPE 合并高频片段，永不出现未知词）
  → Embedding 查表 → [3, d_model] 向量矩阵（可加 RoPE 相对位置旋转在 Q/K 上）
  → 重复 N 层 Transformer Block：
       x = x + Attention(LayerNorm(x))     # 带因果掩码（未来分数=-inf）+ 缩放1/√d + 多头拼接
       x = x + FFN(LayerNorm(x))           # 逐位置升维非线性再降维，残差保留原信息
  → 最后 LayerNorm + 线性输出头 → logits [3, vocab]
       ├─ 训练时：输入 A,B,C 对目标 B,C,D（错位一位）算交叉熵 → backward → AdamW 更新参数
       └─ 推理时：只取最后一个位置的 logits → 温度缩放 / Top-k → 采样出下一个 id
                 → 把新 id 拼回输入末尾，借助 KV Cache 只算新 token 继续下一步
```

**三条必须带走的话：**

1. **Q/K/V 和缩放的根源都很朴素**：Q 问“我找什么”、K 说“我是什么标签”、V 传“关注我就拿走的内容”；除以 `√d_k` 是防高维点积把 softmax 压进梯度消失的饱和区；防偷看未来必须在 softmax 前把未来分数设为 `-inf` 而不是 `0`。
2. **深度模型不训崩靠三件套**：残差连接留信息高速路与梯度直通车，LayerNorm 稳住每个 token 的特征尺度，多头注意力用相同计算量并行捕捉多种关系；训练目标一定要和输入**错位一位**。
3. **生成是按 token 自回归循环 + 概率采样**：温度是除在 logits 上（越低越保守）；KV Cache 用显存换掉了每步重算历史 K/V 的计算，但也因此成为长上下文高并发推理的显存瓶颈。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 深入 · Transformer 内部结构：从 token ID 到 logits 的完整数据流

理解了注意力之后，本节把现代 Decoder-only 大模型的结构补全：Tokenizer 的三种主流算法、Embedding 与 RoPE、MHA/GQA/MQA/MLA、RMSNorm/残差/SwiGLU、Dense 与 MoE，以及一条完整的数据流。学完你应该能看着模型配置（如 `hidden_size/layers/heads/kv_heads/intermediate_size`）估算参数量与 KV Cache。

#### Tokenizer：BPE、WordPiece、SentencePiece

| 算法 | 合并/切分单位 | 训练目标 | 代表模型 | 特点 |
| --- | --- | --- | --- | --- |
| BPE | 字符/字节对，反复合并最高频相邻对 | 频率（出现次数） | GPT 系列、LLaMA（byte-level BPE） | 简单、可处理未登录词；词表大小可控 |
| WordPiece | 子词，合并使语言模型似然提升最大的相邻对 | 似然增益（带 `##` 续接标记） | BERT、DistilBERT | 对词边界更敏感，常用于理解类模型 |
| SentencePiece | 把句子当原始字节流（含空格 `▁`），BPE 或 Unigram 均可 | 频率或 Unigram 语言模型 | LLaMA 2/3、T5、Gemma | 不依赖预分词，中文/多语言友好 |

工程要点：

- **词表大小是权衡**：词表大，序列短、推理快、Embedding 参数多；词表小，序列长、单 token 语义弱、上下文更费 token。常见 32K–152K。
- **byte-level BPE** 把字节作为初始单元，永远不会出现 `<unk>`；代价是某些 UTF-8 字符会被拆成多个 byte token，中文尤其明显。
- **特殊 token**（`<s>`、`</s>`、`<|im_start|>`、`<|eot_id|>`）必须在词表里并作为原子 token 处理；训练/推理时用 tokenizer 的 chat template，不要手动拼字符串再 encode，否则特殊 token 可能被拆碎。
- **`apply_chat_template` 生成的是 token id 序列**，不是文本；SFT 掩码、loss 对齐都依赖它。
- **Tokenizer 与模型绑定**：换 tokenizer 等于换 token id 语义，权重无法直接复用。

`examples/ai_core_lab.py` 的 `bpe_train`/`bpe_encode` 用 30 行展示“统计相邻对 → 合并最高频对 → 记录 merges → 按 merges 顺序编码”的完整过程。

#### Embedding 与位置编码

- **Token Embedding**：形状 `[vocab_size, d_model]` 的可训练查表；输入 token id `i` 取第 `i` 行。输出层 `lm_head` 常与它**权重共享**（weight tying），省参数且提升泛化。
- **位置编码的三种路线**：
  1. **可学习绝对位置**（BERT/GPT-2）：`pos_emb[0..max_len]` 直接相加，简单但外推差。
  2. **正弦/余弦固定编码**（原始 Transformer）：`sin(pos/10000^{2i/d})`，无需训练但现代大模型少用。
  3. **RoPE（旋转位置编码）**：对每对维度 `(2i, 2i+1)` 按位置 `m` 旋转角度 `θ_i = m / base^{2i/d}`。旋转后 `q_m·k_n` 只依赖相对距离 `m-n`，天然适合长上下文外推；LLaMA/Qwen/DeepSeek 等主流模型采用，配合 `rope_theta`（如 1e6）支持更长窗口。
- **RoPE 的工程直觉**：Q/K 不额外加位置向量，而是在计算点积前“转一下”；推理时位置从 KV Cache 的长度继续递增；长上下文外推可调 `rope_theta` 或做位置插值（NTK/YaRN），但效果需评测验证。

#### 注意力家族：MHA、GQA、MQA、MLA

标准缩放点积注意力：

```text
scores = Q K^T / sqrt(d_k) + causal_mask
weights = softmax(scores, dim=-1)
out = weights V
```

- **MHA（Multi-Head Attention）**：`H` 个 query 头、`H` 个 key/value 头，各自独立投影；表达力强，KV Cache 最大。
- **MQA（Multi-Query Attention）**：所有 query 头共享 1 组 K/V；KV Cache 缩到 `1/H`，但质量损失较明显。
- **GQA（Grouped-Query Attention）**：把 `H` 个 query 头分成 `G` 组，每组共享 1 组 K/V（`H_kv = G`）；在质量与显存之间折中，LLaMA 2/3、Qwen 等广泛采用。
- **MLA（Multi-head Latent Attention，DeepSeek 系）**：把 K/V 联合压缩到一个低秩 latent 向量 `c_KV`（如 512 维），再上投影回多头；另保留少量解耦 RoPE 分量（如 64 维）。缓存的是压缩后的 `c_KV + k_rope`，而不是每头完整的 K/V。

##### KV Cache 每 token 字节数（手算）

对 MHA/GQA/MQA：`bytes = 2 × layers × kv_heads × head_dim × dtype_bytes`（K 和 V 各一份）。以 32 层、32 头、head_dim=128、fp16（2 字节）为例：

- MHA（32 KV 头）：`2×32×32×128×2 = 524,288 B = 512 KiB/token`；
- GQA（8 KV 头）：`128 KiB/token`，是 MHA 的 1/4；
- MQA（1 KV 头）：`16 KiB/token`，是 MHA 的 1/32；
- MLA（latent 512 + rope 64）：`32×(512+64)×2 = 36,864 B = 36 KiB/token`，远小于 MHA，质量接近 MHA。

注意：MLA 的 36 KiB 比 MQA 的 16 KiB 大，但比 GQA/MHA 小得多；它不是“无脑最小”，而是用略多于 MQA 的缓存换回接近 MHA 的表达力。

`examples/ai_core_lab.py` 提供 `kv_cache_bytes_per_token` 与 `kv_cache_mla_bytes_per_token`，测试覆盖 MHA/GQA/MQA/MLA 的比例关系。

#### 归一化、残差、FFN 与 MoE

- **残差连接**：`x = x + Sublayer(Norm(x))`。让梯度有一条恒等路径直达浅层，几十层 Transformer 才能稳定训练。
- **LayerNorm vs RMSNorm**：LayerNorm 对每个 token 的隐藏维做减均值除标准差再缩放平移；RMSNorm 只除以均方根 `sqrt(mean(x²)+ε)` 再乘可学习缩放 `γ`，不减均值、无偏置，计算更省、训练更稳，LLaMA 等采用。Pre-LN（先 Norm 再进子层）是现代主流，Post-LN 需 warmup 更谨慎。
- **FFN**：对每个 token 独立做 `W2 · act(W1 x)`；传统 `d_ff = 4 d_model`，SwiGLU 结构为 `down_proj( SiLU(gate_proj(x)) * up_proj(x) )`，三个矩阵、中间维常取 `≈ 8/3 d_model` 以对齐参数量。FFN 通常占模型参数的大头，负责“知识存储与非线性加工”。
- **MoE（Mixture of Experts）**：把 FFN 换成 `N` 个专家 + 一个 router。每个 token 由 router 选 top-k 个专家（如 k=2）计算并加权求和；总参数量随专家数线性增长，但**每个 token 只激活少数专家**，所以计算量（FLOPs）远小于同参数量的 Dense 模型。代价：显存要装下所有专家、路由负载不均需要 auxiliary loss 或 capacity factor、分布式训练/推理通信复杂、微调时容易路由塌缩。MoE 省的是计算，不是显存。

#### Decoder-only 完整数据流

```text
token ids [B, n]
  → token_embedding → x [B, n, d]
  → for each layer (×L):
        h = x + Attention(RMSNorm(x))          # 含 RoPE、因果掩码、GQA/MLA
        x = h + FFN(RMSNorm(h))                # SwiGLU 或 MoE
  → final RMSNorm
  → lm_head [d, vocab] → logits [B, n, vocab]
  → 采样/贪婪 → 下一个 token id
```

- **训练**：一次前向并行计算所有位置的 next-token 预测（教师强制），loss 只在需要的位置计算；因果掩码保证位置 `i` 看不到 `i+1` 及以后。
- **推理**：Prefill 一次性处理整个 prompt 并填满 KV Cache；Decode 每次只输入 1 个新 token，复用历史 KV，逐 token 生成。
- **参数量粗算**：每层注意力约 `4 d²`（Q/K/V/O，GQA 的 K/V 更小）+ FFN（SwiGLU 约 `3 d d_ff`）+ Embedding `vocab·d`（若共享则一份）。看到 `hidden_size`、`num_layers`、`intermediate_size`、`vocab_size` 就能估算 7B/70B 量级。

#### 动手实验

```bash
python -m examples.ai_core_lab
python -m unittest tests.test_ai_core_lab -v
```

1. 修改 `attention()` 的 `d`（如 4、64、256）与 `scale`，观察行熵与权重分布：不缩放时高维更容易接近 one-hot。
2. 打开 `causal=True`，验证位置 0 只能看到自己，未来位置权重严格为 0。
3. 调 `kv_cache_bytes_per_token` 的头数，手算 7B 模型（32 层、32 头、head_dim=128）在 32K 上下文、batch=8 下的 KV Cache 总量。
4. 跑 `python examples/transformer_torch_demo.py`（需 `pip install torch`）看一个 2 层小 Transformer 的前向与训练。

#### 闭卷自测

1. BPE、WordPiece、SentencePiece 的核心区别是什么？为什么中文在 byte-level BPE 下 token 数可能偏多？
2. RoPE 为什么能让内积只依赖相对位置？长上下文外推时 `rope_theta` 起什么作用？
3. 写出 GQA 的 KV Cache 公式，并计算 80 层、64 头、8 组 KV、head_dim=128、fp16 的每 token 缓存。
4. RMSNorm 与 LayerNorm 的差异是什么？为什么现代 LLM 偏爱 Pre-RMSNorm？
5. MoE 为什么“省算力不省显存”？路由不均会带来什么问题？
6. 画出 Decoder-only 一个 Transformer Block 的数据流，标出残差与 Norm 的位置。

##### 自测参考

1. BPE 按频率合并相邻对；WordPiece 按语言模型似然增益合并并用 `##` 标记续接；SentencePiece 直接在原始文本（含空格 `▁`）上训练，可 BPE 或 Unigram。byte-level BPE 以字节为初始单元，一个汉字通常 3 个 UTF-8 字节，可能被拆成多个 token，词表没覆盖的词尤其明显。
2. 旋转矩阵使 `q_m·k_n` 展开后只含 `(m-n)` 的三角函数项；`rope_theta` 控制不同维度旋转频率的基，调大可缓解长距离旋转过快导致的周期冲突，但需配合长上下文训练/评测。
3. `2×80×8×128×2 = 327,680 B = 320 KiB/token`；32K 上下文单条序列约 10 GiB，batch=8 约 80 GiB，必须靠 GQA/MLA、量化或分页管理。
4. RMSNorm 不减均值、无偏置，只做均方根归一化再缩放；Pre-Norm 把归一化放在子层前，残差主干保持恒等路径，深层训练更稳定、对 warmup 不敏感。
5. 总参数包含所有专家所以显存要全装；每个 token 只路由 top-k 专家所以 FLOPs 低。路由不均会导致某些专家过载、其他专家闲置（负载塌缩），需要 aux loss、capacity factor、随机路由或专家并行。
6. `x → RMSNorm → Attention（Q/K/V 投影、RoPE、因果 mask、softmax、输出投影）→ +x → RMSNorm → SwiGLU FFN → +x`；堆叠 L 层后 final RMSNorm → lm_head。

### 补充讲义与独立加练（每张卡只补一个正文没展开的点）

主线步骤已经用新的例子把核心概念讲过一遍，这里不再整课重复。下面每张卡上方都写了“这张卡比正文多讲了什么”，需要哪个主题再展开哪张，不必按顺序通读。

**补充讲义 · PyTorch 最小集**

PyTorch 最小入门四件套示例：创建 `tensor`、自动求导 `autograd`（附 `x.grad` 输出）、`nn.Module` 自定义网络类和优化器更新，跑模型前可以先确认这些基础语法。

<details>
<summary>展开原课对照小节 · PyTorch 最小集</summary>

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

</details>

**补充讲义 · 数据：tinyshakespeare**

训练数据 tinyshakespeare 的下载命令与字符集统计代码（约 1MB 的莎士比亚剧本，原始文件只用来离线复现）。

<details>
<summary>展开原课对照小节 · 数据：tinyshakespeare</summary>

```bash
curl -O https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt
```

约 1MB，全是莎翁戏剧。我们让模型学会接龙。

```python
text = open("input.txt").read()
print(text[:200])
```

</details>

**补充讲义 · Tokenizer：先字符级，再 BPE**

正文侧重字符级 Tokenizer 原理，这张卡补充了 BPE 字节对合并的示意过程（高频字符对逐步合并成子词）和用 OpenAI `tiktoken` 查看真实 GPT 分词编号的代码。

<details>
<summary>展开原课对照小节 · Tokenizer：先字符级，再 BPE</summary>

**字符级（最简单）**


```python
chars = sorted(set(text))
vocab = {c:i for i,c in enumerate(chars)}
ivocab = {i:c for c,i in vocab.items()}

encode = lambda s: [vocab[c] for c in s]
decode = lambda l: "".join(ivocab[i] for i in l)
```

vocab 大约 65 个字符。


**BPE（GPT 用的）**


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

</details>

**补充讲义 · Embedding 层**

`nn.Embedding` 的最小代码与输出形状说明：`(3, n_embd)` 表示 3 个 token 编号各自被查成了一行 `n_embd` 维向量。

<details>
<summary>展开原课对照小节 · Embedding 层</summary>

把整数 token id 映射成 d 维稠密向量：

```python
emb = nn.Embedding(vocab_size, n_embd)
ids = torch.tensor([5, 12, 7])
print(emb(ids).shape)   # (3, n_embd)
```

理解：每个 token 学到一个"语义向量"。

</details>

**补充讲义 · Self-Attention 核心**

单头 `SelfAttention` 的完整 PyTorch 类实现（含 `tril` 下三角掩码的 causal mask 写法），配合正文公式对照矩阵维度变化时可以展开。

<details>
<summary>展开原课对照小节 · Self-Attention 核心</summary>

> 读下面的实现时，跟踪一个位置怎样给其他位置分配权重，再检查未来位置的权重是否始终为零。


**直觉**


读到 "The bank raised rates"，你想搞清 bank 是哪个 bank，会**回头看上下文**。Attention 让每个 token **看其他 token，并加权融合信息**。


**公式**


对每个 token 学 3 个投影：

- Q (query)：我要找什么
- K (key)：我能被什么找到
- V (value)：我携带什么信息

```
Attention(Q,K,V) = softmax(Q K^T / √d_k) V
```

`Q K^T` 衡量每对 token 相似度；除 √d_k 防数值过大；softmax 转概率；乘 V 加权聚合。


**PyTorch 实现（单头）**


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

</details>

**补充讲义 · Multi-Head Attention**

多头注意力 `MHA` 类的精简 PyTorch 实现：怎样把 `d` 维拆成多个头并行算注意力再拼回来。

<details>
<summary>展开原课对照小节 · Multi-Head Attention</summary>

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

</details>

**补充讲义 · Position Embedding**

位置编码两种方案对照：GPT-2 的绝对位置 `nn.Embedding` 写法，以及现代模型常用的相对位置 RoPE（旋转位置编码）简化函数实现。

<details>
<summary>展开原课对照小节 · Position Embedding</summary>

Attention 本身**对顺序无感**（"猫咬狗" = "狗咬猫"），必须加位置信息。


**绝对位置 (GPT-2)**


```python
pos_emb = nn.Embedding(block_size, n_embd)
x = tok_emb + pos_emb(torch.arange(T))
```


**相对 / RoPE (LLaMA / Claude)**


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

</details>

**补充讲义 · Feed Forward + LayerNorm + 残差**

前馈网络 `FFN` 和 `Block`（注意力 + 前馈 + 残差连接 + LayerNorm）的类实现，并指出 Pre-LN（先归一化再进子层）为什么训练更稳定。

<details>
<summary>展开原课对照小节 · Feed Forward + LayerNorm + 残差</summary>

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

</details>

**补充讲义 · 完整 GPT 模型**

把前面所有积木拼起来的完整 `GPT(nn.Module)` 类：包含 `forward`（计算 logits 与交叉熵损失）和带 `temperature`、`top_k` 参数的 `generate` 生成函数。

<details>
<summary>展开原课对照小节 · 完整 GPT 模型</summary>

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

</details>

**补充讲义 · 训练循环**

完整训练循环代码：随机采样批次 `get_batch`、前向算损失、反向传播与优化器更新，以及 Mac MPS 上的参考训练时长与生成样例。

<details>
<summary>展开原课对照小节 · 训练循环</summary>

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

</details>

**补充讲义 · 生成策略**

四种文本生成解码策略（贪心、温度 temperature、top-k、top-p 核采样）的一句话对照表和常用参数组合，调模型输出随机性时直接查这张表。

<details>
<summary>展开原课对照小节 · 生成策略</summary>

| 方法 | 说明 |
|---|---|
| **贪心** | 每步取最大概率，重复严重 |
| **temperature** | <1 更确定，>1 更随机 |
| **top-k** | 只在概率前 k 中采样 |
| **top-p (nucleus)** | 累计概率到 p 内采样，更自适应 |

实战：`temperature=0.8, top_k=200` 是常用组合。

</details>

**补充讲义 · 跟着两本"圣经"**

两本适合继续深入的开源教材推荐：`karpathy/nanoGPT`（约 300 行复现 GPT-2）和 Sebastian Raschka 的 `LLMs-from-scratch`（含 BPE、SFT、LoRA 章节）。

<details>
<summary>展开原课对照小节 · 跟着两本"圣经"</summary>

**nanoGPT (Karpathy)**


仓库：`karpathy/nanoGPT`。一个 ~300 行 Python 实现 GPT-2 复现。**所有概念**都看得见摸得着。建议把 `model.py` 抄一遍。


**LLMs-from-scratch (Sebastian Raschka)**


仓库：`rasbt/LLMs-from-scratch`。**章节式教学**（含 BPE、SFT、LoRA、DPO），中文社区翻译多。和当前课的 GPT 实现对照着学最佳。

</details>

**补充加练 · 实战交付**

本课实战交付检查清单：跑通字符级小 GPT、画 loss 曲线、加 dropout 看变化、换 RoPE、写一篇完整复盘博客的结构提纲。

<details>
<summary>展开原课对照小节 · 实战交付</summary>

完成清单：

1. **跑通**字符级小 GPT，loss < 1.5
2. **可视化** loss 曲线（matplotlib / wandb）
3. **生成 500 字莎翁腔**
4. **加 dropout** 看过拟合改善
5. **换 RoPE**，对比效果
6. **写 5000 字博客**：《我从零实现了一个 GPT》
   - 结构：动机 → Transformer 拆解 → 关键代码截图 → loss 曲线 → 生成样例 → 踩过的坑 → 我学到了什么
   - 发布到 GitHub Pages / 掘金 / 知乎

</details>

**补充加练 · 练习**

五个进阶练习方向：换《红楼梦》中文语料、手工构造 100 对指令数据做 SFT、加 LoRA 低秩微调、给 `generate` 加 KV Cache 加速、跑 124M 参数的 GPT-2 复现。

<details>
<summary>展开原课对照小节 · 练习</summary>

1. **数据替换**：用《红楼梦》训中文小 GPT
2. **加 SFT**：手工编 100 对"指令-回答"，让模型听话
3. **加 LoRA**：只训低秩矩阵，省 10× 显存
4. **加 KV Cache**：让 generate 速度翻倍
5. **跑 Karpathy 的 GPT-2 复现**：扩到 124M 参数

</details>

<details>
<summary>速查 · 神经网络 10 分钟速览（用到再查）</summary>

> 已学过可跳。


**神经元**


输入 x，权重 w，偏置 b，激活 σ：

```
y = σ(w·x + b)
```


**层**


把 N 个神经元堆一起 = 一层；堆 L 层 = 深度网络。


**训练 = 找 w**


定义 **损失** L（预测与真值差距），对 w 求梯度（链式法则 = 反向传播），用 **优化器**（SGD / Adam）沿负梯度更新 w。

```
w ← w - lr × ∂L/∂w
```

数据反复喂进来 → loss 一步步降 → 模型学会任务。

</details>

<details>
<summary>速查 · 推理优化简介（了解即可）（用到再查）</summary>

| 技术 | 一句话 |
|---|---|
| **KV Cache** | 推理时缓存历史 K/V，避免重复计算 |
| **Flash Attention** | IO 感知的 attention 实现，2-4× 提速 |
| **量化 (GGUF / AWQ / GPTQ)** | 把 fp16 压成 int4，内存降 4× |
| **PagedAttention (vLLM)** | 像 OS 分页一样管理 KV，吞吐 ↑↑ |
| **Speculative Decoding** | 小模型先猜，大模型批量校验 |

llama.cpp + GGUF 让 70B 模型在你笔记本上跑成为可能。

</details>

<details>
<summary>速查 · 本课小结（用到再查）</summary>

到这里，你已经：

- **第 53 课** 知道 LLM 是什么、市场上有什么、怎么调 API
- **第 54 课** 能用 prompt 精确控制模型
- **第 61 课** 让模型动手做事（Tool Use）
- **第 55 课** 给模型外接知识库（RAG）
- **第 57 课** 能科学地评测 LLM 应用
- **第 59 课** 从零实现了 Transformer，建立了终极心智模型

</details>

<details>
<summary>原课开篇导言与补充阅读资源汇总（按需展开）</summary>

**原课开篇导言**

> 这一周是**整章的终极挑战**：你将不再把 LLM 当黑盒，而是亲手把 Transformer 的每一个齿轮拼起来。完成它，你看 Claude / GPT 的眼神都不一样了。

</details>

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 注意力的 Q、K、V 到底在做什么**

为什么注意力本身对输入顺序不敏感，必须加位置编码？

**自测 2 · 为什么需要 causal mask 和 KV Cache**

如果没有 causal mask，模型训练时会发生什么？

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 注意力的 Q、K、V 到底在做什么**

- 直觉：query 是"我在找什么"，key 是"我能被什么匹配"，value 是"我携带的信息"；QK 点积算相关性权重，再对 V 加权求和。
- 卡点：把注意力当成硬查表；它是可微的软加权，权重由训练学出来。

**2. 为什么需要 causal mask 和 KV Cache**

- 直觉：自回归模型预测下一个 token，训练时不能看到未来，所以用下三角 mask 遮住未来位置；推理时历史 token 的 K 和 V 不变，缓存起来避免重复计算。
- 卡点：mask 加错位置导致训练泄漏；KV Cache 随上下文变长占显存。

</details>

**原理闭卷自测 · Tokenizer、Transformer 与采样解码**

1. 注意力公式里的 `1/√d_k` 是防什么问题的？如果去掉它在 `d_k = 4096` 时会发生什么？
2. 为什么“温度设为 0”在工业高并发服务里不能严格当作每次输出字符串完全一样的保证？
3. 模型为什么不能可靠地回答“strawberry 里有几个 r”？最稳的工程解法是什么？
4. 预训练、SFT、RAG 三者分别擅长解决什么问题？为什么私有制度文档更新了 10 条内容，首选 RAG 而不是立刻全参微调？
5. Top-p = 0.9 和 Top-k = 5 的核心区别是什么？

<details>
<summary>展开核对 · Tokenizer、Transformer 与采样解码 自测参考答案</summary>

1. 防点积方差随维度 `d_k` 增大导致 softmax 饱和到近似 one-hot，从而梯度接近 0 无法训练。去掉后高维向量内积尺度大，`d_k=4096` 时标准差被放大 `√4096 = 64` 倍，注意力权重极易极端化。
2. 浮点运算非严格结合律：并发批次大小改变底层矩阵乘法分块累加顺序会产生末位浮点差异；当两个候选 logits 极其接近时末位差异足以改变 argmax。temp=0 只是消除主动采样随机性。
3. 模型输入单位是 token 子词块而非字符数组，字符计数信息在切分后不是直接显式序列。最稳是调用代码执行工具（Python 一行 `text.count('r')`）或程序计算，不让 LLM 心算。
4. 预训练学通用语言与世界模式；SFT 学指令遵循与输出风格；RAG 注入可更新、可引用、带权限边界的外部事实。私有制度更新频繁且需精确引用与撤权，微调既慢又难精确擦除/定位来源，RAG 改索引即可秒级生效。
5. Top-k 固定保留候选个数 k，不随概率分布形状变化；Top-p 按累计概率阈值保留最小集合，自适应保留候选数量（可能 1 个也可能 50 个）。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- 最小 GPT 组件：Token Embedding + 位置编码 → N 层 Transformer Block（多头因果自注意力 + FFN + 残差 + LayerNorm）→ 输出投影到词表 → Softmax/交叉熵；训练时用 teacher forcing 并行算整段 loss，推理时逐 token 自回归采样。
- 注意力公式 `Attention(Q,K,V)=softmax(QKᵀ/√d_k + causal_mask)V`：缩放防止点积方差过大导致 softmax 饱和，因果掩码保证位置 t 只能看 ≤t 的 token；多头让不同子空间关注不同关系。
- 小模型实验能验证机制（形状、掩码、采样温度），但不代表大模型能力；不要把玩具模型的输出质量当工程结论，重点是用它理解张量形状与训练/推理差异。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**Checklist**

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

</details>

## 本课验收

做一个三位置的注意力矩阵，标出哪些格子必须为零。更换最后一个 token，检查前面位置的输出。保留手算和程序结果。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

用 `examples/ai_core_lab.py` 里的 `attention` 直接做“修改未来 token 不影响过去位置”的实验：

```python
from examples.ai_core_lab import attention

q = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
k = [row[:] for row in q]
v1 = [[1.0, 0.0], [0.0, 1.0], [2.0, 2.0]]
v2 = [[1.0, 0.0], [0.0, 1.0], [99.0, 99.0]]  # 只改最后一个位置的 value

_, causal_1 = attention(q, k, v1, causal=True)
_, causal_2 = attention(q, k, v2, causal=True)
assert causal_1[0] == causal_2[0] and causal_1[1] == causal_2[1]
assert causal_1[2] != causal_2[2]

w_open, _ = attention(q, k, v1, causal=False)
print([round(row[2], 3) for row in w_open])
# 约 [0.401, 0.401, 0.503]：不加掩码时，前两行也分配了约 40% 权重给未来位置
```

因果掩码的本质是把 `j > i` 的打分设成 `-inf`，`softmax` 后精确为 0。这也是为什么训练时可以把整段序列并行喂进去算（Prefill），而推理时一个 token 不能看到它后面的内容。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_ai_core_lab.AttentionAndInfoTest -v
```

---

原作者 Karovia · [W06-从零实现GPT](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W06-%E4%BB%8E%E9%9B%B6%E5%AE%9E%E7%8E%B0GPT.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./58-注意力所需的数学与反向传播.md)　·　[主线目录](./index.md)　·　[下一课 · 60 训练、推理与微调决策 →](./60-训练、推理与微调决策.md)
