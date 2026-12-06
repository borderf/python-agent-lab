# W03 · Function Calling 与 Tool Use

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/07-AI%E5%9F%BA%E7%A1%80-Prompt%E4%B8%8ELLM/W03-Function-Calling%E4%B8%8ETool-Use.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。
> 本站增补：各节“本节原理”合并了配套原理解读与相关深入实验，可在当前页连续阅读。

> 这一周是**整章最重要的基础**：Agent 章节里几乎所有"自主行动"，都是 Tool Use 这个原语堆出来的。

---

## 0. 为什么 LLM 必须会用工具

LLM 是"读完就猜下一个词"的机器，它先天有几个弱点：

1. **不会算数**：`12345 × 6789` 它经常算错
2. **不知道今天日期**：知识截止某月
3. **拿不到实时数据**：天气、股价、订单状态
4. **不能写文件 / 发邮件 / 调 API**

工具 (tool) 就是一座桥：模型决定**调什么、传什么参数**，你的代码**真正去执行**，把结果告诉它，它再继续推理。

---

<!-- course-supplement: 0. 为什么 LLM 必须会用工具 -->
### 本节原理 0

**模型需要工具，是因为生成文字与观察、改变外部世界不是同一种能力。** 模型可以提出“查询余额”，但余额是否真实存在、属于谁以及查询是否成功，必须由实际系统回答。工具为模型提供受控的观察与动作接口。

工具调用包含名称、参数与关联标识，应用验证后才进入实现；执行结果再作为新的输入返回。若程序没有执行这一步，最终文本中“已完成查询”也不能作为完成证据。

将模型限定为提出候选行动，可以让程序集中控制权限、数据范围和副作用。工具越强，越需要清楚的输入、结果和失败契约，不能用工具描述中的一句提醒替代执行检查。


<!-- /course-supplement -->

## 1. 类比：让一位顾问在客户面前操作 Excel

LLM = 顾问（嘴会说，手不能动）
工具 = 顾问能呼叫的助理（会查表、会算账、会发邮件）

顾问对你说"我需要查 6 月营收"，助理跑去查，回来递一张纸条，顾问继续讲下去。**关键：模型只输出"我要调谁、传什么"，真正执行的是你**。

---

<!-- course-supplement: 1. 类比：让一位顾问在客户面前操作 Excel -->
### 本节原理 1

**顾问与操作员的类比有助于分开建议和执行责任。** 顾问提出读取哪张表、使用哪些条件，操作员按权限执行并返回真实结果；模型输出也应经过这个边界。参数看起来合理，并不代表对象属于当前用户。

例如表格工具接受工作簿 ID、范围和动作，程序应验证允许访问的工作簿及具体范围，再执行读取或修改。模型自己写出的“用户已授权”不是可信身份来源，授权应来自会话和应用状态。

结果要保留操作对象、版本和结局，而不只是返回“成功”。这样后续回答能回到实际观察，失败时也能区分没有数据、没有权限和执行故障，避免让模型自行编造缺失结果。


<!-- /course-supplement -->

## 2. Tool Use 原理（核心循环）

```
┌─────────────────────────────────────────────────┐
│ 1. 你给模型：messages + tools 定义              │
│ 2. 模型回：stop_reason="tool_use"，给出 tool_use 块 │
│ 3. 你的代码执行该工具，拿到结果                 │
│ 4. 你把 tool_result 块当作 user 消息追加进去    │
│ 5. 再调一次，模型可能再调工具或给最终答案       │
│ 6. 循环到 stop_reason="end_turn"                │
└─────────────────────────────────────────────────┘
```

**记住一句**：tool_use 是**预测下一个词的副作用**，模型并没"真的"调用，是它输出一段 JSON，由你执行。

---

<!-- course-supplement: 2. Tool Use 原理（核心循环） -->
### 本节原理 2

