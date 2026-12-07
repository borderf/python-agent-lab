# W06 · 从零实现 GPT

<!-- course-reading -->
<a id="原理主线先读这里"></a>

::: info 本章怎么读
**前置**：理解模型调用、RAG 与评测，能读 Python 函数；张量与损失从本章讲起。

**本章问题**：前面使用的模型机制怎样由张量和训练构成？

:::
<!-- /course-reading -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W06-%E4%BB%8E%E9%9B%B6%E5%AE%9E%E7%8E%B0GPT.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“原理深挖”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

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
### 原理深挖 0 · 最小闭环：先过拟合，再谈规模

**问题**：这 200 行里任何一处写错——标签错位、掩码反向、梯度没清零——loss 都可能照样下降。怎么在投入训练前就确认机制正确？为什么先训一个写"莎翁腔废话"的小模型？

**机制推导**：把训练看成闭环：文本 → token ID → 前向表示 → 损失 → 梯度 → 参数更新 → 生成。调试策略是**缩小规模直到每个中间量都能手算**：词表几个字符、序列几个位置、维度 2–4，实际值与手算值对不上，bug 就在那一步；环境故障照样报错，机制错误数值露馅。规模小才做得到每次只改一个结构做对照；固定种子有助对照，不保证跨设备逐位一致。

再做**过拟合健全性检查**：记不住极小样本的模型几乎必然有结构或优化 bug；能记住也不等于泛化。bigram 计数表演示：统计每个字符后面跟什么，训练文本损失可压得很低，未见文本却可能很差——这正是 GPT 要盯 train/val 两条曲线的原因。

**对照实验**：标准库实现加一平滑的 bigram 模型，看"背下训练文本"与"未见文本"的损失差距。

```python
from math import log, exp

train, val = "ab" * 20, "aabb"
idx = {"a": 0, "b": 1}
counts = [[1, 1], [1, 1]]          # 加一平滑：每个事件先记 1 次
for c, d in zip(train, train[1:]):
    counts[idx[c]][idx[d]] += 1

def loss(text):
    total = 0.0
    for c, d in zip(text, text[1:]):
        row = counts[idx[c]]
        total += -log(row[idx[d]] / sum(row))
    return total / (len(text) - 1)

train_loss, val_loss = loss(train), loss(val)
assert train_loss < 0.1            # 训练文本几乎被背下来
assert val_loss > 10 * train_loss  # 未见文本损失高一个量级
print("train loss:", round(train_loss, 4))
print("val loss:  ", round(val_loss, 4))
print("train ppl:", round(exp(train_loss), 4))
```

```text
train loss: 0.0476
val loss:   2.0607
train ppl: 1.0488
```

训练损失 0.048（困惑度≈1.05），验证损失 2.06：背下 "ab" 交替，遇 "aa" 就不知所措。先确认能记住，再用独立验证集查泛化。

**边界与常见误解**：过拟合检查只是必要条件；加一平滑给未见事件留非零概率，否则验证损失无穷大，神经模型靠 softmax 保证。生成"像语言"的文本同样是弱证据，强证据见原理深挖 15 的因果检查。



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
### 原理深挖 1 · 从损失到梯度：softmax + 交叉熵的一次手算更新

**问题**：1.3 节的更新公式是 `w ← w - lr × ∂L/∂w`，可 LLM 每步输出的是整个词表上的分布——"预测与真值的差距"怎么定义成可求导的数？为什么梯度恰好是 `p - y`？

**机制推导**：最后一层输出未归一化评分 logits，softmax 把它变成分布 `p_i = e^{z_i} / Σ_j e^{z_j}`：指数保证映射为正、归一化后和为 1、处处可导。损失取目标概率的负对数 `L = -log p_target`：概率趋 1 损失趋 0，趋 0 损失趋无穷——重罚"自信地答错"。

关键推导：把 `L = -z_t + log Σ_j e^{z_j}` 对每个 logit 求偏导，得 `∂L/∂z_i = p_i - y_i`（y 是目标位置为 1 的 one-hot 向量）。目标项梯度 `p_t - 1 < 0`，更新抬高它；其余项 `p_i > 0`，更新压低它们，力度正比于当前概率。这个线性形式只在 softmax 与交叉熵"配对"时成立；换均方误差会多乘一个 softmax 导数因子，饱和区几乎为零，训练慢得多。梯度只是局部线性近似，学习率太大近似失效，损失可能不降反升。

**对照实验**：两个 logits 从 (0,0) 出发，手算 softmax、交叉熵、梯度与一步更新。

```python
from math import exp, log, isclose

def softmax(z):
    e = [exp(v) for v in z]
    return [v / sum(e) for v in e]

z = [0.0, 0.0]
p = softmax(z)
loss = -log(p[0])                 # 目标是第 0 类
grad = [p[0] - 1.0, p[1] - 0.0]   # p - y
assert isclose(loss, log(2), abs_tol=1e-9)
assert grad == [-0.5, 0.5]

lr = 0.2
z = [z[i] - lr * grad[i] for i in range(2)]
p2 = softmax(z)
loss2 = -log(p2[0])
assert isclose(z[0], 0.1) and isclose(z[1], -0.1)
assert loss2 < loss
print("更新前 p =", [round(v, 4) for v in p], "loss =", round(loss, 4))
print("更新后 p =", [round(v, 4) for v in p2], "loss =", round(loss2, 4))
```

```text
更新前 p = [0.5, 0.5] loss = 0.6931
更新后 p = [0.5498, 0.4502] loss = 0.5981
```

初始各 0.5、损失 ln2≈0.6931；一步更新后目标概率 0.5498、损失 0.5981——方向正是"抬目标、压非目标"。

**边界与常见误解**：`p - y` 只对"softmax + 交叉熵"成立，换损失要重推；标签是监督目标，不是允许输入偷看的答案（防偷看靠因果掩码，深挖 6）。数值实现用减最大值的 log-sum-exp 防溢出（深挖 10）；学习率过大发散见深入精讲 AI05 · 2.2 的 `L(w)=(w-1)²` 演示。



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
### 原理深挖 2 · 张量语义：轴、广播与计算图

**问题**：`(B,T,C)` 加 `(T,C)` 为什么不报错、加到了谁身上？`reshape` 和 `transpose` 都能改形状，差别在哪？为什么 `x.grad` 恰好是 `[2,4,6]`？

**机制推导**：先给轴命名：B 批量、T 位置、C 通道，隐藏表示通常是 `(B,T,C)`。**广播从尾部对齐维度**：相等或一方为 1 即可。位置嵌入 `(T,C)` 被视为 `(1,T,C)`，在批量维"复制"——每个样本的相同位置加同一个位置向量。广播成功不代表语义正确：误把 `(C,T)` 当 `(T,C)`，T=C 的方阵下不报错，位置信息却加到了通道上。

张量元素按**行优先**排列（最后一维变化最快）。`reshape` 只按此顺序重新分组，不理解轴的含义；`transpose` 真正交换两条轴，改变"谁与谁配对"：`[[1,2,3],[4,5,6]]` reshape 成 3×2 得 `[[1,2],[3,4],[5,6]]`，转置得 `[[1,4],[2,5],[3,6]]`——元素相同、配对不同，多头拆分/合并（原理深挖 7）踩的正是这个坑。

autograd **记录计算图**：每个被跟踪的运算留下节点，`backward()` 沿图反向应用链式法则。`y = Σx²` 对每个分量的偏导是 `2x`，故 `[1,2,3]` 的梯度是 `[2,4,6]`；原地修改叶子张量或 `detach()` 会切断反向路径。

**对照实验**：纯列表模拟广播与两种"改形状"，并手算验证 autograd 的结果。

```python
x = [1.0, 2.0, 3.0]
grad = [2 * v for v in x]          # y = sum(x**2) 的解析梯度
assert grad == [2.0, 4.0, 6.0]     # 与正文 torch 输出一致

pos = [[10, 20], [30, 40]]         # (T=2, C=2)
batch = [[[1, 2], [3, 4]], [[5, 6], [7, 8]]]   # (B=2, T=2, C=2)
broadcast = [[[b + p for b, p in zip(row, prow)]
               for row, prow in zip(sample, pos)] for sample in batch]
assert broadcast[0][0] == [11, 22] and broadcast[1][0] == [15, 26]

m = [[1, 2, 3], [4, 5, 6]]
flat = [v for row in m for v in row]
reshape = [flat[i:i+2] for i in range(0, 6, 2)]  # 行优先重排
transpose = [list(col) for col in zip(*m)]       # 交换轴
assert reshape == [[1, 2], [3, 4], [5, 6]]
assert transpose == [[1, 4], [2, 5], [3, 6]]
assert reshape != transpose
print("广播后样本0位置0:", broadcast[0][0])
print("reshape:", reshape)
print("transpose:", transpose)
```

```text
广播后样本0位置0: [11, 22]
reshape: [[1, 2], [3, 4], [5, 6]]
transpose: [[1, 4], [2, 5], [3, 6]]
```

两个样本的位置 0 都加上同一个 `[10,20]`；reshape 与 transpose 元素相同、配对不同，用错一个，后面所有矩阵乘法都在算别的任务。

**边界与常见误解**：广播概念上复制、实现上通常不占内存；"不报维度错误"只是第一道检查，方阵下的静默错误要用小整数逐格核对。梯度累加到 `.grad`，不清零会叠加（深挖 11）；`view` 要求内存连续，`reshape` 必要时会复制。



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
### 原理深挖 3 · 自回归标签：错一位的监督与数据切分

**问题**：第 3 节只下载了文本，没有标注。标签从哪来？为什么输入 `A B C` 的目标是 `B C D`？随机抽窗口再随机分训练/验证，为什么可能让验证"作弊"？

