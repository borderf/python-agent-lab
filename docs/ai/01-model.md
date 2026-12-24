# 01　模型接入与结构化输出

::: tip 本站导学：定位、原理与勘误

**学习定位**：精读 · 建议 50 分钟 · 先修：[07　Tokenizer、Transformer 与采样解码](../foundations/07-tokenizer-transformer-decoding.md) · [08　自回归推理、KV Cache 与结构化输出](../foundations/08-context-kvcache-structured-output.md) · [00　把已有后端经验用到 AI 项目里](00-bridge.md)

**核心原理（先懂再写）**
- 调用模型的三层契约：**HTTP/传输层**（超时、429、5xx 重试）→ **响应完整性层**（`done`/`finish_reason` 是否截断）→ **业务 Schema 层**（字段集合、枚举值、类型严格校验），三层缺一不可。
- `temperature=0` 不保证逐字节确定性：浮点归约顺序、批处理调度、硬件差异都可能让采样结果不同，所以系统不能依赖“同 prompt 必然同输出”，必须有输出校验与幂等。
- 结构化输出优先用约束解码/JSON Schema（如 `format` / `response_format`），比在提示词里“请只输出 JSON”可靠得多；但语法合法≠语义合法，字段值是否越权、是否存在仍要代码校验。
- Claude 4.6 及更新模型已不支持最后一轮 assistant prefill（请求会返回 400），替代方案是明确指令 + 结构化输出/工具 schema，不要再把 prefill 当通用技巧。

**勘误与版本边界**
- 旧教程中的 assistant prefill 锁格式写法对 Claude 4.6+ 会直接 400；用 JSON Schema / 工具调用替代。
- `select()` 里校验 `done is True` 且 `done_reason != 'length'` 是为了拦截截断造成的半截 JSON，这个检查不能省。

**最小动手验收**
- 跑 `python -m examples.helpdesk`，再用 `HELPDESK_MODEL=...` 接入本地 Ollama（可选），观察无模型与有模型两种路径。
- 先运行 `tests/test_helpdesk.py` 里已有的非 JSON 用例，再补一条“JSON 可解析但结果是数组”的用例，断言 `error_code == 'invalid_output'` 且 `retryable is False`。

**主线下一步**：[02　上下文工程、记忆与缓存](02-context.md) · [08　自回归推理、KV Cache 与结构化输出](../foundations/08-context-kvcache-structured-output.md) —— 掌握结构化输出后进入上下文预算与缓存
:::

接 [07 W01 模型与 API](../karovia-roadmap/07-AI基础-Prompt与LLM/W01-LLM全景与API.md)。你要把“VPN 怎么申请”接到服务台。模型返回 HTTP 200、JSON 能解析、来源编号存在，这三个条件加在一起足够吗？

## 先拆响应，再接 SDK

在 `examples/helpdesk.py` 依次找到 `answer → select → Answer`。候选原文 F2 由程序取出。只允许模型选择 `F2` 或 `none`，最终文字从原始记录读取。这减少自由改写带来的事实偏差，也让错误可以定位到选择器。代价是暂时不能综合多份资料。

```json
{"done":true,"done_reason":"stop","message":{"content":"{\"id\":\"F2\"}"}}
```

外层是本地模型服务的响应，内层 `content` 仍是字符串。第一次解析拿到完成状态，第二次解析才得到业务字段。依次检查 HTTP、完成标志、截断、字段集合和候选集合。把 F2 换成 F1，F1 虽然存在于知识库，却没出现在本次候选中，应判为上游异常。返回 `none` 表示证据不足，和超时的处理不同。

## 做一次供应商切换演练

| 层 | 本地 Ollama | 千问兼容接口适配时要核对 |
| --- | --- | --- |
| 请求 | `format` 传 Schema，实验关闭流式 | 核对目标模型与思考模式是否支持 `response_format.json_schema` |
| 完成 | `done` 与 `done_reason` | 检查 choices、结束原因和空内容 |
| 计量 | 读返回的评估 token 计数 | 单独记录输入、输出、缓存用量和模型版本 |
| 降级 | 服务不可用返回 `unavailable` | 区分限流、超时、无权访问、格式不支持 |

按 [Ollama 结构化输出](https://docs.ollama.com/capabilities/structured-outputs) 和 [百炼结构化输出](https://help.aliyun.com/zh/model-studio/qwen-structured-output) 逐项核对。JSON Object 仅约束 JSON 形式。协议兼容不保证每个模型都执行严格 Schema。切换供应商时只替换适配函数，保持输出契约和测试不变。

## 故障注入

```powershell
python -m unittest discover -s tests -p test_helpdesk.py -v
python -m examples.helpdesk
```

阅读 `tests/test_helpdesk.py` 里的 `test_model`。测试把网络替换成受控响应。把 `done_reason` 设为 `length`，即使内容碰巧是合法 JSON 也应拒绝。再加入 `{"id":"none"}`，验证系统不会把正常拒答计入网络故障。

如果已在本机安装 Ollama 且有支持结构化输出的模型，在当前 PowerShell 设置 `$env:HELPDESK_MODEL="本机实际模型名"` 再运行第二条。之后用 `Remove-Item Env:HELPDESK_MODEL` 还原。记录模型标识和逐题变化。默认运行只测规则，不能据此评价模型效果。

**过关**　面试官问“模型已经用了严格 Schema，为什么还要做后端校验？”用 F1 不在本次候选、F2 不能证明报销政策两个反例，分别说明权限范围和语义支持。下一步看 [上下文](./02-context.md)。
