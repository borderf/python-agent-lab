"""可选 PyTorch 小 Transformer 演示（CPU 可跑，需自行安装 torch）。

用途：对应 docs/ai-core/03-training-inference.md 的实验 2/3。
先手写缩放点积注意力与因果掩码，再用 nn.Module 搭 2 层字符级 Transformer 训练并生成。
"""
from __future__ import annotations

import math
import sys

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
except ImportError:  # pragma: no cover - 可选依赖
    print("未安装 torch；先执行 `pip install torch`，纯标准库实验请运行 `python -m examples.ai_core_lab`")
    sys.exit(0)

torch.manual_seed(42)

TEXT = (
    "员工申请 VPN 需要到服务门户提交工单，由直属主管审批。"
    "密码重置请到统一身份中心自助办理。"
    "邮箱扩容需要提交容量截图和用途说明。"
    "新电脑领用请在资产平台登记，凭工号领取。"
    "报销标准以财务制度为准，证据不足时请咨询人工服务台。"
)


class CausalSelfAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int):
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.out = nn.Linear(d_model, d_model, bias=False)

    def forward(self, x):
        b, n, d = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q = q.view(b, n, self.n_heads, self.head_dim).transpose(1, 2)
        k = k.view(b, n, self.n_heads, self.head_dim).transpose(1, 2)
        v = v.view(b, n, self.n_heads, self.head_dim).transpose(1, 2)
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(self.head_dim)
        mask = torch.triu(torch.ones(n, n, dtype=torch.bool), diagonal=1)
        scores = scores.masked_fill(mask, float("-inf"))
        weights = F.softmax(scores, dim=-1)
        y = weights @ v
        y = y.transpose(1, 2).contiguous().view(b, n, d)
        return self.out(y)


class TinyTransformer(nn.Module):
    def __init__(self, vocab: int, d_model=64, n_heads=4, n_layers=2, max_len=128):
        super().__init__()
        self.token_emb = nn.Embedding(vocab, d_model)
        self.pos_emb = nn.Embedding(max_len, d_model)
        self.blocks = nn.ModuleList([
            nn.ModuleDict({
                "ln1": nn.LayerNorm(d_model),
                "attn": CausalSelfAttention(d_model, n_heads),
                "ln2": nn.LayerNorm(d_model),
                "ffn": nn.Sequential(
                    nn.Linear(d_model, 4 * d_model), nn.GELU(), nn.Linear(4 * d_model, d_model)
                ),
            }) for _ in range(n_layers)
        ])
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab, bias=False)
        self.head.weight = self.token_emb.weight  # weight tying

    def forward(self, idx):
        b, n = idx.shape
        pos = torch.arange(n, device=idx.device)
        x = self.token_emb(idx) + self.pos_emb(pos)
        for block in self.blocks:
            x = x + block["attn"](block["ln1"](x))
            x = x + block["ffn"](block["ln2"](x))
        return self.head(self.ln_f(x))


def main():
    vocab_chars = sorted(set(TEXT))
    stoi = {ch: i for i, ch in enumerate(vocab_chars)}
    itos = {i: ch for ch, i in stoi.items()}
    data = torch.tensor([stoi[ch] for ch in TEXT], dtype=torch.long)
    model = TinyTransformer(vocab=len(vocab_chars), max_len=len(data))
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=0.01)
    params = sum(p.numel() for p in model.parameters())
    print("词表大小", len(vocab_chars), "参数量", params)

    for step in range(1, 201):
        x, y = data[:-1], data[1:]
        logits = model(x.unsqueeze(0))[0]
        loss = F.cross_entropy(logits, y)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 50 == 0:
            print(f"step {step:3d} loss {loss.item():.4f}")

    model.eval()
    prompt = "员工申请"
    idx = torch.tensor([[stoi[ch] for ch in prompt]], dtype=torch.long)
    with torch.no_grad():
        for _ in range(40):
            logits = model(idx)[:, -1, :]
            next_id = int(torch.argmax(logits, dim=-1))
            idx = torch.cat([idx, torch.tensor([[next_id]])], dim=1)
    print("生成:", "".join(itos[int(i)] for i in idx[0]))


if __name__ == "__main__":
    main()
