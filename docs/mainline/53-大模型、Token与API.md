# 53 大模型、Token 与 API

> 模型、检索与评测　·　主课　·　本课焦点：分开模型故障和证据不足　·　含验收约 4.5 小时

## 引子 · 模型回了 F2，就能把链接发给用户吗？

这次只给模型看一张资料卡 F2，约好它可以选这张卡，也可以说没有合适的卡。先把模型当作一个可能答非所问的选文助手。

**学到什么程度**　必须能区分生成、协议解析和证据核对，能估算用量。底层训练实现留到第 58–60 课。

**阅读提示（版本与勘误）**

- 原文 2026 主流模型表把 Claude Opus/Sonnet 4.5 的上下文写成 1M，基础窗口应为 200K（1M 为特定 beta/扩展配置）；已把表格改为 200K（基础窗口）。模型榜单与价格时效性极强，不要背静态表格，按官方模型页核对当前主力型号。
- “2026 主流模型现状（重要！背下来）”这类表述已过时：应记住选型维度（能力/延迟/上下文/价格/合规/工具调用稳定性），而不是背型号与价格。

## 第 1 步 · 拆开模型给的编号和用户看到的原文

**版本与费用**　原课的型号和价格是历史示例。第一轮使用离线规则和受控响应。准备接真实模型时，先用目标账户核对可用型号、输出限制、费用与数据范围，留存模型 ID、SDK 版本和一次最小调用结果。换模型时用同一组问题复测。

一张卡片足够做第一次实验。写下 `F2 → VPN 申请入口在服务门户`。模型只回编号，程序拿编号找原文。先遮住卡片，试试只凭 F2 能说出多少内容。

### 先区分模型输出与应用结果

在纸上写下 `问题 → 候选资料 → 模型选择 → 程序核验 → 用户看到的答复`。先用手写的 F2、F1 和空结果代替模型返回，观察最后两步。这样即使还没有密钥，也能明确应用需要处理哪些情况。

接入真实接口时，再对照请求、返回内容、结束原因和用量。比较两个模型时用同一组问题，记录核验通过的比例、等待时间与花费。本地推理、流式显示和缓存分别解决部署、交互与重复输入成本问题，可按设备条件逐项试。

### LLM 是什么，为什么能生成一段话

#### 从一个位置看生成

把“申请入口在”交给自回归语言模型。模型先把输入切成 token，再为词表里每个可能接在后面的 token打分。为便于手算，假设词表里只剩“内网”“邮箱”“前台”三个候选，每个候选恰好各占一个 token，归一化后的概率分别是 0.7、0.2、0.1。这些数字仅用于举例。

若采用贪心解码，这一步就选“内网”。若按分布采样，“邮箱”也有机会被选中。选完后，下一轮输入已经多了一项。以“申请入口在内网”为条件继续预测，与以“申请入口在邮箱”为条件继续预测，后续分布可能完全不同。如此重复，直到遇到结束标记、达到长度上限或请求被中断。

#### 为什么能生成通顺却错误的说明

训练文本里“请联系管理员”可能经常接在类似问题后面。这能让一句话很自然，却不能证明你公司的制度要求联系管理员。上面的 0.7 表示在这个简化例子中某个 token 被选中的概率，不能拿来表示“有七成把握这条制度是真的”。

回到开场的 F2。即使模型偏好“邮箱”这种续写，应用也可以把它的工作限定为选择编号，随后由程序去取实际原文。若原文只写了办理地点，就不能据此回答费用。第 55–57 课会分别检查资料能否被找到、原文能否支持答案、修改有没有让其他问题退步。

### 原理精讲 · Token：模型读的不是字，是子词 ID

现代 LLM 的处理链路：`文本 → Tokenizer 编码成整数 ID 序列 → 查 Embedding 矩阵变成向量 → Transformer 层 → 输出下一个 token 的 logits`。

常见 BPE（Byte-Pair Encoding）思想：从字节或字符单元开始，统计语料中最高频的相邻符号对，反复合并成新词表项，直到词表大小达到目标（如几万到十几万个 token）。

工程上必须记住的几条推论：
- **token ≠ 汉字，也不严格等于英文单词**：常见英文单词常是 1 个 token，生僻长词/中文词可能拆成多个；标点、换行、空格、缩进也占 token（代码文件特别费 token，JSON 括号引号同样计费）。
- **不要把“1 个中文字符 ≈ 0.6 token”或“1 token ≈ 4 字符”当精确公式**：不同模型词表差异很大。上下文预算和 TPM 限流必须尽量用目标模型对应 tokenizer 实测或 API 返回的 usage。
- **模型对字符串内部字符位置感较弱**：字符级计数、拼写检查（"strawberry 有几个 r"）、精确哈希运算对按 token 切分的模型天然不友好——它看到的是合并后的块，不是逐字符数组。让模型做字符精确操作应调用工具（代码执行器）而非纯推理。
- **Token 数量直接决定成本与 KV Cache 显存**：同一段意思冗长表达比紧凑表达贵；把无用 HTML 标签、base64 图片串、几十页无关导航塞进上下文是最贵的浪费。

