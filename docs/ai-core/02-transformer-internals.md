# 02　Transformer 内部结构：从 token ID 到 logits 的完整数据流

原理 07 给了直觉，这一篇把现代 Decoder-only 大模型的结构补全：Tokenizer 的三种主流算法、Embedding 与 RoPE、MHA/GQA/MQA/MLA、RMSNorm/残差/SwiGLU、Dense 与 MoE，以及一条完整的数据流。学完你应该能看着模型配置（如 `hidden_size/layers/heads/kv_heads/intermediate_size`）估算参数量与 KV Cache。

## 1. Tokenizer：BPE、WordPiece、SentencePiece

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

## 2. Embedding 与位置编码

- **Token Embedding**：形状 `[vocab_size, d_model]` 的可训练查表；输入 token id `i` 取第 `i` 行。输出层 `lm_head` 常与它**权重共享**（weight tying），省参数且提升泛化。
- **位置编码的三种路线**：
  1. **可学习绝对位置**（BERT/GPT-2）：`pos_emb[0..max_len]` 直接相加，简单但外推差。
  2. **正弦/余弦固定编码**（原始 Transformer）：`sin(pos/10000^{2i/d})`，无需训练但现代大模型少用。
  3. **RoPE（旋转位置编码）**：对每对维度 `(2i, 2i+1)` 按位置 `m` 旋转角度 `θ_i = m / base^{2i/d}`。旋转后 `q_m·k_n` 只依赖相对距离 `m-n`，天然适合长上下文外推；LLaMA/Qwen/DeepSeek 等主流模型采用，配合 `rope_theta`（如 1e6）支持更长窗口。
- **RoPE 的工程直觉**：Q/K 不额外加位置向量，而是在计算点积前“转一下”；推理时位置从 KV Cache 的长度继续递增；长上下文外推可调 `rope_theta` 或做位置插值（NTK/YaRN），但效果需评测验证。

## 3. 注意力家族：MHA、GQA、MQA、MLA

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

### KV Cache 每 token 字节数（手算）

对 MHA/GQA/MQA：`bytes = 2 × layers × kv_heads × head_dim × dtype_bytes`（K 和 V 各一份）。以 32 层、32 头、head_dim=128、fp16（2 字节）为例：

- MHA（32 KV 头）：`2×32×32×128×2 = 524,288 B = 512 KiB/token`；
- GQA（8 KV 头）：`128 KiB/token`，是 MHA 的 1/4；
- MQA（1 KV 头）：`16 KiB/token`，是 MHA 的 1/32；
- MLA（latent 512 + rope 64）：`32×(512+64)×2 = 36,864 B = 36 KiB/token`，远小于 MHA，质量接近 MHA。

注意：MLA 的 36 KiB 比 MQA 的 16 KiB 大，但比 GQA/MHA 小得多；它不是“无脑最小”，而是用略多于 MQA 的缓存换回接近 MHA 的表达力。

`examples/ai_core_lab.py` 提供 `kv_cache_bytes_per_token` 与 `kv_cache_mla_bytes_per_token`，测试覆盖 MHA/GQA/MQA/MLA 的比例关系。

## 4. 归一化、残差、FFN 与 MoE

- **残差连接**：`x = x + Sublayer(Norm(x))`。让梯度有一条恒等路径直达浅层，几十层 Transformer 才能稳定训练。
- **LayerNorm vs RMSNorm**：LayerNorm 对每个 token 的隐藏维做减均值除标准差再缩放平移；RMSNorm 只除以均方根 `sqrt(mean(x²)+ε)` 再乘可学习缩放 `γ`，不减均值、无偏置，计算更省、训练更稳，LLaMA 等采用。Pre-LN（先 Norm 再进子层）是现代主流，Post-LN 需 warmup 更谨慎。
- **FFN**：对每个 token 独立做 `W2 · act(W1 x)`；传统 `d_ff = 4 d_model`，SwiGLU 结构为 `down_proj( SiLU(gate_proj(x)) * up_proj(x) )`，三个矩阵、中间维常取 `≈ 8/3 d_model` 以对齐参数量。FFN 通常占模型参数的大头，负责“知识存储与非线性加工”。
- **MoE（Mixture of Experts）**：把 FFN 换成 `N` 个专家 + 一个 router。每个 token 由 router 选 top-k 个专家（如 k=2）计算并加权求和；总参数量随专家数线性增长，但**每个 token 只激活少数专家**，所以计算量（FLOPs）远小于同参数量的 Dense 模型。代价：显存要装下所有专家、路由负载不均需要 auxiliary loss 或 capacity factor、分布式训练/推理通信复杂、微调时容易路由塌缩。MoE 省的是计算，不是显存。

