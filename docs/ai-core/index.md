# AI 数学与大模型底层：能推导，才敢做选型

这一模块补的是“看得懂文字，但推不动公式、写不出最小实现”的断层。它不是算法研究岗的数学课，而是 AI 应用/Agent 工程师够用的那一层：看到 Attention 的 `1/√d`、交叉熵、KV Cache 公式、GQA/MLA、LoRA 参数量、投机解码加速比时，能自己推一遍、手算一遍、用几十行代码验证一遍。

**先修**：[原理 07：Tokenizer、Transformer 与采样解码](../foundations/07-tokenizer-transformer-decoding.md)、[原理 08：自回归推理、KV Cache 与结构化输出](../foundations/08-context-kvcache-structured-output.md)、[原理 18：SFT 掩码、LoRA 与偏好对齐](../foundations/18-lora-sft-alignment.md)。按[学习主线](../mainline/index.md)阅读时，第 58–60 课已经依次安排数学、Transformer、训练与推理。

## 一、三篇内容与要解决的问题

| 篇 | 主题 | 学完必须能回答 | 对应实验 |
| --- | --- | --- | --- |
| [01　AI 数学基础](./01-math-foundations.md) | 线代、概率、信息论、微积分、反向传播、优化器 | 为什么 Attention 要除以 `√d`？为什么训练用交叉熵？Embedding 语义怎么来的？为什么需要反向传播？ | `Value` 自动微分、梯度校验、XOR MLP |
| [02　Transformer 内部结构](./02-transformer-internals.md) | BPE/WordPiece/SentencePiece、RoPE、MHA/GQA/MQA/MLA、RMSNorm、SwiGLU、MoE | 一个 token 从 ID 到 logits 经过什么？GQA 省多少 KV Cache？MoE 为什么省算力不省显存？ | 手写注意力、因果掩码、KV Cache 四种结构对比、BPE 合并 |
| [03　训练与推理系统](./03-training-inference.md) | 预训练/SFT/RLHF/DPO/GRPO、蒸馏量化、Prefill/Decode、FlashAttention、PagedAttention、连续批处理、投机解码 | 训练三阶段各改什么？DPO 与 GRPO 区别？PagedAttention 解决什么碎片？投机解码何时才加速？ | 注意力缩放实验、PyTorch 小 Transformer、字符级小模型训练、投机解码期望产出 |

## 二、建议学习顺序（约 18–22 小时）

1. **第 1–2 天**：读 [01 数学基础](./01-math-foundations.md)，手推 2 层 MLP 反向传播，跑 `python -m examples.ai_core_lab`，做闭卷自测 1–5。
2. **第 3–4 天**：读 [02 Transformer 内部结构](./02-transformer-internals.md)，在 `examples/ai_core_lab.py` 里改 `d`、`causal`、`kv_heads`，观察注意力熵与 KV Cache 字节数变化。
3. **第 5–6 天**：读 [03 训练与推理系统](./03-training-inference.md)，跑一遍 PyTorch 小 Transformer（没有 GPU 用 CPU 即可，只训练几百步看 loss 下降），再跑字符级小模型生成。
4. **第 7 天**：合上资料画一遍 Decoder-only 数据流与 Prefill/Decode 时间线；把回答写进项目笔记，作为面试“AI 原理”题库的底稿。

## 三、实验命令

```bash
# 纯标准库：自动微分、XOR MLP、注意力缩放、BPE、KV Cache、投机解码
python -m examples.ai_core_lab
python -m unittest tests.test_ai_core_lab -v

# 可选：PyTorch 小 Transformer（需要自行安装 torch，CPU 即可）
pip install torch
python examples/transformer_torch_demo.py
```

## 四、和主项目的关系

- **模型选型**：知道 MHA/GQA/MLA 的 KV 显存差异，才能解释为什么长上下文推理更贵、为什么同样的 GPU 上 128K 上下文的并发会掉一个量级。
- **成本与延迟**：知道 Prefill 算力密集、Decode 显存带宽密集，才能读懂 TTFT/TPOT、PagedAttention、连续批处理与 Prefix Caching 的价值。
- **微调决策**：知道反向传播与 LoRA 低秩假设，才不会把“背下公司制度”这种动态事实交给微调，而会选择 RAG。
- **评测与面试**：能推导交叉熵、softmax 饱和、投机解码期望产出，回答原理题时不会只背结论。

## 五、过关标准

- [ ] 能手推 `Attention(Q,K,V)=softmax(QK^T/√d + Mask)V` 的维度变化与缩放原因，并解释点积为何同时受方向与模长影响。
- [ ] 能写出 2 层 MLP 的反向传播公式，并用数值梯度校验解析梯度。
- [ ] 能解释交叉熵 = 负对数似然，其梯度是 `softmax - onehot`，以及为什么不用 MSE 做分类/语言模型损失。
- [ ] 能手算 32 层、32 头、head_dim=128、fp16 的 MHA 与 GQA(8 头) 每 token KV Cache 字节数（答案：512 KiB 与 128 KiB）。
- [ ] 能说明 GQA/MQA/MLA 各自牺牲什么、换回什么；能解释 MoE 的显存与计算不对称。
- [ ] 能推导投机解码期望产出 `Σ_{i=0}^{γ} α^i` 并说明加速比何时小于 1。