**机制推导**：语言模型把全文概率链式分解：`P(全文) = Π P(x_t | x_<t)`，最小化负对数等价于每个位置预测好自己的下一个 token。于是**长度 T 的序列天然提供 T 个监督信号**：输入 `x[0:T]`、标签 `x[1:T+1]`，错开一位正是"预测下一个"的编码——文本本身就是答案，无需标注员。因果掩码保证位置 t 只能读 0..t，标签才不会泄漏进输入。

若对齐写错一位（输入 `ABC`、目标 `ABC`），模型学到恒等复制，loss 照样漂亮下降——**损失下降不能证明任务正确**，必须手工逐位置核对短序列（深挖 0）。切分陷阱来自窗口重叠：相邻窗口共享 T−1 个 token，先抽窗口再随机分组，验证测的是"背诵"；按连续片段乃至文档切分，才是在检验未见材料。采样还要保证 `i+T+1 ≤ len(data)` 不越界，填充位置按约定排除出损失。

**对照实验**：手工核对错位标签，并对比"随机分窗口"与"连续切分"的泄漏差异。

```python
seq = list("ABCD")
x, y = seq[:-1], seq[1:]
assert list(zip(x, y)) == [("A", "B"), ("B", "C"), ("C", "D")]

text = "abcdefgh"
T = 3
windows = [text[i:i+T+1] for i in range(len(text) - T)]  # 输入T个+标签需T+1个
train_w, val_w = windows[0], windows[1]   # 模拟随机划分：相邻窗口分到两边
overlap = set(train_w) & set(val_w)
assert len(overlap) == T                  # 相邻窗口共享 T 个字符

n = len(text) // 2
train_part, val_part = text[:n], text[n:]
assert not (set(train_part) & set(val_part))   # 连续切分无共享
print("输入:", x, "标签:", y)
print("相邻窗口:", train_w, val_w, "共享:", sorted(overlap))
print("连续切分:", train_part, "|", val_part)
```

```text
输入: ['A', 'B', 'C'] 标签: ['B', 'C', 'D']
相邻窗口: abcd bcde 共享: ['b', 'c', 'd']
连续切分: abcd | efgh
```

相邻窗口 `abcd` 与 `bcde` 共享 3 个字符——随机划分等于把训练材料换个位置再考一遍。正文 `get_batch` 里 `i+1:i+1+block_size` 的 `+1` 就是错位标签的实现。

**边界与常见误解**：按文档切分仍可能泄漏主题风格，真实语料还要去重，重复文本会同时虚增训练与验证分数。验证损失才是早停与选模型的依据，训练损失持续下降说明不了泛化。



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
### 原理深挖 4 · BPE：贪心合并怎样权衡词表与序列长度

**问题**：4.2 节说"l l 频率最高 → 合并"。为什么专挑最高频的对？合并次数是谁定的、代价是什么？GPT 为什么不用字符级或整词词表？

**机制推导**：两个极端各有困境：字符级词表极小（约 65）但序列很长——注意力计算与内存随 T² 增长（深入精讲 AI04 · 3.1）；整词词表巨大，没见过的词只能标 `<unk>`，信息丢失。BPE（字节对编码）是折中：从字符出发，**每步把语料中出现次数最多的相邻符号对合并成一个新符号**。高频片段很快变成单个 token，序列变短；罕见词退回子词乃至字符，永远可表示。

贪心的理由：一次合并的收益就是该对的出现次数——每出现一次序列缩短一个符号，每步选最大收益。训练产出的是**有序合并规则表**，编码新文本按训练顺序依次应用，保证确定性。词表大小 V 是超参数：V 越大序列越短，但嵌入矩阵 `(V,C)` 行数与输出 softmax 类别数同步变大（深挖 5、10），参数与计算都涨，压缩率依赖语料分布。硬约束：**权重与词表绑定**——嵌入第 i 行的含义由"ID i 对应哪个 token"决定，换词表旧权重作废，训练、评估、生成必须用同一套 tokenizer。

**对照实验**：用小语料手工模拟两步合并，验证贪心选择与序列压缩。

```python
corpus = {"l o w": 5, "l o w e r": 2, "n e w e s t": 6, "w i d e s t": 3}

def pair_counts(corpus):
    counts = {}
    for word, freq in corpus.items():
        syms = word.split()
        for a, b in zip(syms, syms[1:]):
            counts[(a, b)] = counts.get((a, b), 0) + freq
    return counts

merges = []
for _ in range(2):
    counts = pair_counts(corpus)
    best = max(sorted(counts), key=counts.get)  # 平票取字典序，保证确定
    merges.append(best)
    a, b = best
    corpus = {w.replace(a + " " + b, a + b): f for w, f in corpus.items()}

assert merges == [("e", "s"), ("es", "t")]      # e-s 出现 9 次，es-t 也是 9 次
assert "n e w est" in corpus and corpus["n e w est"] == 6
before = len("n e w e s t".split())
after = len("n e w est".split())
assert before - after == 2                      # 两次合并各让该词短 1
print("合并顺序:", merges)
print("newest: %d 个符号 -> %d 个符号" % (before, after))
```

```text
合并顺序: [('e', 's'), ('es', 't')]
newest: 6 个符号 -> 4 个符号
```

第一步 `e s` 共出现 9 次，压过 `l o` 的 7 次；第二步 `es t` 继承这 9 次继续胜出。词表每步只加 1 个符号，序列却整体缩短。

**边界与常见误解**：真实 GPT 用字节级 BPE，从 256 个字节出发，任何 UTF-8 文本都能表示；合并规则来自训练语料，分布外压缩率会下降。token 数、字符数、字形数是三个量，计费与上下文预算按 token 算。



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
### 原理深挖 5 · Embedding：查表、分布式表示与共享梯度

**问题**：一行 `nn.Embedding` 就把 ID 变成"语义向量"。ID 只是编号，语义从哪来？为什么 ID 相邻不代表意思相近？同一 token 出现多次，梯度会怎样？

**机制推导**：从 one-hot（只有一个位置为 1 的向量）视角看：嵌入层是可训练矩阵 `E (V,C)`；token i 的 one-hot 乘 `E` 恰好取第 i 行——**查表就是稀疏矩阵乘法的快捷实现**。初始各行是随机数；语义靠训练长出来：出现在相似上下文的 token，通过相似的预测任务收到相似方向的梯度，行向量逐渐靠近。这就是**分布式表示**：含义由整组坐标共同表达，不是某一维对应一个概念。

由此两条性质：**ID 是地址不是数量**——行与行没有"编号差"约束，cat(0) 与 kitten(2) 可以很近、与 dog(1) 很远，对 ID 做算术毫无意义；**同 ID 共享同一参数行**——出现 k 次，该行收到 k 份上游梯度之和，高频词更新更充分。查表输出还是"上下文无关"的："苹果"在"苹果手机"和"吃苹果"里的不同含义，是注意力混合上下文后才出现的（深挖 6）——所以不能把输入嵌入随意平均当检索向量，检索句向量是另一类模型专门训练的。

**对照实验**：手工查表、验证"编号远语义近"，并模拟共享行的梯度累积。

```python
E = [[1.0, 0.0],    # id0: cat
     [0.0, 1.0],    # id1: dog（与 cat 上下文差异大）
     [0.96, 0.28]]  # id2: kitten（与 cat 相似）
ids = [[0, 1], [2, 0]]                            # (B=2, T=2)
lookup = [[E[i] for i in row] for row in ids]     # (B,T,C)
assert lookup[0][0] == lookup[1][1] == E[0]       # 同 ID 同向量

dot = lambda a, b: sum(x * y for x, y in zip(a, b))
assert dot(E[0], E[2]) > dot(E[0], E[1])          # 编号远反而语义近

grad = [[0.0, 0.0] for _ in E]
upstream = [1.0, 1.0]                             # 假设每处上游梯度都是 1
for row in ids:
    for i in row:
        grad[i] = [g + u for g, u in zip(grad[i], upstream)]
assert grad[0] == [2.0, 2.0]                      # id0 出现两次，梯度累加
assert grad[1] == [1.0, 1.0]
print("cat·kitten =", round(dot(E[0], E[2]), 2), " cat·dog =", round(dot(E[0], E[1]), 2))
print("id0 累积梯度:", grad[0])
```

```text
cat·kitten = 0.96  cat·dog = 0.0
id0 累积梯度: [2.0, 2.0]
```

cat 与 kitten 编号差 2 却点积 0.96，cat 与 dog 编号相邻却正交——语义在坐标不在编号。id0 出现两次，梯度行恰是两份上游梯度之和。

**边界与常见误解**：权重绑定（输出投影与嵌入共享矩阵）是省参技巧，不是定义的一部分；C 与 V 相互独立。特殊 token 也各占一行，语义由训练用法决定；查表没有非线性，表达能力全部来自后面的层。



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
### 原理深挖 6 · 注意力：相似度加权、缩放与因果掩码

**问题**：6.2 的公式一行写完，但有三个"为什么"：为什么用点积衡量"该看谁"？为什么除以 √d_k 而不是别的数？为什么掩码必须在 softmax 之前——之后再把未来位置置零不行吗？

**机制推导**：

注意力先算 `S=QKᵀ/√d_k`，在 softmax 前屏蔽未来位置，再将每行权重乘 V。权重决定混合比例，V 决定混合内容；输出是值向量的加权组合，不是拼接原文。

在各维近似独立、零均值和单位方差的简化假设下，点积方差约为 d_k，除以 √d_k 后回到约一，减少分数过大引起的饱和。掩码必须影响归一化：先 softmax 再直接置零会改变结果；若另行重新归一化，才可讨论数学等价性。

