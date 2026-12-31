# W01 · LLM 全景与 API

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W01-LLM%E5%85%A8%E6%99%AF%E4%B8%8EAPI.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[01　模型接入与结构化输出](../../ai/01-model.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读（注意勘误） · 建议 45 分钟 · 先修：[07　Tokenizer、Transformer 与采样解码](../../foundations/07-tokenizer-transformer-decoding.md) · [08　自回归推理、KV Cache 与结构化输出](../../foundations/08-context-kvcache-structured-output.md) · [原课 07 总纲](07-AI%E5%9F%BA%E7%A1%80%E6%80%BB%E7%BA%B2.md)

**核心原理（先懂再写）**
- LLM 是自回归下一 token 预测器：输入 token 序列 → Transformer 计算上下文表示 → 输出词表 logits → 采样出下一个 token 并追加循环；模型没有内置数据库，所有“知识”来自训练参数或当前上下文。
- API 调用三要素：模型、消息列表（system/user/assistant/tool 角色与状态机）、生成参数（温度/top_p/最大输出 token）；流式响应按 SSE 返回增量，需要处理首 token 延迟（TTFT）与截断（finish_reason=length）。
- 上下文窗口与计费按 token 计算（输入+输出），不是字数；中文、代码、特殊符号的 token 数差异大，预算与成本要按实际 tokenizer 估算并预留输出空间。
- 模型能力有边界：会幻觉、对提示注入脆弱、对数值计算与精确检索不可靠，所以需要工具调用、RAG 与输出校验。

**勘误与版本边界**
- 原文 2026 主流模型表把 Claude Opus/Sonnet 4.5 的上下文写成 1M，基础窗口应为 200K（1M 为特定 beta/扩展配置）；已把表格改为 200K（基础窗口）。模型榜单与价格时效性极强，不要背静态表格，按官方模型页核对当前主力型号。
- “2026 主流模型现状（重要！背下来）”这类表述已过时：应记住选型维度（能力/延迟/上下文/价格/合规/工具调用稳定性），而不是背型号与价格。

**最小动手验收**
- 写一个最小脚本调用本地 Ollama（或任意兼容 API），打印响应、token 用量与耗时；再打开流式模式观察增量到达。
- 用原理 08 的预算表为一个 8K 窗口任务分配 system/证据/历史/输出各占多少 token。

**主线下一步**：[原课 07 W02](W02-Prompt%E5%B7%A5%E7%A8%8B%E8%BF%9B%E9%98%B6.md) · [07　Tokenizer、Transformer 与采样解码](../../foundations/07-tokenizer-transformer-decoding.md) —— 进入 Prompt 工程进阶（注意 prefill 勘误）
:::

> 一句话：**LLM 是一台"读完前文就猜下一个字"的超级机器**。把这个直觉刻进脑子，后面所有玄学（Prompt、RAG、Agent）都能落回到地面。

---

## 0. 先区分模型输出与应用结果

在纸上写下 `问题 → 候选资料 → 模型选择 → 程序核验 → 用户看到的答复`。先用手写的 F2、F1 和空结果代替模型返回，观察最后两步。这样即使还没有密钥，也能明确应用需要处理哪些情况。

接入真实接口时，再对照请求、返回内容、结束原因和用量。比较两个模型时用同一组问题，记录核验通过的比例、等待时间与花费。本地推理、流式显示和缓存分别解决部署、交互与重复输入成本问题，可按设备条件逐项试。

---

## 1. LLM 是什么，为什么能生成一段话

### 从一个位置看生成

把“申请入口在”交给自回归语言模型。模型先把输入切成 token，再为词表里每个可能接在后面的 token打分。为便于手算，假设词表里只剩“内网”“邮箱”“前台”三个候选，每个候选恰好各占一个 token，归一化后的概率分别是 0.7、0.2、0.1。这些数字仅用于举例。

若采用贪心解码，这一步就选“内网”。若按分布采样，“邮箱”也有机会被选中。选完后，下一轮输入已经多了一项。以“申请入口在内网”为条件继续预测，与以“申请入口在邮箱”为条件继续预测，后续分布可能完全不同。如此重复，直到遇到结束标记、达到长度上限或请求被中断。

### 为什么能生成通顺却错误的说明

训练文本里“请联系管理员”可能经常接在类似问题后面。这能让一句话很自然，却不能证明你公司的制度要求联系管理员。上面的 0.7 表示在这个简化例子中某个 token 被选中的概率，不能拿来表示“有七成把握这条制度是真的”。

回到开场的 F2。即使模型偏好“邮箱”这种续写，应用也可以把它的工作限定为选择编号，随后由程序去取实际原文。若原文只写了办理地点，就不能据此回答费用。第 55–57 课会分别检查资料能否被找到、原文能否支持答案、修改有没有让其他问题退步。

---

## 2. 训练流程中，模型从什么信号学习

把“VPN 费用能报销吗”作为同一个例子，分别看看三种训练信号。这里展示一种常见组合，具体模型的训练流程可以不同。

**预训练**使用大量文本，让模型根据前文预测后续 token。真实的下一项来自文本本身，所以可以直接构造监督信号。这一步能学到语言模式和大量常见关联，无法自动同步公司今天修订的制度。

**监督微调（SFT）**提供任务示范。输入是问题和一段只介绍 VPN 入口的材料，目标回答为“材料未说明费用，请补充报销制度”。通过多组不同问题和证据，训练模型在依据不足时显式说明缺口。只提供拒答样本也会有副作用，模型可能在有依据时仍拒答。

**偏好优化**可以把两个候选回答配成一对。材料不足时，标注者更认可明确指出缺失的回答，降低编造报销金额的回答的相对偏好。DPO 可直接利用偏好对，常见的 RLHF 流程则先学习奖励信号再优化策略。偏好数据本身若有误，优化也可能放大这种误差。

验证时给模型一份确实写了金额的新制度。能随证据改变答案，才比机械复述同一句拒答更有用。第 60 课再看这些样本具体怎样参与损失计算。

---

## 3. 从历史样例学习模型选型

> 下面是原课 2026 年 6 月的型号样例。型号、可用区域、价格与上下文限制会变，表格仅说明怎样比较。实际接入前按账户可用列表核对，并保存测试日期和模型 ID。

### 3.1 Claude（Anthropic）— 代码与 Agent 之王

| 模型 | 定位 | 上下文 | 特点 |
|---|---|---|---|
| **Claude Opus 4.5** | 复杂任务 | 200K（基础窗口） | 长任务规划、复杂代码 |
| **Claude Sonnet 4.5** | 主力 | 200K（基础窗口） | 支持 extended thinking |
| **Claude Haiku 4.5** | 小快灵 | 200K | 高频调用、便宜快 |

测试时分别记录上下文上限、工具调用成功率、前缀缓存命中率与端到端延迟。

### 3.2 OpenAI

| 模型 | 定位 | 备注 |
|---|---|---|
| **GPT-5** | 旗舰 | 通用强 |
| **GPT-4.5** | 上一代主力 | 仍在大量产品中 |
| **o3 / o4** | 推理系列 | 数学/代码题霸 |

### 3.3 Google Gemini 2.5

- **Pro**：可用视频理解任务测试多模态能力
- **Flash**：超长上下文 + 极便宜

### 3.4 开源阵营

| 模型 | 厂家 | 特点 |
|---|---|---|
| **Llama 4** | Meta | 开源旗舰，本地可跑 |
| **DeepSeek V3 / R1** | DeepSeek | 可对比推理质量与费用 |
| **Qwen 3** | 阿里 | 可用中文任务评测 |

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

## 4. 闭源 vs 开源 vs 本地

| | 闭源 API | 开源 API | 本地 (Ollama) |
|---|---|---|---|
| 质量 | 用同一批题实测 | 固定模型与版本 | 还需记录量化方式 |
| 成本 | 输入、输出与缓存计费 | 服务用量或自建成本 | 硬件、电力与运维 |
| 数据路径 | 核对处理地域与留存 | 核对部署方和数据流 | 检查是否还有外部工具与日志 |
| 延迟 | 网络、排队、生成 | 网络、排队、生成 | 硬件、排队、生成 |
| 验证方式 | 记录实际请求 | 记录服务与版本 | 记录硬件与内存峰值 |

---

## 5. Anthropic API 完整教程

### 5.1 申请 API key

1. 打开 console.anthropic.com → 注册
2. 仅在准备调用付费服务时核对账户计费和用量上限。离线实验不需要充值。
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

## 7. Tokenizer 与成本

### 7.1 BPE 速览

同一段文本经不同分词器处理，可能得到不同长度的 token 序列。先试“VPN 入口”，再试带订单编号的整行 JSON。空格、数字和标点都会参与编码。用目标模型的计数接口或匹配的分词器实测，两者与字符数没有固定换算比例。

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

假设某次请求有 1,200 个普通输入 token，另有 800 个缓存读取 token，输出 300 个。下面用虚构的每百万 token 单价练习计算，不代表任何厂商报价。

```python
from decimal import Decimal

def usage_cost(ordinary, write, read, output):
    counts = (ordinary, write, read, output)
    rates = ("2", "2.5", "0.2", "8")
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("各类用量必须是非负整数")
    return sum(n * Decimal(r) for n, r in zip(counts, rates)) / 1_000_000

assert usage_cost(1200, 0, 800, 300) == Decimal("0.00496")
assert usage_cost(2000, 0, 0, 300) == Decimal("0.0064")
```

普通输入 0.00240，缓存读取 0.00016，输出 0.00240，合计 0.00496 个计费货币单位。第一次写入前缀还要按写入价单独算。若接口的总输入已经包含缓存读取量，先拆成互斥计数再传入函数。若接口直接分项返回普通输入、缓存写入与缓存读取，就不要再扣一次。可对照 [Claude 提示缓存的用量字段](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) 核对一次真实响应。

---

## 8. Prompt Caching 与实际命中成本

每轮都要用同一本手册时，可以尝试让服务端复用已处理的相同前缀。以下片段假设已初始化客户端，并将手册正文赋给 LONG_DOC。请求通常仍要包含完整前缀，节省的是重复计算。验证时看响应的实际命中量。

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

把缓存写入、缓存读取、未命中的输入和输出分别计费。假设一次写入按普通输入的 1.25 倍收费，读取按 0.1 倍收费，同一前缀一次写入、九次命中共花 2.15 份普通输入费。输出费用还要另算。费率与有效期按实际模型核对。

---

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

## 11. 练习

1. 把上面 CLI 加上 `/save filename.md`，把对话存成 Markdown。
2. 给 system prompt 加一段 5000 字的"使用手册"，开 prompt cache，比较 1/2/10 次调用账单。
3. 写一个脚本：读取一张图（图里是手写算式），调 Sonnet 4.5 算出结果。
4. 在 Ollama 上跑 Llama 4，让它和 Claude Haiku 回答同一个问题，肉眼对比。
5. 用 `count_tokens` 估算一份 100 页 PDF 塞进 1M 上下文要花多少钱。

---

## 12. Checklist

- [ ] 能说清 Pretrain / SFT / RLHF 三阶段
- [ ] 能用同一组问题比较两种方案的完成率、延迟、费用和数据范围
- [ ] 用模拟响应或真实客户端完成一次请求，验证来源和结束原因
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
