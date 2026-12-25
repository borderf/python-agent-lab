# 59 从零实现 GPT 与 Transformer 原理

> 模型、检索与评测　·　深入　·　本课焦点：验证注意力看不到未来　·　首轮约 2 小时，精读约 5 小时

**模型为什么能在训练时一次看整句，却不能偷看答案？** 把句子简化成三个 token，用 A、B、C 表示。第一行拿 A 预测 B，第二行拿 A、B 预测 C。若第一行也能读到 B，就等于把答案印在题面上。

**学到什么程度**　能跟踪注意力张量的形状、因果遮罩和训练标签。高性能算子实现按目标岗位选读。

> 这一周是**整章的终极挑战**：你将不再把 LLM 当黑盒，而是亲手把 Transformer 的每一个齿轮拼起来。完成它，你看 Claude / GPT 的眼神都不一样了。

## 为什么必须从零写一遍

读 100 篇 RAG 综述不如自己训出一个 GPT 的那个下午。原因：

1. **建立心智模型**：调 prompt、做 RAG、写 Agent，本质都基于"模型怎么看 token"的直觉
2. **去神秘化**：Transformer 加起来 200 行代码，没那么玄
3. **求职资本**：项目+博客比 leetcode 抢眼

不是要你训 GPT-5，而是把"小莎士比亚 GPT"训出来——它会写"To be or not to be"风的废话，但**每一行代码你都懂**。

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

## 3. 数据：tinyshakespeare

```bash
curl -O https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt
```

约 1MB，全是莎翁戏剧。我们让模型学会接龙。

```python
text = open("input.txt").read()
print(text[:200])
```

## 4. Tokenizer：先字符级，再 BPE

把行当作正在预测的位置，列当作能读取的位置。三行允许看到的列依次为 A、AB、ABC。对禁止的格子，在 softmax 前把分数设为负无穷，取指数后它们才变成零。若只把分数改成 0，指数仍是 1，未来信息就会漏进来。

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

## 5. Embedding 层

把整数 token id 映射成 d 维稠密向量：

```python
emb = nn.Embedding(vocab_size, n_embd)
ids = torch.tensor([5, 12, 7])
print(emb(ids).shape)   # (3, n_embd)
```

理解：每个 token 学到一个"语义向量"。

## 6. Self-Attention 核心

> 读下面的实现时，跟踪一个位置怎样给其他位置分配权重，再检查未来位置的权重是否始终为零。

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

### 遮住未来位置后，为什么训练损失仍可能低得可疑？

把 A、B、C、D 切成输入 A、B、C，监督目标依次是 B、C、D。第一行可以读取 A，应该预测 B。若误把 A、B、C 同时当作逐位置目标，模型只需学会复述当前位置，即使遮罩完全正确也会得到很低的损失。手写损失时检查错位一次，使用封装好的因果语言模型时再确认内部是否已经移位，避免多移一格。

### 原理 · Embedding 与注意力：信息如何流动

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

## 12. 生成策略

| 方法 | 说明 |
|---|---|
| **贪心** | 每步取最大概率，重复严重 |
| **temperature** | <1 更确定，>1 更随机 |
| **top-k** | 只在概率前 k 中采样 |
| **top-p (nucleus)** | 累计概率到 p 内采样，更自适应 |

实战：`temperature=0.8, top_k=200` 是常用组合。

## 13. 跟着两本"圣经"

### 13.1 nanoGPT (Karpathy)

仓库：`karpathy/nanoGPT`。一个 ~300 行 Python 实现 GPT-2 复现。**所有概念**都看得见摸得着。建议把 `model.py` 抄一遍。

### 13.2 LLMs-from-scratch (Sebastian Raschka)

仓库：`rasbt/LLMs-from-scratch`。**章节式教学**（含 BPE、SFT、LoRA、DPO），中文社区翻译多。和当前课的 GPT 实现对照着学最佳。

## 14. 推理优化简介（了解即可）