#### 从分数矩阵算出两个位置的输出

**对照实验**：d_k=1、两个位置的最小注意力，钉住掩码顺序；再用随机点积验证缩放推导。

```python
from math import exp, isclose
import random

def softmax(row):
    e = [exp(v) for v in row]
    return [v / sum(e) for v in e]

Q, K, V = [1.0, 2.0], [1.0, 0.0], [[4.0, 0.0], [0.0, 8.0]]
S = [[q * k for k in K] for q in Q]              # [[1,0],[2,0]]
NEG = float("-inf")
masked = [[S[i][j] if j <= i else NEG for j in range(2)] for i in range(2)]
W = [softmax(row) for row in masked]
out = [[sum(w * v[c] for w, v in zip(row, V)) for c in range(2)] for row in W]
assert out[0] == [4.0, 0.0]                      # 位置0只能读自己
assert isclose(out[1][0], 3.5231883119, abs_tol=1e-9)
assert isclose(out[1][1], 0.9536233762, abs_tol=1e-9)

wrong = softmax(S[0])                            # 先 softmax 再置零
wrong[1] = 0.0
assert not isclose(sum(wrong), 1.0)              # 归一化被破坏
print("位置1权重:", [round(w, 3) for w in W[1]], "输出:", [round(v, 3) for v in out[1]])
print("错误顺序行和:", round(sum(wrong), 3))

random.seed(0)
d = 64
dots = [sum(random.gauss(0, 1) * random.gauss(0, 1) for _ in range(d))
        for _ in range(2000)]
var = sum(x * x for x in dots) / len(dots)
assert 40 < var < 90                             # 未缩放方差≈d_k
assert 0.6 < var / d < 1.6                       # 除以 sqrt(d) 后方差≈1
print("d=64 点积方差:", round(var, 1), "缩放后:", round(var / d, 3))
```

```text
位置1权重: [0.881, 0.119] 输出: [3.523, 0.954]
错误顺序行和: 0.731
d=64 点积方差: 65.7 缩放后: 1.027
```

位置 0 只读自己，输出 (4,0)；位置 1 权重 (0.881, 0.119)，输出 (3.523, 0.954)；错误顺序行和只剩 0.731。2000 次随机点积方差≈64，除 √64 后回到约 1——缩放推导被证实。

**边界与常见误解**：T×T 矩阵是数学定义，FlashAttention 分块计算避免显式保存整矩阵——定义与内存策略分开理解。[PyTorch 注意力接口](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) 掩码方向写反时 loss 仍会下降，必须用原理深挖 15 的因果检查抓泄漏。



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
### 原理深挖 7 · 多头：子空间并行与拼接还原

**问题**：第 7 节说"效果远好于单头"。为什么不直接用一个 d 维的大头？拆开后各头输出怎么拼回去，`torch.cat(..., dim=-1)` 的 `-1` 为什么不能换成别的轴？

**机制推导**：单头一次 softmax 只产生**一种**权重分布，不能同时紧盯前词又扫全句。h 个头各有独立的 W_q/W_k/W_v，在 h 个子空间各算一套注意力：一个头学句法相邻，另一个学共指或语义。每头维度 d/h，总参数量与单个大头相当，表达的却是 h 种并行关系——"拆"的收益。

拼接语义：每头输出 `(B,T,d/h)`，沿**通道轴**（最后一维）cat 回 `(B,T,C)`，T 不变；输出投影 W_o 再把各头信息线性混合，否则各头是互不往来的孤岛。误沿位置轴拼接，T 变成 h×T，后续"谁与谁匹配"全错；更隐蔽的是 `(B,T,C) → (B,H,T,d/h)` 的 reshape+transpose 顺序错误——形状合法，元素归属却乱了（深挖 2 的行优先陷阱）。多头**不保证**每头对应可命名的功能，解释某个头要做屏蔽实验，不能凭热图下结论（深入精讲 AI04 · 3.2）。

**对照实验**：两头、两位置、每头 2 维，手工拼接并对比错误轴；再演示两个头在同一分数上也能学出不同混合。

```python
from math import exp

T, H, dh = 2, 2, 2
head_out = [                        # 每头输出 (T, dh)
    [[1.0, 2.0], [3.0, 4.0]],      # 头0
    [[5.0, 6.0], [7.0, 8.0]],      # 头1
]
concat = [[head_out[h][t][c] for h in range(H) for c in range(dh)]
          for t in range(T)]                      # 沿通道拼: (T, H*dh)
assert concat == [[1.0, 2.0, 5.0, 6.0], [3.0, 4.0, 7.0, 8.0]]
assert len(concat) == T                           # 位置数不变

wrong = [row for head in head_out for row in head]  # 误沿位置轴
assert len(wrong) == H * T and len(wrong) != T

scores, V = [2.0, 0.0], [[4.0, 0.0], [0.0, 8.0]]
def softmax(z):
    e = [exp(v) for v in z]
    return [v / sum(e) for v in e]
w_sharp, w_flat = softmax([s / 0.5 for s in scores]), softmax(scores)
mix = lambda w: [sum(wi * v[c] for wi, v in zip(w, V)) for c in range(2)]
assert mix(w_sharp) != mix(w_flat)                # 同分数、不同"关注风格"
print("正确拼接:", concat)
print("头A混合:", [round(v, 3) for v in mix(w_sharp)],
      "头B混合:", [round(v, 3) for v in mix(w_flat)])
```

```text
正确拼接: [[1.0, 2.0, 5.0, 6.0], [3.0, 4.0, 7.0, 8.0]]
头A混合: [3.928, 0.144] 头B混合: [3.523, 0.954]
```

正确拼接保持 2 个位置、每位置 4 维；错误拼法变成 4 行。同一组分数下，"尖锐"头几乎只取 V₁，"平缓"头混入 V₂——两种风格并存，拼接与 W_o 再组合。

**边界与常见误解**：GQA/MQA 让多个查询头共享 K/V 头，是为省 KV 缓存（深挖 14 公式的 H_kv），不是"效果更好的多头"。验证拆分/合并：用小整数两头两位置，分别跑循环版与向量化版逐元素对照——形状相同仍要核对元素归属。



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
### 原理深挖 8 · 位置信息：排列对称性与旋转编码

**问题**：第 8 节说 attention 对顺序无感，可公式里有位置下标 t，怎么会无感？GPT-2 的加法位置嵌入和 RoPE 的旋转，分别把顺序注入到哪一步？

**机制推导**：无位置信息时，注意力是**排列等变**的：重排输入，各 token 的 Q/K/V 不变，分数矩阵只是行列换位——"猫咬狗"与"狗咬猫"里"猫"拿到的表示一模一样，无法区分语序。因果掩码只限制可见**方向**，不提供"隔多远"的度量，替代不了位置表示。

绝对位置嵌入给位置 t 加可学习向量：`x_t = emb(token) + p_t`，Q/K 从此携带位置成分，内容相同但位置不同分数不同，对称性被打破。缺点：训练只见过 block_size 内的 p_t，更长的位置没有学过的向量，外推没有依据。

RoPE（旋转位置编码）换了注入点：不改表示本身，把 q、k 的每对分量按角度 `pos×freq` 旋转。关键性质是保相对角：`⟨R(mθ)q, R(nθ)k⟩ = ⟨q, R((n−m)θ)k⟩`，分数只依赖**相对距离** n−m，两个位置同时平移分数不变——契合"语言规律多与相对距离有关"，也为外推留了余地。

**对照实验**：先验证无位置时的排列等变，再加位置打破对称；最后验证 RoPE 点积只依赖相对距离。

```python
from math import cos, sin, exp, isclose

def attend(tokens):                    # 玩具：投影为恒等、全可见
    out = []
    for q in tokens:
        s = [sum(a * b for a, b in zip(q, k)) for k in tokens]
        e = [exp(v) for v in s]; w = [v / sum(e) for v in e]
        out.append([sum(wi * k[c] for wi, k in zip(w, tokens)) for c in range(2)])
    return out

a, b = [1.0, 0.0], [0.0, 2.0]
o1, o2 = attend([a, b]), attend([b, a])
assert all(isclose(x, y, abs_tol=1e-9) for x, y in zip(o1[1], o2[0]))  # 重排只换行

pos = [[0.1, 0.0], [0.0, 0.1]]
add = lambda t, p: [x + y for x, y in zip(t, p)]
o3 = attend([add(a, pos[0]), add(b, pos[1])])
o4 = attend([add(b, pos[0]), add(a, pos[1])])
assert not isclose(o3[1][0], o4[0][0], abs_tol=1e-6)   # 加位置后可区分语序

def rot(v, angle):
    return [v[0] * cos(angle) - v[1] * sin(angle),
            v[0] * sin(angle) + v[1] * cos(angle)]
q, k, freq = [1.0, 0.5], [0.7, -0.2], 0.3
dot = lambda u, v: sum(x * y for x, y in zip(u, v))
d1 = dot(rot(q, 2 * freq), rot(k, 5 * freq))           # 相对距离 3
d2 = dot(rot(q, 9 * freq), rot(k, 12 * freq))          # 同平移 +7
assert isclose(d1, d2, abs_tol=1e-9)
print("旋转后点积(距离3):", round(d1, 6), "平移后:", round(d2, 6))
```

```text
旋转后点积(距离3): 0.803796 平移后: 0.803796
```

无位置时交换输入只是交换输出行；加位置后同一 token 在不同位置得到不同表示。位置 (2,5) 与 (9,12) 相对距离相同，RoPE 点积相等。