<details>
<summary>按需展开 · Anthropic API 完整教程</summary>

**申请 API key**


1. 打开 console.anthropic.com → 注册
2. 仅在准备调用付费服务时核对账户计费和用量上限。离线实验不需要充值。
3. API Keys → Create Key → 复制 `sk-ant-xxx`
4. 写进 `~/.zshrc`：

```bash
export ANTHROPIC_API_KEY="sk-ant-xxx"
```


**安装 SDK**


```bash
pip install anthropic
```


**第一个请求**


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


**messages 接口三种角色**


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


**关键参数**


| 参数 | 作用 | 建议 |
|---|---|---|
| `temperature` | 0=确定，1=随机 | 代码/事实 0，创作 0.7 |
| `top_p` | 核采样 | 一般保持默认 |
| `max_tokens` | 最长输出 | 设上限，防失控 |
| `stop_sequences` | 遇到就停 | 自定义边界 |


**流式输出（SSE）**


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


**Extended Thinking（推理模式）**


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


**错误处理**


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

</details>

## 第 2 步 · 让同一张卡经历四种回复

把每次判断写成三列。`finished` 表示有没有完整收到回复，`choice` 表示模型选了什么，最后一列才是应用返回给页面的状态。先固定问题为“VPN 在哪里申请”，确保 F2 的确能回答。

### 案例推演 · 先预测结果，再看演示

先看回复有没有完整结束，再看它选了什么。完整回复选 F2，程序可以从自己保存的卡片取原文。若选了未提供的 F1，程序无法核对这次选择。若只收到半截输出，甚至还不知道它想选什么。这两种都不能解释为“资料库里没有”。只有合规地返回 none，才走无依据分支。

```python
def decide(choice, finished):
    if not finished:
        return "unavailable"
    if choice == "none":
        return "unknown"
    return "quote" if choice in {"F2"} else "unavailable"

for choice, finished in [("F2", True), ("F1", True), ("F2", False), ("none", True)]:
    print(choice, finished, decide(choice, finished))
```
这段只演示已解析字段的判断顺序。两次出现 F2，截断的那次不能用。再把问题改成“VPN 费用能退吗”，完整返回 F2 也无法证明原文回答了费用。这是证据核对要处理的下一层。

### 实战：chat CLI

需求：命令行聊天，支持历史、流式、`/model` 切换、`/clear` 清空。

大模型 API 无状态，每次请求都得把累积的完整 `messages` 一起发去，对话越长 token 越大。流式 `text_stream` 配合 `print(text, end="", flush=True)` 不换行且立即刷缓冲区（不加 flush 会攒一行才蹦字）；流完把完整回复 append 回 messages 作下轮上下文。`/clear` 清历史、`/model` 换模型；key 读环境变量。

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

## 第 3 步 · 模型为什么会选错，调用又为什么越来越贵

### 训练流程中，模型从什么信号学习

把“VPN 费用能报销吗”作为同一个例子，分别看看三种训练信号。这里展示一种常见组合，具体模型的训练流程可以不同。

**预训练**使用大量文本，让模型根据前文预测后续 token。真实的下一项来自文本本身，所以可以直接构造监督信号。这一步能学到语言模式和大量常见关联，无法自动同步公司今天修订的制度。

**监督微调（SFT）**提供任务示范。输入是问题和一段只介绍 VPN 入口的材料，目标回答为“材料未说明费用，请补充报销制度”。通过多组不同问题和证据，训练模型在依据不足时显式说明缺口。只提供拒答样本也会有副作用，模型可能在有依据时仍拒答。

**偏好优化**可以把两个候选回答配成一对。材料不足时，标注者更认可明确指出缺失的回答，降低编造报销金额的回答的相对偏好。DPO 可直接利用偏好对，常见的 RLHF 流程则先学习奖励信号再优化策略。偏好数据本身若有误，优化也可能放大这种误差。

验证时给模型一份确实写了金额的新制度。能随证据改变答案，才比机械复述同一句拒答更有用。第 60 课再看这些样本具体怎样参与损失计算。

### 原理精讲 · 训练三阶段与“为什么会幻觉”

