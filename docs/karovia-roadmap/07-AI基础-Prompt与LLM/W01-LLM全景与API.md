# W01 · LLM 全景与 API

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W01-LLM%E5%85%A8%E6%99%AF%E4%B8%8EAPI.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 一句话：**LLM 是一台"读完前文就猜下一个字"的超级机器**。把这个直觉刻进脑子，后面所有玄学（Prompt、RAG、Agent）都能落回到地面。

---

## 0. 写在前面：本周学完你能做什么

- 能向同事用大白话解释"LLM 是什么 / 怎么训出来的"
- 知道 2026 年主流模型分别擅长什么、贵不贵、上下文多大
- 能用 Anthropic API 写出**流式 + 多轮 + 切模型 + prompt cache** 的命令行聊天工具
- 能在自己的 Mac 上用 Ollama 跑本地 Llama 4
- 看见账单不慌，能用 tokenizer 反推一段对话花了多少钱

---

<!-- course-supplement: 0. 写在前面：本周学完你能做什么 -->
### 本节原理 0

**一轮调用究竟交付什么**

先把目标限定为可解析、可核对的结果。一次成功响应只能说明模型返回了候选，应用还需检查结束原因、结构和证据。保存一份输入消息、原响应与校验结果，后面每项优化都可沿同一份记录重放。
<!-- /course-supplement -->

## 1. LLM 是什么：5 分钟建立心智模型

### 1.1 一句话定义

> **LLM (Large Language Model) = 给定一串 token，预测下一个 token 概率分布的神经网络。**

### 1.2 类比：写作接龙的天才学生

想象一个从小读完了整个互联网的学生，你给他半句话"今天天气真"，他立刻知道接"好"的概率 70%、"差"的概率 20%、"热"的概率 10%……然后他从这个分布里**采样**一个词，写出来，再把这个词加回去，继续猜下一个。

ChatGPT、Claude、Gemini 本质都在做这件事。

### 1.3 为什么"只是猜下一个词"能涌现智能？

因为要把"猜下一个词"做到极致，模型必须**学会**：
- 语法（不然句子不通）
- 事实（不然下一个词错）
- 推理（不然解不了"小明有 3 个苹果……"）
- 风格（不然不像人写的）

规模一上去，这些能力**涌现 (emergence)**。这就是 Scaling Law 的魔法。

---

<!-- course-supplement: 1. LLM 是什么：5 分钟建立心智模型 -->
### 本节原理 1

**下一个 token 怎样形成整段输出**

每步在既有上下文条件下计算分布，选出一个 token 再追加回输入。第一步选了不同的数值或单位，后续分布也会改变。语言流畅来自统计关联与训练，具体业务结论需要看可用证据和确定性约束。
<!-- /course-supplement -->

## 2. 训练流程速览：从乱码到 ChatGPT

```
原始互联网文本 (15T tokens)
     │ Pretrain（无监督，下一个词预测）
     ▼
基础模型 (Base Model) — 会接龙但不会聊天
     │ SFT（监督微调，给"指令-回答"对）
     ▼
指令模型 (Instruct Model) — 会聊天但有时不听话
     │ RLHF / DPO（用人类偏好对齐）
     ▼
对齐后模型 (Chat Model) — 你在用的 Claude/GPT
```

| 阶段 | 数据 | 算力 | 时间 |
|---|---|---|---|
| Pretrain | 万亿 tokens | 数千 H100，数月 | 占 99% 成本 |
| SFT | 数万-数百万对话 | 几十张卡，几天 | 教礼貌 |
| RLHF/DPO | 数万人类偏好 | 同上 | 教价值观 |

记一句：**Pretrain 决定了"知道多少"，后训练决定了"听不听话"**。

---

<!-- course-supplement: 2. 训练流程速览：从乱码到 ChatGPT -->
### 本节原理 2

**训练怎样改变参数的使用范围**

预训练优化大量文本上的预测，监督微调调整示例行为，偏好优化影响回答选择。训练梯度更新共享参数，可能改变许多任务，检索则只改变当次上下文。更新一条生效规则时，先维护资料和索引比重新训练更容易逐版本核对。
<!-- /course-supplement -->

## 3. 2026 主流模型现状（重要！背下来）

> 截至 2026 年 6 月，下面是真实在用的旗舰阵容。

### 3.1 Claude（Anthropic）— 代码与 Agent 之王

| 模型 | 定位 | 上下文 | 特点 |
|---|---|---|---|
| **Claude Opus 4.5** | 最强旗舰 | 1M | 长任务规划、复杂代码 |
| **Claude Sonnet 4.5** | 主力 | 1M | 性价比之王，extended thinking |
| **Claude Haiku 4.5** | 小快灵 | 200K | 高频调用、便宜快 |