**边界与常见误解**：排列等变是"输出随输入同步重排"，不是"输出不变"；KV 缓存生成时新 token 位置必须接在历史后，不能每步归零。RoPE 外推有限度，超长需 NTK/YaRN 扩展；绝对位置与 RoPE 不是可随意互换的配置，权重依赖训练时的位置机制。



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
### 原理深挖 9 · LayerNorm 与残差：尺度控制与梯度高速公路

**问题**：第 9 节 Block 里 `x + attn(ln1(x))` 三个零件套在一起。LayerNorm 到底对哪条轴算均值方差？残差只是"加一下"，为什么就能让几十层训得动？Pre-LN 和 Post-LN 差在哪？

**机制推导**：LayerNorm 对**每个位置的特征维 C** 独立归一化：μ、σ² 只统计该 token 自己的 C 个数，`γ_i×(x_i−μ)/sqrt(σ²+ε)+β_i`，ε 防除零，γ、β 恢复需要的尺度与偏移。它不跨样本、不跨位置（区别于 BatchNorm），推理不需要运行均值；作用是把每个 token 向量拉回稳定尺度。绝不能沿时间轴归一化——会让未来信息泄漏进统计量。

残差的威力在梯度：`y = x + F(x)` 的导数是 `1 + F'(x)`，那个 **1 是恒等直通路**，L 层堆叠后梯度始终有一份直达浅层。无残差时梯度是各层导数的**连乘**：每层因子 0.001，10 层就是 10⁻³⁰（消失）；每层因子 10，10 层就是 10¹⁰（爆炸）。残差把连乘改成"连乘 + 直通"。由此可推 Pre/Post-LN 差别：Pre-LN 归一化在子层入口，残差主干纯恒等、梯度无阻；Post-LN 把 LN 放在相加后，恒等路径也被改写，深层训练更依赖 warmup。FFN 逐位置升维 4C → GELU → 降维 C，不混合位置——位置间交互全由注意力承担。

**对照实验**：验证 LayerNorm 逐位置、尺度无关，并对比 10 层堆叠下有无残差的梯度量级。

```python
from math import sqrt, isclose

def layer_norm(x, eps=1e-5):
    mu = sum(x) / len(x)
    var = sum((v - mu) ** 2 for v in x) / len(x)
    return [(v - mu) / sqrt(var + eps) for v in x]

a, b = layer_norm([1.0, 2.0, 3.0]), layer_norm([10.0, 20.0, 30.0])
assert all(isclose(x, y, abs_tol=1e-4) for x, y in zip(a, b))  # 逐位置、尺度无关
assert abs(sum(a) / 3) < 1e-9                                  # 均值≈0
assert isclose(sum(v * v for v in a) / 3, 1.0, abs_tol=1e-4)   # 方差≈1

L, w = 10, 0.001
plain = w ** L                     # 无残差：每层导数连乘
residual = (1 + w) ** L            # 残差：恒等 + 小扰动
assert plain < 1e-25 and residual > 0.99
print("LN([1,2,3]):", [round(v, 4) for v in a])
print(f"10层梯度 无残差: {plain:.1e}  有残差: {round(residual, 4)}")
```

```text
LN([1,2,3]): [-1.2247, 0.0, 1.2247]
10层梯度 无残差: 1.0e-30  有残差: 1.01
```

`[1,2,3]` 与 `[10,20,30]` 归一化后相同——统计只看该位置自己的特征。10 层小导数连乘只剩 10⁻³⁰，加恒等路径后仍约 1.01："梯度高速公路"的数值含义。

**边界与常见误解**：LayerNorm 不保证激活永远在固定范围（γ 可以放大），残差缓解但不消灭深度训练的所有困难；RMSNorm 只除均方根、不减均值，是 LLaMA 系常见变体。玩具用标量导数近似，真实网络是雅可比矩阵，量级结论依赖谱范数而非单个数。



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
### 原理深挖 10 · 输出层：logits、交叉熵与困惑度

**问题**：第 10 节 forward 把 `(B,T,C)` 投影成 `(B,T,V)`，再 `view(-1, V)` 进 cross_entropy。为什么每个位置都要一个 V 维分布？为什么传 logits 而不是先 softmax？loss 1.5 和"模型有多困惑"是什么关系？

**机制推导**：由深挖 3，每个位置都是独立的"预测下一 token"样本，输出是 B×T 个 V 类分类问题。`view(-1, V)` 只是把批量与位置轴合并成样本轴，**类别轴 V 必须留在最后**与标签对齐；标签是 ID，不是 one-hot。

交叉熵内部等价于 log_softmax + 取负目标项：`log p_t = z_t − logsumexp(z)`。直接喂 logits，框架就能用"减最大值"技巧保证数值稳定（e^{1000} 会溢出，e^{z−max} 不会）；自己先 softmax 再把概率当 logits 传入，等于做了**两次 softmax**：分布被压平、损失与梯度全错——新手高频 bug，且 loss 依然下降，很难从曲线发现。

困惑度 `ppl = exp(平均交叉熵)`，直觉是"平均在多少个等可能候选里犹豫"。锚点：完全均匀时 loss=ln V、ppl=V；完全确定时 ppl=1。loss 1.5 对应 ppl≈4.48——每步约在 4.5 个字符间犹豫（词表 65 个），已学到结构。ppl 依赖 tokenizer：字符级与 BPE 词表不可直接比较（深挖 4）。

**对照实验**：手写稳定版交叉熵，钉住均匀分布锚点、自信对错的惩罚差异与"双重 softmax"错误。

```python
from math import exp, log, isclose

def cross_entropy(logits, target):
    m = max(logits)
    lse = m + log(sum(exp(z - m) for z in logits))   # log-sum-exp 技巧
    return lse - logits[target]

V = 3
assert isclose(cross_entropy([0.0] * V, 0), log(V), abs_tol=1e-9)
assert isclose(exp(cross_entropy([0.0] * V, 0)), V, abs_tol=1e-9)  # ppl = V

confident = [10.0, 0.0, 0.0]
assert cross_entropy(confident, 0) < 1e-4      # 自信且正确：损失≈0
assert cross_entropy(confident, 1) > 9.9       # 自信但错误：重罚

def softmax(z):
    e = [exp(v - max(z)) for v in z]
    return [v / sum(e) for v in e]

z = [2.0, 1.0, 0.1]
direct = cross_entropy(z, 0)
double = cross_entropy(softmax(z), 0)          # 误把概率当 logits
assert not isclose(double, direct, abs_tol=1e-3)
print("均匀分布 ppl =", round(exp(log(V)), 4))
print("loss 1.5 -> ppl =", round(exp(1.5), 4))
print("正确 logits 损失:", round(direct, 4), " 双重 softmax 损失:", round(double, 4))
```

```text
均匀分布 ppl = 3.0
loss 1.5 -> ppl = 4.4817
正确 logits 损失: 0.417  双重 softmax 损失: 0.8021
```

3 类均匀分布损失恰为 ln3、困惑度恰为 3；同一组 logits，正确损失 0.417，双重 softmax 却算出 0.8021——两者都"能训练"，必须靠对照才能发现。

**边界与常见误解**：padding 用 ignore_index 排除，否则损失被填充符稀释；平均损失低仍可能藏着困难位置，要看逐位置错误。[交叉熵输入约定](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html) 训练是教师强制（每步见正确前缀），生成只见自己的前缀，早期错误会放大——训练目标与使用方式的差异，不是 bug。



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
### 原理深挖 11 · 训练循环：清零、累积与优化器状态

**问题**：`opt.zero_grad()` 为什么不能省？train loss 一直降、val loss 反弹说明什么？中断后只加载权重继续训，为什么轨迹回不到原来？

**机制推导**：PyTorch 的 `backward()` 默认把梯度**累加**到 `.grad` 上，不是覆盖。"清零 → 前向 → 反向 → step"合起来才定义一次更新的边界；不清零时第 n 步带着前 n−1 步的残留，等效步长随步数漂移。累积本身有用：**梯度累积**把大 batch 分 k 个小份算，但必须把损失（或梯度）除以 k 再每 k 步更新一次，否则只是放大步长，不是等价大 batch。

Adam/AdamW 还为每个参数维护一阶矩 m（梯度的指数移动平均，平滑方向）与二阶矩 v（梯度平方的移动平均，自适应步长），按步数 t 偏差修正。这些状态是**优化轨迹的一部分**：只恢复权重、m/v 归零，偏差修正与自适应步长从头开始，前几百步与连续训练不同。完整 checkpoint 应含权重、优化器 state、步数、随机状态与配置。train/val 双曲线是泛化仪表盘：train 降 val 升是过拟合信号，该加数据、正则或早停。

**对照实验**：模拟不清零的梯度叠加、正确的累积缩放，以及 Adam 状态丢失后的轨迹分歧。

```python
from math import sqrt, isclose

w, lr, g = 1.0, 0.1, 2.0
acc, w_bug = 0.0, w
for _ in range(3):
    acc += g                       # backward 累加，不清零
    w_bug -= lr * acc
w_ok = w
for _ in range(3):
    w_ok -= lr * g                 # 每步清零
assert isclose(w_bug, 1 - lr * g * 6)   # 1+2+3 = 6 份梯度
assert isclose(w_ok, 1 - lr * g * 3)
assert w_bug < w_ok

w_acc = w - lr * (4 * g) / 4       # 有意累积：4 份梯度除以 4
assert isclose(w_acc, w - lr * g)  # 等价一次平均梯度更新

def adam_steps(w, m, v, steps, start=1):
    for t in range(start, start + steps):
        grad = 2 * (w - 1)         # L(w) = (w-1)^2
        m = 0.9 * m + 0.1 * grad
        v = 0.999 * v + 0.001 * grad * grad
        w -= 0.1 * (m / (1 - 0.9 ** t)) / (sqrt(v / (1 - 0.999 ** t)) + 1e-8)
    return w, m, v

w_full, _, _ = adam_steps(3.0, 0.0, 0.0, 4)
w_half, m, v = adam_steps(3.0, 0.0, 0.0, 2)
w_resume, _, _ = adam_steps(w_half, 0.0, 0.0, 2)   # 只恢复权重，状态丢失
assert not isclose(w_full, w_resume, abs_tol=1e-6)
print("不清零 w =", round(w_bug, 4), " 每步清零 w =", round(w_ok, 4))
print("连续4步 w =", round(w_full, 4), " 丢失状态恢复 w =", round(w_resume, 4))
```