## 5. Decoder-only 完整数据流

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
- **推理**：Prefill 一次性处理整个 prompt 并填满 KV Cache；Decode 每次只输入 1 个新 token，复用历史 KV，逐 token 生成（见第 03 篇）。
- **参数量粗算**：每层注意力约 `4 d²`（Q/K/V/O，GQA 的 K/V 更小）+ FFN（SwiGLU 约 `3 d d_ff`）+ Embedding `vocab·d`（若共享则一份）。看到 `hidden_size`、`num_layers`、`intermediate_size`、`vocab_size` 就能估算 7B/70B 量级。

## 6. 动手实验

```bash
python -m examples.ai_core_lab
python -m unittest tests.test_ai_core_lab -v
```

1. 修改 `attention()` 的 `d`（如 4、64、256）与 `scale`，观察行熵与权重分布：不缩放时高维更容易接近 one-hot。
2. 打开 `causal=True`，验证位置 0 只能看到自己，未来位置权重严格为 0。
3. 调 `kv_cache_bytes_per_token` 的头数，手算 7B 模型（32 层、32 头、head_dim=128）在 32K 上下文、batch=8 下的 KV Cache 总量。
4. 跑 `python examples/transformer_torch_demo.py`（需 `pip install torch`）看一个 2 层小 Transformer 的前向与训练。

## 7. 闭卷自测

1. BPE、WordPiece、SentencePiece 的核心区别是什么？为什么中文在 byte-level BPE 下 token 数可能偏多？
2. RoPE 为什么能让内积只依赖相对位置？长上下文外推时 `rope_theta` 起什么作用？
3. 写出 GQA 的 KV Cache 公式，并计算 80 层、64 头、8 组 KV、head_dim=128、fp16 的每 token 缓存。
4. RMSNorm 与 LayerNorm 的差异是什么？为什么现代 LLM 偏爱 Pre-RMSNorm？
5. MoE 为什么“省算力不省显存”？路由不均会带来什么问题？
6. 画出 Decoder-only 一个 Transformer Block 的数据流，标出残差与 Norm 的位置。

### 自测参考

1. BPE 按频率合并相邻对；WordPiece 按语言模型似然增益合并并用 `##` 标记续接；SentencePiece 直接在原始文本（含空格 `▁`）上训练，可 BPE 或 Unigram。byte-level BPE 以字节为初始单元，一个汉字通常 3 个 UTF-8 字节，可能被拆成多个 token，词表没覆盖的词尤其明显。
2. 旋转矩阵使 `q_m·k_n` 展开后只含 `(m-n)` 的三角函数项；`rope_theta` 控制不同维度旋转频率的基，调大可缓解长距离旋转过快导致的周期冲突，但需配合长上下文训练/评测。
3. `2×80×8×128×2 = 327,680 B = 320 KiB/token`；32K 上下文单条序列约 10 GiB，batch=8 约 80 GiB，必须靠 GQA/MLA、量化或分页管理。
4. RMSNorm 不减均值、无偏置，只做均方根归一化再缩放；Pre-Norm 把归一化放在子层前，残差主干保持恒等路径，深层训练更稳定、对 warmup 不敏感。
5. 总参数包含所有专家所以显存要全装；每个 token 只路由 top-k 专家所以 FLOPs 低。路由不均会导致某些专家过载、其他专家闲置（负载塌缩），需要 aux loss、capacity factor、随机路由或专家并行。
6. `x → RMSNorm → Attention（Q/K/V 投影、RoPE、因果 mask、softmax、输出投影）→ +x → RMSNorm → SwiGLU FFN → +x`；堆叠 L 层后 final RMSNorm → lm_head。