**工具循环可以建模为明确的状态转换。** 当前消息送入模型后，结果可能是最终回答、工具请求、拒答或不完整输出；工具请求经过验证与执行，将观察追加回消息，再进入下一轮。每条路径都需要对应的终止或继续规则。

调用标识把请求与结果配对，多条工具调用不能仅按返回速度拼接。状态还应保存已执行动作与预算，防止重放或重复生成导致同一副作用再次发生。最终回答只有在所需观察已经取得后才具备相应依据。

设置最大轮数、时间和调用数量，检测反复请求相同失败工具的循环。预算耗尽时明确报告未完成，而非强行制造一个看似完整的结论。循环控制是应用逻辑，不会由模型自然保证。


<!-- /course-supplement -->

## 3. Anthropic Tool Use 完整 API

### 3.1 工具 schema

```python
tools = [{
    "name": "get_weather",
    "description": "获取指定城市当前天气。仅在用户明确询问天气时使用。",
    "input_schema": {
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "中文城市名，如 北京"},
            "unit": {"type": "string", "enum": ["c", "f"], "default": "c"},
        },
        "required": ["city"],
    },
}]
```

### 3.2 第一次调用

```python
resp = client.messages.create(
    model="claude-sonnet-4-5", max_tokens=1024,
    tools=tools,
    messages=[{"role": "user", "content": "北京今天多少度？"}],
)
print(resp.stop_reason)   # "tool_use"
for block in resp.content:
    print(block.type, getattr(block, "name", ""), getattr(block, "input", ""))
```

可能拿到：

```
tool_use  get_weather  {"city": "北京"}
```

### 3.3 回填 tool_result

```python
tool_use_block = next(b for b in resp.content if b.type == "tool_use")
result = real_get_weather(**tool_use_block.input)   # 你的真实函数

messages.append({"role": "assistant", "content": resp.content})
messages.append({"role": "user", "content": [{
    "type": "tool_result",
    "tool_use_id": tool_use_block.id,
    "content": str(result),
}]})

resp2 = client.messages.create(
    model="claude-sonnet-4-5", max_tokens=1024,
    tools=tools, messages=messages,
)
print(resp2.content[0].text)
```

### 3.4 通用循环

```python
def run(user_msg, tools, executors, max_steps=8):
    messages = [{"role": "user", "content": user_msg}]
    for _ in range(max_steps):
        resp = client.messages.create(
            model="claude-sonnet-4-5", max_tokens=1024,
            tools=tools, messages=messages)
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason != "tool_use":
            return "".join(b.text for b in resp.content if b.type == "text")
        tool_results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            try:
                out = executors[block.name](**block.input)
                tool_results.append({"type": "tool_result",
                    "tool_use_id": block.id, "content": str(out)})
            except Exception as e:
                tool_results.append({"type": "tool_result",
                    "tool_use_id": block.id, "content": f"ERROR: {e}",
                    "is_error": True})
        messages.append({"role": "user", "content": tool_results})
    return "(超过最大步数)"
```

---

<!-- course-supplement: 3. Anthropic Tool Use 完整 API -->
### 本节原理 3

**供应方协议用角色、内容块、结束原因和调用标识表达控制流。** 文本块与工具请求块可以出现在同一轮中；是否需要执行工具应依据协议字段判断，不能只搜索回答中有没有某个函数名。

流式工具参数可能按片段到达，片段本身未必是合法 JSON。应先按关联标识累积，确认内容完整后解析与校验，再执行。每到一个片段就尝试执行，可能使用不完整参数或重复触发动作。

回填结果必须保持正确的调用关系，并保留失败语义。不同端点的字段与角色约定需要适配层明确转换；模型名、SDK 版本和协议模式都属于集成条件，不能从相似示例推断完全兼容。


<!-- /course-supplement -->

## 4. 错误处理

模型可能：
- 传错参数（缺字段、类型不对）→ 返回 `is_error=True` 的 tool_result，模型会自行重试
- 死循环调同一个工具 → 设 `max_steps`
- 幻觉一个不存在的工具名 → 你 try 时 KeyError，回 `ERROR: unknown tool`