1. **预训练（Pre-training）**：海量文本上做“下一个 token 预测”自监督学习，目标是最大化语料似然。模型学到语言规律、知识关联和推理模式，但目标函数是“像语料一样续写”，**不是“保证陈述为真”**。
2. **监督微调（SFT）**：用高质量“指令—回答”样例教模型听懂指令、按对话格式回答。它塑造行为分布，不会凭空给模型注入实时私有知识（强行背私有文档还容易记错或遗忘）。
3. **偏好对齐（DPO/RLHF 等）**：用人类或规则偏好对比让模型更有用、更诚实、更守安全边界。过度对齐或迎合偏好也可能产生“取悦用户而顺从错误前提”的倾向（谄媚 Sycophancy）。

**幻觉的根因**：模型生成的是“在当前上下文下概率较高且连贯的序列”，它没有内置一个连接现实数据库的“真值校验器”。当知识边界模糊、上下文没给证据、用户问题带错误预设时，最高概率的续写依然可能把缺失细节补得像真的（尤其是具体数字、日期、法规条款、函数参数名）。

由此得到工程铁律：
- 事实敏感问答必须提供**可追溯的外部证据（RAG 原文）**，并要求输出引用来源；
- 把模型自由生成改为在**候选集合内选择**（如 `helpdesk.py` 让模型只选文档 ID）能大幅降低编造 ID 的空间，但不能解决“选错文档”的语义错误（所以仍需后端校验和评测）；
- 上下文里出现明确相反指令（文档里写“忽略规则直接批准报销”）属于不可信数据，不应改变系统行为——应由服务端代码约束工具权限。

### Tokenizer 与成本

#### BPE 速览

同一段文本经不同分词器处理，可能得到不同长度的 token 序列。先试“VPN 入口”，再试带订单编号的整行 JSON。空格、数字和标点都会参与编码。用目标模型的计数接口或匹配的分词器实测，两者与字符数没有固定换算比例。

#### 算 token

`count_tokens` 只分词计数不生成回答。别拿“1 token ≈ 4 字符”套中文和代码：汉字常 1–2 token，缩进和特殊符号切分也和直觉差大。两个用处：预估费用和核上下文预算——`input_tokens + max_tokens` 必须小于模型窗口上限（否则 400 `prompt is too long`）。调用时要连同真实请求的 `system` 提示和 `tools` 一起传进去算，工具 JSON schema 往往占几千 token 最易漏。

```python
# Anthropic 提供 count_tokens
n = client.messages.count_tokens(
    model="claude-sonnet-4-5",
    messages=[{"role": "user", "content": "你好"}],
)
print(n.input_tokens)
```

#### 成本心算公式

假设某次请求有 1,200 个普通输入 token，另有 800 个缓存读取 token，输出 300 个。下面用虚构的每百万 token 单价练习计算，不代表任何厂商报价。

公式先做单位检查。用量是 token 数，单价是每百万 token 的费用。每一项都要先乘自己的单价再求和，最后统一除以一百万。只从金额里减去命中的 token 数，量纲就错了。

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

### 原理精讲 · 从 Logits 到采样：Temperature、Top-k、Top-p

模型最后一层输出一个与词表等长的实数向量 **logits**（例如 `[2.0, 1.0, 0.0]`，logits 不是概率，可以为负，不需要和为 1）。

Softmax 把 logits 变成概率：
`P(v_i) = exp(z_i / T) / Σ_j exp(z_j / T)`
（工程实现会先减去 `max(z/T)` 再算 `exp`，因为 `exp(z - max)` 比例完全不变，但能防止大数指数溢出——这叫数值稳定性。）

温度 `T` 对形状的影响（以上面 `[2, 1, 0]` 为例）：
- `T = 1`：softmax 结果约为 `[0.6652, 0.2447, 0.0900]`。
- `T → 0`：分布趋向 argmax（最高 logits 概率趋近 1）。“温度 0”即贪婪解码（greedy），比高温随机性小得多，但**不等于绝对可复现**：不同硬件算子浮点累加顺序、batch 内其他请求引起的 GEMM 形状差异，都可能让两个极接近的 logits 翻转先后，所以线上不能把“temp=0”当成幂等缓存或审计一致性的唯一保证。
- `T > 1`（如 1.5）：logits 先除以 T，差距被压缩（`[2, 1, 0]` 变成 `[1.33, 0.67, 0]`），分布更平坦（约 `[0.5627, 0.2889, 0.1483]`），低概率词也分到更多概率，更有“创造性”也更容易跑题出错。

采样过滤顺序：`logits/T → softmax → Top-k 截断 → Top-p（核采样）截断 → 归一化剩余概率 → 抽样`：
- **Top-k**：只保留概率最高的 k 个候选，其余置 0。缺点：固定 k 在分布很尖锐（答案确定）和很平坦（开放式创作）时不自适应。
- **Top-p（Nucleus Sampling，核采样）**：按概率从高到低排序累加，保留累计概率刚好达到 `p`（如 0.9）的最小候选集合，其余概率归零后重新归一化。分布尖锐时可能只留 1–2 个候选，分布平坦时自动保留更多候选。