| 技术 | 一句话 |
|---|---|
| **KV Cache** | 推理时缓存历史 K/V，避免重复计算 |
| **Flash Attention** | IO 感知的 attention 实现，2-4× 提速 |
| **量化 (GGUF / AWQ / GPTQ)** | 把 fp16 压成 int4，内存降 4× |
| **PagedAttention (vLLM)** | 像 OS 分页一样管理 KV，吞吐 ↑↑ |
| **Speculative Decoding** | 小模型先猜，大模型批量校验 |

llama.cpp + GGUF 让 70B 模型在你笔记本上跑成为可能。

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

## 16. 练习

1. **数据替换**：用《红楼梦》训中文小 GPT
2. **加 SFT**：手工编 100 对"指令-回答"，让模型听话
3. **加 LoRA**：只训低秩矩阵，省 10× 显存
4. **加 KV Cache**：让 generate 速度翻倍
5. **跑 Karpathy 的 GPT-2 复现**：扩到 124M 参数

<details>
<summary>原课自测清单（选做）</summary>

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

<details>
<summary>原课阶段小结存档（课序已按主线重排，此处仅供回看，可跳过）</summary>

到这里，你已经：

- **第 53 课** 知道 LLM 是什么、市场上有什么、怎么调 API
- **第 54 课** 能用 prompt 精确控制模型
- **第 61 课** 让模型动手做事（Tool Use）
- **第 56 课** 给模型外接知识库（RAG）
- **第 57 课** 能科学地评测 LLM 应用
- **第 59 课** 从零实现了 Transformer，建立了终极心智模型

</details>

## 原理复盘

### Tokenizer、Transformer 与采样解码 · 闭卷自测

1. 注意力公式里的 `1/√d_k` 是防什么问题的？如果去掉它在 `d_k = 4096` 时会发生什么？
2. 为什么“温度设为 0”在工业高并发服务里不能严格当作每次输出字符串完全一样的保证？
3. 模型为什么不能可靠地回答“strawberry 里有几个 r”？最稳的工程解法是什么？
4. 预训练、SFT、RAG 三者分别擅长解决什么问题？为什么私有制度文档更新了 10 条内容，首选 RAG 而不是立刻全参微调？
5. Top-p = 0.9 和 Top-k = 5 的核心区别是什么？

### Tokenizer、Transformer 与采样解码 · 自测参考

1. 防点积方差随维度 `d_k` 增大导致 softmax 饱和到近似 one-hot，从而梯度接近 0 无法训练。去掉后高维向量内积尺度大，`d_k=4096` 时标准差被放大 `√4096 = 64` 倍，注意力权重极易极端化。
2. 浮点运算非严格结合律：并发批次大小改变底层矩阵乘法分块累加顺序会产生末位浮点差异；当两个候选 logits 极其接近时末位差异足以改变 argmax。temp=0 只是消除主动采样随机性。
3. 模型输入单位是 token 子词块而非字符数组，字符计数信息在切分后不是直接显式序列。最稳是调用代码执行工具（Python 一行 `text.count('r')`）或程序计算，不让 LLM 心算。
4. 预训练学通用语言与世界模式；SFT 学指令遵循与输出风格；RAG 注入可更新、可引用、带权限边界的外部事实。私有制度更新频繁且需精确引用与撤权，微调既慢又难精确擦除/定位来源，RAG 改索引即可秒级生效。
5. Top-k 固定保留候选个数 k，不随概率分布形状变化；Top-p 按累计概率阈值保留最小集合，自适应保留候选数量（可能 1 个也可能 50 个）。

## 深入 · Transformer 内部结构：从 token ID 到 logits 的完整数据流

理解了注意力之后，本节把现代 Decoder-only 大模型的结构补全：Tokenizer 的三种主流算法、Embedding 与 RoPE、MHA/GQA/MQA/MLA、RMSNorm/残差/SwiGLU、Dense 与 MoE，以及一条完整的数据流。学完你应该能看着模型配置（如 `hidden_size/layers/heads/kv_heads/intermediate_size`）估算参数量与 KV Cache。

### Tokenizer：BPE、WordPiece、SentencePiece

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