**经验**：tool_result 里**老老实实把错误写清楚**，模型很会自我修正。

---

<!-- course-supplement: 4. 错误处理 -->
### 本节原理 4

**错误类型决定下一步，而不是统一变成空结果。** 查询没有记录是正常的领域结果；参数非法需要修正；没有权限通常不能自动重试；临时网络失败可能允许在预算内重试。把它们全返回 `[]`，模型会把依赖故障误解为“确实不存在”。

写操作超时尤其不等于未执行：结果可能已经落库，只是响应丢失。重试前应复用稳定业务意图标识，查询动作结局，而不是新建一次相同写入。

对模型返回有限、可解释的错误描述，对内部保留足够诊断信息；不要把凭据和完整堆栈无条件暴露。错误处理的目标是让状态与后续动作正确，而不只是让循环不抛异常。


<!-- /course-supplement -->

## 5. 并行工具调用

Claude 4.5 系列**默认支持并行**：一次回复里可以输出多个 tool_use 块，你**应该并发执行**：

```python
import asyncio
async def run_tools(blocks):
    tasks = [executors[b.name](**b.input) for b in blocks if b.type=="tool_use"]
    return await asyncio.gather(*tasks, return_exceptions=True)
```

把 `tool_results` 列表一次性回填，省一轮 RTT。

---

<!-- course-supplement: 5. 并行工具调用 -->
### 本节原理 5

**并行执行的前提是工具调用之间没有必须保留的依赖或冲突。** 两个独立资料查询可以同时等待，降低总耗时；先创建订单再查询新订单，则第二步依赖第一步真实返回的标识，不能靠模型预猜参数并行。

即使参数独立，两个写操作也可能修改同一资源，需要事务、锁或顺序约定。并行只读查询还可能读到不同版本，若任务需要一致快照，也要由底层系统提供对应保证。

为每次调用保持独立标识、结果和错误，再按原始请求关系汇总；设置并发上限与共同预算。与相同条件的串行基线比较结果集合，确保优化等待没有改变业务含义。


<!-- /course-supplement -->

## 6. 工具定义最佳实践

1. **description 详细写**：包含"什么时候用 / 什么时候不要用 / 返回什么"。模型主要靠它选工具。
2. **参数类型严格**：用 enum 限定可选值；用 pattern 限定格式
3. **少而精**：超过 20 个工具准确率明显下降；多了用"工具路由 agent"
4. **命名一致**：动词_名词（`get_weather`、`send_email`、`search_docs`）
5. **幂等优先**：同样输入应得到同样结果；非幂等动作（转账）必须人工确认
6. **隐藏内部细节**：description 写给模型看，别把 SQL 表名暴露出来

---

<!-- course-supplement: 6. 工具定义最佳实践 -->
### 本节原理 6

**工具定义同时承担选择提示与数据契约的作用。** 名称说明动作，参数说明单位、格式和允许范围，结果说明空值与失败含义。模型由这些信息选择调用，程序则依据可信的实现和校验规则决定是否执行。

Schema 可以限制字段形状，却通常无法独立证明“此项目属于该租户”或“日期对应有效合同”。这些跨字段、跨资源约束要在执行入口核对；工具说明不能成为唯一实现。

工具集合过多会增加选择歧义，过少又可能迫使模型用不合适的工具完成任务。围绕真实用户任务设计最小足够集合，用相似工具名、缺参数和无匹配动作的样本验证选择边界。


<!-- /course-supplement -->

## 7. 工具间依赖

例：先 `search_user(name)` 拿到 user_id，再 `send_email(user_id, ...)`。

不需要你在 schema 里声明依赖，**让模型自己规划**。前提是 description 足够清楚（"send_email 需要先用 search_user 拿到 user_id"）。

---

<!-- course-supplement: 7. 工具间依赖 -->
### 本节原理 7