亮点：1M 上下文、Tool Use 稳定、prompt caching 省钱、computer use。

### 3.2 OpenAI

| 模型 | 定位 | 备注 |
|---|---|---|
| **GPT-5** | 旗舰 | 通用强 |
| **GPT-4.5** | 上一代主力 | 仍在大量产品中 |
| **o3 / o4** | 推理系列 | 数学/代码题霸 |

### 3.3 Google Gemini 2.5

- **Pro**：多模态最强（视频原生）
- **Flash**：超长上下文 + 极便宜

### 3.4 开源阵营

| 模型 | 厂家 | 特点 |
|---|---|---|
| **Llama 4** | Meta | 开源旗舰，本地可跑 |
| **DeepSeek V3 / R1** | DeepSeek | 推理强 + 价格屠夫 |
| **Qwen 3** | 阿里 | 中文最强开源 |

### 3.5 选型矩阵

| 场景 | 推荐 |
|---|---|
| 写代码 / Agent | Claude Sonnet 4.5 |
| 极致便宜批处理 | Haiku 4.5 / DeepSeek V3 |
| 多模态视频 | Gemini 2.5 Pro |
| 离线 / 数据敏感 | Llama 4 本地 |
| 中文创作 | Qwen 3 / Claude |
| 数学题 | o4 / DeepSeek R1 |

**比较维度**：上下文、价格（input/output）、速度（tok/s）、推理能力、Tool Use 稳定性、多模态、是否开源。

---

<!-- course-supplement: 3. 2026 主流模型现状（重要！背下来） -->
### 本节原理 3

**模型选择为何要以任务评测更新**

型号、可用端点和价格会变化，记住某份排行不足以判断自己的任务。固定题集、延迟预算与结构化输出需求，跑候选的逐题结果，再记录实际模型标识和时间。版本换了以后重跑同样反例，才能知道收益与退步。
<!-- /course-supplement -->

## 4. 闭源 vs 开源 vs 本地

| | 闭源 API | 开源 API | 本地 (Ollama) |
|---|---|---|---|
| 质量 | 最强 | 中-强 | 弱-中 |
| 成本 | 按 token | 按 token / 自建 | 一次电费 |
| 隐私 | 数据出境 | 看供应商 | 100% 本地 |
| 延迟 | 网络 | 网络 | 取决于硬件 |
| 适合 | 产品上线 | 国内合规 | 学习/原型 |

---

<!-- course-supplement: 4. 闭源 vs 开源 vs 本地 -->
### 本节原理 4

**部署位置改变了哪些资源约束**

本地部署要承担权重、KV 缓存和并发预算，托管调用则受网络、配额和供应方协议影响。开放权重还需核对许可和所需算力。将隐私、吞吐、成本与运维责任放同一决策表，先测最小可行版本。
<!-- /course-supplement -->

## 5. Anthropic API 完整教程

### 5.1 申请 API key

1. 打开 console.anthropic.com → 注册
2. Billing 充值（最低 5 美元）
3. API Keys → Create Key → 复制 `sk-ant-xxx`
4. 写进 `~/.zshrc`：

```bash
export ANTHROPIC_API_KEY="sk-ant-xxx"
```

### 5.2 安装 SDK

```bash
pip install anthropic
```

### 5.3 第一个请求

```python
from anthropic import Anthropic

client = Anthropic()  # 自动读 ANTHROPIC_API_KEY

resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[
        {"role": "user", "content": "用一句话解释 LLM"}
    ],
)
print(resp.content[0].text)
```

### 5.4 messages 接口三种角色

```python
messages = [
    {"role": "user", "content": "你好"},          # 用户
    {"role": "assistant", "content": "您好！"},    # 模型上一轮
    {"role": "user", "content": "讲个笑话"},
]

resp = client.messages.create(
    model="claude-sonnet-4-5",
    system="你是一位幽默的相声演员，回答都用包袱。",  # ← system 单独传
    max_tokens=512,
    messages=messages,
)
```

注意：**system 不放在 messages 里**，是顶级参数。

### 5.5 关键参数

| 参数 | 作用 | 建议 |
|---|---|---|
| `temperature` | 0=确定，1=随机 | 代码/事实 0，创作 0.7 |
| `top_p` | 核采样 | 一般保持默认 |
| `max_tokens` | 最长输出 | 设上限，防失控 |
| `stop_sequences` | 遇到就停 | 自定义边界 |

### 5.6 流式输出（SSE）

```python
with client.messages.stream(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "写一首关于秋天的诗"}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
```

