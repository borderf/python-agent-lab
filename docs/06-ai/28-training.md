# 28　亲手训练一个分类器

上课让人决定哪些词算特征。今天让数据决定每个特征该有多大影响。打开 `examples/learn.py`，先执行 `python -m examples.learn`，记录第一行和四个预测。下面慢慢解释为什么会出现这些数字。

## 第一次预测一定是 0.5

```python
def features(text):
    return [int("报名" in text), int("名额" in text), 1]


def probability(x, weights):
    score = sum(a * b for a, b in zip(x, weights, strict=True))
    return 1 / (1 + exp(-score))
```

模型有两个词特征和一个固定为 1 的常数。给每个数配一个权重，相乘再求和得分。常数对应的权重叫偏置，它控制没有关键词时的基础倾向。最后用 S 形的 sigmoid 把得分压到 0 到 1 之间。exp 表示以自然常数 e 为底的指数。

初始三个权重都是 0，任何输入的得分都是 0，exp(0) 是 1，因此预测值为 1/2。我们约定达到 0.5 判为 1。预测数值表现模型的倾向，小数据下不能把它当作经过验证的真实概率。

## 怎么判断离目标还有多远

如果真实标签为 1，用负的 log(p) 衡量损失；标签为 0，改用负的 log(1-p)。当真实为 1，预测 0.9 损失约 0.105，预测 0.1 损失约 2.303。越自信地犯错，惩罚越重。这个量叫[对数损失](https://developers.google.com/machine-learning/crash-course/logistic-regression/loss-regularization)。

```python
def train(rounds=80, rate=0.8):
    w = [0.0, 0.0, 0.0]
    history = []
    for _ in range(rounds):
        grad = [0.0] * len(w)
        loss = 0.0
        for text, y in TRAIN:
            x = features(text)
            p = probability(x, w)
            loss -= log(p if y else 1 - p)
            for i, value in enumerate(x):
                grad[i] += (p - y) * value
        history.append(loss / len(TRAIN))
        for i in range(len(w)):
            w[i] -= rate * grad[i] / len(TRAIN)
    return w, history
```

## 手推一次更新

梯度告诉我们稍微增加某个权重时，损失会往哪边变。对这里的 sigmoid 和对数损失组合，一个样本对某个权重的梯度正好是 `(预测值 - 标签) × 该列输入`。朝相反方向迈一步，步长由 rate 控制。

六条训练句里有两句提到报名，两句都标 1。第一轮每句对报名这一列的贡献是 -0.5，其余四句为 0。平均梯度 -1/6，更新得到 `0 - 0.8 × (-1/6) ≈ 0.1333`。名额列同理。三正三负使偏置平均梯度为 0。运行 `python -c "from examples.learn import train; print(train(1))"` 进行核对。

重复 80 轮，历史中的平均损失从约 0.693 降到 0.131。四条预测约为 0.843、0.843、0.134、0.134。最后一条“还有位置吗”漏掉了。它和“纸张有吗”的特征都是 [0,0,1]，继续训练一万次也无法让相同输入得出相反判断。

## 练习

只改特征，不改向量长度，让“还有位置吗”能归入报名类。再加入“集合位置在哪”当作反例。把轮次改为 1 和 80 比较。结论需要同时提及训练损失和样例表现。

<details>
<summary>做完再看参考解法</summary>

```python
def features(text):
    seat = "名额" in text or "还有位置" in text
    return [int("报名" in text), int(seat), 1]
```

第一个变化会让“还有位置吗”借用名额的权重，但不会误把“集合位置在哪”算进去。六条训练数据的向量没有变，所以训练损失曲线不变。第一轮偏置仍为零，完全没命中的句子会在阈值上判成 1。80 轮后偏置降低才分开。修订已经看过样例，下一次请找全新的说法检验。

</details>