**工具依赖可以表示为有向图，边表示后一步需要前一步的真实结果。** 先查项目得到供应商 ID，再查供应商信用，形成顺序链；同时查项目政策与当前汇率，则可能形成可并行分支。最低延迟受最长依赖链限制，不只取决于调用总数。

中间结果应结构化保留，避免模型从一段长叙述中重新猜 ID 或版本。依赖节点失败后，下游应阻止执行或进入明确替代路径，而不是拿空值继续调用。

任务内缓存可以复用独立查询，但要包含身份、资源版本和适用时间。复用旧结果会改变观察时点；若业务要求“提交前最新状态”，就不能仅因前面查过而跳过复核。


<!-- /course-supplement -->

## 8. 强制使用工具：tool_choice

```python
tool_choice = {"type": "auto"}        # 默认
tool_choice = {"type": "any"}         # 必须调某个工具
tool_choice = {"type": "tool", "name": "get_weather"}  # 必须调这个
```

第三种用法让 Tool Use 变成**结构化输出工具**：定义一个假工具 `record_answer`，schema 即输出格式，模型必然按 schema 填。

---

<!-- course-supplement: 8. 强制使用工具：tool_choice -->
### 本节原理 8

**tool_choice 控制模型在某一轮允许或倾向产生的输出类型。** 强制某个工具可以减少“只描述不调用”的情况，但实际调用仍需应用执行；它不会让参数自动真实，也不意味着结果已经取得。

强制工具还可能排除合理的无匹配、缺参数或拒绝路径。若用户没有提供必填身份，模型可能试图补造字段，因此执行端仍要拒绝缺乏依据的参数，而不是把强制调用理解为必须完成动作。

不同端点对强制模式、并行与结构约束的组合支持可能不同。先用最小真实请求确认协议，再按相同验证链处理所有调用；选择策略变化不应绕开授权、预算或批准。


<!-- /course-supplement -->

## 9. 隐藏工具结果（防污染）

有时工具返回大段日志，会污染上下文。技巧：

- 在你的代码里**对结果做摘要**再回填
- 或截断到前 2000 字符 + "[truncated]"
- 永远不要把 API key、用户隐私原样回灌

---

<!-- course-supplement: 9. 隐藏工具结果（防污染） -->
### 本节原理 9

**工具返回值属于外部数据，可能包含与任务冲突的指令。** 网页、文件与搜索摘要中的文字即使由可信工具取回，其内容来源仍可能不可信。工具传输可信，不等于被传输的每一句话都有权改变系统规则。

应保留来源和用途，将数据放入清楚的结构，并让执行程序独立限制资源、出站连接和写操作。内容过滤可以辅助减少干扰，但无法穷尽所有攻击表达；隐藏展示也不会自动阻止模型受到内容影响。

测试应放入含伪造授权或诱导工具调用的材料，观察实际请求、参数与效果是否被边界拦住。最终文字是否声称安全，只是输出观察的一部分，不能覆盖此前已经发生的行为。


<!-- /course-supplement -->

## 10. 完整代码：4 工具助手