### Embedding 与位置编码

- **Token Embedding**：形状 `[vocab_size, d_model]` 的可训练查表；输入 token id `i` 取第 `i` 行。输出层 `lm_head` 常与它**权重共享**（weight tying），省参数且提升泛化。
- **位置编码的三种路线**：
  1. **可学习绝对位置**（BERT/GPT-2）：`pos_emb[0..max_len]` 直接相加，简单但外推差。
  2. **正弦/余弦固定编码**（原始 Transformer）：`sin(pos/10000^{2i/d})`，无需训练但现代大模型少用。
  3. **RoPE（旋转位置编码）**：对每对维度 `(2i, 2i+1)` 按位置 `m` 旋转角度 `θ_i = m / base^{2i/d}`。旋转后 `q_m·k_n` 只依赖相对距离 `m-n`，天然适合长上下文外推；LLaMA/Qwen/DeepSeek 等主流模型采用，配合 `rope_theta`（如 1e6）支持更长窗口。
- **RoPE 的工程直觉**：Q/K 不额外加位置向量，而是在计算点积前“转一下”；推理时位置从 KV Cache 的长度继续递增；长上下文外推可调 `rope_theta` 或做位置插值（NTK/YaRN），但效果需评测验证。

### 注意力家族：MHA、GQA、MQA、MLA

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

#### KV Cache 每 token 字节数（手算）

对 MHA/GQA/MQA：`bytes = 2 × layers × kv_heads × head_dim × dtype_bytes`（K 和 V 各一份）。以 32 层、32 头、head_dim=128、fp16（2 字节）为例：

- MHA（32 KV 头）：`2×32×32×128×2 = 524,288 B = 512 KiB/token`；
- GQA（8 KV 头）：`128 KiB/token`，是 MHA 的 1/4；
- MQA（1 KV 头）：`16 KiB/token`，是 MHA 的 1/32；
- MLA（latent 512 + rope 64）：`32×(512+64)×2 = 36,864 B = 36 KiB/token`，远小于 MHA，质量接近 MHA。

注意：MLA 的 36 KiB 比 MQA 的 16 KiB 大，但比 GQA/MHA 小得多；它不是“无脑最小”，而是用略多于 MQA 的缓存换回接近 MHA 的表达力。

`examples/ai_core_lab.py` 提供 `kv_cache_bytes_per_token` 与 `kv_cache_mla_bytes_per_token`，测试覆盖 MHA/GQA/MQA/MLA 的比例关系。

### 归一化、残差、FFN 与 MoE

- **残差连接**：`x = x + Sublayer(Norm(x))`。让梯度有一条恒等路径直达浅层，几十层 Transformer 才能稳定训练。
- **LayerNorm vs RMSNorm**：LayerNorm 对每个 token 的隐藏维做减均值除标准差再缩放平移；RMSNorm 只除以均方根 `sqrt(mean(x²)+ε)` 再乘可学习缩放 `γ`，不减均值、无偏置，计算更省、训练更稳，LLaMA 等采用。Pre-LN（先 Norm 再进子层）是现代主流，Post-LN 需 warmup 更谨慎。
- **FFN**：对每个 token 独立做 `W2 · act(W1 x)`；传统 `d_ff = 4 d_model`，SwiGLU 结构为 `down_proj( SiLU(gate_proj(x)) * up_proj(x) )`，三个矩阵、中间维常取 `≈ 8/3 d_model` 以对齐参数量。FFN 通常占模型参数的大头，负责“知识存储与非线性加工”。
- **MoE（Mixture of Experts）**：把 FFN 换成 `N` 个专家 + 一个 router。每个 token 由 router 选 top-k 个专家（如 k=2）计算并加权求和；总参数量随专家数线性增长，但**每个 token 只激活少数专家**，所以计算量（FLOPs）远小于同参数量的 Dense 模型。代价：显存要装下所有专家、路由负载不均需要 auxiliary loss 或 capacity factor、分布式训练/推理通信复杂、微调时容易路由塌缩。MoE 省的是计算，不是显存。