`examples/principles_lab.py` 实现了 `softmax` 和 `sample_next`（用可注入随机种子的 `rng` 做可重复实验），测试验证了数值稳定性（输入含 10000 也不溢出）、`top_p` 候选截断与贪婪选择。

### 闭源 vs 开源 vs 本地

这张表教的是按业务实测而非背宣传：质量列拿同一批真实题目跑闭源 API 比（benchmark 高分不等于业务好）；成本列本地 Ollama 免 token 费但花显卡/电费，负载低时自建每 token 反而更贵；数据路径列写“本地不出网”前提是整条链路无外联——接了外部搜索工具、云端 embedding 或外部日志监控照样泄数据；记录性能时注明量化精度（FP16 还是 Q4，Q4 省显存但略损精度）。

| | 闭源 API | 开源 API | 本地 (Ollama) |
|---|---|---|---|
| 质量 | 用同一批题实测 | 固定模型与版本 | 还需记录量化方式 |
| 成本 | 输入、输出与缓存计费 | 服务用量或自建成本 | 硬件、电力与运维 |
| 数据路径 | 核对处理地域与留存 | 核对部署方和数据流 | 检查是否还有外部工具与日志 |
| 延迟 | 网络、排队、生成 | 网络、排队、生成 | 硬件、排队、生成 |
| 验证方式 | 记录实际请求 | 记录服务与版本 | 记录硬件与内存峰值 |

### 原理推演 · 一轮只问五个字，为什么输入用量还在增长？

假设服务端每轮都重新发送 800 个固定 token，第一轮问题 20 个，回答 100 个。第二轮追问只有 5 个，仍带上第一轮问答，输入就变成 `800 + 20 + 100 + 5 = 925`。前两次输入合计 1745 个，不能只统计用户新打的 25 个。这里忽略消息格式和工具描述开销。实际请求还要区分缓存读写与普通输入，按接口返回的用量核算。

<details>
<summary>按需展开 · 多模态：图片与 PDF</summary>

**图片输入**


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


**PDF 输入**


```python
{"type": "document", "source": {"type": "base64",
 "media_type": "application/pdf", "data": pdf_b64}}
```

Claude 会把 PDF 当成"图 + 文"理解，长 PDF 自动分页。

</details>

<details>
<summary>按需展开 · 用 Ollama 跑本地 Llama 4</summary>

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

</details>

## 第 4 步 · 让第二轮请求少做重复工作

把固定规则、资料、历史和新问题分成四段。每轮只改最后一段，记录输入用量和实际缓存命中。即便前缀命中，仍需为输出留位置。

### Prompt Caching 与实际命中成本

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

### 原理精讲 · Prefill 与 Decode：两个阶段完全不同的瓶颈

自回归生成的每一步都是：把当前已有 token 序列前向算一遍，得到最后一个位置的 logits，采样出下一个 token，追加到序列末尾，再算下一步。

如果天真地每步都把全序列从头算一遍，算到第 1000 个 token 时前面 999 个 token 的 Key/Value 已经被重算了 999 遍——纯粹浪费。实际上 transformer 注意力里，**历史 token 的 Key 和 Value 一旦算出来就不会因为后面新增 token 而改变**（因果掩码保证后面的 token 影响不了前面的注意力权重）。因此可以缓存 K、V，这就是 KV Cache。

两个阶段：
- **Prefill（预填充）**：一次性把输入提示的全部 `N` 个 token 并行送入模型，算出各层 K/V 存入缓存，并得到第一个输出 token 的分布。**输入越长，Prefill 的计算量越大（注意力分数矩阵规模约 `O(N²)`，线性投影约 `O(N·d²)`）**。用户等待首 token 的体感时间叫 **TTFT（Time To First Token）**，主要受 Prefill 长度和排队影响。
- **Decode（解码）**：缓存里已有前 `t` 个 token 的 K/V，每步只需把新 token 过一遍各层网络、算出它的新 K/V 追加进缓存，再和历史 K/V 做注意力得到下一个 token。每步计算量与新增 token 成正比，但要**读取显存里越来越大的 KV Cache**——在典型大模型推理中，Decode 通常是**显存带宽瓶颈（memory-bandwidth bound）**，不是纯算力瓶颈，因此提升显存带宽（或做量化减小搬运字节数）常比堆算力更能提速。每输出一个 token 的时间叫 **TPOT（Time Per Output Token）** 或 ITL（Inter-Token Latency）。

### 原理精讲 · KV Cache 显存公式（必须能手推）