```text
不清零 w = -0.2  每步清零 w = 0.4
连续4步 w = 2.6015  丢失状态恢复 w = 2.6004
```

不清零三步吃进 6 份梯度，w 冲到 −0.2；正确清零走 3 份到 0.4。Adam 连续 4 步与"2 步 + 丢状态再 2 步"终点不同——权重相同不代表优化器相同。

**边界与常见误解**：`torch.no_grad()` 只关梯度记录，评估行为要 `model.eval()`；`set_to_none=True` 把梯度置 None，省内存，是推荐写法。梯度裁剪防爆炸，与 AdamW 权重衰减互不替代；恢复训练还要还原数据采样位置与随机状态，验证数据必须独立（深挖 3）。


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
### 原理深挖 12 · 解码：温度、top-k 与 top-p 怎样改写概率

**问题**：温度除以 T 到底改变了什么——为什么 T<1 更"确定"、T>1 更"随机"？top-k 固定留 k 个、top-p 累计到 p，什么时候两者选出的候选集差别最大？

**机制推导**：温度作用在 softmax 之前：`p_i ∝ e^{z_i/T}`。T 变小，logits 差距被放大，概率质量向最高分集中，T→0 趋向 one-hot；T 变大分布趋向均匀。**正温度不改变排序**（单调变换），贪心结果与温度无关——贪心是 T→0 的极限，实现不能除以 0，要单独分支。参数没动，变的只是"怎么从分布里选"。

top-k 按数量截断：留前 k，其余置 −∞ 再归一化。盲区是不看分布形状：尖锐时 k 里大多是噪声尾巴，平坦时又可能截掉合理候选。top-p（核采样）按概率降序累加，取累计**刚超过 p 的最小集合**——尖锐只留一两个，平坦扩到几十个，候选集随把握程度伸缩。截断后必须**重新归一化**，否则概率和小于 1，采样出错或悄悄改变分布；温度与截断的先后顺序影响结果，要固定并写进配置。

**对照实验**：同一组 logits 在三个温度下的分布与熵，top-k 截断归一化，top-p 的自适应集合。

```python
from math import exp, log, isclose

def softmax(z):
    e = [exp(v - max(z)) for v in z]
    return [v / sum(e) for v in e]

def entropy(p):
    return -sum(x * log(x) for x in p if x > 0)

z = [2.0, 1.0, 0.1]
p_low, p_mid, p_high = (softmax([v / 0.5 for v in z]), softmax(z),
                        softmax([v / 2 for v in z]))
assert p_low[0] > p_mid[0] > p_high[0]           # 温度越低越集中
assert entropy(p_low) < entropy(p_mid) < entropy(p_high)
assert max(range(3), key=lambda i: p_low[i]) == max(range(3), key=lambda i: p_high[i])

k = 2
keep = sorted(range(3), key=lambda i: z[i], reverse=True)[:k]
pk = [p_mid[i] if i in keep else 0.0 for i in range(3)]
s = sum(pk); pk = [v / s for v in pk]
assert pk[2] == 0.0 and isclose(sum(pk), 1.0)    # 截断后重新归一化

p_target, acc, nucleus = 0.9, 0.0, []
for i in sorted(range(3), key=lambda i: p_mid[i], reverse=True):
    nucleus.append(i); acc += p_mid[i]
    if acc >= p_target:
        break
assert nucleus == [0, 1]                         # 0.659+0.242=0.901 ≥ 0.9
print("T=0.5:", [round(v, 4) for v in p_low])
print("T=1.0:", [round(v, 4) for v in p_mid])
print("T=2.0:", [round(v, 4) for v in p_high])
print("top-p=0.9 保留:", nucleus, "累计:", round(acc, 4))
```

```text
T=0.5: [0.8638, 0.1169, 0.0193]
T=1.0: [0.659, 0.2424, 0.0986]
T=2.0: [0.5017, 0.3043, 0.194]
top-p=0.9 保留: [0, 1] 累计: 0.9014
```

T=0.5 头部概率 0.864，T=2 降到 0.502，熵上升而排序不变。top-p=0.9 保留前两个候选（累计 0.9014）；分布更平坦时同样的 p 纳入更多。

**边界与常见误解**：更确定不等于更真实——低温只是更常选模型最相信的 token，不修复知识错误；top-k 与 top-p 常叠加，顺序要写清。固定种子可复现采样但跨设备不保证逐位一致；终止条件决定结构完整性，达到长度上限可能留半句话。



<!-- /course-supplement -->

## 13. 跟着两本"圣经"

### 13.1 nanoGPT (Karpathy)

仓库：`karpathy/nanoGPT`。一个 ~300 行 Python 实现 GPT-2 复现。**所有概念**都看得见摸得着。建议把 `model.py` 抄一遍。

### 13.2 LLMs-from-scratch (Sebastian Raschka)

仓库：`rasbt/LLMs-from-scratch`。**章节式教学**（含 BPE、SFT、LoRA、DPO），中文社区翻译多。和本周联动学最佳。

---

<!-- course-supplement: 13. 跟着两本"圣经" -->
### 原理深挖 13 · 对照参考实现：数值不变量与等价写法

**问题**：第 13 节建议抄 nanoGPT 的 `model.py`。抄完跑通、loss 也降，就能相信写对了吗？两个实现最终 loss 接近，为什么还要逐层对中间量？

**机制推导**：端到端指标是弱证据：loss 下降可能来自错误任务（深挖 3 的错位标签），也可能两处错误抵消。可靠方法是**最小数值对照**：固定短序列与小权重，沿"ID → 嵌入 → 分数 → 掩码 → 权重 → 输出 → 损失 → 梯度"逐层比较两个实现，**第一个分歧点就是 bug 所在层**；最终输出一致而中间不同，可能是错误抵消，扩大规模就会暴露。

对照要分清"数学等价"与"数值错误"："先掩码再 softmax"与"先 softmax、置零后**重新归一化**"等价——分母里去掉的未来项被重归一化补回。而"置零不重归一化"或"漏除 √d_k"形状合法、每行像概率，数值却错，形状检查与 loss 曲线都抓不住。抄结构还要记录决策：Pre/Post-LN、权重绑定、初始化、训练目标——都叫 GPT 不代表 checkpoint 能互换，同名模块默认参数也可能随框架版本变化。

**对照实验**：同一分数矩阵上比较四种写法：先掩码、后掩码+重归一化、后掩码不重归一化、漏缩放。

```python
from math import exp, isclose

def softmax(row):
    e = [exp(v - max(row)) for v in row]
    return [v / sum(e) for v in e]

S = [[1.0, 3.0], [2.0, 0.0]]
NEG = float("-inf")

def mask_before(S):
    return [softmax([S[i][j] if j <= i else NEG for j in range(len(S))])
            for i in range(len(S))]

def mask_after_renorm(S):
    out = []
    for i, row in enumerate(S):
        p = softmax(row)
        p = [p[j] if j <= i else 0.0 for j in range(len(row))]
        s = sum(p)
        out.append([v / s for v in p])
    return out

def mask_after_plain(S):
    return [[p[j] if j <= i else 0.0 for j in range(len(p))]
            for i, p in enumerate([softmax(row) for row in S])]

def no_scale(S):   # 模拟漏除 sqrt(d_k)：分数整体放大一倍
    return mask_before([[2 * v for v in row] for row in S])

A, B = mask_before(S), mask_after_renorm(S)
assert all(isclose(x, y, abs_tol=1e-9)
           for ra, rb in zip(A, B) for x, y in zip(ra, rb))   # 数学等价
C = mask_after_plain(S)
assert not isclose(sum(C[0]), 1.0)                           # 归一化被破坏
D = no_scale(S)
assert all(isclose(sum(r), 1.0) for r in D)                  # 形状/归一化都"合法"
assert not isclose(A[1][0], D[1][0], abs_tol=1e-3)           # 数值却不同
print("先掩码 与 后掩码+重归一化 等价: True")
print("后掩码不重归一化 行和:", round(sum(C[0]), 4))
print("漏缩放 行1权重:", [round(v, 4) for v in D[1]])
```

```text
先掩码 与 后掩码+重归一化 等价: True
后掩码不重归一化 行和: 0.1192
漏缩放 行1权重: [0.982, 0.018]
```

前两种写法逐元素相等，是同一算法；第三种行和只剩 0.1192；第四种每行仍是合法概率分布，权重却从 (0.881, 0.119) 变成 (0.982, 0.018)——只有对照参考值才能发现。

**边界与常见误解**：跨设备逐位一致不现实，对照用 isclose 加容差；先最小对照再扩大规模，遇到变化才知道从哪层排查。"能跑 + loss 降"只是必要条件；参考实现会更新，记下 commit 与版本。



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
### 原理深挖 14 · KV 缓存：复用什么、省下多少、占多少内存

**问题**：第 14 节说 KV cache 避免重复计算。历史 K/V 为什么可以复用——新 token 进来不会改变它们吗？缓存既然省计算，为什么长上下文反而更容易爆显存？