底层是 Server-Sent Events，每个 `event: content_block_delta` 携带一片 token。

### 5.7 Extended Thinking（推理模式）

Sonnet 4.5 支持显式"先想再答"：

```python
resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=8192,
    thinking={"type": "enabled", "budget_tokens": 4000},
    messages=[{"role": "user", "content": "证明根号 2 是无理数"}],
)
for block in resp.content:
    if block.type == "thinking":
        print("【思考】", block.thinking)
    elif block.type == "text":
        print("【回答】", block.text)
```

`budget_tokens` 是模型可以"在脑子里写草稿"的预算。

### 5.8 错误处理

| 状态码 | 含义 | 处理 |
|---|---|---|
| 400 | 请求格式错 | 修代码 |
| 401 | key 错 | 检查 env |
| 429 | 速率限制 | 退避重试 |
| 529 | 服务器忙 | 退避重试 |

```python
import time, anthropic
def call_with_retry(fn, max_try=5):
    for i in range(max_try):
        try:
            return fn()
        except (anthropic.RateLimitError, anthropic.APIStatusError) as e:
            if e.status_code in (429, 529) and i < max_try - 1:
                time.sleep(2 ** i)
                continue
            raise
```

---

<!-- course-supplement: 5. Anthropic API 完整教程 -->
### 本节原理 5

**API 参数如何进入可靠调用链**

消息、模型标识与输出预算形成一次请求，HTTP 成功后仍要检查结束状态、内容块与用量。流式协议的工具块和文本块可能交错，不能只拼 content 字符串。供应方协议按模型版本核对，统一适配器只收敛自己实际需要的能力。
<!-- /course-supplement -->

## 6. 多模态：图片与 PDF

### 6.1 图片输入

```python
import base64, httpx
img = base64.standard_b64encode(httpx.get("https://...").content).decode()
resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    messages=[{
        "role": "user",
        "content": [
            {"type": "image", "source": {"type": "base64",
             "media_type": "image/jpeg", "data": img}},
            {"type": "text", "text": "图里有几只猫？"},
        ],
    }],
)
```

### 6.2 PDF 输入

```python
{"type": "document", "source": {"type": "base64",
 "media_type": "application/pdf", "data": pdf_b64}}
```

Claude 会把 PDF 当成"图 + 文"理解，长 PDF 自动分页。

---

<!-- course-supplement: 6. 多模态：图片与 PDF -->
### 本节原理 6

**多模态如何影响证据定位**

图片或 PDF 可能包含文字、布局与扫描页，输入成功不代表逐页内容都被模型读取正确。给输出字段绑定页号、来源版本和原文片段，必要时人工核对。定位与模型生成分别保存，便于区分解析缺口和理解错误。
<!-- /course-supplement -->

## 7. Tokenizer 与成本

### 7.1 BPE 速览

LLM 不直接看字符，先把文本切成 **token**（一段子词）。Claude/GPT 用 BPE 算法：高频组合合并成一个 id。

经验值（英文）：1 token ≈ 0.75 词；（中文）：1 字 ≈ 1.5-2 token。

### 7.2 算 token

```python
# Anthropic 提供 count_tokens
n = client.messages.count_tokens(
    model="claude-sonnet-4-5",
    messages=[{"role": "user", "content": "你好"}],
)
print(n.input_tokens)
```

### 7.3 成本心算公式

```
成本 = input_tokens × 单价_in + output_tokens × 单价_out
       - cached_tokens × (1 - 0.1)   # 命中缓存只收 10%
```

每次调用前估一估，月底就不会被账单吓到。

---

<!-- course-supplement: 7. Tokenizer 与成本 -->
### 本节原理 7

**token 预算如何留出输出空间**

上下文上限 C 先减系统指令、问题、消息格式与工具描述，再减预留回答量，剩余才给证据。字符数不能稳定换算 token。实际使用目标 tokenizer 或供应方计数方式，截断时保留条款的条件和来源边界。
<!-- /course-supplement -->

## 8. Prompt Caching（重点！能省 90%）

如果你的 system prompt 很长（比如塞了一本说明书），每次都重传太浪费。Anthropic 让你**缓存前缀**：

```python
resp = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=1024,
    system=[
        {"type": "text", "text": "You are a helpful assistant."},
        {"type": "text", "text": LONG_DOC,
         "cache_control": {"type": "ephemeral"}},   # ← 缓存这一段
    ],
    messages=[{"role": "user", "content": "总结第三章"}],
)
```

第一次写入贵 25%，之后 5 分钟内命中只收 10%。RAG / Agent / 长 system 必开。

---

<!-- course-supplement: 8. Prompt Caching（重点！能省 90%） -->
### 本节原理 8

