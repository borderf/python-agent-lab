"""AI 数学与大模型底层实验测试（纯标准库）。"""
import math
from unittest import TestCase

from examples.ai_core_lab import (
    Value,
    attention,
    bpe_encode,
    bpe_train,
    cross_entropy,
    cross_entropy_grad,
    finite_difference,
    kv_cache_bytes_per_token,
    kv_cache_mla_bytes_per_token,
    row_entropy,
    softmax,
    speculative_expected_tokens,
    speculative_speedup,
    train_xor,
)


class AutogradTest(TestCase):
    def test_chain_rule_matches_finite_difference(self):
        # f(x) = tanh(3x^2 + 2x) * x
        def f(x):
            return math.tanh(3 * x * x + 2 * x) * x

        x = Value(0.7)
        y = (3 * x * x + 2 * x).tanh() * x
        y.backward()
        self.assertAlmostEqual(x.grad, finite_difference(f, 0.7), places=6)

    def test_add_mul_pow_gradients(self):
        a, b = Value(2.0), Value(-3.0)
        c = (a * b + a ** 2 + 10).relu()  # relu(8) = 8
        c.backward()
        self.assertAlmostEqual(a.grad, b.data + 2 * a.data)
        self.assertAlmostEqual(b.grad, a.data)
        self.assertEqual(c.data, 8.0)

    def test_mlp_learns_xor(self):
        result = train_xor()
        self.assertLess(result["loss"], 1e-6)
        self.assertGreater(result["history"][0], result["loss"])


class AttentionAndInfoTest(TestCase):
    def test_softmax_and_cross_entropy(self):
        probs = softmax([2.0, 1.0, 0.0])
        self.assertAlmostEqual(sum(probs), 1.0)
        self.assertAlmostEqual(probs[0], 0.6652, places=4)
        self.assertAlmostEqual(cross_entropy([2.0, 1.0, 0.0], 0), -math.log(probs[0]))
        # 交叉熵梯度 = softmax - onehot，用有限差分逐分量校验
        logits = [0.4, -1.2, 2.0]
        grad = cross_entropy_grad(logits, 2)
        for i in range(3):
            def fn(x, idx=i):
                vals = list(logits)
                vals[idx] = x
                return cross_entropy(vals, 2)
            self.assertAlmostEqual(grad[i], finite_difference(fn, logits[i]), places=6)

    def test_causal_mask_zeros_future(self):
        q = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
        k = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
        v = [[1.0], [2.0], [3.0]]
        weights, output = attention(q, k, v, causal=True)
        self.assertEqual(weights[0][1], 0.0)
        self.assertEqual(weights[0][2], 0.0)
        self.assertAlmostEqual(weights[0][0], 1.0)
        self.assertAlmostEqual(output[0][0], 1.0)
        self.assertAlmostEqual(weights[1][2], 0.0)
        self.assertAlmostEqual(sum(weights[1]), 1.0)
        expected_w10 = 1.0 / (1.0 + math.exp(1.0 / math.sqrt(2.0)))
        self.assertAlmostEqual(weights[1][0], expected_w10)
        self.assertAlmostEqual(output[1][0], expected_w10 * 1.0 + (1 - expected_w10) * 2.0)
        self.assertAlmostEqual(sum(weights[2]), 1.0)

    def test_scaling_prevents_softmax_saturation(self):
        # 同方向高维向量：不缩放时点积随 d 线性增长，softmax 接近 one-hot
        d = 64
        q = [[1.0] * d, [1.0] * d]
        k = [[1.0] * d, [0.9] * d]
        v = [[1.0], [2.0]]
        w_raw, _ = attention(q, k, v, scale=False)
        w_scaled, _ = attention(q, k, v, scale=True)
        self.assertLess(row_entropy(w_raw[0]), row_entropy(w_scaled[0]))
        self.assertGreater(w_raw[0][0], w_scaled[0][0])


class TokenizerAndServingTest(TestCase):
    def test_bpe_merges_and_encode(self):
        merges = bpe_train("ababababc", 4)
        self.assertTrue(merges)
        encoded = bpe_encode("ababababc", merges)
        self.assertLess(len(encoded), len("ababababc"))
        self.assertEqual("".join(encoded), "ababababc")
        # 同一语料重复训练结果确定性一致
        self.assertEqual(merges, bpe_train("ababababc", 4))

    def test_kv_cache_variants(self):
        mha = kv_cache_bytes_per_token(32, 32, 128)
        gqa = kv_cache_bytes_per_token(32, 8, 128)
        mqa = kv_cache_bytes_per_token(32, 1, 128)
        self.assertEqual(mha, 2 * 32 * 32 * 128 * 2)
        self.assertEqual(mha // gqa, 4)
        self.assertEqual(mha // mqa, 32)
        mla = kv_cache_mla_bytes_per_token(32, 512, 64)
        self.assertLess(mla, mha)
        self.assertLess(mla, gqa)
        self.assertGreater(mla, mqa)  # MLA 用略大于 MQA 的缓存换取接近 MHA 的质量

    def test_speculative_decoding_bounds_and_monotonicity(self):
        self.assertEqual(speculative_expected_tokens(0.0, 4), 1.0)
        self.assertEqual(speculative_expected_tokens(1.0, 4), 5.0)
        self.assertAlmostEqual(speculative_expected_tokens(0.8, 4), 3.3616)
        self.assertGreater(speculative_speedup(0.9, 4), speculative_speedup(0.8, 4))
        self.assertGreater(speculative_speedup(0.8, 4), speculative_speedup(0.6, 4))
        with self.assertRaises(ValueError):
            speculative_expected_tokens(1.2, 4)