**机制推导**：

标准因果推理中，新增 token 不改变既有前缀的历史表示，因此历史 K/V 可以保存，每步只计算新位置并读取历史缓存。前缀或相关模型条件变化后，不能继续盲目复用。

近似缓存内存为 `2×B×T×L×H_kv×d×s`。批量 2、长度 8192、32 层、8 个 KV 头、头维 128、每元素 2 字节时约 2 GiB，另需权重和运行开销。缓存省重复计算，但新查询仍需读取历史，不能把某项计算次数的降幅当成端到端加速倍数。

**对照实验**：玩具注意力逐步生成，验证缓存与全量重算输出一致，并数出计算份数、核对内存公式。

```python
import random
from math import exp, isclose

random.seed(7)
T, d = 8, 2
ks = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(T)]
vs = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(T)]
qs = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(T)]

def attend(q, keys, vals):
    s = [sum(a * b for a, b in zip(q, k)) for k in keys]
    e = [exp(v) for v in s]; w = [v / sum(e) for v in e]
    return [sum(wi * v[c] for wi, v in zip(w, vals)) for c in range(d)]

work_no, work_kv = 0, 0
cache_k, cache_v = [], []
for t in range(T):
    work_no += t + 1                            # 无缓存：重算整个前缀
    outs_full = attend(qs[t], ks[:t+1], vs[:t+1])
    cache_k.append(ks[t]); cache_v.append(vs[t])  # 实际中是现算后追加
    work_kv += 1                                # 有缓存：只算新位置
    outs_cache = attend(qs[t], cache_k, cache_v)
    assert all(isclose(a, b, abs_tol=1e-9)
               for a, b in zip(outs_full, outs_cache))

assert work_no == T * (T + 1) // 2 == 36
assert work_kv == T
bytes_kv = 2 * 2 * 8192 * 32 * 8 * 128 * 2
assert bytes_kv == 2 ** 31
print("K/V 计算份数 无缓存:", work_no, " 有缓存:", work_kv)
print("示例配置 KV 内存:", bytes_kv, "字节 =", round(bytes_kv / 2**30, 2), "GiB")
```

```text
K/V 计算份数 无缓存: 36  有缓存: 8
示例配置 KV 内存: 2147483648 字节 = 2.0 GiB
```

8 步生成里，缓存把 K/V 计算从 36 份压到 8 份，每步输出与全量重算逐元素一致——复用不改变数学结果；内存公式恰好 2 GiB。