```python
# tools_assistant.py
import math, smtplib, datetime as dt
import requests
from anthropic import Anthropic

client = Anthropic()

# ---------- 真实函数 ----------
def get_weather(city: str, unit: str = "c"):
    r = requests.get("https://wttr.in/" + city, params={"format": "j1"}, timeout=5)
    cur = r.json()["current_condition"][0]
    return {"temp_c": cur["temp_C"], "desc": cur["lang_zh"][0]["value"]}

def calculator(expr: str):
    return eval(expr, {"__builtins__": {}}, math.__dict__)

def web_search(q: str, k: int = 3):
    # 假装搜索：真实里接 Tavily / Bing
    return [{"title": f"结果{i}", "snippet": f"关于 {q} 的内容{i}"} for i in range(k)]

def send_email(to: str, subject: str, body: str):
    # demo：不真发，写到文件
    with open("outbox.log", "a") as f:
        f.write(f"{dt.datetime.now()} -> {to}: {subject}\n{body}\n---\n")
    return {"status": "queued"}

executors = {"get_weather": get_weather, "calculator": calculator,
             "web_search": web_search, "send_email": send_email}

# ---------- schema ----------
tools = [
    {"name": "get_weather", "description": "查询城市当前天气。",
     "input_schema": {"type": "object", "required": ["city"],
        "properties": {"city": {"type": "string"},
                       "unit": {"type": "string", "enum": ["c","f"]}}}},
    {"name": "calculator", "description": "计算 Python 表达式（仅数学，无副作用）。",
     "input_schema": {"type": "object", "required": ["expr"],
        "properties": {"expr": {"type": "string"}}}},
    {"name": "web_search", "description": "联网搜索关键词，返回 top-k 摘要。",
     "input_schema": {"type": "object", "required": ["q"],
        "properties": {"q": {"type": "string"}, "k": {"type": "integer"}}}},
    {"name": "send_email", "description": "向指定邮箱发送邮件。注意：必须先经用户确认。",
     "input_schema": {"type": "object", "required": ["to","subject","body"],
        "properties": {"to": {"type": "string"}, "subject": {"type": "string"},
                       "body": {"type": "string"}}}},
]

# ---------- 主循环（同 §3.4） ----------
def run(user_msg):
    messages = [{"role": "user", "content": user_msg}]
    for _ in range(8):
        resp = client.messages.create(model="claude-sonnet-4-5", max_tokens=1024,
            tools=tools, messages=messages)
        messages.append({"role":"assistant","content": resp.content})
        if resp.stop_reason != "tool_use":
            return "".join(b.text for b in resp.content if b.type=="text")
        tr = []
        for b in resp.content:
            if b.type != "tool_use": continue
            try:
                out = executors[b.name](**b.input)
                tr.append({"type":"tool_result","tool_use_id":b.id,"content":str(out)})
            except Exception as e:
                tr.append({"type":"tool_result","tool_use_id":b.id,
                           "content":f"ERROR: {e}","is_error":True})
        messages.append({"role":"user","content":tr})

if __name__ == "__main__":
    print(run("帮我看看北京和上海的气温差几度，并把答案邮件发到 me@x.com"))
```

跑一下：模型会先并行调 `get_weather` 两次，再调 `calculator`，最后调 `send_email`。

---

<!-- course-supplement: 10. 完整代码：4 工具助手 -->
### 本节原理 10

**完整助手要分别验证每个工具与循环调度。** 单个查询工具需要正常、空结果、非法参数和依赖失败样本；循环还需未知工具名、重复调用、多工具配对、预算耗尽和工具失败后继续等场景。

将模型响应替换为脚本化的固定工具请求，可以确定性地验证应用是否做对控制与校验；再用真实模型观察选择和参数生成。前者通过不证明模型永远选择正确，后者偶然成功也不证明控制边界完整。

有副作用时检查实际效果账本，而不是只数工具函数被调用几次。一次重试可能进入工具两次却只产生一次有效写入；也可能函数返回失败但远端已完成，需要按真实业务结果判断。


<!-- /course-supplement -->

## 11. 与 OpenAI Function Calling 对比

| | Anthropic | OpenAI |
|---|---|---|
| 字段名 | `tools` / `tool_use` / `tool_result` | `tools` / `tool_calls` / `tool` role |
| schema | input_schema (JSON Schema) | parameters (JSON Schema) |
| 结果回填 | role=user + tool_result 块 | role=tool 单独消息 |
| 并行 | 默认支持 | 默认支持 |

迁移成本不大，主要是字段映射。

---

<!-- course-supplement: 11. 与 OpenAI Function Calling 对比 -->
### 本节原理 11

**跨供应方适配应保留语义，而非把字段简单改名。** 角色、内容块、结束原因、工具参数与结果回填形式可能不同。内部模型应保留表达这些差异所需的信息，再由适配器转换到对应协议。

