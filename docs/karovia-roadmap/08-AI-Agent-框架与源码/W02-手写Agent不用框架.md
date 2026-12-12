# W02 · 手写 Agent，不用框架

<!-- course-reading -->
<a id="原理主线先读这里"></a>

### 用十几行代码跑完一次工具循环

先用固定的两条消息代替模型。这样每次都能看到相同的执行顺序。

```python
def find(key):
    return {"P200": 25}.get(key)

tools = {"lookup": find}
history = []
for action, value in [("lookup", "P200"), ("finish", None)]:
    if action == "finish":
        print(history)
        break
    if action not in tools:
        raise ValueError(action)
    result = tools[action](value)
    history.append((action, value, result))
```

第一轮按名字找到函数，查询结果 25 表示申请预付 25%。第二轮遇到结束信号，打印记录并退出。真正接模型时，把固定列表换成每轮根据历史取得的新消息。保留工具检查和停止条件。

**试一试**　如果模型一直返回 `lookup` 会怎样？

<details class="course-answer">
<summary>核对思路</summary>

固定列表总会耗尽，真实模型却可以不断请求。把外层循环限制为最多几步，退出时区分“已完成”和“用完次数”。

</details>

**独立练习**　把动作列表换成连续三次查询，规定最多执行两次。核对第三次没有进入工具，且最终记录明确说明次数用尽。
<!-- /course-reading -->

<details class="course-reference">
<summary>展开本章详解、原理与练习</summary>

