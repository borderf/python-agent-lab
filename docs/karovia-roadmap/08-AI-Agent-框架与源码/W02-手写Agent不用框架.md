# W02 · 手写 Agent，不用框架

> 原作者：Karovia · [上游原文](https://github.com/Karovia/fullstack-ai-agent-roadmap/blob/8b32f5dea4c2d65f3ecceb331f7ce3780bfc5752/%E5%85%A8%E6%A0%88%E5%AD%A6%E4%B9%A0%E8%B7%AF%E7%BA%BF/08-AI-Agent-%E6%A1%86%E6%9E%B6%E4%B8%8E%E6%BA%90%E7%A0%81/W02-%E6%89%8B%E5%86%99Agent%E4%B8%8D%E7%94%A8%E6%A1%86%E6%9E%B6.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
> 网页适配：转换 Obsidian 链接与页面格式，方便在本站阅读。

**本站配套**　[08　从工作流到有边界的 Agent](../../ai/08-loop.md)

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 核心（安全代码已替换） · 建议 60 分钟 · 先修：[12　Agent 循环、状态机、终止性与多智能体成本](../../foundations/12-agent-loop-state-machine.md) · [11　工具调用协议、权限与幂等副作用](../../foundations/11-tool-calling-auth-idempotency.md) · [原课 08 W01](W01-Agent%E5%85%A8%E6%99%AF%E4%B8%8E5%E6%A8%A1%E5%BC%8F.md)

**核心原理（先懂再写）**
- 手写循环的核心状态机：`messages` 历史 + 预算计数（步数/token/费用/时间）+ 重复动作检测 + 错误计数；每轮：调模型 → 若给最终回答结束 → 若给 `tool_calls` 则逐个执行并回填 `tool` 消息（每个 id 必须配对）→ 检查预算/停滞 → 继续。
- 工具执行结果无论成功失败都要回写为 `tool` 消息；未知工具、参数错误、执行异常都是可回写的错误结果，而不是抛断整个循环。
- 提前终止（预算耗尽/重复停滞/连续错误）时，必须为当前 assistant 消息中所有 `tool_calls` 补上 `skipped` 类型的 tool 响应，保证历史合法可被人工接管或下一轮调用。

**勘误与版本边界**
- 原文 `run_tool` 两处用 `eval(args['expr'])` 计算表达式（第 1 版带注释“生产别用”，第 2 版连注释都没有），极易被提示注入执行任意代码；本站已替换为自包含 AST 白名单 `safe_calc`（拒绝属性访问/函数调用/超大指数/除零）。

**最小动手验收**
- 运行 `python -m examples.principles_lab`，对照 `run_bounded_loop` 的测试理解最大步数、时间预算、重复检测与 tool 响应闭合。
- 基于 W02 代码补一个 `max_steps=5` 与重复动作熔断测试，断言终止时 `tool_pairing_valid(messages)` 为真。

**主线下一步**：[原课 08 W03](W03-LangGraph%E5%85%A5%E9%97%A8.md) · [12　Agent 循环、状态机、终止性与多智能体成本](../../foundations/12-agent-loop-state-machine.md) —— 进入 LangGraph，把状态与持久化交给图编排
:::

> 这一周你将**完全不用 LangGraph、不用任何 Agent 框架**，从 0 写一个约 300 行的 mini-agent，跑通 Claude Code 同款的"思考-工具-循环"内核。

**为什么要这么做？**
- 先手写一轮，标出消息追加、参数校验、工具执行和停止判断。换用框架后，再查这些职责分别由哪一层承担。
- 你看不懂 LangGraph 的源码，往往是因为不知道它在包装什么。
- 手写一遍后，你会惊讶："框架不过如此"。

读完这周，你能回答：
1. Agent 主循环到底循环什么？
2. tool_use 在 message 里长什么样？
3. 流式 + tool_use 怎么处理？
4. 历史压缩、错误重试、成本控制、人工审批 hook 在哪里加？

---

## 一、Agent 核心循环如何传递结果

下面是函数内部的协议伪代码。先把工具替换成只返回固定字符串的本地函数。第一轮模型请求查询，历史里先追加请求，再追加带相同 ID 的结果。第二轮模型才能看到上次查到了什么。若一次返回两个调用，就需要给两者分别写回结果。

读到 `while True` 时，先找它依赖哪个退出信号。若模型始终请求工具，该片段就无法自行停止。后续实现还需要限制预算、校验工具权限、处理异常和截断，并用真实回执核对完成状态。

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

def safe_calc(expr: str) -> float:
    """只允许数值与四则/取模/有限幂的 AST 白名单计算器（替代不安全的 eval）。"""
    import ast
    import operator

    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
           ast.Mod: operator.mod, ast.Pow: operator.pow}

    def ev(node, depth=0):
        if depth > 20:
            raise ValueError("表达式嵌套过深")
        if isinstance(node, ast.Expression):
            return ev(node.body, depth + 1)
        if (isinstance(node, ast.Constant) and not isinstance(node.value, bool)
                and isinstance(node.value, (int, float))):
            value = node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in ops:
            left, right = ev(node.left, depth + 1), ev(node.right, depth + 1)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("除数不能为 0")
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("指数过大")
            value = ops[type(node.op)](left, right)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            operand = ev(node.operand, depth + 1)
            value = operand if isinstance(node.op, ast.UAdd) else -operand
        else:
            raise ValueError(f"不支持的语法: {type(node).__name__}")
        if abs(value) > 1e15:
            raise ValueError("结果过大")
        return value

    return ev(ast.parse(expr.strip(), mode="eval"))


def run_tool(name, args):
    if name == "calculator":
        return str(safe_calc(args["expr"]))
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
    if name == "calculator": return str(safe_calc(args["expr"]))  # 复用第 1 版定义的 safe_calc
    if name == "get_weather": return f"{args['city']} 24度晴"
    return "unknown"
```

主循环不变——一次返回多个 `tool_use`，遍历执行即可。提问 "北京和上海各 24 度还是 25 度？哪个更凉？" 时，Claude 会**同一回合**返回两个 `get_weather` 调用。

---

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

流式返回能让用户在完整答案生成前读到首段。分别记录从请求发出到首段可见、到最终完成的时间，两者可能变化不同。工具参数必须等到完整接收并通过校验后再执行。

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