**缓存省掉什么计算**

提示缓存通常复用符合条件的输入前缀处理，答案仍要生成。命中依赖前缀、长度、有效期、模型和供应方规则，不能固定承诺节省比例。对照冷、热请求，分别记录缓存命中用量、首字延迟和总耗时，再按真实账单计费项计算收益。
<!-- /course-supplement -->

## 9. 用 Ollama 跑本地 Llama 4

```bash
brew install ollama
ollama serve &
ollama pull llama4
ollama run llama4 "你好"
```

也提供 OpenAI 兼容 API：

```python
from openai import OpenAI
local = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
print(local.chat.completions.create(
    model="llama4",
    messages=[{"role": "user", "content": "你好"}],
).choices[0].message.content)
```

M2/M3 Mac 16G 跑 8B 模型流畅，70B 需要 64G+。

---

<!-- course-supplement: 9. 用 Ollama 跑本地 Llama 4 -->
### 本节原理 9

**本地模型为何要先分聊天与嵌入**

聊天模型生成文本，嵌入模型把文本映射成向量，端点和返回结构不同。先确认模型实际可用、上下文与格式支持，再做最小调用。检索切换嵌入模型需重建对应索引，不能把相同维数当兼容空间。
<!-- /course-supplement -->

## 10. 实战：chat CLI

需求：命令行聊天，支持历史、流式、`/model` 切换、`/clear` 清空。

```python
# chat_cli.py
import os, sys
from anthropic import Anthropic

MODELS = {
    "1": "claude-haiku-4-5",
    "2": "claude-sonnet-4-5",
    "3": "claude-opus-4-5",
}

def main():
    client = Anthropic()
    model = MODELS["2"]
    history = []
    system = "你是一位耐心的中文助教。"
    print(f"模型 {model}，输入 /help 查看命令")
    while True:
        try:
            user = input("\n你> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user:
            continue
        if user.startswith("/"):
            cmd, *arg = user.split(maxsplit=1)
            if cmd == "/help":
                print("/model 1|2|3  /clear  /quit"); continue
            if cmd == "/model" and arg and arg[0] in MODELS:
                model = MODELS[arg[0]]; print("已切到", model); continue
            if cmd == "/clear":
                history = []; print("历史已清空"); continue
            if cmd == "/quit":
                break
            print("未知命令"); continue

        history.append({"role": "user", "content": user})
        print("AI> ", end="", flush=True)
        with client.messages.stream(
            model=model, max_tokens=1024, system=system, messages=history,
        ) as stream:
            chunks = []
            for t in stream.text_stream:
                print(t, end="", flush=True); chunks.append(t)
        history.append({"role": "assistant", "content": "".join(chunks)})

if __name__ == "__main__":
    main()
```

跑：`python chat_cli.py`，体验流式吐字。

---

<!-- course-supplement: 10. 实战：chat CLI -->
### 本节原理 10

**CLI 如何处理会话和失败**

每次轮次明确传哪些历史，限制输入和输出预算，捕获网络与格式错误。连续对话增长会占用上下文，摘要又可能丢条件。为同一问题保留原始消息与当前历史，测试失败重试是否重复追加消息或工具效果。
<!-- /course-supplement -->

## 11. 练习

1. 把上面 CLI 加上 `/save filename.md`，把对话存成 Markdown。
2. 给 system prompt 加一段 5000 字的"使用手册"，开 prompt cache，比较 1/2/10 次调用账单。
3. 写一个脚本：读取一张图（图里是手写算式），调 Sonnet 4.5 算出结果。
4. 在 Ollama 上跑 Llama 4，让它和 Claude Haiku 回答同一个问题，肉眼对比。
5. 用 `count_tokens` 估算一份 100 页 PDF 塞进 1M 上下文要花多少钱。

---

## 12. Checklist

- [ ] 能说清 Pretrain / SFT / RLHF 三阶段
- [ ] 能背出 2026 年 5 家主流厂商的旗舰名字
- [ ] API Key 已配好，第一个请求跑通
- [ ] system / user / assistant 三角色不混
- [ ] 流式输出能跑
- [ ] Extended thinking 至少试过一次
- [ ] 知道 429 / 529 怎么处理
- [ ] 多模态（图 + PDF）至少各试一次
- [ ] 用 count_tokens 算过一次成本
- [ ] prompt caching 能正确写 cache_control
- [ ] Ollama 本地跑通一个开源模型
- [ ] chat CLI 完成且支持流式 + 切模型

读完这一周，你已经站在 LLM 应用开发的起跑线上。下一周我们让 Prompt 从"能用"变成"好用"。
