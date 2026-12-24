"""AI 数学与大模型底层实验：标量自动微分、MLP 训练、注意力、BPE、KV Cache 与投机解码。

纯 Python 标准库，不依赖 NumPy/PyTorch/GPU；对应 docs/ai-core/ 三篇原理与实验。
"""
from __future__ import annotations

import math
import random
from collections import Counter


# ---------------------------------------------------------------------------
# 1. 标量自动微分（反向传播的最小实现）
# ---------------------------------------------------------------------------

class Value:
    """标量计算图节点：forward 存值，backward 沿拓扑逆序累加梯度。"""

    def __init__(self, data, _children=(), _op=""):
        self.data = float(data)
        self.grad = 0.0
        self._backward = lambda: None
        self._prev = set(_children)
        self._op = _op

    def __add__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other), "+")

        def _backward():
            self.grad += out.grad
            other.grad += out.grad

        out._backward = _backward
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other), "*")

        def _backward():
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad

        out._backward = _backward
        return out

    def __pow__(self, power):
        if not isinstance(power, (int, float)):
            raise TypeError("只支持数值幂")
        out = Value(self.data ** power, (self,), f"**{power}")

        def _backward():
            self.grad += power * (self.data ** (power - 1)) * out.grad

        out._backward = _backward
        return out

    def tanh(self):
        t = math.tanh(self.data)
        out = Value(t, (self,), "tanh")

        def _backward():
            self.grad += (1.0 - t * t) * out.grad

        out._backward = _backward
        return out

    def relu(self):
        out = Value(max(0.0, self.data), (self,), "relu")

        def _backward():
            self.grad += (1.0 if out.data > 0 else 0.0) * out.grad

        out._backward = _backward
        return out

    def backward(self):
        topo: list[Value] = []
        visited: set[Value] = set()

        def build(node: Value) -> None:
            if node in visited:
                return
            visited.add(node)
            for child in node._prev:
                build(child)
            topo.append(node)

        build(self)
        for node in topo:
            node.grad = 0.0
        self.grad = 1.0
        for node in reversed(topo):
            node._backward()

    def __radd__(self, other):
        return self + other

    def __rmul__(self, other):
        return self * other

    def __neg__(self):
        return self * -1

    def __sub__(self, other):
        return self + (-other if isinstance(other, Value) else -other)

    def __rsub__(self, other):
        return other + (-self)

    def __repr__(self):
        return f"Value(data={self.data:.4f}, grad={self.grad:.4f})"


def finite_difference(fn, x, eps=1e-6):
    """中心差分近似导数，用于校验解析梯度。"""
    return (fn(x + eps) - fn(x - eps)) / (2 * eps)


def train_xor(steps=600, lr=0.2, seed=7):
    """用标量自动微分训练 2-4-1 tanh MLP 学 XOR，返回最终 loss 与训练历史。"""
    rng = random.Random(seed)

    def rand():
        return Value(rng.uniform(-1.0, 1.0))

    w1 = [[rand() for _ in range(2)] for _ in range(4)]
    b1 = [rand() for _ in range(4)]
    w2 = [rand() for _ in range(4)]
    b2 = rand()
    params = [p for row in w1 for p in row] + b1 + w2 + [b2]
    data = [((0.0, 0.0), 0.0), ((0.0, 1.0), 1.0), ((1.0, 0.0), 1.0), ((1.0, 1.0), 0.0)]
    history = []
    for _ in range(steps):
        for p in params:
            p.grad = 0.0
        loss = Value(0.0)
        for (x0, x1), target in data:
            hidden = [(w1[j][0] * x0 + w1[j][1] * x1 + b1[j]).tanh() for j in range(4)]
            out = b2
            for j in range(4):
                out = out + w2[j] * hidden[j]
            diff = out - target
            loss = loss + diff * diff
        loss = loss * (1.0 / len(data))
        loss.backward()
        for p in params:
            p.data -= lr * p.grad
        history.append(loss.data)
    return {"loss": history[-1], "history": history, "params": params}


# ---------------------------------------------------------------------------
# 2. 注意力与信息论
# ---------------------------------------------------------------------------

def softmax(values):
    finite = [v for v in values if v != float("-inf")]
    if not finite:
        raise ValueError("softmax 输入全为 -inf")
    top = max(finite)
    exps = [0.0 if v == float("-inf") else math.exp(v - top) for v in values]
    total = sum(exps)
    return [e / total for e in exps]


def row_entropy(row):
    return -sum(p * math.log(p) for p in row if p > 0)


def attention(q, k, v, *, scale=True, causal=False):
    """缩放点积注意力；返回 (每行权重, 输出向量)。"""
    n, d = len(q), len(q[0])
    weights, output = [], []
    for i in range(n):
        scores = []
        for j in range(n):
            if causal and j > i:
                scores.append(float("-inf"))
                continue
            dot = sum(q[i][r] * k[j][r] for r in range(d))
            if scale:
                dot /= math.sqrt(d)
            scores.append(dot)
        row = softmax(scores)
        weights.append(row)
        output.append([sum(row[j] * v[j][r] for j in range(n)) for r in range(len(v[0]))])
    return weights, output