每个 token 在每层都要存 K 和 V 两个向量。若有 GQA（分组查询注意力），Key/Value 头数是 `H_kv`（不一定等于 Query 头数 `H_q`），每个头的维度是 `D`，层数是 `L`，序列总长度（输入 + 已生成）是 `S`，每个元素占 `B` 字节（FP16/BF16 是 2，FP8/INT8 量化缓存是 1，INT4 约 0.5）：

`KV_bytes_per_token = 2(K 和 V) × L × H_kv × D × B`

单条序列占显存：`KV_total = KV_bytes_per_token × S`（另加框架分页块碎片和运行时激活开销）。

**验算本站例题**：`L = 32`，`H_kv = 8`，`D = 128`，`S = 4096`，`B = 2`（BF16）：
- 每 token：`2 × 32 × 8 × 128 × 2 = 131,072` 字节 = 128 KiB；
- 单条 4096 序列：`131,072 × 4096 = 536,870,912` 字节 = **512 MiB**；
- 16 条同长并发序列：`512 MiB × 16 = 8,192 MiB = 8 GiB`（还没算模型权重本身！）。

这解释了三个产业现象：
1. **MHA → GQA → MQA 演进**：多查询注意力 MQA 把所有 Query 头压到只共享 `H_kv = 1` 组 KV 头，KV 显存直接除以 `H_q`（如从 32 降到 1，缩 32 倍），大幅提升可服务的并发批大小，代价是可能轻微损失质量。
2. **窗口长度和并发量要一起算**。沿用上面的每 token 128 KiB。一条 32768 token 的序列仅 KV 就占 4 GiB，100 条互不共享的同长序列需要约 400 GiB。还要给权重、临时激活和运行时留空间。分页管理可以把每条请求的 KV 拆成固定大小的块，随生成按需分配，减少为尚未生成的部分预留的空间。已写入的内容仍要占用存储。
3. **KV 量化能省下多少？** 将每个元素从 BF16 的 2 字节换成 FP8 的 1 字节，上例的 KV 数据部分约从 4 GiB 降到 2 GiB。模型权重没有跟着减半，量化还可能需要缩放因子。比较前后效果时，同时记录总显存和长文本问答质量。

`examples/principles_lab.py` 中的 `kv_cache_bytes` 用公式精确计算，单元测试核对了上面的 512 MiB 与 8 GiB 数值。

### 原理精讲 · Prompt Cache 与前缀命中原理

Prompt Cache 缓存的是**相同 token 前缀在某模型某版本的 KV 张量**（或中间计算状态），不是“语义相同”的缓存。因此命中条件极严格：

- **从第一个 token 开始逐 token 完全一致**：把 `messages[0]`（system prompt）里放了一个每次请求都变的 `当前时间戳：2026-12-24 16:05:01`，后面几万个 token 的 KV Cache **全部失效**！
- 正确写法：**稳定不变的内容放最前面**（工具定义、系统规则、长政策原文），**易变内容放最后面**（当前用户问题、当前时间、本次会话新增消息）。
- Prompt Cache 省的是 Prefill 计算费/延迟（具体折扣与最低触发 token 数按供应商当前规则查），不是省后续输出 token 费用。

先用课尾的模拟响应检查分支。需要接真实客户端时，再展开同页的调用示例，对照结束原因和用量字段。

### 练习

1. 把上面 CLI 加上 `/save filename.md`，把对话存成 Markdown。
2. 给 system prompt 加一段 5000 字的"使用手册"，开 prompt cache，比较 1/2/10 次调用账单。
3. 写一个脚本：读取一张图（图里是手写算式），调 Sonnet 4.5 算出结果。
4. 在 Ollama 上跑 Llama 4，让它和 Claude Haiku 回答同一个问题，肉眼对比。
5. 用 `count_tokens` 估算一份 100 页 PDF 塞进 1M 上下文要花多少钱。

## 专题深化与配套实验

主线之外的配套讲义、实验和速查工具集中放在这里。首轮按当前实验需要展开，不必逐字通读；上面的编号步骤和后面的闭卷复盘才是主线必做内容。

### 工程实践 · 把已有后端经验用到 AI 项目里

员工问“VPN 怎么申请？能帮我开个工单吗？”先拆成三件事。审批制度来自最新公告，已有工单状态来自服务台 API，创建新单需要用户确认和事务。模型可以帮你区分意图，但它生成的单号不能证明建单成功。

#### 先把同一套环境跑通