[手写循环先处理哪几种结果](#原理深挖-1--手写循环先处理哪几种结果) · [同时提了两个请求，怎样把结果交回去](#原理深挖-2--同时提了两个请求怎样把结果交回去) · [工具失败后下一步做什么](#原理深挖-3--工具失败后下一步做什么) · [历史太长时可以删哪几条](#原理深挖-4--历史太长时可以删哪几条) · [用户拒绝以后怎样继续](#原理深挖-5--用户拒绝以后怎样继续) · [如何让循环一定停下来](#原理深挖-6--如何让循环一定停下来)

<!-- course-material -->

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W02-%E6%89%8B%E5%86%99Agent%E4%B8%8D%E7%94%A8%E6%A1%86%E6%9E%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 本站改编了页面格式和部分讲解，另写了开篇案例与自测。

> 这一周你将**完全不用 LangGraph、不用任何 Agent 框架**，从 0 写一个约 300 行的 mini-agent，跑通 Claude Code 同款的"思考-工具-循环"内核。

**为什么要这么做？**
- 框架是一层抽象，**不亲手写一遍永远不知道里面在干什么**。
- 你看不懂 LangGraph 的源码，往往是因为不知道它在包装什么。
- 手写一遍后，你会惊讶："框架不过如此"。

读完这周，你能回答：
1. Agent 主循环到底循环什么？
2. tool_use 在 message 里长什么样？
3. 流式 + tool_use 怎么处理？
4. 历史压缩、错误重试、成本控制、人工审批 hook 在哪里加？

---

## 一、Agent 核心循环骨架（30 秒看懂）

```python
while True:
    response = llm.create(messages=messages, tools=tools)
    messages.append(assistant_message_from(response))

    if response.stop_reason == "end_turn":
        return  # 模型说"我做完了"

    # 模型要求调工具
    tool_results = []
    for block in response.content:
        if block.type == "tool_use":
            result = execute(block.name, block.input)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result
            })
    messages.append({"role": "user", "content": tool_results})
```

**就这 10 行**。下面我们一版一版加功能。

---

<!-- course-supplement: 一、Agent 核心循环骨架（30 秒看懂） -->
<a id="原理深挖-1--循环的状态机本质模型只产出输出应用决定继续"></a>

### 原理深挖 1 · 手写循环先处理哪几种结果

每次模型返回后，先看这次是最终答案、工具请求，还是异常结束。答案可以交给校验程序，工具请求要执行后再回填，异常结束则记录原因。不要把所有没有工具请求的回复都当作成功。

用脚本化响应序列（第一轮请求计算器，第二轮给最终答案）驱动骨架，断言历史结构。这是机制模拟，不调用真实模型。

```python
SCRIPT = [
    {"stop_reason": "tool_use",
     "content": [{"type": "tool_use", "id": "t1",
                  "name": "calculator", "input": {"expr": "(123+456)*7"}}]},
    {"stop_reason": "end_turn",
     "content": [{"type": "text", "text": "结果是 4053"}]},
]

def fake_llm(messages):
    turns = sum(1 for m in messages if m["role"] == "assistant")
    return SCRIPT[turns]

def execute(name, args):
    assert name == "calculator"
    return str(eval(args["expr"]))  # 演示用固定输入，生产别用 eval

messages = [{"role": "user", "content": "(123+456)*7 是多少？"}]
while True:
    r = fake_llm(messages)
    messages.append({"role": "assistant", "content": r["content"]})
    if r["stop_reason"] == "end_turn":
        answer = "".join(b["text"] for b in r["content"] if b["type"] == "text")
        break
    results = [{"type": "tool_result", "tool_use_id": b["id"],
                "content": execute(b["name"], b["input"])}
               for b in r["content"] if b["type"] == "tool_use"]
    messages.append({"role": "user", "content": results})

print(answer)
print([m["role"] for m in messages])
assert messages[2]["content"][0]["tool_use_id"] == "t1"
assert messages[2]["content"][0]["content"] == "4053"
```

```text
结果是 4053
['user', 'assistant', 'user', 'assistant']
```

角色序列 `user → assistant → user → assistant` 就是循环的心跳：每轮两次追加缺一不可；断言验证结果按 id 配对，且 4053 是执行端算出来的，不是模型生成的。

误解一："模型记得上一轮"——不追加历史，下一轮就是从零开始。误解二：靠搜索回复文本里有没有工具名来决定是否执行工具——判定依据只能是块类型与 `stop_reason`。边界：`stop_reason` 不止这两种取值（如输出被截断的 `max_tokens`），本骨架只处理两个分支，生产版必须覆盖其余情况，否则会把截断响应当正常。


<!-- /course-supplement -->

## 二、第 1 版：单工具 Calculator Agent

```python
# v1_calculator.py
import os, json
from anthropic import Anthropic

client = Anthropic()
MODEL = "claude-sonnet-4-5"

TOOLS = [{
    "name": "calculator",
    "description": "执行数学表达式，例如 '1+2*3'",
    "input_schema": {
        "type": "object",
        "properties": {"expr": {"type": "string"}},
        "required": ["expr"]
    }
}]

def run_tool(name, args):
    if name == "calculator":
        return str(eval(args["expr"]))  # demo 用 eval，生产别用
    return f"unknown tool: {name}"

def agent(user_msg: str):
    messages = [{"role": "user", "content": user_msg}]
    while True:
        r = client.messages.create(
            model=MODEL, max_tokens=1024, tools=TOOLS, messages=messages
        )
        messages.append({"role": "assistant", "content": r.content})

        if r.stop_reason == "end_turn":
            # 找文本块输出
            return "".join(b.text for b in r.content if b.type == "text")

        # 处理 tool_use
        tool_results = []
        for b in r.content:
            if b.type == "tool_use":
                result = run_tool(b.name, b.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": b.id,
                    "content": result
                })
        messages.append({"role": "user", "content": tool_results})

if __name__ == "__main__":
    print(agent("(123 + 456) * 7 是多少？"))
```

跑一下，你会看到 Claude 主动调了 `calculator`，再回答你。

---

## 三、第 2 版：多工具 + 并行调用

Claude 一次可以返回多个 `tool_use` 块（并行调用）。

```python
TOOLS = [
    {"name": "calculator", "description": "...", "input_schema": {...}},
    {"name": "get_weather", "description": "查天气",
     "input_schema": {
         "type": "object",
         "properties": {"city": {"type": "string"}},
         "required": ["city"]
     }},
]

def run_tool(name, args):
    if name == "calculator": return str(eval(args["expr"]))
    if name == "get_weather": return f"{args['city']} 24度晴"
    return "unknown"
```

主循环不变——一次返回多个 `tool_use`，遍历执行即可。提问 "北京和上海各 24 度还是 25 度？哪个更凉？" 时，Claude 会**同一回合**返回两个 `get_weather` 调用。

---

<!-- course-supplement: 三、第 2 版：多工具 + 并行调用 -->
<a id="原理深挖-2--工具分发与-id-配对一回合多条调用必须全部回应"></a>

### 原理深挖 2 · 同时提了两个请求，怎样把结果交回去

用工具名在注册表里找实现，用调用编号匹配这一次的结果。若同一轮有两次同名调用，它们仍然有各自的编号。按所用协议为每个请求提供结果或错误，避免下一轮缺少其中一条。

注册表分发 + 同一回合三个 tool_use（其中一个是未注册工具），断言回填覆盖全部 id。这是机制模拟。

```python
REGISTRY = {
    "calculator": lambda args: str(eval(args["expr"])),  # 演示用固定输入
    "get_weather": lambda args: f"{args['city']} 24度晴",
}

def dispatch(name, args):
    fn = REGISTRY.get(name)
    if fn is None:
        return f"ERROR: unknown tool {name}"
    return fn(args)

turn = [
    {"type": "tool_use", "id": "a", "name": "get_weather", "input": {"city": "北京"}},
    {"type": "tool_use", "id": "b", "name": "get_weather", "input": {"city": "上海"}},
    {"type": "tool_use", "id": "c", "name": "search", "input": {"q": "天气"}},
]
results = [{"type": "tool_result", "tool_use_id": b["id"],
            "content": dispatch(b["name"], b["input"])} for b in turn]
assert {r["tool_use_id"] for r in results} == {"a", "b", "c"}
for r in results:
    print(r["tool_use_id"], r["content"])
by_id = {r["tool_use_id"]: r["content"] for r in reversed(results)}
assert by_id["b"] == "上海 24度晴"
print("按 id 取结果与排列顺序无关:", by_id["b"])
```

```text
a 北京 24度晴
b 上海 24度晴
c ERROR: unknown tool search
按 id 取结果与排列顺序无关: 上海 24度晴
```

未注册的 `search` 没有让循环崩溃，而是变成一条错误观察；结果倒序后按 id 仍取对归属，证明配对靠 id 不靠顺序。

误解一："并行调用必须并发执行"——串行执行完全合法，并发只影响延迟，不影响协议正确性。误解二："结果按完成顺序回填，模型自己能对上"——模型按 id 配对，id 错了结果就安到别的调用头上。边界：哪怕工具执行失败或名字不存在，每个 id 都必须有回应。缺一条，下一次请求整体无效。


<!-- /course-supplement -->

## 四、第 3 版：加 system prompt

```python
SYSTEM = """你是一个严谨的助理。规则：
1. 不知道答案就说不知道，不要瞎编。
2. 调工具前先告诉用户你要做什么。
3. 工具失败时换思路再试。
"""

r = client.messages.create(
    model=MODEL, max_tokens=1024,
    system=SYSTEM, tools=TOOLS, messages=messages
)
```

System prompt 是**控制 Agent 性格和边界**的最直接手段。

---

## 五、第 4 版：错误重试

```python
import time

def safe_run(name, args, retries=2):
    for i in range(retries + 1):
        try:
            return run_tool(name, args)
        except Exception as e:
            if i == retries:
                return f"ERROR: {e}"  # 把错误塞回给 LLM，让它自己决定下一步
            time.sleep(1.5 ** i)
```

**关键**：错误也是给 LLM 看的"工具结果"。LLM 看到 ERROR 会自己换思路。

---

<!-- course-supplement: 五、第 4 版：错误重试 -->
<a id="原理深挖-3--错误是观察先分类再决定重试还是回填"></a>

### 原理深挖 3 · 工具失败后下一步做什么

输入日期格式错误，返回需要的格式。临时超时，在剩余时间内有限重试。用户无权读取，结束相关操作。把原因写进本次调用的结果，下一轮才有依据换一种做法。

模拟瞬时故障（第三次成功）与确定性故障（永远除零），统计尝试次数。再验证错误转观察后循环继续。这是机制模拟，sleep 用空操作代替。

```python
def safe_run(fn, retries=2, sleep=lambda s: None):
    for i in range(retries + 1):
        try:
            return fn()
        except Exception as e:
            if i == retries:
                return f"ERROR: {e}"
            sleep(1.5 ** i)

calls = {"n": 0}
def flaky():
    calls["n"] += 1
    if calls["n"] < 3:
        raise TimeoutError("上游超时")
    return "ok"

print("瞬时故障:", safe_run(flaky), "| 尝试", calls["n"], "次")

zero = {"n": 0}
def always_zero():
    zero["n"] += 1
    return 1 / 0

print("确定性故障:", safe_run(always_zero), "| 白白尝试", zero["n"], "次")

history = []
for expr in ["1/0", "1/2"]:
    try:
        obs = str(eval(expr))
    except Exception as e:
        obs = f"ERROR: {e}"
    history.append(obs)
assert history == ["ERROR: division by zero", "0.5"]
print("错误转观察后循环继续:", history)
```

```text
瞬时故障: ok | 尝试 3 次
确定性故障: ERROR: division by zero | 白白尝试 3 次
错误转观察后循环继续: ['ERROR: division by zero', '0.5']
```

瞬时故障第三次尝试成功；除零重试三次全失败，最终变成观察进入历史，下一步照常推进——重试花在了不该花的地方，这正是需要分类的原因。

误解："重试次数越多越稳"——确定性故障重试纯属烧预算。对非幂等工具（转账、发邮件）盲目重试还可能重复产生副作用，重试只适用于幂等或明确瞬时的调用。边界一：重试耗尽后的 ERROR 文本仍必须携带原 tool_use_id 回填，不能悄悄丢弃。边界二：`except Exception` 会把你自己的代码 bug（如拼错的键名）也吞成"工具错误"，调试时先区分工具域失败与程序缺陷。


<!-- /course-supplement -->

## 六、第 5 版：流式（streaming）+ tool_use 块

```python
def agent_stream(user_msg):
    messages = [{"role": "user", "content": user_msg}]
    while True:
        with client.messages.stream(
            model=MODEL, max_tokens=2048,
            system=SYSTEM, tools=TOOLS, messages=messages
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    if event.delta.type == "text_delta":
                        print(event.delta.text, end="", flush=True)
            final = stream.get_final_message()

        messages.append({"role": "assistant", "content": final.content})
        if final.stop_reason == "end_turn":
            return

        tool_results = []
        for b in final.content:
            if b.type == "tool_use":
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": b.id,
                    "content": safe_run(b.name, b.input)
                })
        messages.append({"role": "user", "content": tool_results})
```

流式的好处：用户**立刻看到模型在打字**，体验差 100 倍。

---

## 七、第 6 版：历史压缩

当 `messages` 很长（> 100k token），模型会变慢、变贵。压缩思路：

```python
def compress_if_long(messages, threshold=80_000):
    # 简单做法：用 client.messages.count_tokens 估算
    tokens = client.messages.count_tokens(
        model=MODEL, messages=messages
    ).input_tokens
    if tokens < threshold:
        return messages

    # 取早期前 80% 摘要 + 最后 20% 保留
    cut = int(len(messages) * 0.8)
    early, recent = messages[:cut], messages[cut:]

    summary = client.messages.create(
        model=MODEL, max_tokens=2048,
        messages=[{"role": "user",
                   "content": f"用 500 字总结以下对话历史：\n{early}"}]
    ).content[0].text

    return [{"role": "user",
             "content": f"[历史摘要]\n{summary}"}] + recent
```

> Claude Code 用的是更复杂的"分段摘要 + 关键信息保留"。

---

<!-- course-supplement: 七、第 6 版：历史压缩 -->
<a id="原理深挖-4--历史是唯一状态压缩不能切断工具调用对"></a>

### 原理深挖 4 · 历史太长时可以删哪几条

工具请求和它的返回结果是一对。若只删掉请求，剩下的结果就没有对应的来源。按完整轮次压缩已结束的内容，保留仍在等待的操作、关键参数和证据编号。需要恢复的业务状态还要单独保存。

构造含 4 对工具调用的历史，按 80% 切一刀，检测孤儿结果，再把切点回移到配对完整。这是机制模拟，摘要用固定字符串代替。

```python
def tu(i):
    return {"role": "assistant",
            "content": [{"type": "tool_use", "id": f"t{i}", "name": "calc", "input": {}}]}

def tr(i):
    return {"role": "user",
            "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "42"}]}

history = [{"role": "user", "content": "帮我算 4 个数"}]
for i in range(4):
    history += [tu(i), tr(i)]
history.append({"role": "assistant", "content": [{"type": "text", "text": "都算完了"}]})

def unpaired(msgs):
    bad = 0
    for i, m in enumerate(msgs):
        if not isinstance(m["content"], list):
            continue
        prev = msgs[i - 1]["content"] if i > 0 else []
        if not isinstance(prev, list):
            prev = []
        prev_ids = {b["id"] for b in prev if b["type"] == "tool_use"}
        bad += sum(1 for b in m["content"]
                   if b["type"] == "tool_result" and b["tool_use_id"] not in prev_ids)
    return bad

cut = int(len(history) * 0.8)
recent = history[cut:]
print("朴素切点 cut =", cut, "孤儿结果:", unpaired(recent))
while unpaired(recent):
    cut -= 1
    recent = history[cut:]
print("安全切点 cut =", cut, "孤儿结果:", unpaired(recent))
summary = [{"role": "user", "content": "[历史摘要] 前 3 次计算结果均为 42"}]
compressed = summary + recent
assert unpaired(compressed) == 0
assert compressed[1]["content"][0]["id"] == "t3"
print("压缩后消息数:", len(compressed))
```

```text
朴素切点 cut = 8 孤儿结果: 1
安全切点 cut = 7 孤儿结果: 0
压缩后消息数: 4
```

朴素切点 8 恰好只留下 tr(3)，产生一条孤儿结果；回移到 7 后 t3 这一对完整保留，拼接摘要后的历史通过校验，10 条消息压成 4 条。

误解："压缩是无损的"——细节一旦进入摘要就无法逐字找回，后续步骤若依赖精确值，必须把它显式写进摘要或单独验证。边界一：切点不能拆散工具对，压缩后的首条消息仍要满足角色约束。边界二：压缩本身要调一次模型，也花钱、也可能丢信息。阈值定得太低会频繁压缩，太高则每轮都贵，是经验权衡而非精确公式。


<!-- /course-supplement -->

## 八、第 7 版：人工审批 hook

危险操作（删文件、付款、发邮件）必须问人：

```python
DANGEROUS = {"delete_file", "send_email", "run_shell"}

def maybe_ask_human(name, args):
    if name in DANGEROUS:
        print(f"\n[审批] Agent 要执行: {name}({args})")
        ans = input("批准吗 (y/N): ").strip().lower()
        if ans != "y":
            return "USER_REJECTED: 用户拒绝执行"
    return None  # 没拦截

def safe_run(name, args, retries=2):
    rejection = maybe_ask_human(name, args)
    if rejection:
        return rejection
    # ... 后续重试逻辑
```

---

<!-- course-supplement: 八、第 7 版：人工审批 hook -->
<a id="原理深挖-5--审批是控制流拒绝也是一条必须回填的观察"></a>

### 原理深挖 5 · 用户拒绝以后怎样继续

用户拒绝提交后，程序记录拒绝决定，不执行写入，并告诉模型本次操作已被拒绝。模型可以解释当前状态或提供修改入口。若把拒绝当成网络失败重试，就会重复请求用户已经拒绝的操作。

用脚本化答案代替 input()，验证拒绝后副作用为零、配对不缺，批准后正常执行。这是机制模拟。

```python
side_effects = []
def delete_file(path):
    side_effects.append(path)
    return f"deleted {path}"

DANGEROUS = {"delete_file"}
def approve(name, args, answer):
    if name in DANGEROUS and answer != "y":
        return "USER_REJECTED: 用户拒绝执行"
    return None

def guarded_run(name, args, answer):
    rejection = approve(name, args, answer)
    if rejection:
        return rejection
    return delete_file(args["path"])

call = {"type": "tool_use", "id": "d1",
        "name": "delete_file", "input": {"path": "out/poem.txt"}}
obs = guarded_run(call["name"], call["input"], answer="n")
result = {"type": "tool_result", "tool_use_id": call["id"], "content": obs}
assert side_effects == []
assert result["tool_use_id"] == "d1"
print("拒绝后的观察:", obs)
obs2 = guarded_run(call["name"], call["input"], answer="y")
print("批准后的观察:", obs2, "| 副作用记录:", side_effects)
```

```text
拒绝后的观察: USER_REJECTED: 用户拒绝执行
批准后的观察: deleted out/poem.txt | 副作用记录: ['out/poem.txt']
```

拒绝发生在副作用之前：`side_effects` 为空，但 d1 仍拿到配对的观察；批准后才真正执行——拒绝没有中断循环，只改变了模型下一轮的输入。

误解："模型在 prompt 里答应会先问我，就安全了"——承诺不是强制，硬闸门必须在代码里。边界一：按工具名划危险粒度太粗，`run_shell` 跑 `ls` 与跑 `rm` 风险完全不同，生产应按参数再分级。边界二：拒绝文本应说明原因，否则模型可能反复重试同一调用直到烧穿预算（原理深挖 6）。`input()` 阻塞也不适合异步服务，生产用暂停/恢复式审批。


<!-- /course-supplement -->

## 九、第 8 版：可观测性（trace）

```python
import json, time, pathlib

class Trace:
    def __init__(self, path="trace.jsonl"):
        self.path = pathlib.Path(path)
    def log(self, kind, payload):
        self.path.open("a").write(json.dumps({
            "t": time.time(), "kind": kind, "data": payload
        }, default=str) + "\n")

trace = Trace()

# 在主循环每一步记录
trace.log("step_start", {"messages_len": len(messages)})
trace.log("llm_response", {"stop_reason": r.stop_reason,
                           "usage": r.usage.model_dump()})
trace.log("tool_call", {"name": b.name, "input": b.input,
                        "result_preview": result[:200]})
```

事后就能复现 Agent 的每一步。

---

## 十、第 9 版：成本控制

```python
class Budget:
    def __init__(self, max_steps=20, max_cost_usd=1.0):
        self.steps, self.cost = 0, 0.0
        self.max_steps, self.max_cost = max_steps, max_cost_usd

    def add(self, usage):
        self.steps += 1
        # Sonnet 4.5 价格：$3/M input, $15/M output（示例）
        self.cost += (usage.input_tokens * 3 + usage.output_tokens * 15) / 1_000_000
        if self.steps >= self.max_steps:
            raise RuntimeError(f"超步数限制 {self.max_steps}")
        if self.cost >= self.max_cost:
            raise RuntimeError(f"超预算 ${self.max_cost:.2f}")
```

每次 LLM 返回后 `budget.add(r.usage)`。

---

<!-- course-supplement: 十、第 9 版：成本控制 -->
<a id="原理深挖-6--终止与预算熔断由应用书写不托付模型自觉"></a>

### 原理深挖 6 · 如何让循环一定停下来

在发出请求前检查剩余步数和截止时刻，每次调用都消耗预算，包括失败的调用。若反复收到相同请求且没有新资料，也可以提前结束，返回已完成的工作和仍缺的条件。

用三条脚本化 usage 序列驱动简化版 Budget：自然收敛、步数熔断、费用熔断。这是机制模拟，usage 为固定数值，不是真实计费。

```python
class Budget:
    def __init__(self, max_steps=20, max_cost=1.0):
        self.steps, self.cost = 0, 0.0
        self.max_steps, self.max_cost = max_steps, max_cost

    def add(self, input_tokens, output_tokens):
        self.steps += 1
        self.cost += (input_tokens * 3 + output_tokens * 15) / 1_000_000
        if self.steps >= self.max_steps:
            raise RuntimeError(f"超步数限制 {self.max_steps}")
        if self.cost >= self.max_cost:
            raise RuntimeError(f"超预算 ${self.max_cost:.2f}")

def run_with_budget(usages, max_steps=20, max_cost=1.0):
    b = Budget(max_steps, max_cost)
    try:
        for tin, tout in usages:
            b.add(tin, tout)
        return f"自然结束 steps={b.steps} cost=${b.cost:.4f}"
    except RuntimeError as e:
        return f"熔断: {e} (已花费 ${b.cost:.4f})"

print(run_with_budget([(1000, 200)] * 3))
print(run_with_budget([(1000, 200)] * 30, max_steps=5))
print(run_with_budget([(200_000, 10_000)] * 10, max_cost=1.0))
```

```text
自然结束 steps=3 cost=$0.0180
熔断: 超步数限制 5 (已花费 $0.0300)
熔断: 超预算 $1.00 (已花费 $1.5000)
```

第三条路径值得盯住：预算 $1.00，实际花到 $1.50 才停——调用后检查让越线的那一轮完整发生，这就是"最多一轮超调"的具体形态。

误解一："max_steps 够大就安全"——单轮 20 万 input 也能一步烧穿预算，费用熔断与步数熔断相互独立，缺一不可。误解二："熔断 = 失败，应该从头重跑"——历史还在，审查后可以续跑，从头重跑往往更贵。边界：若要硬上限不超调，必须在调用前预估（count_tokens）并留出余量，而不是调用后结算。两种检查点各有成本与精度取舍。


<!-- /course-supplement -->

## 十一、第 10 版：多步规划

让 Agent 先列计划再执行：

```python
PLAN_PROMPT = """
在执行任何工具之前，先用 1-5 步描述你的计划。
格式：
PLAN:
1. ...
2. ...
然后再开始动手。
"""
SYSTEM = SYSTEM + "\n" + PLAN_PROMPT
```

或更结构化：先调一个 `make_plan` 工具产出 JSON 计划，再逐步执行。

---

## 十二、整合：把 10 版拼成 mini-agent.py（约 300 行）

文件结构：

```
mini_agent/
  __init__.py
  agent.py        # 主循环
  tools.py        # 工具集（calculator, read_file, write_file, shell, search）
  budget.py       # 成本控制
  trace.py        # 可观测
  compress.py     # 历史压缩
  approve.py      # 人工审批
  cli.py          # 命令行入口
```

`agent.py` 主类（精简示意）：

```python
class MiniAgent:
    def __init__(self, system, tools, budget=None,
                 trace=None, dangerous=set(), max_steps=20):
        self.client = Anthropic()
        self.system = system
        self.tools = tools
        self.budget = budget or Budget(max_steps=max_steps)
        self.trace = trace or Trace()
        self.dangerous = dangerous
        self.messages = []

    def run(self, user_msg):
        self.messages.append({"role": "user", "content": user_msg})
        while True:
            self.messages = compress_if_long(self.messages)
            r = self.client.messages.create(
                model=MODEL, max_tokens=2048,
                system=self.system, tools=self.tools,
                messages=self.messages
            )
            self.budget.add(r.usage)
            self.trace.log("llm", {"stop": r.stop_reason})
            self.messages.append({"role": "assistant", "content": r.content})

            if r.stop_reason == "end_turn":
                return "".join(b.text for b in r.content if b.type == "text")

            tool_results = []
            for b in r.content:
                if b.type == "tool_use":
                    if b.name in self.dangerous:
                        if not approve(b.name, b.input):
                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": b.id,
                                "content": "USER_REJECTED"
                            })
                            continue
                    try:
                        out = run_tool(b.name, b.input)
                    except Exception as e:
                        out = f"ERROR: {e}"
                    self.trace.log("tool", {"name": b.name, "out": out[:200]})
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": b.id,
                        "content": out
                    })
            self.messages.append({"role": "user", "content": tool_results})
```

---

## 十三、用 mini-agent 完成 5 个真实任务

写一份 `examples/run_tasks.py`：

1. **写文件**：让 Agent 写一首诗保存到 `out/poem.txt`
2. **跑命令**：让 Agent `ls -la` 当前目录并总结
3. **搜索**：接 Brave Search API 工具，让 Agent 查"2026 年最佳本地模型"
4. **计算**：复杂数学应用题
5. **总结**：让 Agent 读 README.md 并输出 3 行摘要

每个任务后看 `trace.jsonl`，能完整复现每一步。

---

## 十四、开源到 GitHub

把 `mini_agent/` 推到 GitHub，README 写：
- 它是什么
- 为什么 300 行
- 怎么用
- 与 LangGraph / OpenAI Agents SDK 对比

> 这会成为你简历里**很硬的一个项目**——会有面试官问你"主循环里 stop_reason 有几种"。

---

## 十五、checklist

- [ ] 第 1 版能跑（calculator）
- [ ] 第 2 版多工具 + 并行调用
- [ ] system prompt 改写后行为变化能感受到
- [ ] 流式输出顺畅
- [ ] 历史压缩在长对话里触发过一次
- [ ] 危险操作弹出审批
- [ ] trace.jsonl 能完整复盘一次跑
- [ ] budget 超了能正常熔断
- [ ] 5 个真实任务全部跑通
- [ ] 仓库 push 到 GitHub

---

## 十六、参考

- Anthropic 官方 Cookbook · `tool_use` 章
- Claude Code 开源版（Anthropic SDK 内核相同）
- 本路线 W01《Agent 全景》
- Anthropic API 文档 · streaming + tool_use

**手写完了再看 LangGraph，你会发现"哦，原来它就是把这些抽象成了图"。** 这正是下一周的内容。

</details>