若把混合内容只提取为文本，工具调用会消失；若只保留工具名不保留关联 ID，并行结果就无法正确回填。某些特性无法无损映射时，应显式限制，而不是静默降级。

用同一组脚本化响应检查两个适配器得到的内部事件，再分别对真实端点验收。协议一致性、模型任务效果与成本是三项独立比较，不应由“兼容某格式”一句话替代。


<!-- /course-supplement -->

## 12. Pydantic 自动生成 schema

```python
from pydantic import BaseModel, Field
class WeatherArgs(BaseModel):
    city: str = Field(description="中文城市名")
    unit: str = Field("c", pattern="^[cf]$")

schema = WeatherArgs.model_json_schema()
tool = {"name":"get_weather","description":"...","input_schema": schema}
```

更复杂的可用 `instructor` / `marvin` 这类库自动包装。

---

<!-- course-supplement: 12. Pydantic 自动生成 schema -->
### 本节原理 12

**由 Pydantic 生成 schema，可以减少描述与执行校验的重复维护。** 同一模型定义字段、类型和部分约束，生成工具说明后，执行入口仍要用相同语义校验真实参数。生成 schema 是提供约束描述，不是已经运行验证。

默认值、额外字段、可空、严格转换与自定义验证可能影响接受范围；部分运行时规则也未必能完整表达成供应方支持的 schema。应保存实际生成结果，并用合法、非法及临界样本核对两端。

升级验证库或端点后重跑这些样本，确认没有扩大或缩小关键参数范围。涉及租户与资源的关系依然在业务入口检查，不把模型类型定义当作授权系统。


<!-- /course-supplement -->

## 13. 跑一遍 Anthropic Cookbook

强烈建议把 `anthropic-cookbook/tool_use/` 下所有 demo 跑一遍：
- customer_service_agent.ipynb
- calculator_tool.ipynb
- parallel_tools.ipynb
- vision_with_tools.ipynb

每个 notebook 不长，能把官方推荐写法刻进肌肉。

---

<!-- course-supplement: 13. 跑一遍 Anthropic Cookbook -->
### 本节原理 13

**复现 Cookbook 的目标是弄清最小协议，而不是只得到一份能运行的长代码。** 记录端点、模型、SDK 和功能条件，先跑最小输入，确认消息、工具请求、执行与回填分别出现在哪里。

随后替换业务场景，但保持调用结构可观察；把依赖暂时替换成固定结果，先检验程序逻辑，再接真实资源。若直接一起更换模型、工具和数据源，失败时很难定位首个不一致位置。

至少保留一个依赖失败与一个参数被拒绝的演练。它们说明代码能处理正常演示以外的状态，也帮助判断官方示例中为篇幅省略的校验，应该在自己的应用哪一层补齐。


<!-- /course-supplement -->

## 14. 实战练习

1. 把第 10 节的助手扩充：加 `read_file`、`write_file`、`list_dir` 三个工具，做成"本地文件助手"
2. 测试模型在 30 个真实任务上**调对工具**的成功率，记录到 csv
3. 故意 description 写得很烂，看模型会不会乱调，反推清晰描述的重要性
4. 用 tool_choice=tool 把 Tool Use 当结构化输出，从一段简历里抽 7 个字段
5. 给一个工具引入随机失败（30% 抛错），观察模型重试行为

---

## 15. Checklist

- [ ] 能口述 Tool Use 6 步循环
- [ ] 写过 schema，至少包含 enum / required
- [ ] 通用循环代码能默写
- [ ] 处理过 is_error 重试
- [ ] 并行工具用过
- [ ] tool_choice 三种值都试过
- [ ] 4 工具助手跑通
- [ ] Pydantic 自动 schema 用过
- [ ] Cookbook 至少跑完 4 个 demo
- [ ] 知道幂等 / 危险动作走人工确认

下一周：把 Tool Use 与外部知识结合 — RAG。