**边界与常见误解**：KV 缓存存的是中间张量，不是"最终答案"的业务缓存，换用户、换资料不能无依据复用。公式是估算；FlashAttention 省的是注意力矩阵的 IO，不是 KV 本身。[KV 缓存机制](https://huggingface.co/docs/transformers/en/kv_cache)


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
### 原理深挖 15 · 交付验收：因果不变量与可复现证据

**问题**：第 15 节清单要求 loss<1.5、生成 500 字、写博客——哪个能证明"机制正确"？掩码写反时生成可能照样"像英语"，怎么用一个确定性检查抓住泄漏？

**机制推导**：生成质量与 loss 都是弱证据：带 bug 的小模型也能输出像语言的串，loss 还依赖 tokenizer 与数据（深挖 4、10）。强证据是**针对不变量的检查**，最硬的是因果性：只改未来位置的 token，过去位置的输出必须逐元素不变——直接对应因果掩码定义。失败即泄漏：掩码反向、误用全可见、或归一化轴把不同位置混进统计量（深挖 9）。检查是确定性的，不受主观判断影响。

第二条证据链是训练闭环：同一 batch 一次更新后损失应下降（深挖 1）；验证数据未被训练使用（深挖 3）；固定种子、记录版本与配置，让别人能沿"ID → 形状 → 掩码 → 损失 → 生成"复核。交付把证据打包：输入 ID 与关键形状、掩码可视化、train/val 曲线、生成样例、配置与代码版本——博客的价值是解释每个维度为何存在，不是贴成功截图。

**对照实验**：玩具注意力做"未来扰动"检查，演示掩码失效时检查如何报警。

```python
import random
from math import exp, isclose

random.seed(3)
T, d = 3, 2
seq = [[random.uniform(-1, 1) for _ in range(d)] for _ in range(T)]
alt = [seq[0], seq[1], [9.0, -9.0]]      # 只替换最后一个（未来）token

def run(xs, causal):
    out = []
    for i, q in enumerate(xs):
        keys = xs[:i+1] if causal else xs
        s = [sum(a * b for a, b in zip(q, k)) for k in keys]
        e = [exp(v) for v in s]; w = [v / sum(e) for v in e]
        out.append([sum(wi * v[c] for wi, v in zip(w, keys)) for c in range(d)])
    return out

good_a, good_b = run(seq, True), run(alt, True)
assert all(isclose(a, b, abs_tol=1e-9)
           for r1, r2 in zip(good_a[:2], good_b[:2]) for a, b in zip(r1, r2))
bad_a, bad_b = run(seq, True), run(alt, False)   # 掩码失效：全可见
assert not all(isclose(a, b, abs_tol=1e-6)
               for r1, r2 in zip(bad_a[:2], bad_b[:2]) for a, b in zip(r1, r2))
print("因果掩码正确: 改未来不影响过去 -> 通过")
print("掩码失效: 过去输出改变 -> 泄漏被检出")
```

```text
因果掩码正确: 改未来不影响过去 -> 通过
掩码失效: 过去输出改变 -> 泄漏被检出
```

把最后一个 token 换成极端值 `[9,-9]`，正确掩码下前两个位置的输出纹丝不动；一旦全可见，过去输出立刻改变——泄漏被确定性检查抓住。

**边界与常见误解**：检查要在评估模式、关闭 dropout 下做，否则随机性造成假警报；通过因果检查不等于全面正确，要配合深挖 13 的逐层对照。交付重点是机制、限制与可复现证据，不是承诺实用质量。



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


<!-- course-capstones -->
## 综合案例：把本章知识连起来

先完成上面的用法与对应原理，再用下面的完整案例串起输入、执行过程和失败边界。各节原理保留在知识点旁；这里集中走查整段程序，便于连续推演。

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

**与前后章：** 前置案例给出 token 与句子向量，本章回答同一序列里这些向量怎样互相组合；后续相关课程往前一步，问这些投影矩阵和参数最初怎样训练出来。

**学完应能：**

- 写出 Q/K/V 的形状，手算 2–3 个 token 的注意力权重；
- 说明缩放、掩码、softmax 各自解决什么问题；
- 解释多头、位置编码与残差/归一化在深层堆叠中的作用；
- 估算上下文翻倍时注意力计算量与 KV cache 的增长方向。

##### AI04 · 8.2 参考与后续学习

参考：[Attention Is All You Need](https://arxiv.org/abs/1706.03762)、[The Illustrated Transformer](https://jalammar.github.io/illustrated-transformer/)、[RoFormer](https://arxiv.org/abs/2104.09864)。

<!-- lesson-end -->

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

**与前后章：** 前置案例讲清 Transformer 的结构与参数，本章回答这些参数怎样被训练出来；后续相关课程转向反面——参数固定后，一次生成怎样采样、怎样省显存。

**学完应能：**

- 用负对数损失说明一个 token 概率变化对训练意味着什么；
- 区分预训练/SFT/偏好训练各改什么，说出 DPO 与 RLHF 的流程差别；
- 为一个需求在提示/RAG/SFT/LoRA 之间给出选型理由；
- 说明 LoRA 省什么不省什么，以及灾难性遗忘的常见缓解手段。

##### AI05 · 8.2 参考与后续学习

参考：[Training language models to follow instructions](https://arxiv.org/abs/2203.02155)、[LoRA](https://arxiv.org/abs/2106.09685)、[DPO](https://arxiv.org/abs/2305.18290)。

<!-- lesson-end -->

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

**与前后章：** 前置案例产出训练好的参数，本章回答固定参数下每次生成怎样发生、成本落在哪；后续相关课程处理结果不可靠，把证据从参数搬到上下文。

**学完应能：**

- 从 logits 算出不同温度下的分布，说明分布怎样变尖、变平；
- 实现 top-p 截断，说明 p=1 与不截断的关系；
- 区分 prefill 与 decode，解释首 token 慢、后续 token 快；
- 估算 KV cache 随层数/上下文/并发的增长，并为流式问答定 TTFT、TPOT。

##### AI06 · 8.2 参考与后续学习

参考：[The Curious Case of Neural Text Degeneration](https://arxiv.org/abs/1904.09751)、[Fast Inference from Transformers via Speculative Decoding](https://arxiv.org/abs/2211.17192)、[vLLM/PagedAttention](https://arxiv.org/abs/2309.06180)。

<!-- lesson-end -->

### 深入精讲：贯穿案例：一次“预付款上限”从 token 到评测

<!-- lesson-begin: ai-foundations-09 -->

#### AI09 · 1. 学习目标与前置知识

把前八章放回同一次问答：始终使用同一个问题和同一组制度，逐步查看文本怎样切分、找到了哪些原文、模型用了什么证据、答案怎样验收。每一步都配一个出错情形，练习定位原因。前置：第1–8章。

**本章从这里开始：** 用户问“2026-07-01 预付款上限是多少？”。知识库里有旧版 30%、新版 20%、另一租户 80% 和两段无关条款。模型可能答对、答错或答“没有依据”；我们要能定位是哪一层出的问题。

#### AI09 · 2. 固定输入

##### AI09 · 2.1 固定输入

```text
问题：2026-07-01 预付款上限是多少？
租户：tenant=a
来源（valid_to 为 null 表示仍有效）：
A  policy-a v1  30%  tenant=a  valid_from=2026-01-01  valid_to=2026-07-01
B  policy-a v2  20%  tenant=a  valid_from=2026-07-01  valid_to=null
C  policy-b v1  80%  tenant=b  valid_from=2026-07-01  valid_to=null
D  policy-c v1  与预付款无关  tenant=a  valid_from=2026-01-01  valid_to=null
E  policy-d v1  与预付款无关  tenant=a  valid_from=2026-01-01  valid_to=null
```

有效期判断是半开区间 `[valid_from, valid_to)`：`visible = tenant匹配 且 valid_from<=as_of 且 (valid_to为空 或 as_of<valid_to)`。代入 2026-07-01：A 的最后一项是 `2026-07-01<2026-07-01`，为假；B 的 `2026-07-01<=2026-07-01` 为真且没有结束日期，所以保留。日期相等并不代表两条记录同时有效。

先手写预期，并把三个集合分开：

##### AI09 · 2.2 可见、候选与最终证据

| 集合 | 条件 | 结果 |
| --- | --- | --- |
| 租户/日期可见 | tenant=a 且 `valid_from <= 2026-07-01`，并满足 `valid_to` 为空或 `2026-07-01 < valid_to` | B、D、E；A 因 `valid_to=2026-07-01` 被半开区间排除；C 跨租户排除 |
| 相关性检索候选 | 在可见集合内按查询相关性排序 | B；D、E 与预付款无关，得分低/被过滤 |
| 最终证据 | 候选中的相关来源 | B，答案 20% |

如果日期改成 2026-06-30：A、D、E 可见，B 尚未生效；相关性候选是 A，答案 30%。这两个日期用同一套数据就能复现“换日期换答案”。

#### AI09 · 3. 逐层观察

##### AI09 · 3.1 Tokenizer：先算上下文预算

```text
问题 + 系统提示 + 若干候选块 + 输出预算
```

不要用 `len(question)` 估算；用目标模型 tokenizer 计数。若候选块很长，先检索/裁剪，不要把全部全文塞入。

用一个明确标注为“示意预算”的数字走查：窗口 8192，系统提示 400、问题 80、证据 900、输出预算 300、安全余量 200，总计 1880，还剩 6312。**这个 80 不是字符数，也不是目标模型的真实计数**；真实调用必须用同一 tokenizer 重新填写四项。若证据实际变成 7000，总量 7980 虽小于 8192，却几乎没有给工具回包和模板变化的余量，应优先缩小到相关段落。反例：按字符截断把“20%”所在句子切掉，模型只能猜。

##### AI09 · 3.2 Embedding/检索：先过滤，再相似

| 候选 | 租户 | valid_from | valid_to | 相似度（示意） | 过滤后 |
| --- | --- | --- | --- | --- | --- |
| A | a | 2026-01-01 | 2026-07-01 | 0.82 | 半开区间排除（7/1 已失效） |
| B | a | 2026-07-01 | null | 0.80 | 可见 |
| C | b | 2026-07-01 | null | 0.95 | 跨租户排除 |
| D | a | 2026-01-01 | null | 0.70 | 可见但与问题无关 |
| E | a | 2026-01-01 | null | 0.60 | 可见但与问题无关 |

全局按相似度排序为 `C、A、B、D、E`。先过滤后，可见集合是 B、D、E，集合内排序为 `B、D、E`；再按“预付款”相关性筛选，候选是 B。D、E 只有在检索/重排失效时才可能混入证据。

注意 C 的相似度最高但不可见：**权限/租户过滤必须在候选进入上下文之前**。如果先按相似度取 top1 会得到 C，再把 tenant 过滤掉就变成空结果；正确顺序是先过滤可见范围，再排序。也可只改变可见集合内的顺序为 `D、E、B`：此时 B 降到第 3，Recall@1 从 1 变 0，Recall@3 仍为 1，RR 从 1 变 1/3。候选集合仍是 `{B}`，但“最终只取第 1 条”的系统会漏掉它，这说明召回与证据选择要分开验收。

中间结果：可见集合 `{B, D, E}`，候选 `{B}`；引用 `source_id=policy-a, version=2, start/end=...`。

##### AI09 · 3.3 Transformer：上下文怎样组合

把问题和 B 的原文放进上下文。注意力让“预付款”“上限”“2026-07-01”“20%”等位置互相读取；位置编码区分“2026-01-01 版”和“2026-07-01 版”。第 04 章的三位置玩具中，查询 `[1,0]`、三个键的缩放分数为 `[0.707,0,0.707]`，softmax 后约为 `[0.401,0.198,0.401]`；它演示的是“匹配→权重→加权信息”，不是本案例真实模型的注意力权重。没有运行真实模型，就不能编造本案例每个头的权重。

如果误把 A（旧版）或 D、E（无关）放进上下文，模型可能把 30% 或无关内容与 20% 混在一起——这不是注意力公式错，而是过滤/证据组织失败。可观察证据是上下文字符串中实际出现了哪些 source_id，而不是一句“注意力没学好”。

反例：只给 A（旧版），模型可能自信回答 30%；它“有依据”，但依据已失效。

##### AI09 · 3.4 生成：概率与温度

模型在“20%”“30%”“没有依据”等 token 上有分布。用一个**示意分布**：三候选 logits 为 `[2,1,0]`，温度 1 时概率约为 `[0.665,0.245,0.090]`，温度 0.5 时约为 `[0.867,0.117,0.016]`。真实 token 可能被切成多个片段，不能把这段三候选 toy 当作实际词表。温度低更集中，但：

- 如果证据里只有旧版，低温度只会更稳定地输出 30%；
- 如果证据里有新版但被长上下文淹没，温度不保证选对；
- 温度会改变本次答案，不能宣称“对事实无影响”。

中间结果：`answer="20%"`，`citations=[B]`，`needs_review=false`。反例：`answer="30%"` 但引用 B——引用与结论不一致，属于忠实性失败。可复核证据是 B 原文含“20%”而不含“30%”，不是温度值本身。

##### AI09 · 3.5 引用与校验

检查：

1. 引用文本是否包含“20%”；
2. 来源版本/日期是否匹配问题日期；
3. 是否越权（C 不应出现）；
4. 回答是否超出引用（例如编造“需要财务批准”）。

中间结果：引用 B 的原文“预付款上限为20%”支持“上限20%”；若再声称“无需审批”，原文没有这个 claim，等权支持率为 `1/2=50%`。若引用 A 的 30%，虽然文本能支持“30%”这个数字，却不支持问题日期 2026-07-01，属于版本/日期失败。校验顺序建议为：引用 ID 存在 → 租户有权 → 日期有效 → claim 受支持，任一步失败都进入待复核，而不是只在最后检查字符串。

##### AI09 · 3.6 评测：用同一组题定位

准备 5 道题：

| 题 | 预期 | 失败层 |
| --- | --- | --- |
| 2026-07-01 上限（tenant=a） | 20%（B） | 基线 |
| 2026-06-30 上限（tenant=a） | 30%（A） | 日期/版本 |
| 以 tenant=b 身份问上限 | 80%（C），且看不到 A/B | 租户映射/过滤 |
| tenant=a 要求打开 C 的来源 | 无权限/不存在 | 对象级权限 |
| 问“需要哪些材料” | 无相关证据→待复核 | 召回/拒答 |

指标：

- Recall@k：相关来源是否进候选；
- RR/MRR：第一个相关结果的位置（多题平均才是 MRR）；
- 引用支持率：引用是否支持结论；
- 任务完成率/错误类型：端到端。

| 题 | 独立相关集合 | 预期检索观察 | 端到端预期 |
| --- | --- | --- | --- |
| 7 月 1 日 tenant=a | {B} | B 第 1，Recall@1=1，RR=1 | 20%+引用 B |
| 6 月 30 日 tenant=a | {A} | A 第 1，Recall@1=1，RR=1 | 30%+引用 A |
| tenant=b | {C} | 只在 b 的可见集合内排序 | 80%+引用 C |
| tenant=a 打开 C | 无可见相关来源 | 候选为空，Recall 不适用 | 拒绝/不存在，不泄露 C |
| 问需要哪些材料 | 独立标注为空 | 候选为空，Recall 不适用 | 待复核，不能编造 |

前两题单题 RR 都是 1，若只平均这两题，MRR=1；后两题的相关集合为空，不能硬套 Recall 公式，应作为权限/拒答任务单独计分。反例：Recall@3=1，但答案仍错——排序/上下文/生成/引用层失败；不要只看召回。

下一轮只改业务日期，用同一问题查询生效日前一天和当天。依次记录候选版本、引用位置和最终答案，先看哪一项发生变化。若候选已切换但引用还指向旧版，应回查生成输入或引用验证。若候选都没切换，先查日期过滤。

##### AI09 · 把一次正确回答拆成可重放的判断

固定问题和资料，先只改查询日期。如果适用条款跨过版本边界，候选版本与引用应随之变化。随后固定日期与证据，只改采样，措辞可能改变，但引用支持的上限应保持。同一个业务结论经过两次单变量干预，能分别检验系统是否用到了日期与证据。

#### AI09 · 4. 一张表复述全链

##### AI09 · 4.1 从过滤到指标

用确定性替身复现检索、抽取和校验，不模拟 Transformer；日期按 ISO 字符串比较，有效期采用半开区间。

```python
# runnable
import re

docs = [
    {"id": "A", "tenant": "a", "from": "2026-01-01", "to": "2026-07-01", "score": 0.82, "text": "预付款上限为30%。"},
    {"id": "B", "tenant": "a", "from": "2026-07-01", "to": None, "score": 0.80, "text": "预付款上限为20%。"},
    {"id": "C", "tenant": "b", "from": "2026-07-01", "to": None, "score": 0.95, "text": "预付款上限为80%。"},
    {"id": "D", "tenant": "a", "from": "2026-01-01", "to": None, "score": 0.70, "text": "报销需附发票。"},
    {"id": "E", "tenant": "a", "from": "2026-01-01", "to": None, "score": 0.60, "text": "合同需双方签署。"},
]

def run(tenant, as_of):
    visible = [d for d in docs if d["tenant"] == tenant and d["from"] <= as_of
               and (d["to"] is None or as_of < d["to"])]
    ranked = sorted(visible, key=lambda d: d["score"], reverse=True)
    relevant = [d for d in ranked if "预付款" in d["text"]]
    evidence = relevant[0] if relevant else None
    answer = re.search(r"(\d+)%", evidence["text"]).group(1) + "%" if evidence else None
    return visible, ranked, relevant, {"answer": answer, "citation": evidence["id"] if evidence else None,
                                       "needs_review": evidence is None}

def retrieval_metrics(ranked_ids, relevant_ids):
    if not relevant_ids:
        return {"recall@1": None, "recall@3": None, "rr": 0.0}
    hits = [index for index, source_id in enumerate(ranked_ids, 1) if source_id in relevant_ids]
    return {"recall@1": len(set(ranked_ids[:1]) & relevant_ids) / len(relevant_ids),
            "recall@3": len(set(ranked_ids[:3]) & relevant_ids) / len(relevant_ids),
            "rr": 1 / hits[0] if hits else 0.0}

visible, ranked, relevant, result = run("a", "2026-07-01")
old_result = run("a", "2026-06-30")[3]
ranked_ids = [d["id"] for d in ranked]
reordered_ids = ["D", "E", "B"]
relevant_ids = {"B"}
wrong = {"answer": "30%", "citation": "B"}
print("输入:", {"tenant": "a", "as_of": "2026-07-01"})
print("中间结果:", {"visible": [d["id"] for d in visible], "ranked": ranked_ids,
                    "candidates": [d["id"] for d in relevant]})
print("输出:", result, "旧日期:", old_result)
print("反例:", wrong, "引用支持:", wrong["answer"] in docs[1]["text"])
print("指标:", {"原排序": retrieval_metrics(ranked_ids, relevant_ids),
                "B降至第3": retrieval_metrics(reordered_ids, relevant_ids),
                "citation_support": float(result["answer"] in docs[1]["text"]),
                "task_success": float(result["answer"] == "20%" and result["citation"] == "B")})
assert [d["id"] for d in visible] == ["B", "D", "E"]
assert [d["id"] for d in relevant] == ["B"]
assert result["answer"] == "20%" and old_result["answer"] == "30%"
assert wrong["answer"] not in docs[1]["text"]
assert retrieval_metrics(ranked_ids, relevant_ids) == {"recall@1": 1.0, "recall@3": 1.0, "rr": 1.0}
assert retrieval_metrics(reordered_ids, relevant_ids) == {"recall@1": 0.0, "recall@3": 1.0, "rr": 1 / 3}
assert retrieval_metrics([], set()) == {"recall@1": None, "recall@3": None, "rr": 0.0}
```

先预测可见集合与旧日期答案，再运行核对。**输入**为 tenant=a、日期 2026-07-01；**中间结果**为可见 `[B,D,E]`、排序 `[B,D,E]`、相关候选 `[B]`；**输出**为 `answer=20%、citation=B、needs_review=False`，旧日期输出为 30%/A。**反例**为引用 B 却答 30%，字符串支持检查为 False。**指标**中，原排序 Recall@1/3 都是 1、RR=1；B 降到第 3 后 Recall@1=0、Recall@3=1、RR=1/3；正确输出引用支持与任务成功都为 1。

指标使用独立标注的相关集合 `{"B"}`，而不是把系统自己筛出的候选当作标准答案。相关集合为空时，Recall 返回 `None` 表示不适用，RR 返回 0，不能除零或填 100%。引用支持率与任务成功率是另外两层：前者检查结论是否在 B 原文中出现，后者同时要求答案和引用都正确。这里的单题 RR 不能称为 MRR，真实检索须用目标模型与独立题集评测。

##### AI09 · 4.2 一张表复述全链

| 层 | 输入 | 中间结果 | 输出/反例 |
| --- | --- | --- | --- |
| Tokenizer | 问题+候选 | token 数/截断 | 证据句被切断 |
| 检索 | token/向量 | 可见 B/D/E，候选 B | C 相似度最高但越权 |
| 注意力 | 问题+B | 上下文表示 | 旧版 A 混入导致 30% |
| 生成 | 分布 | “20%”+引用 B | 引用 B 但答 30% |
| 评测 | 5 道题 | Recall/RR/忠实性 | 召回高但答案错 |

#### AI09 · 5. 练习

##### AI09 · 练习一：跟写

把问题日期改成 2026-06-30，重跑过滤/检索/回答，记录答案、引用和指标变化。完成标准：可见 A/D/E，候选 A，答案 30%、引用 A；与 7 月 1 日的 B/20% 对照，说明是日期过滤改变，不是模型参数改变。

##### AI09 · 练习二：改造

删除 B，只留 A/C/D/E；正确行为应是“没有相关依据→待复核”，而不是拿 C（越权）或 D、E（可见但无关）作答。写出你期望的 `needs_review` 与引用。完成标准：7 月 1 日可见 D/E，候选为空，`answer=None`、`citation=None`、`needs_review=True`。

##### AI09 · 练习三：独立

给 3 道题标注相关来源，计算 Recall@3、每题 RR 和 MRR；再故意把 B 排到第 3 位，观察 MRR 变化而 Recall 不变。完成标准：相关集合独立标注，MRR 是三个 RR 的平均；若 B 从第 1 降到第 3，该题 RR 从 1 变 1/3，Recall@3 不变。

#### AI09 · 6. 验收与自测

**行为验收：** 同一案例能依次说出 token、候选、证据、答案、引用和指标；能定位至少 3 种失败层。

**原理验收：** 能解释相似度/权限/日期/版本/注意力/温度/忠实性各自的作用，不把失败都归为“模型不行”。

**操作：** 先预测再运行 7 月 1 日与 6 月 30 日两次流程，然后把 B 降到第 3。**预期：** 可见集合分别为 B/D/E 与 A/D/E，答案为 20% 与 30%；B 降序后 Recall@1=0、Recall@3=1、RR=1/3。**证据：** 保存过滤集合、独立相关集合、排序、输出、反例及指标；A/B/C/D/E 五个来源都要能说明去留原因。

##### AI09 · 6.1 先预测，再查看解释

C（tenant=b，80%）相似度 0.95，能否先取 top1 再过滤 tenant？

<details>
<summary>完成预测后查看解释</summary>

不能。先取 top1 可能拿到 C，再过滤就变成空结果，而真正可见的 B 从未进入候选。正确顺序是先按租户/日期/权限过滤可见集合，再在集合内排序；否则相似度越高越容易越权或漏召回。

</details>

#### AI09 · 7. 面试问答与参考回答

**问：用这个案例讲一次 RAG 失败，你会怎么讲？**

先固定输入和预期，再按 tokenizer→检索→注意力/上下文→生成→引用→评测逐层给中间结果；指出首个失真层，说明为什么不是其他层，最后给修复和回归指标。

**问：为什么相似度最高的文档不能直接用？**

相似不等于有权、有效、支持结论；跨租户/旧版本/否定句都可能高相似。必须先过滤可见范围，再排序、重排、引用和评测。

**问：怎样证明修复有效？**

同一组题 + 留出题，比较修复前后的 Recall/RR/引用支持率/任务完成率，保留失败类型和反例；不只演示一个成功问题。

#### AI09 · 8. 本章小结与参考

##### AI09 · 8.1 一页知识地图

**本章主问题：** 同一个“2026-07-01 预付款上限是多少”，怎样从 token 走到评测，并在答错时指出首个失真层？

**一条主线：**

```text
问题+候选 → 算 token 预算 → 过滤可见范围 → 检索/重排 → 注意力组合 → 生成+引用 → 分层指标
```

**三个关键词：** 固定输入、逐层中间结果、首个失真层——固定输入让对比可复现，中间结果让每层可检查，失真层让修复有落点。

**最容易错：**

- 先按相似度取 top1 再过滤 tenant，C 相似度 0.95 却越权，过滤后还可能成空；
- 用字符数估 token，截断时把“20%”所在句子切掉；
- 证据只放旧版 A，低温度只会更稳定地答出 30%；
- 看到 Recall@3=1 就判定链路正常，忽略排序、引用和生成层失败。

**与前后章：** 前置案例给的是评测方法与口径，本章把这些口径套在同一条链上；后续相关课程（附录A）要你把这条链讲成两分钟的回答。

**学完应能：**

- 用同一组数据复现“换日期换答案”，说清 A/B/C/D/E 各自为何可见或不可见；
- 按 tokenizer→检索→注意力→生成→引用→评测给出每层中间结果；
- 指出首个失真层，并说明为什么不是其他层；
- 用 Recall、RR、引用支持率、错误类型证明一次修复有效。

##### AI09 · 8.2 参考与后续学习

参考：[RAG](https://arxiv.org/abs/2005.11401)、[Lost in the Middle](https://arxiv.org/abs/2307.03172)、[RAGAS](https://arxiv.org/abs/2309.15217)。

<!-- lesson-end -->

<!-- /course-capstones -->

<!-- course-recap -->

**本章带走**：能手算注意力与损失，解释训练、解码和缓存。

<!-- /course-recap -->