def cross_entropy(logits, target):
    probs = softmax(logits)
    return -math.log(max(probs[target], 1e-12))


def cross_entropy_grad(logits, target):
    """softmax(logits) - onehot(target)，交叉熵对 logits 的解析梯度。"""
    probs = softmax(logits)
    grad = list(probs)
    grad[target] -= 1.0
    return grad


# ---------------------------------------------------------------------------
# 3. Tokenizer（BPE）
# ---------------------------------------------------------------------------

def bpe_train(text, num_merges):
    """在字符序列上反复合并最高频相邻对；同频按字典序保证确定性。"""
    tokens = list(text)
    merges = []
    for _ in range(num_merges):
        pairs = Counter(zip(tokens, tokens[1:]))
        if not pairs:
            break
        best = sorted(pairs.items(), key=lambda item: (-item[1], item[0]))[0][0]
        a, b = best
        merged = []
        i = 0
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                merged.append(a + b)
                i += 2
            else:
                merged.append(tokens[i])
                i += 1
        tokens = merged
        merges.append(best)
    return merges


def bpe_encode(text, merges):
    tokens = list(text)
    for a, b in merges:
        merged = []
        i = 0
        while i < len(tokens):
            if i + 1 < len(tokens) and tokens[i] == a and tokens[i + 1] == b:
                merged.append(a + b)
                i += 2
            else:
                merged.append(tokens[i])
                i += 1
        tokens = merged
    return tokens


# ---------------------------------------------------------------------------
# 4. 推理系统：KV Cache 与投机解码
# ---------------------------------------------------------------------------

def kv_cache_bytes_per_token(layers, kv_heads, head_dim, dtype_bytes=2):
    """MHA/GQA/MQA 通用：每 token 每层存 K 和 V 两份。"""
    return 2 * layers * kv_heads * head_dim * dtype_bytes


def kv_cache_mla_bytes_per_token(layers, latent_dim, rope_dim, dtype_bytes=2):
    """MLA：每层只缓存压缩 latent 与解耦 RoPE 分量。"""
    return layers * (latent_dim + rope_dim) * dtype_bytes


def speculative_expected_tokens(alpha, gamma):
    """draft 每 token 被接受概率 alpha 独立时，一轮期望产出 token 数（含 1 个 bonus）。"""
    if not 0.0 <= alpha <= 1.0 or gamma < 0:
        raise ValueError("alpha 必须在 [0,1]，gamma >= 0")
    return sum(alpha ** i for i in range(gamma + 1))


def speculative_speedup(alpha, gamma, draft_cost_ratio=0.1):
    """相对目标模型逐 token 解码的近似加速比。"""
    expected = speculative_expected_tokens(alpha, gamma)
    round_cost = 1.0 + gamma * draft_cost_ratio
    return expected / round_cost


def main():
    rng = random.Random(0)
    q = [[rng.gauss(0, 1) for _ in range(64)] for _ in range(4)]
    k = [[rng.gauss(0, 1) for _ in range(64)] for _ in range(4)]
    v = [[1.0] for _ in range(4)]
    w_unscaled, _ = attention(q, k, v, scale=False)
    w_scaled, _ = attention(q, k, v, scale=True)
    print("注意力行熵 d=64：不缩放", round(sum(map(row_entropy, w_unscaled)) / 4, 4),
          "缩放", round(sum(map(row_entropy, w_scaled)) / 4, 4), "（ln4≈1.3863 为均匀上界）")

    result = train_xor()
    print("XOR MLP 训练：初始 loss", round(result["history"][0], 4),
          "最终 loss", round(result["loss"], 4))
    print("softmax([2,1,0]) =", [round(x, 4) for x in softmax([2, 1, 0])],
          "交叉熵(目标=0) =", round(cross_entropy([2, 1, 0], 0), 4))

    merges = bpe_train("low lower lowest", 6)
    print("BPE merges:", merges, "编码:", bpe_encode("lowest", merges))

    print("KV Cache 每 token（32 层, 32 头, head_dim=128, fp16）：",
          "MHA", kv_cache_bytes_per_token(32, 32, 128) // 1024, "KiB",
          "GQA(8 kv heads)", kv_cache_bytes_per_token(32, 8, 128) // 1024, "KiB",
          "MQA", kv_cache_bytes_per_token(32, 1, 128) // 1024, "KiB",
          "MLA(512+64)", kv_cache_mla_bytes_per_token(32, 512, 64) // 1024, "KiB")
    for alpha in (0.6, 0.8, 0.9):
        print(f"投机解码 alpha={alpha} gamma=4 期望产出",
              round(speculative_expected_tokens(alpha, 4), 3),
              "加速比", round(speculative_speedup(alpha, 4), 3))


if __name__ == "__main__":
    main()