### Decoder-only 完整数据流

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

### 动手实验

```bash
python -m examples.ai_core_lab
python -m unittest tests.test_ai_core_lab -v
```

1. 修改 `attention()` 的 `d`（如 4、64、256）与 `scale`，观察行熵与权重分布：不缩放时高维更容易接近 one-hot。
2. 打开 `causal=True`，验证位置 0 只能看到自己，未来位置权重严格为 0。
3. 调 `kv_cache_bytes_per_token` 的头数，手算 7B 模型（32 层、32 头、head_dim=128）在 32K 上下文、batch=8 下的 KV Cache 总量。
4. 跑 `python examples/transformer_torch_demo.py`（需 `pip install torch`）看一个 2 层小 Transformer 的前向与训练。

### 闭卷自测

1. BPE、WordPiece、SentencePiece 的核心区别是什么？为什么中文在 byte-level BPE 下 token 数可能偏多？
2. RoPE 为什么能让内积只依赖相对位置？长上下文外推时 `rope_theta` 起什么作用？
3. 写出 GQA 的 KV Cache 公式，并计算 80 层、64 头、8 组 KV、head_dim=128、fp16 的每 token 缓存。
4. RMSNorm 与 LayerNorm 的差异是什么？为什么现代 LLM 偏爱 Pre-RMSNorm？
5. MoE 为什么“省算力不省显存”？路由不均会带来什么问题？
6. 画出 Decoder-only 一个 Transformer Block 的数据流，标出残差与 Norm 的位置。

#### 自测参考

1. BPE 按频率合并相邻对；WordPiece 按语言模型似然增益合并并用 `##` 标记续接；SentencePiece 直接在原始文本（含空格 `▁`）上训练，可 BPE 或 Unigram。byte-level BPE 以字节为初始单元，一个汉字通常 3 个 UTF-8 字节，可能被拆成多个 token，词表没覆盖的词尤其明显。
2. 旋转矩阵使 `q_m·k_n` 展开后只含 `(m-n)` 的三角函数项；`rope_theta` 控制不同维度旋转频率的基，调大可缓解长距离旋转过快导致的周期冲突，但需配合长上下文训练/评测。
3. `2×80×8×128×2 = 327,680 B = 320 KiB/token`；32K 上下文单条序列约 10 GiB，batch=8 约 80 GiB，必须靠 GQA/MLA、量化或分页管理。
4. RMSNorm 不减均值、无偏置，只做均方根归一化再缩放；Pre-Norm 把归一化放在子层前，残差主干保持恒等路径，深层训练更稳定、对 warmup 不敏感。
5. 总参数包含所有专家所以显存要全装；每个 token 只路由 top-k 专家所以 FLOPs 低。路由不均会导致某些专家过载、其他专家闲置（负载塌缩），需要 aux loss、capacity factor、随机路由或专家并行。
6. `x → RMSNorm → Attention（Q/K/V 投影、RoPE、因果 mask、softmax、输出投影）→ +x → RMSNorm → SwiGLU FFN → +x`；堆叠 L 层后 final RMSNorm → lm_head。

<details>
<summary>难点复盘 · 试着解释案例中发生了什么</summary>

**难点 1 · 注意力的 Q、K、V 到底在做什么**

- 直觉：query 是"我在找什么"，key 是"我能被什么匹配"，value 是"我携带的信息"；QK 点积算相关性权重，再对 V 加权求和。
- 卡点：把注意力当成硬查表；它是可微的软加权，权重由训练学出来。
- 自测：为什么注意力本身对输入顺序不敏感，必须加位置编码？

**难点 2 · 为什么需要 causal mask 和 KV Cache**

- 直觉：自回归模型预测下一个 token，训练时不能看到未来，所以用下三角 mask 遮住未来位置；推理时历史 token 的 K 和 V 不变，缓存起来避免重复计算。
- 卡点：mask 加错位置导致训练泄漏；KV Cache 随上下文变长占显存。
- 自测：如果没有 causal mask，模型训练时会发生什么？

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