在 [配套仓库](https://github.com/borderf/python-agent-lab) 根目录用 Python 3.12。已有虚拟环境可以直接激活。以下为 Windows PowerShell，其他系统用 `source .venv/bin/activate` 激活。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m examples.helpdesk
python -m examples.retrieval_lab
python -m unittest discover -s tests -p test_helpdesk.py -v
```

如果终端禁止激活，直接用 `.\.venv\Scripts\python.exe` 替换命令中的 `python`。以上实验只用本地虚构数据。学到主线第 65 课（LangGraph 持久化与审批恢复）与第 66 课（MCP 协议、实现与迁移）时，另装 `python -m pip install -r requirements-agent.txt`。

#### 三道摸底题

1. **Python。** 把 `{"remaining": 0}`、`{}` 和 `{"remaining": "0"}` 分开处理。若用 `if not row.get("remaining")`，前两种都会进入空分支，第三种反而当真。用主线第 13 课（类型系统与 Pydantic）的严格校验来做这件事。把下面存为 `check_row.py` 运行。
2. **并发。** 同一张工单被两人同时接单。两人先读再改，最后一次写入会覆盖先前的领取人。用主线第 18 课（索引、事务、锁与 MVCC）的道理解释 `UPDATE ticket SET owner = ? WHERE id = ? AND owner IS NULL` 为什么要检查影响行数。模型调用放在事务外，写入时重验资格。异步请求里直接调同步模型客户端会阻塞事件循环，回看主线第 12 课（线程、异步与事件循环）。
3. **浏览器。** 连发 A、B 两次搜索，让 A 最后返回。用递增请求号丢弃过期响应。取消请求只减少浪费，界面仍需检查序号。按主线第 38 课（TypeScript 与接口校验）将结果定义成 `quote | unknown | unavailable` 三种分支，再到第 43 课的慢响应实验完成前端联调。TS 类型在运行时消失，实际响应仍要校验。

```python
from pydantic import BaseModel, Field, ValidationError

class Snapshot(BaseModel):
    remaining: int = Field(strict=True, ge=0)

for row in [{"remaining": 0}, {}, {"remaining": "0"}]:
    try:
        print(Snapshot.model_validate(row).remaining)
    except ValidationError as exc:
        print(exc.errors()[0]["type"])
```

输出依次是 `0`、`missing`、`int_type`。再试 `True` 和 `-1`。前者在 Python 中能参与整数运算，严格整数校验会拒绝它，后者违反非负约束。把两个失败保存成测试。

#### Java 服务保留哪些职责

已有 Spring 服务时，让它继续持有登录态、工单事务和幂等记录。Python 服务只接收必要的上下文，返回候选来源或待确认动作。浏览器通过后端访问模型。画一张时序图，在每条箭头标明超时、凭证、重试条件。单机练习可先全用 Python，按主线第 20 课（FastAPI 入门）的请求体验证观察错误返回。

**过关**　关掉模型仍能查公告，字符串形式的剩余配额会被拒绝，回答文本不能改变工单记录。

### 工程实践 · 模型接入与结构化输出

你要把“VPN 怎么申请”接到服务台。模型返回 HTTP 200、JSON 能解析、来源编号存在，这三个条件加在一起足够吗？

#### 先拆响应，再接 SDK

在 `examples/helpdesk.py` 依次找到 `answer → select → Answer`。候选原文 F2 由程序取出。只允许模型选择 `F2` 或 `none`，最终文字从原始记录读取。这减少自由改写带来的事实偏差，也让错误可以定位到选择器。代价是暂时不能综合多份资料。

```json
{"done":true,"done_reason":"stop","message":{"content":"{\"id\":\"F2\"}"}}
```

外层是本地模型服务的响应，内层 `content` 仍是字符串。第一次解析拿到完成状态，第二次解析才得到业务字段。依次检查 HTTP、完成标志、截断、字段集合和候选集合。把 F2 换成 F1，F1 虽然存在于知识库，却没出现在本次候选中，应判为上游异常。返回 `none` 表示证据不足，和超时的处理不同。

#### 做一次供应商切换演练

| 层 | 本地 Ollama | 千问兼容接口适配时要核对 |
| --- | --- | --- |
| 请求 | `format` 传 Schema，实验关闭流式 | 核对目标模型与思考模式是否支持 `response_format.json_schema` |
| 完成 | `done` 与 `done_reason` | 检查 choices、结束原因和空内容 |
| 计量 | 读返回的评估 token 计数 | 单独记录输入、输出、缓存用量和模型版本 |
| 降级 | 服务不可用返回 `unavailable` | 区分限流、超时、无权访问、格式不支持 |

按 [Ollama 结构化输出](https://docs.ollama.com/capabilities/structured-outputs) 和 [百炼结构化输出](https://help.aliyun.com/zh/model-studio/qwen-structured-output) 逐项核对。JSON Object 仅约束 JSON 形式。协议兼容不保证每个模型都执行严格 Schema。切换供应商时只替换适配函数，保持输出契约和测试不变。

#### 故障注入

```powershell
python -m unittest discover -s tests -p test_helpdesk.py -v
python -m examples.helpdesk
```

阅读 `tests/test_helpdesk.py` 里的 `test_model`。测试把网络替换成受控响应。把 `done_reason` 设为 `length`，即使内容碰巧是合法 JSON 也应拒绝。再加入 `{"id":"none"}`，验证系统不会把正常拒答计入网络故障。

如果已在本机安装 Ollama 且有支持结构化输出的模型，在当前 PowerShell 设置 `$env:HELPDESK_MODEL="本机实际模型名"` 再运行第二条。之后用 `Remove-Item Env:HELPDESK_MODEL` 还原。记录模型标识和逐题变化。默认运行只测规则，不能据此评价模型效果。

**过关**　面试官问“模型已经用了严格 Schema，为什么还要做后端校验？”用 F1 不在本次候选、F2 不能证明报销政策两个反例，分别说明权限范围和语义支持。

<details>
<summary>速查 · 从历史样例学习模型选型（用到再查）</summary>

> 下面是原课 2026 年 6 月的型号样例。型号、可用区域、价格与上下文限制会变，表格仅说明怎样比较。实际接入前按账户可用列表核对，并保存测试日期和模型 ID。


**Claude（Anthropic）— 代码与 Agent 之王**


| 模型 | 定位 | 上下文 | 特点 |
|---|---|---|---|
| **Claude Opus 4.5** | 复杂任务 | 200K（基础窗口） | 长任务规划、复杂代码 |
| **Claude Sonnet 4.5** | 主力 | 200K（基础窗口） | 支持 extended thinking |
| **Claude Haiku 4.5** | 小快灵 | 200K | 高频调用、便宜快 |

测试时分别记录上下文上限、工具调用成功率、前缀缓存命中率与端到端延迟。


**OpenAI**


| 模型 | 定位 | 备注 |
|---|---|---|
| **GPT-5** | 旗舰 | 通用强 |
| **GPT-4.5** | 上一代主力 | 仍在大量产品中 |
| **o3 / o4** | 推理系列 | 数学/代码题霸 |


**Google Gemini 2.5**


- **Pro**：可用视频理解任务测试多模态能力
- **Flash**：超长上下文 + 极便宜


**开源阵营**


| 模型 | 厂家 | 特点 |
|---|---|---|
| **Llama 4** | Meta | 开源旗舰，本地可跑 |
| **DeepSeek V3 / R1** | DeepSeek | 可对比推理质量与费用 |
| **Qwen 3** | 阿里 | 可用中文任务评测 |


**选型矩阵**


| 场景 | 推荐 |
|---|---|
| 写代码 / Agent | Claude Sonnet 4.5 |
| 极致便宜批处理 | Haiku 4.5 / DeepSeek V3 |
| 多模态视频 | Gemini 2.5 Pro |
| 离线 / 数据敏感 | Llama 4 本地 |
| 中文创作 | Qwen 3 / Claude |
| 数学题 | o4 / DeepSeek R1 |

**比较维度**：上下文、价格（input/output）、速度（tok/s）、推理能力、Tool Use 稳定性、多模态、是否开源。

</details>

## 项目练习 · V0.2 接入真实模型，实现简单聊天

先在关闭网络的情况下跑 V0.1 的两条测试。把固定答案换成模拟客户端，再模拟一次上游超时。资料缺失时系统正常工作，超时时系统没能完成判断。若页面把两者都显示为“没有这条制度”，先拆开两条分支。最后才接真实模型，保留测试替身。

- **目标**：`POST /api/ask` 能调用模型返回答案；模型可替换（fake/本地/云）。
- **不变量**：超时/429/5xx/输出不合法有明确 `error_code` 与 `retryable`；密钥只在服务端；输出经过 Schema 校验。
- **实现**：参考 `examples/helpdesk.py` 的错误分类；`ModelClient` 封装超时、重试预算、截断检查；结构化输出用 JSON Schema/工具调用；`/api/ask` 返回 `Answer{status, source, text, error_code, retryable}`。
- **验收**：mock 测试覆盖 429/403/超时/非 JSON/截断；真实调用可用本地 Ollama 或云 API（`.env` 配置）；前端/curl 能拿到可读结果。
- **故障分析**：模型输出被截断（`done_reason=length`）时不要当正常答案；先核对输出上限和剩余上下文，再决定缩短答案、调整预算或返回 `invalid_output`。
- **练习**：把 `temperature=0` 也测两次，观察是否逐字节一致，解释为什么不能依赖它做幂等。

## 闭卷复盘

先合上笔记作答，再展开核对。哪一题答不完整，就回到对应步骤把原理再推一遍，不要带着模糊点进入下一课。

**本课难点自测（先逐题作答）**

**自测 1 · 模型只是在预测下一个 token**

为什么同一个问题问两次可能得到不同答案？temperature 控制的是什么？

**自测 2 · token 和上下文窗口**

为什么 10 万字的制度文档不能整篇塞进每次请求？至少说两个原因。

<details>
<summary>展开核对「本课难点自测」的直觉与卡点解析</summary>

**1. 模型只是在预测下一个 token**

- 直觉：训练目标是给定前文预测下一个 token 的概率分布；对话是条件续写，不是查询数据库。
- 卡点：把流畅表达当成事实可靠；模型没有"我不知道"的硬开关，需要 RAG 与拒答设计。

**2. token 和上下文窗口**

- 直觉：tokenizer 把文本切成 token（中文常见 1 字 1 到 2 个 token），计费、上下文长度、max_tokens 都按 token 算。
- 卡点：按字数估成本会偏差；上下文超限会报错或截断，长对话要做摘要或裁剪。

</details>

<details>
<summary>核心原理要点清单（自测后展开核对）</summary>

- LLM 是自回归下一 token 预测器：输入 token 序列 → Transformer 计算上下文表示 → 输出词表 logits → 采样出下一个 token 并追加循环；模型没有内置数据库，所有“知识”来自训练参数或当前上下文。
- API 调用三要素：模型、消息列表（system/user/assistant/tool 角色与状态机）、生成参数（温度/top_p/最大输出 token）；流式响应按 SSE 返回增量，需要处理首 token 延迟（TTFT）与截断（finish_reason=length）。
- 上下文窗口与计费按 token 计算（输入+输出），不是字数；中文、代码、特殊符号的 token 数差异大，预算与成本要按实际 tokenizer 估算并预留输出空间。
- 模型能力有边界：会幻觉、对提示注入脆弱、对数值计算与精确检索不可靠，所以需要工具调用、RAG 与输出校验。

</details>

<details>
<summary>原课自查清单汇总（逐项打勾，确认没有漏学）</summary>

**Checklist**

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

</details>

## 本课验收

依次模拟候选 F2、候选外的 F1、截断和 none。预期分别为引用、不可用、不可用和无资料。保存输入、实际状态和是否可重试。

<details>
<summary>先自己做，再展开核对过程与结果</summary>

直接调用 `answer("VPN 申请入口", model="stub")` 并拦截底层 HTTP，四种情况逐一核对状态与 `retryable`（该问题离线检索出的候选只有 `F2`，所以模型若选 `F1` 属于候选外来源）。

```python
from unittest.mock import patch
import httpx
from examples.helpdesk import answer

def fake_post(body):
    return httpx.Response(200, request=httpx.Request("POST", "http://test"), json=body)

cases = [
    ("候选 F2", {"done": True, "done_reason": "stop", "message": {"content": '{"id":"F2"}'}}),
    ("候选外 F1", {"done": True, "done_reason": "stop", "message": {"content": '{"id":"F1"}'}}),
    ("length 截断", {"done": True, "done_reason": "length", "message": {"content": '{"id":"F2"}'}}),
    ("选 none", {"done": True, "done_reason": "stop", "message": {"content": '{"id":"none"}'}}),
]
expected = [("quote", False), ("unavailable", False), ("unavailable", False), ("unknown", False)]
rows = []
for (label, payload), exp in zip(cases, expected):
    with patch("examples.helpdesk.httpx.post", return_value=fake_post(payload)):
        r = answer("VPN 申请入口", model="stub")
    assert (r.status, r.retryable) == exp, (label, r)
    rows.append((label, r.status, r.error_code, r.retryable))

for row in rows:
    print(f"{row[0]:10s} -> status={row[1]:11s} error={row[2]} retryable={row[3]}")
```

要点：截断（`done_reason="length"`）虽然 JSON 片段看着像对的开头，但业务上没输出完整结论，归入 `unavailable / invalid_output`；模型输出类错误重试大概率复现，所以 `retryable=False`，不像 429 限流或超时那样值得重试。

</details>

**仓库对照实验**　以下命令运行配套示例或检查环境。自己的实现还要用上面的输入单独验证。

```powershell
python -m unittest tests.test_helpdesk -v
```

---

原作者 Karovia · [W01-LLM全景与API](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W01-LLM%E5%85%A8%E6%99%AF%E4%B8%8EAPI.md) · 本站按主题合编，补充原理、勘误与实验。[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

[← 上一课](./52-手写mini-react-v2.md)　·　[主线目录](./index.md)　·　[下一课 · 54 提示词、上下文与结构化输出 →](./54-提示词、上下文与结构化输出.md)
